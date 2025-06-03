"""
JSON Chunking for RAG Pipeline

This module provides context-aware JSON chunking functionality for the RAG pipeline.
It extracts meaningful fields from GitHub data (PRs, commits, etc.) and creates 
semantically meaningful chunks with proper metadata for embedding and retrieval.

Key Features:
- Context-aware chunking that preserves semantic meaning
- Metadata-rich chunks for filtering and grouping
- Support for GitHub PR and commit data structures
- Configurable chunk sizes and overlap
- Maintains relationships between chunks
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

logger = logging.getLogger(__name__)


class ChunkType(Enum):
    """Types of chunks for categorization and filtering."""
    REPOSITORY_INFO = "repository_info"
    PR_METADATA = "pr_metadata"
    PR_DESCRIPTION = "pr_description"
    PR_COMMENTS = "pr_comments"
    CODE_DIFF = "code_diff"
    FILE_CHANGES = "file_changes"
    COMMIT_METADATA = "commit_metadata"
    COMMIT_MESSAGE = "commit_message"
    STATISTICS = "statistics"
    WEEK_CONTEXT = "week_context"


@dataclass
class ChunkMetadata:
    """Metadata for each chunk to enable filtering and grouping."""
    chunk_id: str
    chunk_type: ChunkType
    repository_owner: str
    repository_name: str
    repository_full_name: str
    
    # Time-based metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    week_id: Optional[str] = None
    
    # Content-specific metadata
    pr_number: Optional[int] = None
    commit_sha: Optional[str] = None
    file_path: Optional[str] = None
    author: Optional[str] = None
    
    # Chunk properties
    chunk_size: int = 0
    chunk_index: int = 0
    total_chunks: int = 1
    has_code: bool = False
    language: Optional[str] = None
    
    # Relationships
    parent_chunk_id: Optional[str] = None
    related_chunk_ids: List[str] = field(default_factory=list)
    
    # Additional context
    tags: List[str] = field(default_factory=list)
    priority: int = 1  # 1-5 scale for importance
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary for storage/serialization."""
        return {
            "chunk_id": self.chunk_id,
            "chunk_type": self.chunk_type.value,
            "repository_owner": self.repository_owner,
            "repository_name": self.repository_name,
            "repository_full_name": self.repository_full_name,
            "created_at": self.created_at.isoformat(),
            "period_start": self.period_start,
            "period_end": self.period_end,
            "week_id": self.week_id,
            "pr_number": self.pr_number,
            "commit_sha": self.commit_sha,
            "file_path": self.file_path,
            "author": self.author,
            "chunk_size": self.chunk_size,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
            "has_code": self.has_code,
            "language": self.language,
            "parent_chunk_id": self.parent_chunk_id,
            "related_chunk_ids": self.related_chunk_ids,
            "tags": self.tags,
            "priority": self.priority,
        }


