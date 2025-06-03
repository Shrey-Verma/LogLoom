"""
Weaviate client for storing and retrieving semantic chunks.

This module handles:
- Connection to Weaviate cluster
- Schema creation for semantic chunks
- Embedding generation and storage
- Semantic search and retrieval
- Metadata filtering
"""

import logging
import weaviate
import weaviate.classes as wvc
from typing import List, Dict, Any, Optional
from datetime import datetime, UTC
from openai import OpenAI

from app.data.json_chunker import SemanticChunk, ChunkType, ChunkMetadata
from settings import settings

logger = logging.getLogger(__name__)


class WeaviateClient:
    """Client for Weaviate vector database operations."""
    
    def __init__(self):
        """Initialize Weaviate client with authentication."""
        self.client = None
        self.openai_client = None
        self._initialize_client()
        self._initialize_openai()
        
    def _initialize_client(self):
        """Initialize Weaviate client connection."""
        try:
            if not settings.weaviate_url or not settings.weaviate_api_key:
                raise ValueError("Weaviate URL and API key must be configured")
            
            # Use v4 API
            self.client = weaviate.connect_to_weaviate_cloud(
                cluster_url=settings.weaviate_url,
                auth_credentials=wvc.init.Auth.api_key(settings.weaviate_api_key),
            )
            
            # Test connection
            if self.client.is_ready():
                logger.info("✅ Connected to Weaviate cluster: %s", settings.weaviate_url)
            else:
                raise ConnectionError("Failed to connect to Weaviate cluster")
                
        except Exception as e:
            logger.error("❌ Failed to initialize Weaviate client: %s", e)
            raise
    
    def _initialize_openai(self):
        """Initialize OpenAI client for embeddings."""
        try:
            if not settings.openai_api_key:
                raise ValueError("OpenAI API key must be configured for embeddings")
            
            self.openai_client = OpenAI(api_key=settings.openai_api_key)
            logger.info("✅ OpenAI client initialized for embeddings")
            
        except Exception as e:
            logger.error("❌ Failed to initialize OpenAI client: %s", e)
            raise
    
    def create_schema(self) -> bool:
        """Create Weaviate schema for semantic chunks."""
        try:
            # Check if collection already exists
            if self.client.collections.exists("SemanticChunk"):
                logger.info("📋 SemanticChunk collection already exists")
                return True
            
            # Create collection with v4 API
            collection = self.client.collections.create(
                name="SemanticChunk",
                description="GitHub semantic chunks for RAG pipeline",
                properties=[
                    wvc.config.Property(
                        name="content",
                        data_type=wvc.config.DataType.TEXT,
                        description="The chunk content text"
                    ),
                    wvc.config.Property(
                        name="chunk_id",
                        data_type=wvc.config.DataType.TEXT,
                        description="Unique identifier for the chunk"
                    ),
                    wvc.config.Property(
                        name="chunk_type",
                        data_type=wvc.config.DataType.TEXT,
                        description="Type of chunk (repository_info, pr_metadata, etc.)"
                    ),
                    wvc.config.Property(
                        name="repository_owner",
                        data_type=wvc.config.DataType.TEXT,
                        description="Repository owner"
                    ),
                    wvc.config.Property(
                        name="repository_name",
                        data_type=wvc.config.DataType.TEXT,
                        description="Repository name"
                    ),
                    wvc.config.Property(
                        name="repository_full_name",
                        data_type=wvc.config.DataType.TEXT,
                        description="Full repository name (owner/repo)"
                    ),
                    wvc.config.Property(
                        name="created_at",
                        data_type=wvc.config.DataType.DATE,
                        description="Chunk creation timestamp"
                    ),
                    wvc.config.Property(
                        name="period_start",
                        data_type=wvc.config.DataType.TEXT,
                        description="Analysis period start date"
                    ),
                    wvc.config.Property(
                        name="period_end",
                        data_type=wvc.config.DataType.TEXT,
                        description="Analysis period end date"
                    ),
                    wvc.config.Property(
                        name="week_id",
                        data_type=wvc.config.DataType.TEXT,
                        description="Week identifier"
                    ),
                    wvc.config.Property(
                        name="pr_number",
                        data_type=wvc.config.DataType.INT,
                        description="Pull request number (if applicable)"
                    ),
                    wvc.config.Property(
                        name="commit_sha",
                        data_type=wvc.config.DataType.TEXT,
                        description="Commit SHA (if applicable)"
                    ),
                    wvc.config.Property(
                        name="file_path",
                        data_type=wvc.config.DataType.TEXT,
                        description="File path (if applicable)"
                    ),
                    wvc.config.Property(
                        name="author",
                        data_type=wvc.config.DataType.TEXT,
                        description="Author of the content"
                    ),
                    wvc.config.Property(
                        name="chunk_size",
                        data_type=wvc.config.DataType.INT,
                        description="Size of chunk in characters"
                    ),
                    wvc.config.Property(
                        name="chunk_index",
                        data_type=wvc.config.DataType.INT,
                        description="Index of chunk in sequence"
                    ),
                    wvc.config.Property(
                        name="total_chunks",
                        data_type=wvc.config.DataType.INT,
                        description="Total number of chunks in group"
                    ),
                    wvc.config.Property(
                        name="has_code",
                        data_type=wvc.config.DataType.BOOL,
                        description="Whether chunk contains code"
                    ),
                    wvc.config.Property(
                        name="language",
                        data_type=wvc.config.DataType.TEXT,
                        description="Programming language (if applicable)"
                    ),
                    wvc.config.Property(
                        name="priority",
                        data_type=wvc.config.DataType.INT,
                        description="Priority level (1-5)"
                    ),
                    wvc.config.Property(
                        name="tags",
                        data_type=wvc.config.DataType.TEXT_ARRAY,
                        description="Tags for categorization"
                    ),
                    wvc.config.Property(
                        name="related_chunk_ids",
                        data_type=wvc.config.DataType.TEXT_ARRAY,
                        description="IDs of related chunks"
                    )
                ],
                vectorizer_config=wvc.config.Configure.Vectorizer.none()  # We provide our own embeddings
            )
            
            logger.info("✅ Created SemanticChunk collection in Weaviate")
            return True
            
        except Exception as e:
            logger.error("❌ Failed to create Weaviate schema: %s", e)
            return False
    
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using OpenAI."""
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
            
        except Exception as e:
            logger.error("❌ Failed to generate embedding: %s", e)
            raise
    
    def store_chunks(self, chunks: List[SemanticChunk]) -> Dict[str, Any]:
        """Store semantic chunks in Weaviate with embeddings."""
        try:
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
                batch = chunks[i:i + batch_size]
                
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
                        
                        batch_objects.append(wvc.data.DataObject(
                            properties=data_object,
                            vector=embedding
                        ))
                        
                        stored_count += 1
                        
                    except Exception as e:
                        logger.warning("⚠️ Failed to prepare chunk %s: %s", 
                                     chunk.metadata.chunk_id, e)
                        failed_count += 1
                
                # Insert batch
                try:
                    result = collection.data.insert_many(batch_objects)
                    logger.info("📦 Processed batch %d/%d", 
                               min(i + batch_size, len(chunks)), len(chunks))
                except Exception as e:
                    logger.error("❌ Failed to insert batch: %s", e)
                    failed_count += len(batch_objects)
                    stored_count -= len(batch_objects)
            
            result = {
                "status": "success",
                "total_chunks": len(chunks),
                "stored_count": stored_count,
                "failed_count": failed_count,
                "timestamp": datetime.now(UTC).isoformat()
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
                "timestamp": datetime.now(UTC).isoformat()
            }
    
    def search_chunks(
        self,
        query: str,
        limit: int = 10,
        repository: Optional[str] = None,
        chunk_types: Optional[List[str]] = None,
        authors: Optional[List[str]] = None,
        has_code: Optional[bool] = None,
        min_priority: Optional[int] = None,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Search for semantic chunks using vector similarity and metadata filters."""
        try:
            logger.info("🔍 Searching for: '%s' (limit: %d)", query, limit)
            
            # Generate query embedding
            query_embedding = self.generate_embedding(query)
            
            collection = self.client.collections.get("SemanticChunk")
            
            # Build filters
            where_filters = []
            
            if repository:
                where_filters.append(wvc.query.Filter.by_property("repository_full_name").equal(repository))
            
            if chunk_types:
                chunk_type_filters = [
                    wvc.query.Filter.by_property("chunk_type").equal(ct) 
                    for ct in chunk_types
                ]
                if len(chunk_type_filters) == 1:
                    where_filters.append(chunk_type_filters[0])
                else:
                    where_filters.append(wvc.query.Filter.any_of(chunk_type_filters))
            
            if authors:
                author_filters = [
                    wvc.query.Filter.by_property("author").equal(author) 
                    for author in authors
                ]
                if len(author_filters) == 1:
                    where_filters.append(author_filters[0])
                else:
                    where_filters.append(wvc.query.Filter.any_of(author_filters))
            
            if has_code is not None:
                where_filters.append(wvc.query.Filter.by_property("has_code").equal(has_code))
            
            if min_priority:
                where_filters.append(wvc.query.Filter.by_property("priority").greater_or_equal(min_priority))
            
            if language:
                where_filters.append(wvc.query.Filter.by_property("language").equal(language))
            
            # Combine filters
            where_filter = None
            if where_filters:
                if len(where_filters) == 1:
                    where_filter = where_filters[0]
                else:
                    where_filter = wvc.query.Filter.all_of(where_filters)
            
            # Perform search - use different methods based on whether we have filters
            if where_filter:
                # For filtered search, we need to use a different approach
                # Let's do filtered search first, then sort by vector similarity manually
                result = collection.query.fetch_objects(
                    filters=where_filter,
                    limit=limit * 3,  # Get more results to sort by similarity
                    include_vector=True,
                    return_metadata=wvc.query.MetadataQuery()
                )
                
                # Calculate similarities and sort
                objects_with_distance = []
                for obj in result.objects:
                    if obj.vector:
                        # Calculate cosine similarity manually
                        import numpy as np
                        obj_vector = np.array(obj.vector["default"] if isinstance(obj.vector, dict) else obj.vector)
                        query_vector = np.array(query_embedding)
                        similarity = np.dot(obj_vector, query_vector) / (np.linalg.norm(obj_vector) * np.linalg.norm(query_vector))
                        distance = 1 - similarity  # Convert similarity to distance
                        
                        # Create metadata object with distance
                        metadata = type('metadata', (), {'distance': distance})()
                        setattr(obj, 'metadata', metadata)
                        objects_with_distance.append((obj, distance))
                
                # Sort by distance and take top results
                objects_with_distance.sort(key=lambda x: x[1])
                result.objects = [obj for obj, _ in objects_with_distance[:limit]]
                
            else:
                # For non-filtered search, use near_vector
                result = collection.query.near_vector(
                    near_vector=query_embedding,
                    limit=limit,
                    return_metadata=wvc.query.MetadataQuery(distance=True)
                )
            
            # Format results
            chunks = []
            for obj in result.objects:
                chunk_data = dict(obj.properties)
                chunk_data["_additional"] = {
                    "id": str(obj.uuid),
                    "distance": obj.metadata.distance if hasattr(obj, 'metadata') and obj.metadata else None
                }
                chunks.append(chunk_data)
            
            search_result = {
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
                "timestamp": datetime.now(UTC).isoformat()
            }
            
            logger.info("✅ Found %d chunks for query", len(chunks))
            return search_result
            
        except Exception as e:
            logger.error("❌ Failed to search chunks: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "query": query,
                "total_results": 0,
                "chunks": [],
                "timestamp": datetime.now(UTC).isoformat()
            }
    
    def get_chunk_by_id(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific chunk by its ID."""
        try:
            collection = self.client.collections.get("SemanticChunk")
            
            result = collection.query.fetch_objects(
                where=wvc.query.Filter.by_property("chunk_id").equal(chunk_id),
                limit=1
            )
            
            if result.objects:
                obj = result.objects[0]
                chunk_data = dict(obj.properties)
                chunk_data["_additional"] = {"id": str(obj.uuid)}
                return chunk_data
            
            return None
            
        except Exception as e:
            logger.error("❌ Failed to get chunk by ID %s: %s", chunk_id, e)
            # Try alternative method for chunk retrieval
            try:
                result = collection.query.fetch_objects(limit=1000)  # Get all and filter manually
                for obj in result.objects:
                    if obj.properties.get("chunk_id") == chunk_id:
                        chunk_data = dict(obj.properties)
                        chunk_data["_additional"] = {"id": str(obj.uuid)}
                        return chunk_data
                return None
            except Exception as e2:
                logger.error("❌ Alternative chunk retrieval also failed: %s", e2)
                return None
    
    def delete_repository_chunks(self, repository_full_name: str) -> Dict[str, Any]:
        """Delete all chunks for a specific repository."""
        try:
            logger.info("🗑️ Deleting chunks for repository: %s", repository_full_name)
            
            collection = self.client.collections.get("SemanticChunk")
            
            result = collection.data.delete_many(
                where=wvc.query.Filter.by_property("repository_full_name").equal(repository_full_name)
            )
            
            logger.info("✅ Deleted chunks for repository: %s", repository_full_name)
            return {
                "status": "success",
                "repository": repository_full_name,
                "deleted_count": result.matched if hasattr(result, 'matched') else "unknown",
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error("❌ Failed to delete chunks for repository %s: %s", 
                        repository_full_name, e)
            return {
                "status": "error",
                "error": str(e),
                "repository": repository_full_name,
                "timestamp": datetime.now(UTC).isoformat()
            }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about stored chunks."""
        try:
            collection = self.client.collections.get("SemanticChunk")
            
            # Get total count
            total_result = collection.aggregate.over_all(total_count=True)
            total_count = total_result.total_count
            
            # Get chunk type distribution
            chunk_types_result = collection.aggregate.over_all(
                group_by="chunk_type",
                total_count=True
            )
            
            chunk_types = {}
            if hasattr(chunk_types_result, 'groups'):
                for group in chunk_types_result.groups:
                    chunk_type = group.grouped_by.value
                    count = group.total_count
                    chunk_types[chunk_type] = count
            
            return {
                "status": "success",
                "total_chunks": total_count,
                "chunk_types": chunk_types,
                "timestamp": datetime.now(UTC).isoformat()
            }
            
        except Exception as e:
            logger.error("❌ Failed to get statistics: %s", e)
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now(UTC).isoformat()
            }
    
    def close(self):
        """Close the Weaviate client connection."""
        if self.client:
            self.client.close()


# Global client instance
_weaviate_client = None

def get_weaviate_client() -> WeaviateClient:
    """Get singleton Weaviate client instance."""
    global _weaviate_client
    if _weaviate_client is None:
        _weaviate_client = WeaviateClient()
    return _weaviate_client 