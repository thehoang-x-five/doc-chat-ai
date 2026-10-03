"""
Memory Cache Manager - Redis-based caching for Memory and Memori contexts.

Reduces memory recall latency from 2-3s to <100ms for cached hits.
"""

import hashlib
import json
import logging
from typing import Optional
from uuid import UUID

logger = logging.getLogger(__name__)


class MemoryCacheManager:
    """
    Redis-based cache for Memory and Memori contexts.
    
    Cache Keys:
    - memory:{user_id}:{conversation_id} - TTL 10 min
    - memori:{user_id}:{conversation_id}:{query_hash} - TTL 15 min
    """
    
    MEMORY_TTL = 600  # 10 minutes
    MEMORI_TTL = 900  # 15 minutes
    CONTEXT_BUNDLE_TTL = 600
    CONTEXT_BUNDLE_VERSION = 2
    
    def __init__(self, redis_client=None):
        """
        Initialize cache manager.
        
        Args:
            redis_client: Redis client instance. If None, caching is disabled.
        """
        self.redis = redis_client
        self._enabled = redis_client is not None
        
        if not self._enabled:
            logger.warning("MemoryCacheManager initialized without Redis - caching disabled")
    
    @staticmethod
    def _hash_query(query: str) -> str:
        """Create hash of query for cache key."""
        return hashlib.md5(query.encode()).hexdigest()[:16]
    
    async def get_memory(self, user_id: UUID, conversation_id: UUID) -> Optional[str]:
        """
        Get cached memory context.
        
        Args:
            conversation_id: Conversation ID
            
        Returns:
            Cached context string or None if miss
        """
        if not self._enabled:
            return None
        
        try:
            key = f"memory:{user_id}:{conversation_id}"
            result = await self.redis.get(key)
            
            if result:
                logger.debug(f"Memory cache HIT: {conversation_id}")
                return result.decode() if isinstance(result, bytes) else result
            
            logger.debug(f"Memory cache MISS: {conversation_id}")
            return None
            
        except Exception as e:
            logger.warning(f"Memory cache get error: {e}")
            return None
    
    async def set_memory(self, user_id: UUID, conversation_id: UUID, context: str) -> None:
        """
        Cache memory context.
        
        Args:
            conversation_id: Conversation ID
            context: Memory context string
        """
        if not self._enabled or not context:
            return
        
        try:
            key = f"memory:{user_id}:{conversation_id}"
            await self.redis.setex(key, self.MEMORY_TTL, context)
            logger.debug(f"Memory cache SET: {conversation_id}, TTL: {self.MEMORY_TTL}s")
            
        except Exception as e:
            logger.warning(f"Memory cache set error: {e}")
    
    async def get_memori(self, user_id: UUID, conversation_id: UUID, query: str) -> Optional[str]:
        """
        Get cached memori context for query.
        
        Args:
            conversation_id: Conversation ID
            query: User query (hashed for key)
            
        Returns:
            Cached context string or None if miss
        """
        if not self._enabled:
            return None
        
        try:
            query_hash = self._hash_query(query)
            key = f"memori:{user_id}:{conversation_id}:{query_hash}"
            result = await self.redis.get(key)
            
            if result:
                logger.debug(f"Memori cache HIT: {conversation_id}")
                return result.decode() if isinstance(result, bytes) else result
            
            logger.debug(f"Memori cache MISS: {conversation_id}")
            return None
            
        except Exception as e:
            logger.warning(f"Memori cache get error: {e}")
            return None
    
    async def set_memori(
        self,
        user_id: UUID,
        conversation_id: UUID,
        query: str,
        context: str,
    ) -> None:
        """
        Cache memori context.
        
        Args:
            conversation_id: Conversation ID
            query: User query (hashed for key)
            context: Memori context string
        """
        if not self._enabled or not context:
            return
        
        try:
            query_hash = self._hash_query(query)
            key = f"memori:{user_id}:{conversation_id}:{query_hash}"
            await self.redis.setex(key, self.MEMORI_TTL, context)
            logger.debug(f"Memori cache SET: {conversation_id}, TTL: {self.MEMORI_TTL}s")
            
        except Exception as e:
            logger.warning(f"Memori cache set error: {e}")

    async def get_context_bundle(
        self,
        user_id: UUID,
        conversation_id: UUID,
        query: str,
    ) -> Optional[dict]:
        """Return memory, semantic-memory and graph context as one atomic cache value."""
        if not self._enabled:
            return None
        try:
            key = (
                f"memory-context:v{self.CONTEXT_BUNDLE_VERSION}:"
                f"{user_id}:{conversation_id}:{self._hash_query(query)}"
            )
            raw = await self.redis.get(key)
            if not raw:
                return None
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            payload = json.loads(raw)
            if not isinstance(payload, dict) or payload.get("version") != self.CONTEXT_BUNDLE_VERSION:
                return None
            return {
                "memory": str(payload.get("memory") or ""),
                "memori": str(payload.get("memori") or ""),
                "graph": str(payload.get("graph") or ""),
            }
        except Exception as e:
            logger.warning(f"Memory context bundle get error: {e}")
            return None

    async def set_context_bundle(
        self,
        user_id: UUID,
        conversation_id: UUID,
        query: str,
        *,
        memory: str,
        memori: str,
        graph: str,
    ) -> None:
        """Cache a complete recall result, including intentionally empty fields."""
        if not self._enabled:
            return
        try:
            key = (
                f"memory-context:v{self.CONTEXT_BUNDLE_VERSION}:"
                f"{user_id}:{conversation_id}:{self._hash_query(query)}"
            )
            payload = json.dumps({
                "version": self.CONTEXT_BUNDLE_VERSION,
                "memory": memory or "",
                "memori": memori or "",
                "graph": graph or "",
            }, ensure_ascii=False)
            await self.redis.setex(key, self.CONTEXT_BUNDLE_TTL, payload)
        except Exception as e:
            logger.warning(f"Memory context bundle set error: {e}")
    
    async def invalidate_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID | None = None,
    ) -> None:
        """
        Invalidate all cache entries for a conversation.
        Called when new messages are added.
        
        Args:
            conversation_id: Conversation ID
        """
        if not self._enabled:
            return
        
        try:
            user_part = str(user_id) if user_id else "*"
            patterns = [
                f"memory:{user_part}:{conversation_id}",
                f"memori:{user_part}:{conversation_id}:*",
                f"memory-context:v*:{user_part}:{conversation_id}:*",
                # Remove legacy unscoped entries during the transition.
                f"memory:{conversation_id}",
                f"memori:{conversation_id}:*",
                f"memory-context:v*:{conversation_id}:*",
            ]
            keys = []
            for pattern in patterns:
                async for key in self.redis.scan_iter(match=pattern):
                    keys.append(key)
            if keys:
                await self.redis.delete(*set(keys))
            
            logger.debug(f"Cache invalidated for conversation: {conversation_id}")
            
        except Exception as e:
            logger.warning(f"Cache invalidation error: {e}")
    
    async def get_stats(self) -> dict:
        """Get cache statistics."""
        if not self._enabled:
            return {"enabled": False}
        
        try:
            info = await self.redis.info("keyspace")
            return {
                "enabled": True,
                "keyspace": info,
            }
        except Exception as e:
            return {"enabled": True, "error": str(e)}
