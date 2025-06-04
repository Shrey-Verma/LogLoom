from datetime import UTC, datetime, timezone
from typing import Any

from openai import OpenAI

# Import the new chunking functionality
from app.data.json_chunker import (
    ChunkMetadata,
    ChunkType,
    SemanticChunk,
    chunk_github_json,
    export_chunks_for_embedding,
    filter_chunks,
)
from settings import settings
# Import Weaviate client for RAG
from app.data.weaviate_client import get_weaviate_client


def flatten_json(data: dict[str, Any], parent_key: str = "", sep: str = ".") -> dict[str, Any]:
    """Flatten a nested dictionary/JSON structure into a flat dictionary with dot-notation keys.

    Args:
        data: The nested dictionary to flatten
        parent_key: The parent key for recursive calls
        sep: Separator to use between keys (default: '.')

    Returns:
        Flattened dictionary with dot-notation keys

    """
    items = []

    if isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else key

            if isinstance(value, dict):
                # Recursively flatten nested dictionaries
                items.extend(flatten_json(value, new_key, sep=sep).items())
            elif isinstance(value, list):
                # Handle lists by creating indexed keys
                for i, item in enumerate(value):
                    list_key = f"{new_key}{sep}{i}"
                    if isinstance(item, dict):
                        items.extend(flatten_json(item, list_key, sep=sep).items())
                    else:
                        items.append((list_key, str(item)))
                # Also add list length info
                items.append((f"{new_key}{sep}length", len(value)))
            else:
                # Convert all values to strings for LLM processing
                items.append((new_key, str(value)))

    return dict(items)


def chunk_data_for_rag(data: dict[str, Any]) -> dict[str, Any]:
    """Chunk GitHub data for RAG pipeline while maintaining context.

    This function creates semantic chunks from GitHub data that can be used
    for embedding and retrieval in a RAG system.

    Args:
        data: Input data containing repository info, statistics, and detailed PR/commit data

    Returns:
        Dictionary containing chunked data, metadata, and analysis

    """
    try:
        # Create semantic chunks from the data
        chunks = chunk_github_json(data)

        # Export chunks for embedding systems
        embedding_ready_chunks = export_chunks_for_embedding(chunks)

        # Analyze chunk distribution
        chunk_analysis = _analyze_chunks(chunks)

        return {
            "status": "success",
            "chunks": embedding_ready_chunks,
            "chunk_analysis": chunk_analysis,
            "total_chunks": len(chunks),
            "original_data": data,  # Keep for reference
            "timestamp": datetime.now(UTC).isoformat(),
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "chunks": [],
            "chunk_analysis": {},
            "total_chunks": 0,
            "original_data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        }


def _analyze_chunks(chunks: list[SemanticChunk]) -> dict[str, Any]:
    """Analyze chunk distribution and properties."""
    analysis = {
        "chunk_types": {},
        "languages": {},
        "authors": {},
        "priorities": {},
        "has_code_count": 0,
        "total_content_length": 0,
        "average_chunk_size": 0,
    }

    for chunk in chunks:
        # Count chunk types
        chunk_type = chunk.metadata.chunk_type.value
        analysis["chunk_types"][chunk_type] = analysis["chunk_types"].get(chunk_type, 0) + 1

        # Count languages
        if chunk.metadata.language:
            lang = chunk.metadata.language
            analysis["languages"][lang] = analysis["languages"].get(lang, 0) + 1

        # Count authors
        if chunk.metadata.author:
            author = chunk.metadata.author
            analysis["authors"][author] = analysis["authors"].get(author, 0) + 1

        # Count priorities
        priority = chunk.metadata.priority
        analysis["priorities"][priority] = analysis["priorities"].get(priority, 0) + 1

        # Count code chunks
        if chunk.metadata.has_code:
            analysis["has_code_count"] += 1

        # Sum content length
        analysis["total_content_length"] += len(chunk.content)

    # Calculate average
    if chunks:
        analysis["average_chunk_size"] = analysis["total_content_length"] // len(chunks)

    return analysis


def generate_rag_enhanced_summary(
    query: str,
    github_data: dict[str, Any] | None = None,
    search_limit: int = 5,
    chunk_filters: dict[str, Any] | None = None,
    store_new_data: bool = True
) -> dict[str, Any]:
    """Generate AI summary enhanced with RAG retrieval from vector database.
    
    This function:
    1. Optionally processes and stores new GitHub data
    2. Searches vector database for relevant chunks based on query
    3. Uses retrieved chunks as context for AI summary generation
    
    Args:
        query: Search query to find relevant context
        github_data: Optional new GitHub data to process and store
        search_limit: Number of chunks to retrieve from vector DB
        chunk_filters: Optional filters for chunk search
        store_new_data: Whether to store new data in vector DB
        
    Returns:
        Dictionary containing AI summary and metadata
    """
    try:
        weaviate_client = get_weaviate_client()
        
        # If new GitHub data provided, process and optionally store it
        new_chunks_stored = None
        if github_data:
            # Chunk the new data
            new_chunks = chunk_github_json(github_data)
            
            if store_new_data and new_chunks:
                store_result = weaviate_client.store_chunks(new_chunks)
                new_chunks_stored = store_result
                print(f"🔄 STORED: {store_result.get('stored_count', 0)} new chunks in vector DB")
        
        # Search for relevant chunks
        search_filters = chunk_filters or {}
        search_result = weaviate_client.search_chunks(
            query=query,
            limit=search_limit,
            **search_filters
        )
        
        if search_result["status"] != "success":
            raise RuntimeError(f"Vector search failed: {search_result.get('error')}")
        
        retrieved_chunks = search_result["chunks"]
        print(f"🔍 RETRIEVED: {len(retrieved_chunks)} relevant chunks from vector DB")
        
        # Create enhanced prompt with retrieved context
        prompt = _create_rag_prompt(query, retrieved_chunks, github_data)
        
        # Generate AI response using OpenAI
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7,
        )
        
        ai_response = response.choices[0].message.content
        
        result = {
            "status": "success",
            "query": query,
            "ai_summary": ai_response,
            "model": "gpt-4",
            "rag_context": {
                "chunks_retrieved": len(retrieved_chunks),
                "search_filters": search_filters,
                "retrieved_chunks": retrieved_chunks,
            },
            "token_usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "processing_method": "rag_enhanced",
        }
        
        if new_chunks_stored:
            result["new_data_processed"] = new_chunks_stored
        
        return result
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "query": query,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "processing_method": "rag_enhanced",
        }


