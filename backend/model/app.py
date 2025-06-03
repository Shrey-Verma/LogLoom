from openai import OpenAI
from typing import Any
from datetime import datetime, timezone
from settings import settings

# Import the new chunking functionality
from app.data.json_chunker import (
    chunk_github_json, 
    export_chunks_for_embedding, 
    filter_chunks, 
    ChunkType,
    SemanticChunk,
    ChunkMetadata
)


def flatten_json(data: dict[str, Any], parent_key: str = '', sep: str = '.') -> dict[str, Any]:
    """
    Flatten a nested dictionary/JSON structure into a flat dictionary with dot-notation keys.
    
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
    """
    Chunk GitHub data for RAG pipeline while maintaining context.
    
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "chunks": [],
            "chunk_analysis": {},
            "total_chunks": 0,
            "original_data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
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


def generate_ai_summary(
    data: dict[str, Any] | None = None,
    use_chunking: bool = True,
    chunk_filters: dict[str, Any] | None = None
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
            print(f"🔄 CHUNKING FAILED: {chunked_result['error']}, falling back to flattened approach")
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
                
                chunk = SemanticChunk(
                    content=chunk_data["content"],
                    metadata=metadata
                )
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
            print(f"🔄 JSON FLATTENING: Original structure has {len(str(data))} chars, flattened to {len(flattened_data)} keys")
            print(f"📊 FLATTENED KEYS SAMPLE: {list(flattened_data.keys())[:10]}...")  # Show first 10 keys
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
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "processing_method": "chunked" if use_chunking else "flattened",
            "token_usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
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
            "chunked_data" if use_chunking else "flattened_data": 
                chunked_result if use_chunking else flattened_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


def _apply_chunk_filters(chunks: list[SemanticChunk], filters: dict[str, Any]) -> list[SemanticChunk]:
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
    prompt = """You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing semantically chunked GitHub data.

The data has been processed into semantic chunks that preserve context and relationships. Each chunk represents a meaningful unit of information (repository info, PR details, code changes, etc.).

SEMANTIC CHUNKS BY TYPE:
"""
    
    # Add chunks by type
    for chunk_type, type_chunks in chunk_groups.items():
        prompt += f"\n=== {chunk_type.upper().replace('_', ' ')} ===\n"
        for chunk in type_chunks[:5]:  # Limit chunks per type to avoid overwhelming
            prompt += f"\n{chunk.content}\n"
            prompt += f"[Chunk ID: {chunk.metadata.chunk_id}, Priority: {chunk.metadata.priority}]\n"
        
        if len(type_chunks) > 5:
            prompt += f"\n... and {len(type_chunks) - 5} more {chunk_type} chunks\n"
    
    # Add analysis context
    if "detailed_prs" in original_data:
        prompt += """

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the volume and types of changes in this period
2. **Key Features & Changes**: What major features, fixes, or improvements were implemented
3. **Code Quality & Patterns**: Analyze the types of files changed, code patterns, and development practices observed
4. **Team Collaboration**: Insights from PR comments, review patterns, and collaboration indicators
5. **Technical Impact**: Assess the scope and impact of changes on the codebase
6. **Risk Assessment**: Identify any potentially risky changes or areas requiring attention

Structure your output as a clear, engaging narrative suitable for:
- Internal product updates
- Stakeholder briefs  
- Team retrospectives
- Technical changelogs

Use specific examples from the chunked data. Focus on insights that would be valuable for engineering managers, product managers, and technical stakeholders.

Keep the tone professional but conversational. Highlight trends, patterns, and notable achievements or concerns."""

    elif "commits" in original_data:
        prompt += """

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the commit activity and types of changes made directly to main branch
2. **Key Changes & Updates**: What specific changes, fixes, or improvements were committed
3. **Code Quality & Patterns**: Analyze commit messages, file types changed, and development patterns
4. **Development Workflow**: Insights about the team's development practices and commit discipline
5. **Technical Impact**: Assess the scope and impact of direct commits on the codebase
6. **Risk & Quality Assessment**: Evaluate commit quality, potential risks of direct commits, and areas of focus

Use specific examples from the chunked data. Focus on insights about development practices, code quality, and technical progress."""

    else:
        prompt += """

Generate a comprehensive summary that explains:

1. What development activity occurred during this period
2. Key changes or improvements made
3. Overall project health and progress indicators
4. Any notable patterns or insights

Use specific examples from the chunked data. Focus on actionable insights and meaningful progress indicators."""

    return prompt


def _create_flattened_prompt(data: dict[str, Any] | None, flattened_data: dict[str, Any]) -> str:
    """Create prompt using the existing flattened approach."""
    if data and "detailed_prs" in data:
        # Enhanced prompt for detailed PR data with diffs
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing pull requests with their code changes.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

The data has been flattened from nested JSON structures. Key patterns:
- repository.* = Repository information  
- period_statistics.* = Statistics for this time period
- detailed_prs.N.* = Pull request N details (where N is index)
- detailed_prs.*.files.N.* = File N in a pull request
- week_data.* = Week-specific information
- context.* = Analysis context information

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the volume and types of changes in this period
2. **Key Features & Changes**: What major features, fixes, or improvements were implemented
3. **Code Quality & Patterns**: Analyze the types of files changed, code patterns, and development practices observed
4. **Team Collaboration**: Insights from PR comments, review patterns, and collaboration indicators
5. **Technical Impact**: Assess the scope and impact of changes on the codebase
6. **Risk Assessment**: Identify any potentially risky changes or areas requiring attention

Structure your output as a clear, engaging narrative suitable for:
- Internal product updates
- Stakeholder briefs  
- Team retrospectives
- Technical changelogs

Use specific examples from the flattened data. Focus on insights that would be valuable for engineering managers, product managers, and technical stakeholders.

Keep the tone professional but conversational. Highlight trends, patterns, and notable achievements or concerns."""

    elif data and "commits" in data:
        # Enhanced prompt for detailed commit data with diffs
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress by analyzing direct commits to the main branch.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

The data has been flattened from nested JSON structures. Key patterns:
- repository.* = Repository information
- period_statistics.* = Statistics for this time period  
- commits.N.* = Commit N details (where N is index)
- commits.*.files.N.* = File N in a commit
- week_data.* = Week-specific information
- context.* = Analysis context information

This analysis focuses on direct commits to the main branch (not pull requests), which often indicates:
- Hotfixes and urgent changes
- Direct development workflows
- Maintenance and cleanup work
- Small incremental improvements

Generate a comprehensive, human-readable narrative that explains:

1. **Development Activity Overview**: Summarize the commit activity and types of changes made directly to main branch
2. **Key Changes & Updates**: What specific changes, fixes, or improvements were committed
3. **Code Quality & Patterns**: Analyze commit messages, file types changed, and development patterns
4. **Development Workflow**: Insights about the team's development practices and commit discipline
5. **Technical Impact**: Assess the scope and impact of direct commits on the codebase
6. **Risk & Quality Assessment**: Evaluate commit quality, potential risks of direct commits, and areas of focus

Structure your output as a clear, engaging narrative suitable for:
- Development workflow reviews
- Code quality assessments
- Team process improvements
- Technical progress reports

Use specific examples from the flattened data. Focus on insights about development practices, code quality, and technical progress that would be valuable for engineering leads and technical managers.

Keep the tone professional but conversational. Highlight patterns in commit behavior, code quality indicators, and any concerns about development practices."""

    else:
        # Fallback prompt for basic data
        prompt = f"""You are a senior technical writer and product analyst tasked with understanding software development progress.

FLATTENED DATA STRUCTURE (All nested JSON has been flattened with dot notation):
{flattened_data}

Generate a comprehensive summary that explains:

1. What development activity occurred during this period
2. Key changes or improvements made
3. Overall project health and progress indicators
4. Any notable patterns or insights

Structure your output as a clear narrative suitable for internal updates and stakeholder communications.

Use a conversational but professional tone. Focus on actionable insights and meaningful progress indicators."""

    return prompt


def get_sample_summary() -> dict[str, Any]:
    """Get a sample AI summary for testing purposes."""
    return generate_ai_summary()
