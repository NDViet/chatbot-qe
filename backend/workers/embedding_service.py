"""
Embedding service for generating vector embeddings.

Supports both OpenAI and Ollama providers.
"""

import os
import logging
from typing import List
import time

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating embeddings (OpenAI or Ollama)."""
    
    def __init__(self):
        self.provider = os.getenv('LLM_PROVIDER', 'ollama').lower()
        
        if self.provider == 'ollama':
            from workers.embedding_service_ollama import OllamaEmbeddingService
            self.service = OllamaEmbeddingService()
            logger.info("Using Ollama for embeddings")
        else:
            from workers.embedding_service_openai import OpenAIEmbeddingService
            self.service = OpenAIEmbeddingService()
            logger.info("Using OpenAI for embeddings")
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Delegate to provider-specific service."""
        return self.service.embed_documents(texts)
    
    def embed_query(self, text: str) -> List[float]:
        """Delegate to provider-specific service."""
        return self.service.embed_query(text)
    
    async def embed_query_async(self, text: str) -> List[float]:
        """Async version for API endpoints."""
        # For now, just call sync version (Ollama service uses httpx which is async-compatible)
        return self.service.embed_query(text)
    
    def get_embedding_dimension(self) -> int:
        """Delegate to provider-specific service."""
        return self.service.get_embedding_dimension()