def generate_ai_summary(
    data: dict[str, Any] | None = None,
    use_chunking: bool = True,
    chunk_filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate an AI summary response with enhanced PR analysis.

    Args:
        data: Input data containing repository info, statistics, and detailed PR data
        use_chunking: Whether to use the new chunking system for RAG
        chunk_filters: Optional filters for chunk selection

    Returns:
        Dictionary containing AI summary and metadata

    """
    # Configure OpenAI API key
    OpenAI.api_key = settings.openai_api_key

    client = OpenAI()

    # Initialize variables
    prompt = ""
    chunked_result = {}
    flattened_data = {}

    # Process data based on chunking preference
    if use_chunking and data:
        # Use new chunking system for RAG
        chunked_result = chunk_data_for_rag(data)

        if chunked_result["status"] == "error":
            # Fallback to flattened approach
            use_chunking = False
            print(
                f"🔄 CHUNKING FAILED: {chunked_result['error']}, falling back to flattened approach"
            )
        else:
            # Convert chunks back to SemanticChunk objects
            chunks = []
            for chunk_data in chunked_result["chunks"]:
                # Create proper ChunkMetadata object
                metadata_dict = chunk_data["metadata"]
                metadata = ChunkMetadata(
                    chunk_id=metadata_dict["chunk_id"],
                    chunk_type=ChunkType(metadata_dict["chunk_type"]),
                    repository_owner=metadata_dict["repository_owner"],
                    repository_name=metadata_dict["repository_name"],
                    repository_full_name=metadata_dict["repository_full_name"],
                    period_start=metadata_dict.get("period_start"),
                    period_end=metadata_dict.get("period_end"),
                    week_id=metadata_dict.get("week_id"),
                    pr_number=metadata_dict.get("pr_number"),
                    commit_sha=metadata_dict.get("commit_sha"),
                    file_path=metadata_dict.get("file_path"),
                    author=metadata_dict.get("author"),
                    chunk_size=metadata_dict.get("chunk_size", 0),
                    chunk_index=metadata_dict.get("chunk_index", 0),
                    total_chunks=metadata_dict.get("total_chunks", 1),
                    has_code=metadata_dict.get("has_code", False),
                    language=metadata_dict.get("language"),
                    parent_chunk_id=metadata_dict.get("parent_chunk_id"),
                    related_chunk_ids=metadata_dict.get("related_chunk_ids", []),
                    tags=metadata_dict.get("tags", []),
                    priority=metadata_dict.get("priority", 1),
                )

                chunk = SemanticChunk(content=chunk_data["content"], metadata=metadata)
                chunks.append(chunk)

            # Apply filters if provided
            if chunk_filters:
                chunks = _apply_chunk_filters(chunks, chunk_filters)

            # Create context-aware prompt with chunks
            prompt = _create_chunked_prompt(chunks, data)

            print(f"🔄 CHUNKING: Created {len(chunks)} semantic chunks for RAG analysis")
            print(f"📊 CHUNK ANALYSIS: {chunked_result['chunk_analysis']}")

    if not use_chunking:
        # Fallback to existing flattened approach
        if data:
            flattened_data = flatten_json(data)
            print(
                f"🔄 JSON FLATTENING: Original structure has {len(str(data))} chars, flattened to {len(flattened_data)} keys"
            )
            print(
                f"📊 FLATTENED KEYS SAMPLE: {list(flattened_data.keys())[:10]}..."
            )  # Show first 10 keys
        else:
            flattened_data = {}

        # Create enhanced prompt based on available data (existing logic)
        prompt = _create_flattened_prompt(data, flattened_data)

    try:
        # Make API call to ChatGPT
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.7,
        )

        # Extract the response text
        ai_response = response.choices[0].message.content

        # Prepare response based on processing method
        response_data = {
            "status": "success",
            "data": data,  # Keep original nested structure for API consumers
            "ai_summary": ai_response,
            "model": "gpt-4",
            "timestamp": datetime.now(UTC).isoformat(),
            "processing_method": "chunked" if use_chunking else "flattened",
        }

        # Add token usage if available
        if response.usage:
            response_data["token_usage"] = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }

        if use_chunking:
            response_data["chunked_data"] = chunked_result
        else:
            response_data["flattened_data"] = flattened_data

        return response_data

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "data": data,
            "processing_method": "chunked" if use_chunking else "flattened",
            "chunked_data" if use_chunking else "flattened_data": chunked_result
            if use_chunking
            else flattened_data,
            "timestamp": datetime.now(UTC).isoformat(),
        }


def _apply_chunk_filters(
    chunks: list[SemanticChunk], filters: dict[str, Any]
) -> list[SemanticChunk]:
    """Apply filters to chunks based on provided criteria."""
    # Convert string chunk types to enum if needed
    chunk_types = filters.get("chunk_types")
    if chunk_types and isinstance(chunk_types[0], str):
        chunk_types = [ChunkType(ct) for ct in chunk_types]

    return filter_chunks(
        chunks,
        chunk_types=chunk_types,
        pr_numbers=filters.get("pr_numbers"),
        authors=filters.get("authors"),
        has_code=filters.get("has_code"),
        languages=filters.get("languages"),
        min_priority=filters.get("min_priority", 1),
    )


def _create_rag_prompt(query: str, retrieved_chunks: list[dict], github_data: dict[str, Any] | None = None) -> str:
    """Create a RAG-enhanced prompt using retrieved chunks from vector database."""
    
    # Format retrieved context
    rag_context = "\n\n".join([
        f"**{chunk['chunk_type'].upper()}** (Priority: {chunk.get('priority', 'N/A')}, Author: {chunk.get('author', 'N/A')}):\n{chunk['content']}"
        for chunk in retrieved_chunks
    ])

    prompt = f"""You are a senior technical writer and product analyst. Your task is to generate a customer-facing changelog using development context provided below.

You have access to summarized information from GitHub pull requests, including code changes and descriptions, structured from a vector database.

---

**USER QUERY:** {query}

**RELEVANT CONTEXT FROM VECTOR DATABASE:**
{rag_context}

---

### 🎯 Output Instructions:

Write a clean, user-facing changelog in the following format:

---

## Improvements
- [One-line description of user-facing improvement]
- [Another improvement...]

## Bug Fixes
- [One-line description of user-facing fix]
- ...

---

Each bullet point must:
- Be one line
- Use simple, clear, non-technical language
- Start with a verb or user-centric phrase (e.g. "Improved", "Now lets you", "Fixed an issue that...")
- Focus **only** on what changed from the user's perspective (not from the developer's point of view)
- Omit all references to commits, PRs, code diffs, lines added/removed, etc.

