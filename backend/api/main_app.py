import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
)
from openai import OpenAI

from app.ai_summary.ai_summary_model import AISummary
from app.ai_summary.ai_summary_repository import AISummaryRepository
from app.auth.authenticate import authenticate
from model.app import generate_ai_summary, flatten_json, chunk_data_for_rag
from app.data.weaviate_client import get_weaviate_client
from app.data.json_chunker import chunk_github_json, SemanticChunk, ChunkMetadata, ChunkType
from settings import settings

router = APIRouter(
    prefix="",
    tags=["api"],
    include_in_schema=True,
)
logger = logging.getLogger(__name__)


@router.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now(UTC).isoformat()}


@router.get("/", dependencies=[Depends(authenticate)])
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "Welcome to the Gebind AI Summary API", "timestamp": datetime.now(UTC).isoformat()}


@router.get("/ai-summary")
async def ai_summary(request: Request) -> dict[str, Any]:
    """Generate AI summary response with JSON output.

    This endpoint demonstrates the AI summary functionality.
    For production use with POST data, use the /ai-summary POST endpoint.
    """
    try:
        sample_data = {
            "repository": {"name": "sample-repo", "owner": "sample-user"},
            "statistics": {"total_prs": 5, "open_prs": 2},
        }
        result = generate_ai_summary(sample_data)
        logger.info("AI summary generated successfully")
        return result

    except Exception as e:
        logger.error("Error generating AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary")
