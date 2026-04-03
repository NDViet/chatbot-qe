"""
Vector store manager for Weaviate operations.
"""

import os
import logging
from typing import List, Dict, Any, Optional
import uuid

import weaviate

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """Manager for Weaviate vector database operations."""
    
    def __init__(self):
        self.weaviate_url = os.getenv('WEAVIATE_URL', 'http://localhost:8080')
        self.api_key = os.getenv('WEAVIATE_API_KEY')
        
        # Initialize Weaviate client
        if self.api_key:
            self.client = weaviate.Client(
                url=self.weaviate_url,
                auth_client_secret=weaviate.AuthApiKey(api_key=self.api_key)
            )
        else:
            self.client = weaviate.Client(url=self.weaviate_url)
        
        logger.info(f"Connected to Weaviate at {self.weaviate_url}")
        
        # Ensure schema exists
        self._ensure_schema()
    
    def _ensure_schema(self):
        """Ensure the QEDocument class exists in Weaviate."""
        class_name = "QEDocument"
        
        try:
            # Check if class exists
            schema = self.client.schema.get()
            class_exists = any(c['class'] == class_name for c in schema.get('classes', []))
            
            if not class_exists:
                logger.info(f"Creating Weaviate class: {class_name}")
                self._create_schema()
            else:
                logger.info(f"Weaviate class {class_name} already exists")
                
        except Exception as e:
            logger.error(f"Failed to check/create schema: {e}")
            raise
    
    def _create_schema(self):
        """Create the QEDocument schema in Weaviate."""
        class_obj = {
            "class": "QEDocument",
            "description": "QE knowledge base documents",
            "vectorizer": "none",  # We provide embeddings manually
            "moduleConfig": {
                "text2vec-contextionary": {
                    "vectorizeClassName": False
                }
            },
            "properties": [
                {
                    "name": "content",
                    "dataType": ["text"],
                    "description": "Document chunk content"
                },
                {
                    "name": "title",
                    "dataType": ["string"],
                    "description": "Document title"
                },
                {
                    "name": "category",
                    "dataType": ["string"],
                    "description": "Document category"
                },
                {
                    "name": "source",
                    "dataType": ["string"],
                    "description": "Source repository URL"
                },
                {
                    "name": "sourceType",
                    "dataType": ["string"],
                    "description": "Source type (github, confluence, etc.)"
                },
                {
                    "name": "filePath",
                    "dataType": ["string"],
                    "description": "Relative file path"
                },
                {
                    "name": "fileType",
                    "dataType": ["string"],
                    "description": "File extension"
                },
                {
                    "name": "commitSha",
                    "dataType": ["string"],
                    "description": "Git commit SHA"
                },
                {
                    "name": "repoHash",
                    "dataType": ["string"],
                    "description": "Repository hash"
                },
                {
                    "name": "sourceUrl",
                    "dataType": ["string"],
                    "description": "Direct URL to source file"
                },
                {
                    "name": "chunkIndex",
                    "dataType": ["int"],
                    "description": "Chunk index in document"
                },
                {
                    "name": "chunkCount",
                    "dataType": ["int"],
                    "description": "Total chunks in document"
                },
                {
                    "name": "lastUpdated",
                    "dataType": ["string"],
                    "description": "Last update timestamp"
                }
            ]
        }
        
        self.client.schema.create_class(class_obj)
        logger.info("Created QEDocument schema")
    
    def add_document(
        self,
        content: str,
        embedding: List[float],
        metadata: Dict[str, Any]
    ) -> str:
        """
        Add a document chunk to the vector store.
        
        Args:
            content: Document content
            embedding: Embedding vector
            metadata: Document metadata
        
        Returns:
            Document UUID
        """
        try:
            # Prepare data object
            data_object = {
                "content": content,
                "title": metadata.get("title", ""),
                "category": metadata.get("category", "general"),
                "source": metadata.get("source", ""),
                "sourceType": metadata.get("source_type", ""),
                "filePath": metadata.get("file_path", ""),
                "fileType": metadata.get("file_type", ""),
                "commitSha": metadata.get("commit_sha", ""),
                "repoHash": metadata.get("repo_hash", ""),
                "sourceUrl": metadata.get("source_url", ""),
                "chunkIndex": metadata.get("chunk_index", 0),
                "chunkCount": metadata.get("chunk_count", 1),
                "lastUpdated": metadata.get("last_updated", "")
            }
            
            # Add to Weaviate
            doc_uuid = self.client.data_object.create(
                data_object=data_object,
                class_name="QEDocument",
                vector=embedding
            )
            
            logger.debug(f"Added document chunk: {doc_uuid}")
            
            return doc_uuid
            
        except Exception as e:
            logger.error(f"Failed to add document to vector store: {e}")
            raise
    
    def search(
        self,
        query_embedding: List[float],
        limit: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar documents.
        
        Args:
            query_embedding: Query embedding vector
            limit: Maximum number of results
            filters: Optional filters (category, source, etc.)
        
        Returns:
            List of matching documents with scores
        """
        try:
            # Build query
            query = (
                self.client.query
                .get("QEDocument", [
                    "content", "title", "category", "source", "sourceType",
                    "filePath", "fileType", "sourceUrl", "chunkIndex", "chunkCount"
                ])
                .with_near_vector({"vector": query_embedding})
                .with_limit(limit)
                .with_additional(["distance", "id"])
            )
            
            # Add filters if provided
            if filters:
                where_filter = self._build_where_filter(filters)
                if where_filter:
                    query = query.with_where(where_filter)
            
            # Execute query
            result = query.do()
            
            # Extract documents
            documents = []
            if result and "data" in result and "Get" in result["data"]:
                docs = result["data"]["Get"]["QEDocument"]
                
                for doc in docs:
                    documents.append({
                        "id": doc["_additional"]["id"],
                        "content": doc["content"],
                        "title": doc["title"],
                        "category": doc["category"],
                        "source": doc["source"],
                        "source_type": doc["sourceType"],
                        "file_path": doc["filePath"],
                        "file_type": doc["fileType"],
                        "source_url": doc["sourceUrl"],
                        "chunk_index": doc["chunkIndex"],
                        "chunk_count": doc["chunkCount"],
                        "distance": doc["_additional"]["distance"],
                        "relevance_score": 1 - doc["_additional"]["distance"]  # Convert distance to similarity
                    })
            
            logger.info(f"Found {len(documents)} matching documents")
            
            return documents
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise
    
    def _build_where_filter(self, filters: Dict[str, Any]) -> Optional[Dict]:
        """
        Build Weaviate where filter from dict.
        
        Args:
            filters: Filter dictionary
        
        Returns:
            Weaviate where filter
        """
        conditions = []
        
        if "category" in filters:
            conditions.append({
                "path": ["category"],
                "operator": "Equal",
                "valueString": filters["category"]
            })
        
        if "source" in filters:
            conditions.append({
                "path": ["source"],
                "operator": "Equal",
                "valueString": filters["source"]
            })
        
        if "repo_hash" in filters:
            conditions.append({
                "path": ["repoHash"],
                "operator": "Equal",
                "valueString": filters["repo_hash"]
            })
        
        if not conditions:
            return None
        
        if len(conditions) == 1:
            return conditions[0]
        
        # Multiple conditions: use AND operator
        return {
            "operator": "And",
            "operands": conditions
        }
    
    def delete_by_repo(self, repo_hash: str) -> int:
        """
        Delete all documents from a repository.
        
        Args:
            repo_hash: Repository hash
        
        Returns:
            Number of documents deleted
        """
        try:
            where_filter = {
                "path": ["repoHash"],
                "operator": "Equal",
                "valueString": repo_hash
            }
            
            result = self.client.batch.delete_objects(
                class_name="QEDocument",
                where=where_filter
            )
            
            deleted_count = result.get("results", {}).get("successful", 0)
            logger.info(f"Deleted {deleted_count} documents for repo {repo_hash}")
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise
    
    def get_document_count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """
        Get count of documents in vector store.
        
        Args:
            filters: Optional filters
        
        Returns:
            Document count
        """
        try:
            query = self.client.query.aggregate("QEDocument").with_meta_count()
            
            if filters:
                where_filter = self._build_where_filter(filters)
                if where_filter:
                    query = query.with_where(where_filter)
            
            result = query.do()
            
            count = result["data"]["Aggregate"]["QEDocument"][0]["meta"]["count"]
            
            return count
            
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            return 0
    
    def health_check(self) -> bool:
        """
        Check if Weaviate is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            self.client.schema.get()
            return True
        except Exception as e:
            logger.error(f"Weaviate health check failed: {e}")
            return False