Do not include a section on "Development Activity Overview", "file count", or stats unless directly useful to a user.

Write in a **professional yet conversational** tone. Think like you're writing release notes for Notion, Linear, or Figma.

Only include **Improvements** and **Bug Fixes** sections.

"""
    return prompt


def _create_chunked_prompt(chunks: list[SemanticChunk], original_data: dict[str, Any]) -> str:
    """Create a context-aware prompt using semantic chunks."""
    # Group chunks by type for better organization
    chunk_groups = {}
    for chunk in chunks:
        chunk_type = chunk.metadata.chunk_type.value
        if chunk_type not in chunk_groups:
            chunk_groups[chunk_type] = []
        chunk_groups[chunk_type].append(chunk)

    # Build prompt with organized chunks
    prompt = """You are a product analyst creating user-facing development updates. Focus only on changes that directly impact users, customers, or product functionality.

DEVELOPMENT DATA:
"""

    # Add chunks by type
    for chunk_type, type_chunks in chunk_groups.items():
        prompt += f"\n=== {chunk_type.upper().replace('_', ' ')} ===\n"
        for chunk in type_chunks[:5]:  # Limit chunks per type to avoid overwhelming
            prompt += f"\n{chunk.content}\n"

        if len(type_chunks) > 5:
            prompt += f"\n... and {len(type_chunks) - 5} more {chunk_type} chunks\n"

    prompt += """