@dataclass
class SemanticChunk:
    """A semantic chunk with content and metadata."""
    content: str
    metadata: ChunkMetadata
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary for storage/serialization."""
        return {
            "content": self.content,
            "metadata": self.metadata.to_dict(),
        }


class JSONChunker:
    """
    Context-aware JSON chunker for RAG pipeline.
    
    This class takes flattened JSON data from GitHub APIs and creates 
    semantically meaningful chunks while preserving context and relationships.
    """
    
    def __init__(
        self,
        max_chunk_size: int = 2000,
        min_chunk_size: int = 100,
        overlap_size: int = 200,
        preserve_code_blocks: bool = True,
    ):
        """
        Initialize the JSON chunker.
        
        Args:
            max_chunk_size: Maximum characters per chunk
            min_chunk_size: Minimum characters per chunk
            overlap_size: Number of characters to overlap between chunks
            preserve_code_blocks: Whether to keep code diffs as complete units
        """
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.overlap_size = overlap_size
        self.preserve_code_blocks = preserve_code_blocks
        
    def chunk_github_data(self, data: Dict[str, Any]) -> List[SemanticChunk]:
        """
        Main entry point for chunking GitHub data.
        
        Args:
            data: The GitHub data structure (PRs, commits, etc.)
            
        Returns:
            List of semantic chunks with metadata
        """
        chunks = []
        
        # Extract repository information
        repo_info = self._extract_repository_info(data)
        if repo_info:
            chunks.extend(repo_info)
        
        # Extract period/week context
        context_chunks = self._extract_context_info(data)
        chunks.extend(context_chunks)
        
        # Extract statistics
        stats_chunks = self._extract_statistics(data)
        chunks.extend(stats_chunks)
        
        # Process PRs if present
        if "detailed_prs" in data:
            pr_chunks = self._chunk_pull_requests(data["detailed_prs"], data)
            chunks.extend(pr_chunks)
        
        # Process commits if present
        if "commits" in data:
            commit_chunks = self._chunk_commits(data["commits"], data)
            chunks.extend(commit_chunks)
        
        # Update chunk relationships and indices
        self._update_chunk_relationships(chunks)
        
        logger.info(f"Created {len(chunks)} semantic chunks from GitHub data")
        return chunks
    
    def _extract_repository_info(self, data: Dict[str, Any]) -> List[SemanticChunk]:
        """Extract repository information into chunks."""
        chunks = []
        repo_data = data.get("repository", {})
        
        if not repo_data:
            return chunks
        
        # Create repository overview chunk
        repo_content = self._format_repository_overview(repo_data)
        
        if repo_content:
            metadata = ChunkMetadata(
                chunk_id=f"repo_{repo_data.get('full_name', 'unknown').replace('/', '_')}",
                chunk_type=ChunkType.REPOSITORY_INFO,
                repository_owner=repo_data.get("owner", "unknown"),
                repository_name=repo_data.get("name", "unknown"),
                repository_full_name=repo_data.get("full_name", "unknown"),
                priority=5,  # High priority for repository context
                tags=["repository", "overview", "metadata"],
            )
            metadata.chunk_size = len(repo_content)
            
            chunks.append(SemanticChunk(content=repo_content, metadata=metadata))
        
        return chunks
    
    def _extract_context_info(self, data: Dict[str, Any]) -> List[SemanticChunk]:
        """Extract week/period context information."""
        chunks = []
        
        # Extract week data
        week_data = data.get("week_data", {})
        context_data = data.get("context", {})
        
        if week_data or context_data:
            content = self._format_context_info(week_data, context_data)
            
            if content:
                repo_info = data.get("repository", {})
                metadata = ChunkMetadata(
                    chunk_id=f"context_{week_data.get('title', 'unknown').replace(' ', '_')}",
                    chunk_type=ChunkType.WEEK_CONTEXT,
                    repository_owner=repo_info.get("owner", "unknown"),
                    repository_name=repo_info.get("name", "unknown"),
                    repository_full_name=repo_info.get("full_name", "unknown"),
                    period_start=week_data.get("start_date"),
                    period_end=week_data.get("end_date"),
                    week_id=context_data.get("week_id"),
                    priority=4,  # High priority for context
                    tags=["context", "period", "analysis"],
                )
                metadata.chunk_size = len(content)
                
                chunks.append(SemanticChunk(content=content, metadata=metadata))
        
        return chunks
    
    def _extract_statistics(self, data: Dict[str, Any]) -> List[SemanticChunk]:
        """Extract statistics into chunks."""
        chunks = []
        stats_data = data.get("period_statistics", {})
        
        if stats_data:
            content = self._format_statistics(stats_data)
            
            if content:
                repo_info = data.get("repository", {})
                week_data = data.get("week_data", {})
                
                metadata = ChunkMetadata(
                    chunk_id=f"stats_{repo_info.get('full_name', 'unknown').replace('/', '_')}",
                    chunk_type=ChunkType.STATISTICS,
                    repository_owner=repo_info.get("owner", "unknown"),
                    repository_name=repo_info.get("name", "unknown"),
                    repository_full_name=repo_info.get("full_name", "unknown"),
                    period_start=week_data.get("start_date"),
                    period_end=week_data.get("end_date"),
                    priority=3,
                    tags=["statistics", "metrics", "summary"],
                )
                metadata.chunk_size = len(content)
                
                chunks.append(SemanticChunk(content=content, metadata=metadata))
        
        return chunks
    
    def _chunk_pull_requests(self, prs: List[Dict[str, Any]], context: Dict[str, Any]) -> List[SemanticChunk]:
        """Chunk pull request data maintaining context."""
        chunks = []
        repo_info = context.get("repository", {})
        week_data = context.get("week_data", {})
        
        for pr in prs:
            pr_number = pr.get("number")
            if not pr_number:
                continue
            
            # 1. PR Metadata chunk
            pr_metadata = self._create_pr_metadata_chunk(pr, repo_info, week_data)
            if pr_metadata:
                chunks.append(pr_metadata)
            
            # 2. PR Description chunk
            pr_description = self._create_pr_description_chunk(pr, repo_info, week_data)
            if pr_description:
                chunks.append(pr_description)
            
            # 3. PR Comments chunks
            comment_chunks = self._create_pr_comment_chunks(pr, repo_info, week_data)
            chunks.extend(comment_chunks)
            
            # 4. File changes chunks
            file_chunks = self._create_file_change_chunks(pr, repo_info, week_data)
            chunks.extend(file_chunks)
        
        return chunks
    
    def _chunk_commits(self, commits: List[Dict[str, Any]], context: Dict[str, Any]) -> List[SemanticChunk]:
        """Chunk commit data maintaining context."""
        chunks = []
        repo_info = context.get("repository", {})
        week_data = context.get("week_data", {})
        
        for commit in commits:
            commit_sha = commit.get("sha")
            if not commit_sha:
                continue
            
            # 1. Commit metadata chunk
            commit_metadata = self._create_commit_metadata_chunk(commit, repo_info, week_data)
            if commit_metadata:
                chunks.append(commit_metadata)
            
            # 2. Commit message chunk (if substantial)
            commit_message = self._create_commit_message_chunk(commit, repo_info, week_data)
            if commit_message:
                chunks.append(commit_message)
            
            # 3. File changes chunks
            file_chunks = self._create_commit_file_chunks(commit, repo_info, week_data)
            chunks.extend(file_chunks)
        
        return chunks
    
    def _create_pr_metadata_chunk(self, pr: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> Optional[SemanticChunk]:
        """Create a chunk for PR metadata."""
        content = f"""Pull Request #{pr.get('number')}: {pr.get('title', 'Untitled')}

