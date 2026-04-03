"""
Redis cache service for query results with semantic similarity.
"""

import os
import json
import hashlib
import logging
from typing import Optional, Any, List, Tuple
import redis
import numpy as np

logger = logging.getLogger(__name__)


class CacheService:
    """Redis-based caching with semantic similarity matching."""
    
    def __init__(self):
        redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis_client = redis.from_url(redis_url, decode_responses=True)
        self.ttl = int(os.getenv('CACHE_TTL', '3600'))  # 1 hour default
        self.similarity_threshold = float(os.getenv('CACHE_SIMILARITY_THRESHOLD', '0.95'))
        logger.info(f"Initialized CacheService with TTL: {self.ttl}s, similarity threshold: {self.similarity_threshold}")
    
    def _generate_key(self, query: str, prefix: str = "query") -> str:
        """Generate cache key from query."""
        query_hash = hashlib.md5(query.lower().strip().encode()).hexdigest()
        return f"{prefix}:{query_hash}"
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        try:
            v1 = np.array(vec1)
            v2 = np.array(vec2)
            
            dot_product = np.dot(v1, v2)
            norm_v1 = np.linalg.norm(v1)
            norm_v2 = np.linalg.norm(v2)
            
            if norm_v1 == 0 or norm_v2 == 0:
                return 0.0
            
            similarity = dot_product / (norm_v1 * norm_v2)
            return float(similarity)
        except Exception as e:
            logger.error(f"Similarity calculation error: {e}")
            return 0.0
    
    def get_cached_response_semantic(
        self,
        query: str,
        query_embedding: List[float]
    ) -> Optional[dict]:
        """
        Get cached response using semantic similarity.
        
        Args:
            query: User query
            query_embedding: Query embedding vector
        
        Returns:
            Cached response dict or None
        """
        try:
            # First try exact match
            key = self._generate_key(query)
            cached = self.redis_client.get(key)
            
            if cached:
                logger.info(f"Cache EXACT HIT for query: {query[:50]}...")
                return json.loads(cached)
            
            # Try semantic similarity search
            all_embeddings_key = "cache:embeddings"
            cached_embeddings = self.redis_client.hgetall(all_embeddings_key)
            
            if not cached_embeddings:
                logger.info(f"Cache MISS (no cached embeddings) for query: {query[:50]}...")
                return None
            
            # Find most similar cached query
            best_similarity = 0.0
            best_match_key = None
            
            for cache_key, embedding_json in cached_embeddings.items():
                try:
                    cached_embedding = json.loads(embedding_json)
                    similarity = self._cosine_similarity(query_embedding, cached_embedding)
                    
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_match_key = cache_key
                        
                except Exception as e:
                    logger.error(f"Error comparing embedding: {e}")
                    continue
            
            # Check if similarity exceeds threshold
            if best_match_key and best_similarity >= self.similarity_threshold:
                cached_response = self.redis_client.get(best_match_key)
                if cached_response:
                    logger.info(f"Cache SEMANTIC HIT (similarity: {best_similarity:.3f}) for query: {query[:50]}...")
                    return json.loads(cached_response)
            
            logger.info(f"Cache MISS (best similarity: {best_similarity:.3f}) for query: {query[:50]}...")
            return None
            
        except Exception as e:
            logger.error(f"Semantic cache get error: {e}")
            return None
    
    def get_cached_response(self, query: str) -> Optional[dict]:
        """
        Get cached response for a query (exact match only).
        Deprecated: Use get_cached_response_semantic for better results.
        
        Args:
            query: User query
        
        Returns:
            Cached response dict or None
        """
        try:
            key = self._generate_key(query)
            cached = self.redis_client.get(key)
            
            if cached:
                logger.info(f"Cache HIT for query: {query[:50]}...")
                return json.loads(cached)
            
            logger.info(f"Cache MISS for query: {query[:50]}...")
            return None
            
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    def cache_response(
        self,
        query: str,
        response: dict,
        query_embedding: Optional[List[float]] = None
    ) -> bool:
        """
        Cache a response with optional embedding for semantic search.
        
        Args:
            query: User query
            response: Response dict to cache
            query_embedding: Query embedding vector for semantic matching
        
        Returns:
            True if successful
        """
        try:
            key = self._generate_key(query)
            
            # Cache the response
            self.redis_client.setex(
                key,
                self.ttl,
                json.dumps(response)
            )
            
            # Cache the embedding for semantic search
            if query_embedding:
                all_embeddings_key = "cache:embeddings"
                self.redis_client.hset(
                    all_embeddings_key,
                    key,
                    json.dumps(query_embedding)
                )
                # Set expiry on the embeddings hash
                self.redis_client.expire(all_embeddings_key, self.ttl)
            
            logger.info(f"Cached response for query: {query[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    def invalidate_cache(self, pattern: str = "query:*") -> int:
        """
        Invalidate cache entries matching pattern.
        
        Args:
            pattern: Redis key pattern
        
        Returns:
            Number of keys deleted
        """
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                deleted = self.redis_client.delete(*keys)
                logger.info(f"Invalidated {deleted} cache entries")
                return deleted
            return 0
            
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
            return 0
    
    def get_conversation_context(self, conversation_id: str) -> Optional[list]:
        """
        Get conversation context/history.
        
        Args:
            conversation_id: Conversation ID
        
        Returns:
            List of messages or None
        """
        try:
            key = f"conversation:{conversation_id}"
            cached = self.redis_client.get(key)
            
            if cached:
                return json.loads(cached)
            return None
            
        except Exception as e:
            logger.error(f"Failed to get conversation context: {e}")
            return None
    
    def save_conversation_context(
        self,
        conversation_id: str,
        messages: list,
        ttl: int = 86400  # 24 hours
    ) -> bool:
        """
        Save conversation context.
        
        Args:
            conversation_id: Conversation ID
            messages: List of messages
            ttl: Time to live in seconds
        
        Returns:
            True if successful
        """
        try:
            key = f"conversation:{conversation_id}"
            self.redis_client.setex(
                key,
                ttl,
                json.dumps(messages)
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to save conversation context: {e}")
            return False
    
    def get_stats(self) -> dict:
        """Get cache statistics."""
        try:
            info = self.redis_client.info('stats')
            return {
                'total_connections': info.get('total_connections_received', 0),
                'total_commands': info.get('total_commands_processed', 0),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'hit_rate': self._calculate_hit_rate(
                    info.get('keyspace_hits', 0),
                    info.get('keyspace_misses', 0)
                )
            }
        except Exception as e:
            logger.error(f"Failed to get cache stats: {e}")
            return {}
    
    def _calculate_hit_rate(self, hits: int, misses: int) -> float:
        """Calculate cache hit rate."""
        total = hits + misses
        if total == 0:
            return 0.0
        return round((hits / total) * 100, 2)
