"""Weaviate client for storing and retrieving semantic chunks.

This module handles:
- Connection to Weaviate cluster
- Schema creation for semantic chunks
- Embedding generation and storage
- Semantic search and retrieval
- Metadata filtering
"""

import logging
from datetime import UTC, datetime
from typing import Any

import weaviate as wv
import weaviate.classes as wvc
from openai import OpenAI

from app.data.json_chunker import SemanticChunk
from settings import settings

logger = logging.getLogger(__name__)


class WeaviateClient:
    """Client for Weaviate vector database operations."""

    def __init__(self) -> None:
        """Initialize Weaviate client with authentication."""
        self.client: wv.WeaviateClient | None = None
        self.openai_client: OpenAI | None = None
        self._initialize_client()
        self._initialize_openai()

    def _initialize_client(self) -> None:
        """Initialize Weaviate client connection."""
        try:
            if not settings.weaviate_url:
                logger.error("❌ Weaviate URL not configured")
                return

            if settings.weaviate_api_key:
                self.client = wv.connect_to_weaviate_cloud(
                    cluster_url=settings.weaviate_url,
                    auth_credentials=wv.auth.AuthApiKey(settings.weaviate_api_key),
                )
            else:
                self.client = wv.connect_to_local()

            logger.info("✅ Weaviate client initialized successfully")

        except Exception as e:
            logger.error("❌ Failed to initialize Weaviate client: %s", e)
            self.client = None

    def _initialize_openai(self) -> None:
        """Initialize OpenAI client for embeddings."""
        try:
            self.openai_client = OpenAI(api_key=settings.openai_api_key)
            logger.info("✅ OpenAI client initialized successfully")
        except Exception as e:
            logger.error("❌ Failed to initialize OpenAI client: %s", e)
            self.openai_client = None

    def create_schema(self) -> bool:
        """Create Weaviate schema for semantic chunks."""
        try:
            if not self.client:
                logger.error("❌ Weaviate client not available")
                return False

            # Check if collection already exists
            if self.client.collections.exists("SemanticChunk"):
                logger.info("📋 SemanticChunk collection already exists")
                return True

            # Create collection with v4 API
            self.client.collections.create(
                name="SemanticChunk",
                description="GitHub semantic chunks for RAG pipeline",
                properties=[
                    wvc.config.Property(
                        name="content",
                        data_type=wvc.config.DataType.TEXT,
                        description="The chunk content text",
                    ),
                    wvc.config.Property(
                        name="chunk_id",
                        data_type=wvc.config.DataType.TEXT,
                        description="Unique identifier for the chunk",
                    ),
                    wvc.config.Property(
                        name="chunk_type",
                        data_type=wvc.config.DataType.TEXT,
                        description="Type of chunk (repository_info, pr_metadata, etc.)",
                    ),
                    wvc.config.Property(
                        name="repository_owner",
                        data_type=wvc.config.DataType.TEXT,
                        description="Repository owner",
                    ),
                    wvc.config.Property(
                        name="repository_name",
                        data_type=wvc.config.DataType.TEXT,
                        description="Repository name",
                    ),
                    wvc.config.Property(
                        name="repository_full_name",
                        data_type=wvc.config.DataType.TEXT,
                        description="Full repository name (owner/repo)",
                    ),
                    wvc.config.Property(
                        name="created_at",
                        data_type=wvc.config.DataType.DATE,
                        description="Chunk creation timestamp",
                    ),
                    wvc.config.Property(
                        name="period_start",
                        data_type=wvc.config.DataType.TEXT,
                        description="Analysis period start date",
                    ),
                    wvc.config.Property(
                        name="period_end",
                        data_type=wvc.config.DataType.TEXT,
                        description="Analysis period end date",
                    ),
                    wvc.config.Property(
                        name="week_id",
                        data_type=wvc.config.DataType.TEXT,
                        description="Week identifier",
                    ),
                    wvc.config.Property(
                        name="pr_number",
                        data_type=wvc.config.DataType.INT,
                        description="Pull request number (if applicable)",
                    ),
                    wvc.config.Property(
                        name="commit_sha",
                        data_type=wvc.config.DataType.TEXT,
                        description="Commit SHA (if applicable)",
                    ),
                    wvc.config.Property(
                        name="file_path",
                        data_type=wvc.config.DataType.TEXT,
                        description="File path (if applicable)",
                    ),
                    wvc.config.Property(
                        name="author",
                        data_type=wvc.config.DataType.TEXT,
                        description="Author of the content",
                    ),
                    wvc.config.Property(
                        name="chunk_size",
                        data_type=wvc.config.DataType.INT,
                        description="Size of chunk in characters",
                    ),
                    wvc.config.Property(
                        name="chunk_index",
                        data_type=wvc.config.DataType.INT,
                        description="Index of chunk in sequence",
                    ),
                    wvc.config.Property(
                        name="total_chunks",
                        data_type=wvc.config.DataType.INT,
                        description="Total number of chunks in group",
                    ),
                    wvc.config.Property(
                        name="has_code",
                        data_type=wvc.config.DataType.BOOL,
                        description="Whether chunk contains code",
                    ),
                    wvc.config.Property(
                        name="language",
                        data_type=wvc.config.DataType.TEXT,
                        description="Programming language (if applicable)",
                    ),
                    wvc.config.Property(
                        name="priority",
                        data_type=wvc.config.DataType.INT,
                        description="Priority level (1-5)",
                    ),
                    wvc.config.Property(
                        name="tags",
                        data_type=wvc.config.DataType.TEXT_ARRAY,
                        description="Tags for categorization",
                    ),
                    wvc.config.Property(
                        name="related_chunk_ids",
                        data_type=wvc.config.DataType.TEXT_ARRAY,
                        description="IDs of related chunks",
                    ),
                ],
                vectorizer_config=wvc.config.Configure.Vectorizer.none(),  # We provide our own embeddings
            )

            logger.info("✅ Created SemanticChunk collection in Weaviate")
            return True

        except Exception as e:
            logger.error("❌ Failed to create Weaviate schema: %s", e)
            return False

    def generate_embedding(self, text: str) -> list[float]:
        """Generate embedding for text using OpenAI."""
        try:
            if not self.openai_client:
                raise RuntimeError("OpenAI client not available")

            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002", input=text
            )
            return response.data[0].embedding

        except Exception as e:
            logger.error("❌ Failed to generate embedding: %s", e)
            raise

    def store_chunks(self, chunks: list[SemanticChunk]) -> dict[str, Any]:
        """Store semantic chunks in Weaviate with embeddings."""
        try:
            if not self.client:
                raise RuntimeError("Weaviate client not available")

            logger.info("🔄 Storing %d chunks in Weaviate...", len(chunks))

            # Ensure schema exists
            if not self.create_schema():
                raise RuntimeError("Failed to create Weaviate schema")

            collection = self.client.collections.get("SemanticChunk")
            stored_count = 0
            failed_count = 0
            batch_size = settings.weaviate_batch_size

            # Process chunks in batches
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i : i + batch_size]

                # Prepare batch data
                batch_objects = []
                for chunk in batch:
                    try:
                        # Generate embedding for chunk content
                        embedding = self.generate_embedding(chunk.content)

                        # Prepare data object
                        data_object = {
                            "content": chunk.content,
                            "chunk_id": chunk.metadata.chunk_id,
                            "chunk_type": chunk.metadata.chunk_type.value,
                            "repository_owner": chunk.metadata.repository_owner,
                            "repository_name": chunk.metadata.repository_name,
                            "repository_full_name": chunk.metadata.repository_full_name,
                            "created_at": chunk.metadata.created_at,
                            "period_start": chunk.metadata.period_start,
                            "period_end": chunk.metadata.period_end,
                            "week_id": chunk.metadata.week_id,
                            "pr_number": chunk.metadata.pr_number,
                            "commit_sha": chunk.metadata.commit_sha,
                            "file_path": chunk.metadata.file_path,
                            "author": chunk.metadata.author,
                            "chunk_size": chunk.metadata.chunk_size,
                            "chunk_index": chunk.metadata.chunk_index,
                            "total_chunks": chunk.metadata.total_chunks,
                            "has_code": chunk.metadata.has_code,
                            "language": chunk.metadata.language,
                            "priority": chunk.metadata.priority,
                            "tags": chunk.metadata.tags,
                            "related_chunk_ids": chunk.metadata.related_chunk_ids,
                        }

                        batch_objects.append(
                            wvc.data.DataObject(properties=data_object, vector=embedding)
                        )

                        stored_count += 1

                    except Exception as e:
                        logger.warning(
                            "⚠️ Failed to prepare chunk %s: %s", chunk.metadata.chunk_id, e
                        )
                        failed_count += 1

                # Insert batch
                try:
                    result = collection.data.insert_many(batch_objects)
                    logger.info(
                        "📦 Processed batch %d/%d", min(i + batch_size, len(chunks)), len(chunks)
                    )
                except Exception as e:
                    logger.error("❌ Failed to insert batch: %s", e)
                    failed_count += len(batch_objects)
                    stored_count -= len(batch_objects)

            result = {
                "status": "success",
                "total_chunks": len(chunks),
                "stored_count": stored_count,
                "failed_count": failed_count,
                "timestamp": datetime.now(UTC).isoformat(),
            }

            logger.info("✅ Stored %d/%d chunks in Weaviate", stored_count, len(chunks))
            return result

        except Exception as e:
            logger.error("❌ Failed to store chunks in Weaviate: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "total_chunks": len(chunks),
                "stored_count": 0,
                "failed_count": len(chunks),
                "timestamp": datetime.now(UTC).isoformat(),
            }

    def search_chunks(
        self,
        query: str,
        limit: int = 10,
        repository: str | None = None,
        chunk_types: list[str] | None = None,
        authors: list[str] | None = None,
        has_code: bool | None = None,
        min_priority: int | None = None,
        language: str | None = None,
    ) -> dict[str, Any]:
        """Search for semantic chunks using vector similarity and metadata filters."""
        try:
            if not self.client:
                raise RuntimeError("Weaviate client not available")

            logger.info("🔍 Searching for: '%s' (limit: %d)", query, limit)

            # Generate query embedding
            query_embedding = self.generate_embedding(query)

            collection = self.client.collections.get("SemanticChunk")

            # For now, use simple vector search without complex filtering
            # to avoid API compatibility issues
            result = collection.query.near_vector(
                near_vector=query_embedding,
                limit=limit * 2,  # Get more results to filter manually
            )

            # Apply filters manually if needed
            filtered_objects = []
            for obj in result.objects:
                properties = obj.properties

                # Apply filters
                if repository and properties.get("repository_full_name") != repository:
                    continue
                if chunk_types and properties.get("chunk_type") not in chunk_types:
                    continue
                if authors and properties.get("author") not in authors:
                    continue
                if has_code is not None and properties.get("has_code") != has_code:
                    continue
                if min_priority:
                    priority_val = properties.get("priority", 0)
                    if not isinstance(priority_val, int | float) or priority_val < min_priority:
                        continue
                if language and properties.get("language") != language:
                    continue

                filtered_objects.append(obj)
                if len(filtered_objects) >= limit:
                    break

            # Convert results to dict format
            chunks = []
            for obj in filtered_objects:
                properties = obj.properties

                chunk_data = {
                    "chunk_id": properties.get("chunk_id"),
                    "content": properties.get("content"),
                    "chunk_type": properties.get("chunk_type"),
                    "repository_owner": properties.get("repository_owner"),
                    "repository_name": properties.get("repository_name"),
                    "repository_full_name": properties.get("repository_full_name"),
                    "created_at": properties.get("created_at"),
                    "period_start": properties.get("period_start"),
                    "period_end": properties.get("period_end"),
                    "week_id": properties.get("week_id"),
                    "pr_number": properties.get("pr_number"),
                    "commit_sha": properties.get("commit_sha"),
                    "file_path": properties.get("file_path"),
                    "author": properties.get("author"),
                    "chunk_size": properties.get("chunk_size"),
                    "chunk_index": properties.get("chunk_index"),
                    "total_chunks": properties.get("total_chunks"),
                    "has_code": properties.get("has_code"),
                    "language": properties.get("language"),
                    "priority": properties.get("priority"),
                    "tags": properties.get("tags"),
                    "related_chunk_ids": properties.get("related_chunk_ids"),
                }
                chunks.append(chunk_data)

            result = {
                "status": "success",
                "query": query,
                "total_results": len(chunks),
                "chunks": chunks,
                "filters_applied": {
                    "repository": repository,
                    "chunk_types": chunk_types,
                    "authors": authors,
                    "has_code": has_code,
                    "min_priority": min_priority,
                    "language": language,
                },
                "timestamp": datetime.now(UTC).isoformat(),
            }

            logger.info("✅ Found %d matching chunks", len(chunks))
            return result

        except Exception as e:
            logger.error("❌ Search failed: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "query": query,
                "total_results": 0,
                "chunks": [],
                "timestamp": datetime.now(UTC).isoformat(),
            }

    def get_chunk_by_id(self, chunk_id: str) -> dict[str, Any] | None:
        """Retrieve a specific chunk by its ID."""
        try:
            if not self.client:
                logger.error("❌ Weaviate client not available")
                return None

            collection = self.client.collections.get("SemanticChunk")

            # Use a simple approach to get all objects and filter manually
            # to avoid API compatibility issues
            result = collection.query.fetch_objects(limit=1000)

            for obj in result.objects:
                properties = obj.properties
                if properties.get("chunk_id") == chunk_id:
                    return {
                        "chunk_id": properties.get("chunk_id"),
                        "content": properties.get("content"),
                        "chunk_type": properties.get("chunk_type"),
                        "repository_owner": properties.get("repository_owner"),
                        "repository_name": properties.get("repository_name"),
                        "repository_full_name": properties.get("repository_full_name"),
                        "created_at": properties.get("created_at"),
                        "period_start": properties.get("period_start"),
                        "period_end": properties.get("period_end"),
                        "week_id": properties.get("week_id"),
                        "pr_number": properties.get("pr_number"),
                        "commit_sha": properties.get("commit_sha"),
                        "file_path": properties.get("file_path"),
                        "author": properties.get("author"),
                        "chunk_size": properties.get("chunk_size"),
                        "chunk_index": properties.get("chunk_index"),
                        "total_chunks": properties.get("total_chunks"),
                        "has_code": properties.get("has_code"),
                        "language": properties.get("language"),
                        "priority": properties.get("priority"),
                        "tags": properties.get("tags"),
                        "related_chunk_ids": properties.get("related_chunk_ids"),
                    }

            return None

        except Exception as e:
            logger.error("❌ Failed to get chunk by ID %s: %s", chunk_id, e)
            return None

    def delete_repository_chunks(self, repository_full_name: str) -> dict[str, Any]:
        """Delete all chunks for a specific repository."""
        try:
            if not self.client:
                raise RuntimeError("Weaviate client not available")

            collection = self.client.collections.get("SemanticChunk")

            # Delete objects matching the repository
            result = collection.data.delete_many(
                where=wvc.query.Filter.by_property("repository_full_name").equal(
                    repository_full_name
                )
            )

            deleted_count = getattr(result, "matches", 0) if result else 0

            return {
                "status": "success",
                "repository": repository_full_name,
                "deleted_count": deleted_count,
                "timestamp": datetime.now(UTC).isoformat(),
            }

        except Exception as e:
            logger.error("❌ Failed to delete repository chunks: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "repository": repository_full_name,
                "deleted_count": 0,
                "timestamp": datetime.now(UTC).isoformat(),
            }

    def get_statistics(self) -> dict[str, Any]:
        """Get statistics about the vector database contents."""
        try:
            if not self.client:
                raise RuntimeError("Weaviate client not available")

            collection = self.client.collections.get("SemanticChunk")

            # Get total count
            aggregate_result = collection.aggregate.over_all(total_count=True)
            total_chunks = aggregate_result.total_count or 0

            return {
                "status": "success",
                "total_chunks": total_chunks,
                "collection_name": "SemanticChunk",
                "timestamp": datetime.now(UTC).isoformat(),
            }

        except Exception as e:
            logger.error("❌ Failed to get statistics: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "total_chunks": 0,
                "timestamp": datetime.now(UTC).isoformat(),
            }

    def close(self) -> None:
        """Close the Weaviate client connection."""
        if self.client:
            self.client.close()


# Module-level client instance
_weaviate_client: WeaviateClient | None = None


def get_weaviate_client() -> WeaviateClient:
    """Get singleton Weaviate client instance."""
    global _weaviate_client  # noqa: PLW0603
    if _weaviate_client is None:
        _weaviate_client = WeaviateClient()
    return _weaviate_client