**Author:** {pr.get('author', 'Unknown')}
**State:** {pr.get('state', 'unknown')}
**Created:** {pr.get('created_at', 'unknown')}
**Updated:** {pr.get('updated_at', 'unknown')}
**Merged:** {pr.get('merged_at', 'Not merged')}

**Statistics:**
- Comments: {pr.get('comments_count', 0)}
- Review Comments: {pr.get('review_comments', 0)}
- Commits: {pr.get('commits', 0)}
- Files Changed: {pr.get('changed_files', 0)}
- Additions: +{pr.get('additions', 0)}
- Deletions: -{pr.get('deletions', 0)}
- Draft: {pr.get('draft', False)}
- Merged: {pr.get('merged', False)}

**URL:** {pr.get('html_url', 'N/A')}"""

        metadata = ChunkMetadata(
            chunk_id=f"pr_{pr.get('number')}_metadata",
            chunk_type=ChunkType.PR_METADATA,
            repository_owner=repo_info.get("owner", "unknown"),
            repository_name=repo_info.get("name", "unknown"),
            repository_full_name=repo_info.get("full_name", "unknown"),
            pr_number=pr.get("number"),
            author=pr.get("author"),
            period_start=week_data.get("start_date"),
            period_end=week_data.get("end_date"),
            week_id=week_data.get("title"),
            priority=4,
            tags=["pr", "metadata", "statistics"],
        )
        metadata.chunk_size = len(content)
        
        return SemanticChunk(content=content, metadata=metadata)
    
    def _create_pr_description_chunk(self, pr: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> Optional[SemanticChunk]:
        """Create a chunk for PR description."""
        body = pr.get("body", "").strip()
        if not body or len(body) < self.min_chunk_size:
            return None
        
        # Split large descriptions into smaller chunks
        body_chunks = self._split_text(body, self.max_chunk_size)
        
        if not body_chunks:
            return None
        
        # For now, take the first chunk (we can extend this to handle multiple chunks)
        content = f"""Pull Request #{pr.get('number')} Description:

{body_chunks[0]}"""

        metadata = ChunkMetadata(
            chunk_id=f"pr_{pr.get('number')}_description",
            chunk_type=ChunkType.PR_DESCRIPTION,
            repository_owner=repo_info.get("owner", "unknown"),
            repository_name=repo_info.get("name", "unknown"),
            repository_full_name=repo_info.get("full_name", "unknown"),
            pr_number=pr.get("number"),
            author=pr.get("author"),
            period_start=week_data.get("start_date"),
            period_end=week_data.get("end_date"),
            week_id=week_data.get("title"),
            priority=3,
            tags=["pr", "description", "content"],
        )
        metadata.chunk_size = len(content)
        
        return SemanticChunk(content=content, metadata=metadata)
    
    def _create_pr_comment_chunks(self, pr: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> List[SemanticChunk]:
        """Create chunks for PR comments."""
        chunks = []
        comments = pr.get("comments", [])
        
        for i, comment in enumerate(comments):
            comment_body = comment.get("body", "").strip()
            if not comment_body or len(comment_body) < 50:  # Skip very short comments
                continue
            
            content = f"""Comment on PR #{pr.get('number')} by {comment.get('user', 'Unknown')}:

{comment_body}

**File:** {comment.get('path', 'General comment')}
**Line:** {comment.get('line', 'N/A')}
**Created:** {comment.get('created_at', 'Unknown')}"""

            metadata = ChunkMetadata(
                chunk_id=f"pr_{pr.get('number')}_comment_{i}",
                chunk_type=ChunkType.PR_COMMENTS,
                repository_owner=repo_info.get("owner", "unknown"),
                repository_name=repo_info.get("name", "unknown"),
                repository_full_name=repo_info.get("full_name", "unknown"),
                pr_number=pr.get("number"),
                author=comment.get("user"),
                file_path=comment.get("path"),
                period_start=week_data.get("start_date"),
                period_end=week_data.get("end_date"),
                week_id=week_data.get("title"),
                priority=2,
                tags=["pr", "comment", "review"],
            )
            metadata.chunk_size = len(content)
            
            chunks.append(SemanticChunk(content=content, metadata=metadata))
        
        return chunks
    
    def _create_file_change_chunks(self, pr: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> List[SemanticChunk]:
        """Create chunks for file changes and code diffs."""
        chunks = []
        files = pr.get("files", [])
        
        for file_data in files:
            filename = file_data.get("filename", "unknown")
            status = file_data.get("status", "unknown")
            patch = file_data.get("patch", "")
            
            # Create file change summary
            content = f"""File Change in PR #{pr.get('number')}: {filename}

**Status:** {status}
**Additions:** +{file_data.get('additions', 0)}
**Deletions:** -{file_data.get('deletions', 0)}
**Changes:** {file_data.get('changes', 0)}

**Code Diff:**
```
{patch[:1500] if patch else 'No diff available'}
```"""

            # Detect programming language
            language = self._detect_language(filename)
            has_code = bool(patch)
            
            metadata = ChunkMetadata(
                chunk_id=f"pr_{pr.get('number')}_file_{filename.replace('/', '_').replace('.', '_')}",
                chunk_type=ChunkType.CODE_DIFF,
                repository_owner=repo_info.get("owner", "unknown"),
                repository_name=repo_info.get("name", "unknown"),
                repository_full_name=repo_info.get("full_name", "unknown"),
                pr_number=pr.get("number"),
                file_path=filename,
                author=pr.get("author"),
                has_code=has_code,
                language=language,
                period_start=week_data.get("start_date"),
                period_end=week_data.get("end_date"),
                week_id=week_data.get("title"),
                priority=3 if has_code else 2,
                tags=["pr", "file", "diff", "code"] if has_code else ["pr", "file", "change"],
            )
            metadata.chunk_size = len(content)
            
            chunks.append(SemanticChunk(content=content, metadata=metadata))
        
        return chunks
    
    def _create_commit_metadata_chunk(self, commit: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> Optional[SemanticChunk]:
        """Create a chunk for commit metadata."""
        content = f"""Commit {commit.get('sha', 'unknown')[:8]}

**Author:** {commit.get('author', {}).get('name', 'Unknown')} <{commit.get('author', {}).get('email', 'unknown')}>
**Date:** {commit.get('author', {}).get('date', 'unknown')}
**Committer:** {commit.get('committer', {}).get('name', 'Unknown')}

**Statistics:**
- Files Changed: {commit.get('files_changed', 0)}
- Additions: +{commit.get('additions', 0)}
- Deletions: -{commit.get('deletions', 0)}