Create a concise, user-focused update that highlights:

• New features and functionality added
• User experience improvements 
• Bug fixes that affect user workflows, do not include internal fixes, code internals, only user facing changes.
• Performance enhancements users will notice
• API changes that impact integrations

IMPORTANT: DO NOT CREATE LIST THE HIGHLIGHTS, JUST WRITE THE SUMMARY AS A PERSON WOULD DO.

EXCLUDE:
- Internal refactoring or code organization
- Security patches (unless they change user behavior)
- Developer tooling updates
- Build system changes
- Documentation updates
- Test improvements


Write in a conversational tone as if updating stakeholders on meaningful product progress. Focus on the "what" and "why" rather than technical implementation details."""

    return prompt


def _create_flattened_prompt(data: dict[str, Any] | None, flattened_data: dict[str, Any]) -> str:
    """Create prompt using the existing flattened approach."""
    prompt = f"""You are a product analyst creating user-facing development updates. Focus only on changes that directly impact users, customers, or product functionality.

DEVELOPMENT DATA:
{flattened_data}

Create a concise, user-focused update that highlights:

• New features and functionality added
• User experience improvements
• Bug fixes that affect user workflows, do not include internal fixes, code internals, only user facing changes.
• Performance enhancements users will notice
• API changes that impact integrations

IMPORTANT: DO NOT CREATE LIST THE HIGHLIGHTS, JUST WRITE THE SUMMARY AS A PERSON WOULD DO.

EXCLUDE:
- Internal refactoring or code organization
- Security patches (unless they change user behavior)
- Developer tooling updates
- Build system changes
- Documentation updates
- Test improvements

Write in a conversational tone as if updating stakeholders on meaningful product progress. Focus on the "what" and "why" rather than technical implementation details.

If no user-facing changes are found, simply state "No significant user-facing changes in this period" and briefly mention the type of maintenance work done."""

    return prompt


def get_sample_summary() -> dict[str, Any]:
    """Get a sample AI summary for testing purposes."""
    return generate_ai_summary()