async def ai_summary_post(data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Generate AI summary response with JSON output via POST request.

    This endpoint accepts JSON data in the request body and returns an AI-generated summary.
    """
    try:
        result = generate_ai_summary(data)
        logger.info("AI summary generated successfully via POST")
        return result

    except Exception as e:
        logger.error("Error generating AI summary via POST: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/debug-flatten")
async def debug_flatten_json(data: dict[str, Any]) -> dict[str, Any]:
    """Debug endpoint to test JSON flattening functionality.
    
    This endpoint shows the before/after structure of JSON flattening.
    Send any nested JSON structure to see how it gets flattened.
    """
    try:
        flattened_data = flatten_json(data)
        
        return {
            "status": "success",
            "original_data": data,
            "flattened_data": flattened_data,
            "statistics": {
                "original_keys": len(str(data).split('"')),
                "flattened_keys": len(flattened_data),
                "original_size_chars": len(str(data)),
                "flattened_size_chars": len(str(flattened_data)),
                "sample_flattened_keys": list(flattened_data.keys())[:20]  # First 20 keys
            },
            "timestamp": datetime.now(UTC).isoformat(),
        }
    
    except Exception as e:
        logger.error("Error in debug flatten endpoint: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/chunk")
async def chunk_github_data_endpoint(data: dict[str, Any]) -> dict[str, Any]:
    """Chunk GitHub data for RAG pipeline while maintaining context.
    
    This endpoint takes GitHub data (PRs, commits, etc.) and creates 
    semantically meaningful chunks with proper metadata for embedding and retrieval.
    
    Expected data structure:
    {
        "repository": {...},
        "period_statistics": {...},
        "detailed_prs": [...] or "commits": [...],
        "week_data": {...},
        "context": {...}
    }
    """
    try:
        result = chunk_data_for_rag(data)
        logger.info("GitHub data chunked successfully: %d chunks created", result.get("total_chunks", 0))
        return result
    
    except Exception as e:
        logger.error("Error chunking GitHub data: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/chunked")
async def ai_summary_chunked(
    data: dict[str, Any] | None = None,
    chunk_filters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Generate AI summary using the new chunking system for RAG.
    
    This endpoint uses semantic chunking to create context-aware AI summaries
    that maintain relationships between different parts of the GitHub data.
    
    Request body can include:
    - data: GitHub data to analyze
    - chunk_filters: Optional filters for chunk selection
      - chunk_types: List of chunk types to include
      - pr_numbers: List of PR numbers to include
      - authors: List of authors to include
      - has_code: Boolean to include only chunks with code
      - languages: List of programming languages to include
      - min_priority: Minimum priority level (1-5)
    """
    try:
        result = generate_ai_summary(
            data=data, 
            use_chunking=True, 
            chunk_filters=chunk_filters
        )
        logger.info("Chunked AI summary generated successfully")
        return result
    
    except Exception as e:
        logger.error("Error generating chunked AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/compare")
async def compare_chunked_vs_flattened(data: dict[str, Any]) -> dict[str, Any]:
    """Compare AI summaries generated using chunked vs flattened approaches.
    
    This endpoint generates summaries using both the new chunking system and 
    the existing flattened approach, allowing for comparison of results.
    """
    try:
        # Generate summary using chunking
        chunked_result = generate_ai_summary(data=data, use_chunking=True)
        
        # Generate summary using flattening
        flattened_result = generate_ai_summary(data=data, use_chunking=False)
        
        return {
            "status": "success",
            "chunked_summary": chunked_result,
            "flattened_summary": flattened_result,
            "comparison": {
                "chunked_tokens": chunked_result.get("token_usage", {}).get("total_tokens", 0),
                "flattened_tokens": flattened_result.get("token_usage", {}).get("total_tokens", 0),
                "chunked_method": chunked_result.get("processing_method", "unknown"),
                "flattened_method": flattened_result.get("processing_method", "unknown"),
            },
            "timestamp": datetime.now(UTC).isoformat(),
        }
    
    except Exception as e:
        logger.error("Error comparing chunked vs flattened summaries: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/analyze-chunks")
async def analyze_chunk_distribution(data: dict[str, Any]) -> dict[str, Any]:
    """Analyze the distribution and properties of chunks created from GitHub data.
    
    This endpoint chunks the data and returns detailed analysis about 
    chunk types, sizes, languages, authors, and other metadata properties.
    """
    try:
        result = chunk_data_for_rag(data)
        
        if result["status"] == "success":
            return {
                "status": "success",
                "chunk_analysis": result["chunk_analysis"],
                "total_chunks": result["total_chunks"],
                "chunk_samples": result["chunks"][:5],  # First 5 chunks as examples
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return result
    
    except Exception as e:
        logger.error("Error analyzing chunk distribution: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.get("/ai-summary/check")
async def check_ai_summary(request: Request) -> dict[str, Any]:
    """Check if an AI summary already exists for the given repository and week.

    Query parameters:
    - repository_full_name: Full repository name (e.g., "owner/repo")
    - week_id: Week identifier
    - week_start_date: Week start date (ISO format) - optional
    - week_end_date: Week end date (ISO format) - optional
    """
    try:
        query_params = dict(request.query_params)
        repository_full_name = query_params.get("repository_full_name")
        week_id = query_params.get("week_id")
        week_start_date_str = query_params.get("week_start_date")
        week_end_date_str = query_params.get("week_end_date")

        # Only require repository and week_id
        if not all([repository_full_name, week_id]):
            return {
                "status": "error",
                "error": "Missing required parameters: repository_full_name, week_id",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Parse dates if provided (for backwards compatibility)
        week_start_date = None
        week_end_date = None
        if week_start_date_str and week_end_date_str:
            try:
                week_start_date = datetime.fromisoformat(week_start_date_str.replace("Z", "+00:00"))
                week_end_date = datetime.fromisoformat(week_end_date_str.replace("Z", "+00:00"))
            except ValueError as e:
                return {
                    "status": "error",
                    "error": f"Invalid date format: {e}",
                    "timestamp": datetime.now(UTC).isoformat(),
                }

        # Check database for existing summary
        if not repository_full_name or not week_id:
            return {
                "status": "error",
                "error": "Missing repository or week parameters",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        repository = AISummaryRepository()
        existing_summary = await repository.get_summary(
            repository_full_name=repository_full_name,
            week_id=week_id,
            week_start_date=week_start_date or datetime.now(UTC),  # Dummy values since not used
            week_end_date=week_end_date or datetime.now(UTC),
        )

        logger.info("Checking for existing AI summary: %s - %s", repository_full_name, week_id)

        if existing_summary:
            return {
                "status": "found",
                "ai_summary": existing_summary.model_dump(),
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return {
                "status": "not_found",
                "ai_summary": None,
                "timestamp": datetime.now(UTC).isoformat(),
            }

    except Exception as e:
        logger.error("Error checking existing AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/ai-summary/save")
async def save_ai_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Save an AI summary to the database.

    Expected data structure:
    {
        "repository_owner": str,
        "repository_name": str,
        "repository_full_name": str,
        "week_id": str,
        "week_title": str,
        "week_start_date": str (ISO format),
        "week_end_date": str (ISO format),
        "week_status": str,
        "ai_summary": str,
        "ai_model": str,
        "project_statistics": dict,
        "generated_at": str (ISO format),
        "metadata": dict
    }
    """
    try:
        # Validate required fields
        required_fields = [
            "repository_owner",
            "repository_name",
            "repository_full_name",
            "week_id",
            "week_title",
            "week_start_date",
            "week_end_date",
            "week_status",
            "ai_summary",
        ]

        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            return {
                "status": "error",
                "error": f"Missing required fields: {', '.join(missing_fields)}",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Parse dates
        try:
            week_start_date = datetime.fromisoformat(data["week_start_date"].replace("Z", "+00:00"))
            week_end_date = datetime.fromisoformat(data["week_end_date"].replace("Z", "+00:00"))
            generated_at = None
            if data.get("generated_at"):
                generated_at = datetime.fromisoformat(data["generated_at"].replace("Z", "+00:00"))
        except ValueError as e:
            return {
                "status": "error",
                "error": f"Invalid date format: {e}",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        # Create AISummary object
        ai_summary = AISummary(
            repository_owner=data["repository_owner"],
            repository_name=data["repository_name"],
            repository_full_name=data["repository_full_name"],
            week_id=data["week_id"],
            week_title=data["week_title"],
            week_start_date=week_start_date,
            week_end_date=week_end_date,
            week_status=data["week_status"],
            ai_summary=data["ai_summary"],
            ai_model=data.get("ai_model"),
            project_statistics=data.get("project_statistics"),
            generated_at=generated_at,
            metadata=data.get("metadata"),
        )

        # Save to database
        repository = AISummaryRepository()
        saved_summary = await repository.create_summary(ai_summary)

        if saved_summary:
            logger.info(
                "Successfully saved AI summary to database: %s - %s",
                data["repository_full_name"],
                data["week_id"],
            )
            return {
                "status": "success",
                "message": "AI summary saved successfully",
                "id": str(saved_summary.id),
                "repository_full_name": data["repository_full_name"],
                "week_id": data["week_id"],
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return {
                "status": "error",
                "error": "Failed to save AI summary to database",
                "timestamp": datetime.now(UTC).isoformat(),
            }

    except Exception as e:
        logger.error("Error saving AI summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/vector/store")
async def store_chunks_in_vector_db(data: dict[str, Any]) -> dict[str, Any]:
    """Store semantic chunks in Weaviate vector database.
    
    This endpoint:
    1. Chunks the GitHub data
    2. Generates embeddings for each chunk
    3. Stores chunks with metadata in Weaviate
    
    Expected data structure:
    {
        "repository": {...},
        "period_statistics": {...},
        "detailed_prs": [...] or "commits": [...],
        "week_data": {...},
        "context": {...}
    }
    """
    try:
        # First, chunk the data
        chunks = chunk_github_json(data)
        
        if not chunks:
            return {
                "status": "error",
                "error": "No chunks were created from the data",
                "timestamp": datetime.now(UTC).isoformat(),
            }
        
        # Store in Weaviate
        weaviate_client = get_weaviate_client()
        result = weaviate_client.store_chunks(chunks)
        
        logger.info("Vector storage completed: %s", result.get("status"))
        return result
        
    except Exception as e:
        logger.error("Error storing chunks in vector database: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/vector/search")
async def search_vector_chunks(
    query: str,
    limit: int = 10,
    repository: str | None = None,
    chunk_types: list[str] | None = None,
    authors: list[str] | None = None,
    has_code: bool | None = None,
    min_priority: int | None = None,
    language: str | None = None,
) -> dict[str, Any]:
    """Search semantic chunks using vector similarity and metadata filters.
    
    Query parameters:
    - query: Search query text
    - limit: Maximum number of results (default: 10)
    - repository: Filter by repository (e.g., "owner/repo")
    - chunk_types: Filter by chunk types (e.g., ["pr_metadata", "code_diff"])
    - authors: Filter by authors (e.g., ["alice", "bob"])
    - has_code: Filter by whether chunk contains code (true/false)
    - min_priority: Filter by minimum priority level (1-5)
    - language: Filter by programming language (e.g., "python")
    """
    try:
        weaviate_client = get_weaviate_client()
        result = weaviate_client.search_chunks(
            query=query,
            limit=limit,
            repository=repository,
            chunk_types=chunk_types,
            authors=authors,
            has_code=has_code,
            min_priority=min_priority,
            language=language,
        )
        
        logger.info("Vector search completed: %d results", result.get("total_results", 0))
        return result
        
    except Exception as e:
        logger.error("Error searching vector chunks: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "query": query,
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.get("/vector/chunk/{chunk_id}")
async def get_chunk_by_id(chunk_id: str) -> dict[str, Any]:
    """Retrieve a specific chunk by its ID."""
    try:
        weaviate_client = get_weaviate_client()
        chunk = weaviate_client.get_chunk_by_id(chunk_id)
        
        if chunk:
            return {
                "status": "success",
                "chunk": chunk,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        else:
            return {
                "status": "not_found",
                "chunk_id": chunk_id,
                "timestamp": datetime.now(UTC).isoformat(),
            }
            
    except Exception as e:
        logger.error("Error retrieving chunk %s: %s", chunk_id, e)
        return {
            "status": "error",
            "error": str(e),
            "chunk_id": chunk_id,
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.delete("/vector/repository/{repository_owner}/{repository_name}")
async def delete_repository_chunks(repository_owner: str, repository_name: str) -> dict[str, Any]:
    """Delete all chunks for a specific repository."""
    try:
        repository_full_name = f"{repository_owner}/{repository_name}"
        weaviate_client = get_weaviate_client()
        result = weaviate_client.delete_repository_chunks(repository_full_name)
        
        logger.info("Repository chunks deletion completed: %s", result.get("status"))
        return result
        
    except Exception as e:
        logger.error("Error deleting repository chunks for %s/%s: %s", 
                    repository_owner, repository_name, e)
        return {
            "status": "error",
            "error": str(e),
            "repository": f"{repository_owner}/{repository_name}",
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.get("/vector/stats")
async def get_vector_database_stats() -> dict[str, Any]:
    """Get statistics about the vector database contents."""
    try:
        weaviate_client = get_weaviate_client()
        result = weaviate_client.get_statistics()
        
        logger.info("Vector database stats retrieved: %s", result.get("status"))
        return result
        
    except Exception as e:
        logger.error("Error getting vector database stats: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(UTC).isoformat(),
        }


@router.post("/vector/rag-summary")
async def generate_rag_enhanced_summary(
    query: str,
    github_data: dict[str, Any] | None = None,
    search_limit: int = 5,
    chunk_filters: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Generate AI summary enhanced with RAG retrieval from vector database.
    
    This endpoint:
    1. Searches vector database for relevant chunks based on query
    2. Uses retrieved chunks as context for AI summary generation
    3. Optionally processes new GitHub data and stores it
    
    Request body:
    {
        "query": "What authentication changes were made?",
        "github_data": {...},  // Optional: new data to process
        "search_limit": 5,     // Number of chunks to retrieve
        "chunk_filters": {     // Optional filters for search
            "repository": "owner/repo",
            "chunk_types": ["pr_metadata", "code_diff"],
            "min_priority": 3
        }
    }
    """
    try:
        weaviate_client = get_weaviate_client()
        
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
        
        # If new GitHub data provided, process and store it
        new_chunks_stored = None
        if github_data:
            # Chunk and store new data
            new_chunks = chunk_github_json(github_data)
            if new_chunks:
                store_result = weaviate_client.store_chunks(new_chunks)
                new_chunks_stored = store_result
        
        # Create enhanced prompt with retrieved context
        rag_context = "\n\n".join([
            f"**{chunk['chunk_type'].upper()}** (Priority: {chunk.get('priority', 'N/A')}):\n{chunk['content']}"
            for chunk in retrieved_chunks
        ])
        
        enhanced_prompt = f"""You are analyzing GitHub development activity with access to relevant context from a vector database.

**QUERY:** {query}

**RELEVANT CONTEXT FROM VECTOR DATABASE:**
{rag_context}

Based on this context and your analysis, provide a comprehensive response that:
1. Directly addresses the query
2. References specific information from the retrieved context
3. Provides actionable insights and recommendations
4. Highlights any patterns or trends visible in the data

If the context doesn't fully answer the query, indicate what additional information might be helpful."""

        # Generate AI response using OpenAI
        client = OpenAI(api_key=settings.openai_api_key)
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "user", "content": enhanced_prompt}],
            max_tokens=1000,
            temperature=0.7,
        )
        
        ai_response = response.choices[0].message.content
        
        result = {
            "status": "success",
            "query": query,
            "ai_summary": ai_response,
            "rag_context": {
                "chunks_retrieved": len(retrieved_chunks),
                "search_filters": search_filters,
                "retrieved_chunks": retrieved_chunks,
            },
            "model": "gpt-4",
            "token_usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            "timestamp": datetime.now(UTC).isoformat(),
        }
        
        if new_chunks_stored:
            result["new_data_processed"] = new_chunks_stored
        
        logger.info("RAG-enhanced summary generated successfully")
        return result
        
    except Exception as e:
        logger.error("Error generating RAG-enhanced summary: %s", e)
        return {
            "status": "error",
            "error": str(e),
            "query": query,
            "timestamp": datetime.now(UTC).isoformat(),
        }