**URL:** {commit.get('url', 'N/A')}"""

        metadata = ChunkMetadata(
            chunk_id=f"commit_{commit.get('sha', 'unknown')[:8]}_metadata",
            chunk_type=ChunkType.COMMIT_METADATA,
            repository_owner=repo_info.get("owner", "unknown"),
            repository_name=repo_info.get("name", "unknown"),
            repository_full_name=repo_info.get("full_name", "unknown"),
            commit_sha=commit.get("sha"),
            author=commit.get("author", {}).get("name"),
            period_start=week_data.get("start_date"),
            period_end=week_data.get("end_date"),
            week_id=week_data.get("title"),
            priority=3,
            tags=["commit", "metadata", "statistics"],
        )
        metadata.chunk_size = len(content)
        
        return SemanticChunk(content=content, metadata=metadata)
    
    def _create_commit_message_chunk(self, commit: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> Optional[SemanticChunk]:
        """Create a chunk for commit message if substantial."""
        message = commit.get("message", "").strip()
        if not message or len(message) < 50:  # Skip very short commit messages
            return None
        
        content = f"""Commit Message for {commit.get('sha', 'unknown')[:8]}:

{message}

**Author:** {commit.get('author', {}).get('name', 'Unknown')}
**Date:** {commit.get('author', {}).get('date', 'unknown')}"""

        metadata = ChunkMetadata(
            chunk_id=f"commit_{commit.get('sha', 'unknown')[:8]}_message",
            chunk_type=ChunkType.COMMIT_MESSAGE,
            repository_owner=repo_info.get("owner", "unknown"),
            repository_name=repo_info.get("name", "unknown"),
            repository_full_name=repo_info.get("full_name", "unknown"),
            commit_sha=commit.get("sha"),
            author=commit.get("author", {}).get("name"),
            period_start=week_data.get("start_date"),
            period_end=week_data.get("end_date"),
            week_id=week_data.get("title"),
            priority=2,
            tags=["commit", "message", "description"],
        )
        metadata.chunk_size = len(content)
        
        return SemanticChunk(content=content, metadata=metadata)
    
    def _create_commit_file_chunks(self, commit: Dict[str, Any], repo_info: Dict[str, Any], week_data: Dict[str, Any]) -> List[SemanticChunk]:
        """Create chunks for commit file changes."""
        chunks = []
        files = commit.get("files", [])
        
        for file_data in files:
            filename = file_data.get("filename", "unknown")
            patch = file_data.get("patch", "")
            
            content = f"""File Change in Commit {commit.get('sha', 'unknown')[:8]}: {filename}

**Status:** {file_data.get('status', 'unknown')}
**Additions:** +{file_data.get('additions', 0)}
**Deletions:** -{file_data.get('deletions', 0)}

**Code Diff:**
```
{patch[:1500] if patch else 'No diff available'}
```"""

            language = self._detect_language(filename)
            has_code = bool(patch)
            
            metadata = ChunkMetadata(
                chunk_id=f"commit_{commit.get('sha', 'unknown')[:8]}_file_{filename.replace('/', '_').replace('.', '_')}",
                chunk_type=ChunkType.CODE_DIFF,
                repository_owner=repo_info.get("owner", "unknown"),
                repository_name=repo_info.get("name", "unknown"),
                repository_full_name=repo_info.get("full_name", "unknown"),
                commit_sha=commit.get("sha"),
                file_path=filename,
                author=commit.get("author", {}).get("name"),
                has_code=has_code,
                language=language,
                period_start=week_data.get("start_date"),
                period_end=week_data.get("end_date"),
                week_id=week_data.get("title"),
                priority=3 if has_code else 2,
                tags=["commit", "file", "diff", "code"] if has_code else ["commit", "file", "change"],
            )
            metadata.chunk_size = len(content)
            
            chunks.append(SemanticChunk(content=content, metadata=metadata))
        
        return chunks
    
    def _format_repository_overview(self, repo_data: Dict[str, Any]) -> str:
        """Format repository information into readable text."""
        return f"""Repository: {repo_data.get('full_name', 'Unknown')}

