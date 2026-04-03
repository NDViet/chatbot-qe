"""
Ollama-based Embedding Service

Replaces OpenAI embeddings with local Ollama embeddings.
"""

import os
import logging
from typing import List
import httpx

logger = logging.getLogger(__name__)


class OllamaEmbeddingService:
    """Service for generating embeddings using Ollama."""
    
    def __init__(self):
        self.base_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        self.model = os.getenv('EMBEDDING_MODEL', 'nomic-embed-text')
        self.timeout = int(os.getenv('OLLAMA_TIMEOUT', '300'))
        
        logger.info(f"Initialized OllamaEmbeddingService with model: {self.model}")
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple documents (synchronous).
        
        Args:
            texts: List of text strings to embed
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        logger.info(f"Generating embeddings for {len(texts)} documents")
        
        embeddings = []
        
        for i, text in enumerate(texts):
            try:
                embedding = self._embed_single(text)
                embeddings.append(embedding)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Processed {i + 1}/{len(texts)} embeddings")
                    
            except Exception as e:
                logger.error(f"Failed to embed document {i}: {e}")
                # Return zero vector on failure
                embeddings.append([0.0] * 768)  # nomic-embed-text dimension
        
        return embeddings
    
    def embed_query(self, text: str) -> List[float]:
        """
        Generate embedding for a single query (synchronous).
        
        Args:
            text: Query text
        
        Returns:
            Embedding vector
        """
        return self._embed_single(text)
    
    def _embed_single(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
        
        Returns:
            Embedding vector
        """
        try:
            # Clean text
            text = self._clean_text(text)
            
            # Call Ollama API
            with httpx.Client(timeout=self.timeout) as client:
                payload = {
                    "model": self.model,
                    "prompt": text
                }
                
                response = client.post(
                    f"{self.base_url}/api/embeddings",
                    json=payload
                )
                response.raise_for_status()
                
                result = response.json()
                embedding = result.get('embedding', [])
                
                if not embedding:
                    raise ValueError("Empty embedding returned")
                
                return embedding
                
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        Clean text before embedding.
        
        Args:
            text: Raw text
        
        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        text = ' '.join(text.split())
        
        # Truncate if too long
        max_chars = 8000
        if len(text) > max_chars:
            text = text[:max_chars]
            logger.warning(f"Text truncated to {max_chars} characters")
        
        return text
    
    def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings for the current model.
        
        Returns:
            Embedding dimension
        """
        # nomic-embed-text uses 768 dimensions
        return 768