**Owner:** {repo_data.get('owner', 'Unknown')}
**Name:** {repo_data.get('name', 'Unknown')}
**Default Branch:** {repo_data.get('default_branch', 'unknown')}
**Description:** {repo_data.get('description', 'No description available')}
**Language:** {repo_data.get('language', 'Unknown')}
**Stars:** {repo_data.get('stargazers_count', 0)}
**Forks:** {repo_data.get('forks_count', 0)}
**Open Issues:** {repo_data.get('open_issues_count', 0)}
**Created:** {repo_data.get('created_at', 'Unknown')}
**Updated:** {repo_data.get('updated_at', 'Unknown')}
**Private:** {repo_data.get('private', False)}"""
    
    def _format_context_info(self, week_data: Dict[str, Any], context_data: Dict[str, Any]) -> str:
        """Format context information into readable text."""
        content = f"""Analysis Context

**Week:** {week_data.get('title', 'Unknown')}
**Period:** {week_data.get('start_date', 'Unknown')} to {week_data.get('end_date', 'Unknown')}
**Description:** {week_data.get('description', 'No description')}
**Details:** {week_data.get('details', 'No additional details')}

**Analysis Type:** {context_data.get('analysis_type', 'unknown')}
**Week ID:** {context_data.get('week_id', 'unknown')}
**Week Status:** {context_data.get('week_status', 'unknown')}"""

        if context_data.get('total_prs_in_period'):
            content += f"\n**PRs Analyzed:** {context_data['total_prs_in_period']}"
        
        if context_data.get('total_commits_in_period'):
            content += f"\n**Commits Analyzed:** {context_data['total_commits_in_period']}"
        
        if context_data.get('fallback_reason'):
            content += f"\n**Fallback Reason:** {context_data['fallback_reason']}"
        
        return content
    
    def _format_statistics(self, stats_data: Dict[str, Any]) -> str:
        """Format statistics into readable text."""
        content = "Period Statistics\n\n"
        
        for key, value in stats_data.items():
            if key == "date_range":
                content += f"**Date Range:** {value.get('start', 'Unknown')} to {value.get('end', 'Unknown')}\n"
            elif key == "authors" and isinstance(value, list):
                content += f"**Authors:** {', '.join(value)}\n"
            else:
                # Convert snake_case to Title Case
                display_key = key.replace('_', ' ').title()
                content += f"**{display_key}:** {value}\n"
        
        return content.strip()
    
    def _split_text(self, text: str, max_size: int) -> List[str]:
        """Split text into chunks while preserving semantic boundaries and implementing overlap."""
        if len(text) <= max_size:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        # Split by paragraphs first
        paragraphs = text.split('\n\n')
        
        for paragraph in paragraphs:
            if len(current_chunk) + len(paragraph) + 2 <= max_size:
                if current_chunk:
                    current_chunk += '\n\n' + paragraph
                else:
                    current_chunk = paragraph
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                    # Create overlap from the end of current chunk
                    overlap_start = max(0, len(current_chunk) - self.overlap_size)
                    overlap_text = current_chunk[overlap_start:]
                    current_chunk = overlap_text + '\n\n' + paragraph
                else:
                    # Paragraph is too long, split by sentences
                    sentences = paragraph.split('. ')
                    for sentence in sentences:
                        if len(current_chunk) + len(sentence) + 2 <= max_size:
                            if current_chunk:
                                current_chunk += '. ' + sentence
                            else:
                                current_chunk = sentence
                        else:
                            if current_chunk:
                                chunks.append(current_chunk)
                                # Create overlap from the end of current chunk
                                overlap_start = max(0, len(current_chunk) - self.overlap_size)
                                overlap_text = current_chunk[overlap_start:]
                                current_chunk = overlap_text + '. ' + sentence
                            else:
                                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
        
        # Clean up overlap chunks that are too small or duplicative
        cleaned_chunks = []
        for chunk in chunks:
            if len(chunk.strip()) >= self.min_chunk_size:
                cleaned_chunks.append(chunk.strip())
        
        return cleaned_chunks
    
    def _detect_language(self, filename: str) -> Optional[str]:
        """Detect programming language from filename."""
        if not filename:
            return None
        
        extension_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.tsx': 'typescript',
            '.jsx': 'javascript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.cs': 'csharp',
            '.php': 'php',
            '.rb': 'ruby',
            '.go': 'go',
            '.rs': 'rust',
            '.swift': 'swift',
            '.kt': 'kotlin',
            '.scala': 'scala',
            '.html': 'html',
            '.css': 'css',
            '.scss': 'scss',
            '.sass': 'sass',
            '.sql': 'sql',
            '.sh': 'bash',
            '.yml': 'yaml',
            '.yaml': 'yaml',
            '.json': 'json',
            '.xml': 'xml',
            '.md': 'markdown',
            '.rst': 'restructuredtext',
        }
        
        for ext, lang in extension_map.items():
            if filename.endswith(ext):
                return lang
        
        return None
    
    def _update_chunk_relationships(self, chunks: List[SemanticChunk]) -> None:
        """Update chunk relationships and indices."""
        # Group chunks by type and PR/commit
        pr_chunks = {}
        commit_chunks = {}
        
        for i, chunk in enumerate(chunks):
            chunk.metadata.chunk_index = i
            chunk.metadata.total_chunks = len(chunks)
            
            if chunk.metadata.pr_number:
                pr_key = f"pr_{chunk.metadata.pr_number}"
                if pr_key not in pr_chunks:
                    pr_chunks[pr_key] = []
                pr_chunks[pr_key].append(chunk.metadata.chunk_id)
            
            if chunk.metadata.commit_sha:
                commit_key = f"commit_{chunk.metadata.commit_sha[:8]}"
                if commit_key not in commit_chunks:
                    commit_chunks[commit_key] = []
                commit_chunks[commit_key].append(chunk.metadata.chunk_id)
        
        # Update related chunk IDs
        for chunk in chunks:
            if chunk.metadata.pr_number:
                pr_key = f"pr_{chunk.metadata.pr_number}"
                related_chunks = pr_chunks.get(pr_key, [])
                chunk.metadata.related_chunk_ids = [cid for cid in related_chunks if cid != chunk.metadata.chunk_id]
            
            elif chunk.metadata.commit_sha:
                commit_key = f"commit_{chunk.metadata.commit_sha[:8]}"
                related_chunks = commit_chunks.get(commit_key, [])
                chunk.metadata.related_chunk_ids = [cid for cid in related_chunks if cid != chunk.metadata.chunk_id]


def chunk_github_json(
    data: Dict[str, Any],
    max_chunk_size: int = 2000,
    min_chunk_size: int = 100,
    overlap_size: int = 200,
) -> List[SemanticChunk]:
    """
    Convenience function to chunk GitHub JSON data.
    
    Args:
        data: GitHub data from API (PRs, commits, etc.)
        max_chunk_size: Maximum characters per chunk
        min_chunk_size: Minimum characters per chunk  
        overlap_size: Characters to overlap between chunks
        
    Returns:
        List of semantic chunks with metadata
    """
    chunker = JSONChunker(
        max_chunk_size=max_chunk_size,
        min_chunk_size=min_chunk_size,
        overlap_size=overlap_size,
    )
    
    return chunker.chunk_github_data(data)


def export_chunks_for_embedding(chunks: List[SemanticChunk]) -> List[Dict[str, Any]]:
    """
    Export chunks in a format suitable for embedding systems.
    
    Args:
        chunks: List of semantic chunks
        
    Returns:
        List of dictionaries with content and metadata
    """
    return [chunk.to_dict() for chunk in chunks]


def filter_chunks(
    chunks: List[SemanticChunk],
    chunk_types: Optional[List[ChunkType]] = None,
    pr_numbers: Optional[List[int]] = None,
    authors: Optional[List[str]] = None,
    has_code: Optional[bool] = None,
    languages: Optional[List[str]] = None,
    min_priority: int = 1,
) -> List[SemanticChunk]:
    """
    Filter chunks based on metadata criteria.
    
    Args:
        chunks: List of chunks to filter
        chunk_types: Types of chunks to include
        pr_numbers: PR numbers to include
        authors: Authors to include
        has_code: Whether to include only chunks with code
        languages: Programming languages to include
        min_priority: Minimum priority level
        
    Returns:
        Filtered list of chunks
    """
    filtered = chunks
    
    if chunk_types:
        filtered = [c for c in filtered if c.metadata.chunk_type in chunk_types]
    
    if pr_numbers:
        filtered = [c for c in filtered if c.metadata.pr_number in pr_numbers]
    
    if authors:
        filtered = [c for c in filtered if c.metadata.author in authors]
    
    if has_code is not None:
        filtered = [c for c in filtered if c.metadata.has_code == has_code]
    
    if languages:
        filtered = [c for c in filtered if c.metadata.language in languages]
    
    if min_priority > 1:
        filtered = [c for c in filtered if c.metadata.priority >= min_priority]
    
    return filtered 