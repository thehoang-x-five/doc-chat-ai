"""
Há»‡ thá»‘ng truy há»“i dá»¯ liá»‡u Memory (Memory Recall System).
Sao chÃ©p tá»« project Memori: memori/memory/recall.py

TÃ­nh nÄƒng:
- TÃ¬m kiáº¿m facts dá»±a trÃªn query embedding
- Äá»™ tÆ°Æ¡ng Ä‘á»“ng ngá»¯ nghÄ©a (Semantic similarity) vá»›i FAISS
- Reranking theo tá»« vá»±ng (Lexical reranking) Ä‘á»ƒ tÄƒng Ä‘á»™ chÃ­nh xÃ¡c
- Lá»c theo ngÆ°á»¡ng Ä‘á»™ liÃªn quan (Relevance threshold)
- Giai Ä‘oáº¡n 3 (Phase 3): Suy giáº£m Ä‘á»™ quan trá»ng theo thá»i gian (Importance decay)
- Giai Ä‘oáº¡n 3 (Phase 3): TÄƒng cÆ°á»ng theo ngá»¯ cáº£nh (Contextual boosting)
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Dict, Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.memori.models import MemoriConfig, RecalledFact
from app.services.memori.extraction import embed_texts_sync, format_embedding_for_db
from app.services.memori.search import search_entity_facts

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 0.05

# Phase 3: Tham sá»‘ cho decay vÃ  boosting
IMPORTANCE_DECAY_DAYS = 30  # Facts máº¥t dáº§n Ä‘á»™ quan trá»ng sau 30 ngÃ y
IMPORTANCE_DECAY_RATE = 0.5  # Giáº£m 50% sau má»—i chu ká»³ IMPORTANCE_DECAY_DAYS
CONTEXTUAL_BOOST_FACTOR = 1.5  # TÄƒng 50% cho facts phÃ¹ há»£p ngá»¯ cáº£nh
RECENCY_BOOST_DAYS = 7  # Æ¯u tiÃªn facts trong 7 ngÃ y gáº§n nháº¥t
RECENCY_BOOST_FACTOR = 1.2  # TÄƒng 20% cho facts má»›i


class MemoriRecall:
    """
    Há»‡ thá»‘ng truy há»“i bá»™ nhá»› (Memory Recall System).
    Sao chÃ©p tá»« Memori: TÃ¬m kiáº¿m facts Ä‘Ã£ lÆ°u trá»¯ sá»­ dá»¥ng tÆ°Æ¡ng Ä‘á»“ng ngá»¯ nghÄ©a.
    """
    
    def __init__(self, session: AsyncSession, config: Optional[MemoriConfig] = None):
        """
        Khá»Ÿi táº¡o há»‡ thá»‘ng recall.
        
        Args:
            session: Database session
            config: Cáº¥u hÃ¬nh Memori
        """
        self.session = session
        self.config = config or MemoriConfig()
    
    async def search_facts(
        self,
        query: str,
        entity_id: Optional[str] = None,
        limit: Optional[int] = None,
        min_similarity: Optional[float] = None,
        context: Optional[str] = None,  # Phase 3: Context Ä‘á»ƒ boosting
        enable_decay: bool = True,  # Phase 3: Báº­t importance decay
        enable_boosting: bool = True,  # Phase 3: Báº­t contextual boosting
        memory_type: Optional[str] = None,
    ) -> List[RecalledFact]:
        """
        TÃ¬m kiáº¿m facts liÃªn quan Ä‘áº¿n má»™t thá»±c thá»ƒ (entity).
        Sao chÃ©p tá»« Memori: HÃ m recall chÃ­nh.
        
        Cáº£i tiáº¿n giai Ä‘oáº¡n 3 (Phase 3 Enhancements):
        - Importance decay: Facts giáº£m Ä‘á»™ quan trá»ng theo thá»i gian
        - Contextual boosting: TÄƒng Ä‘iá»ƒm cho facts liÃªn quan ngá»¯ cáº£nh hiá»‡n táº¡i
        - Recency boosting: TÄƒng Ä‘iá»ƒm cho facts vá»«a truy cáº­p/táº¡o gáº§n Ä‘Ã¢y
        
        Args:
            query: CÃ¢u truy váº¥n
            entity_id: ID thá»±c thá»ƒ bÃªn ngoÃ i (vÃ­ dá»¥: user_id)
            limit: Sá»‘ lÆ°á»£ng facts tá»‘i Ä‘a tráº£ vá»
            min_similarity: NgÆ°á»¡ng tÆ°Æ¡ng Ä‘á»“ng tá»‘i thiá»ƒu
            context: Ngá»¯ cáº£nh tÃ¹y chá»n Ä‘á»ƒ boosting (vÃ­ dá»¥: chá»§ Ä‘á» há»™i thoáº¡i hiá»‡n táº¡i)
            enable_decay: Ãp dá»¥ng suy giáº£m theo thá»i gian
            enable_boosting: Ãp dá»¥ng boosting theo ngá»¯ cáº£nh vÃ  thá»i gian
            
        Returns:
            Danh sÃ¡ch RecalledFact kÃ¨m Ä‘iá»ƒm tÆ°Æ¡ng Ä‘á»“ng
        """
        if not query or not query.strip():
            logger.debug("Recall bá»‹ há»§y - query rá»—ng")
            return []
        
        entity_id = entity_id or self.config.entity_id
        if not entity_id:
            logger.debug("Recall bá»‹ há»§y - thiáº¿u entity_id")
            return []
        
        limit = self.config.recall_facts_limit if limit is None else max(0, limit)
        min_similarity = (
            self.config.recall_relevance_threshold
            if min_similarity is None
            else min_similarity
        )
        if limit == 0:
            return []
        
        logger.debug(
            "Báº¯t Ä‘áº§u Recall - query: %s (%d chars), entity: %s, limit: %d, decay: %s, boosting: %s",
            query[:50] + "..." if len(query) > 50 else query,
            len(query),
            entity_id,
            limit,
            enable_decay,
            enable_boosting,
        )
        
        # Láº¥y ID ná»™i bá»™ cá»§a entity
        internal_entity_id = await self._get_entity_id(entity_id)
        if internal_entity_id is None:
            logger.debug("Recall bá»‹ há»§y - khÃ´ng tÃ¬m tháº¥y entity: %s", entity_id)
            return []
        
        # Táº¡o embedding cho query
        logger.debug("Äang táº¡o query embedding")
        embeddings = await asyncio.to_thread(embed_texts_sync, query)
        if not embeddings:
            logger.warning("KhÃ´ng thá»ƒ táº¡o query embedding")
            return []
        query_embedding = embeddings[0]
        
        # Phase 3: Láº¥y facts kÃ¨m metadata cho decay/boosting
        facts_data = await self._get_entity_facts_with_metadata(
            internal_entity_id,
            limit=self.config.recall_embeddings_limit,
            memory_type=memory_type,
        )
        
        if not facts_data:
            logger.debug("KhÃ´ng tÃ¬m tháº¥y facts nÃ o cho entity: %s", entity_id)
            return []
        
        logger.debug("ÄÃ£ láº¥y %d facts tá»« database", len(facts_data))
        
        # TÃ¬m kiáº¿m báº±ng FAISS + lexical reranking
        results = search_entity_facts(
            facts_data=facts_data,
            query_embedding=query_embedding,
            limit=limit * 2,  # Láº¥y nhiá»u hÆ¡n Ä‘á»ƒ rerank
            query_text=query,
        )
        
        # Phase 3: Ãp dá»¥ng importance decay vÃ  boosting
        if enable_decay or enable_boosting:
            results = self._apply_decay_and_boosting(
                results,
                facts_data,
                context=context,
                enable_decay=enable_decay,
                enable_boosting=enable_boosting,
            )
            
            # Sáº¯p xáº¿p láº¡i theo adjusted rank_score
            results = sorted(results, key=lambda x: x.get("rank_score", 0), reverse=True)
            
            # Cáº¯t limit sau khi rerank
            results = results[:limit]
        
        # Lá»c theo Ä‘á»™ tÆ°Æ¡ng Ä‘á»“ng tá»‘i thiá»ƒu
        filtered = [
            r for r in results
            if r.get("similarity", 0) >= min_similarity
        ]
        
        logger.debug(
            "Recall hoÃ n táº¥t - tÃ¬m tháº¥y %d facts (Ä‘Ã£ lá»c tá»« %d)",
            len(filtered),
            len(results),
        )
        
        # Chuyá»ƒn Ä‘á»•i sang RecalledFact objects
        recalled = [
            RecalledFact(
                id=r["id"],
                content=r["content"],
                similarity=r.get("similarity", 0.0),
                lexical_score=r.get("lexical_score", 0.0),
                rank_score=r.get("rank_score", 0.0),
                importance_score=r.get("importance_score", 1.0),
                is_pinned=r.get("is_pinned", False),
                memory_type=r.get("memory_type", "memory"),
                source_type=r.get("source_type", "manual"),
                content_vi=r.get("content_vi"),
                content_en=r.get("content_en"),
                source_language=r.get("source_language"),
            )
            for r in filtered
        ]
        await self._touch_fact_access([r["id"] for r in filtered])
        return recalled
    
    async def _get_entity_id(self, external_id: str) -> Optional[int]:
        """Láº¥y internal entity ID tá»« external ID."""
        from app.db.models import MemoriEntity
        
        try:
            entity_query = select(MemoriEntity.id).where(
                MemoriEntity.external_id == external_id,
            )
            if self.config.workspace_id is None:
                entity_query = entity_query.where(MemoriEntity.workspace_id.is_(None))
            else:
                entity_query = entity_query.where(
                    MemoriEntity.workspace_id == self.config.workspace_id,
                )
            result = await self.session.execute(entity_query)
            row = result.scalar_one_or_none()
            return row
        except Exception as e:
            logger.warning(f"Lá»—i láº¥y entity ID: {e}")
            return None

    async def _touch_fact_access(self, fact_ids: List[Any]) -> None:
        """Update recall recency in one statement without committing the caller transaction."""
        if not fact_ids:
            return
        from app.db.models import MemoriEntityFact

        try:
            await self.session.execute(
                update(MemoriEntityFact)
                .where(MemoriEntityFact.id.in_(fact_ids))
                .values(last_accessed_at=datetime.now(timezone.utc))
            )
            await self.session.flush()
        except Exception as exc:
            logger.warning("Could not update recalled fact access time: %s", exc)
    
    async def _get_entity_facts(
        self,
        entity_id: int,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """Láº¥y facts kÃ¨m embeddings cá»§a má»™t entity."""
        from app.db.models import MemoriEntityFact
        
        try:
            result = await self.session.execute(
                select(
                    MemoriEntityFact.id,
                    MemoriEntityFact.content,
                    MemoriEntityFact.content_embedding,
                    MemoriEntityFact.is_pinned,
                )
                .where(MemoriEntityFact.entity_id == entity_id)
                .order_by(MemoriEntityFact.importance_score.desc())
                .limit(limit)
            )
            rows = result.fetchall()
            
            recalled = [
                {
                    "id": row.id,
                    "content": row.content,
                    "content_embedding": row.content_embedding,
                    "is_pinned": row.is_pinned,
                }
                for row in rows
            ]
        except Exception as e:
            logger.warning(f"Lá»—i láº¥y entity facts: {e}")
            return []
    
    async def _get_entity_facts_with_metadata(
        self,
        entity_id: int,
        limit: int = 1000,
        memory_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Láº¥y facts kÃ¨m embeddings VÃ€ metadata cho decay/boosting.
        Phase 3: Bao gá»“m importance_score, created_at, last_accessed_at.
        """
        from app.db.models import MemoriEntityFact
        
        try:
            facts_query = (
                select(
                    MemoriEntityFact.id,
                    MemoriEntityFact.content,
                    MemoriEntityFact.content_embedding,
                    MemoriEntityFact.importance_score,
                    MemoriEntityFact.is_pinned,
                    MemoriEntityFact.created_at,
                    MemoriEntityFact.last_accessed_at,
                    MemoriEntityFact.memory_type,
                    MemoriEntityFact.source_type,
                    MemoriEntityFact.content_vi,
                    MemoriEntityFact.content_en,
                    MemoriEntityFact.source_language,
                )
                .where(MemoriEntityFact.entity_id == entity_id)
                .order_by(MemoriEntityFact.importance_score.desc())
                .limit(limit)
            )
            if memory_type:
                facts_query = facts_query.where(MemoriEntityFact.memory_type == memory_type)

            result = await self.session.execute(facts_query)
            rows = result.fetchall()
            
            return [
                {
                    "id": row.id,
                    "content": row.content,
                    "content_embedding": row.content_embedding,
                    "importance_score": row.importance_score if row.importance_score is not None else 1.0,
                    "is_pinned": row.is_pinned,
                    "created_at": row.created_at,
                    "last_accessed_at": row.last_accessed_at,
                    "memory_type": row.memory_type or "memory",
                    "source_type": row.source_type or "manual",
                    "content_vi": row.content_vi,
                    "content_en": row.content_en,
                    "source_language": row.source_language,
                }
                for row in rows
            ]
        except Exception as e:
            logger.warning(f"Lá»—i láº¥y entity facts kÃ¨m metadata: {e}")
            return []
    
    def _apply_decay_and_boosting(
        self,
        results: List[Dict[str, Any]],
        facts_data: List[Dict[str, Any]],
        context: Optional[str] = None,
        enable_decay: bool = True,
        enable_boosting: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Ãp dá»¥ng importance decay vÃ  contextual boosting cho káº¿t quáº£ tÃ¬m kiáº¿m.
        Phase 3: Äiá»u chá»‰nh rank_score dá»±a trÃªn thá»i gian vÃ  ngá»¯ cáº£nh.
        
        Args:
            results: Káº¿t quáº£ tÃ¬m kiáº¿m tá»« FAISS
            facts_data: Dá»¯ liá»‡u facts gá»‘c kÃ¨m metadata
            context: Ngá»¯ cáº£nh tÃ¹y chá»n Ä‘á»ƒ boosting
            enable_decay: Ãp dá»¥ng suy giáº£m theo thá»i gian
            enable_boosting: Ãp dá»¥ng boosting theo ngá»¯ cáº£nh vÃ  thá»i gian
            
        Returns:
            Danh sÃ¡ch káº¿t quáº£ vá»›i rank_score Ä‘Ã£ Ä‘iá»u chá»‰nh
        """
        if not results:
            return results
        
        # XÃ¢y dá»±ng metadata map
        metadata_map = {f["id"]: f for f in facts_data}
        
        now = datetime.now(timezone.utc)  # DÃ¹ng timezone-aware datetime
        
        for result in results:
            fact_id = result["id"]
            metadata = metadata_map.get(fact_id)
            
            if not metadata:
                continue
            
            # Láº¥y Ä‘iá»ƒm cÆ¡ sá»Ÿ
            similarity = result.get("similarity", 0.0)
            lexical_score = result.get("lexical_score", 0.0)
            base_rank_score = result.get("rank_score", similarity)
            
            # Láº¥y metadata
            importance = metadata.get("importance_score", 1.0)
            created_at = metadata.get("created_at")
            last_accessed_at = metadata.get("last_accessed_at")
            content = metadata.get("content", "")
            result["content_vi"] = metadata.get("content_vi")
            result["content_en"] = metadata.get("content_en")
            result["source_language"] = metadata.get("source_language")
            
            # Khá»Ÿi táº¡o Ä‘iá»ƒm Ä‘iá»u chá»‰nh
            adjusted_score = base_rank_score
            
            # Phase 3.1: Importance Decay (Suy giáº£m theo thá»i gian)
            if enable_decay and created_at:
                age_days = (now - created_at).days
                if age_days > IMPORTANCE_DECAY_DAYS:
                    # Ãp dá»¥ng suy giáº£m theo hÃ m mÅ©
                    decay_factor = IMPORTANCE_DECAY_RATE ** (age_days / IMPORTANCE_DECAY_DAYS)
                    adjusted_score *= decay_factor
                    logger.debug(
                        f"Applied decay to fact {fact_id}: age={age_days}d, factor={decay_factor:.3f}"
                    )
            
            # Phase 3.2: Recency Boost (Æ¯u tiÃªn má»›i nháº¥t)
            if enable_boosting and last_accessed_at:
                days_since_access = (now - last_accessed_at).days
                if days_since_access <= RECENCY_BOOST_DAYS:
                    adjusted_score *= RECENCY_BOOST_FACTOR
                    logger.debug(
                        f"Applied recency boost to fact {fact_id}: {days_since_access}d ago"
                    )
            
            # Phase 3.3: Contextual Boost (Æ¯u tiÃªn theo ngá»¯ cáº£nh)
            if enable_boosting and context and content:
                # So khá»›p tá»« khÃ³a Ä‘Æ¡n giáº£n Ä‘á»ƒ kiá»ƒm tra Ä‘á»™ liÃªn quan ngá»¯ cáº£nh
                context_lower = context.lower()
                content_lower = content.lower()
                
                # Check trÃ¹ng láº·p tokens
                context_tokens = set(context_lower.split())
                content_tokens = set(content_lower.split())
                overlap = len(context_tokens & content_tokens)
                
                if overlap > 0:
                    # Boost dá»±a trÃªn tá»· lá»‡ trÃ¹ng láº·p
                    overlap_ratio = overlap / len(context_tokens) if context_tokens else 0
                    boost = 1.0 + (CONTEXTUAL_BOOST_FACTOR - 1.0) * overlap_ratio
                    adjusted_score *= boost
                    logger.debug(
                        f"Applied contextual boost to fact {fact_id}: "
                        f"overlap={overlap}, boost={boost:.3f}"
                    )
            
            # Phase 3.4: TÃ­ch há»£p Importance Score
            # NhÃ¢n vá»›i importance Ä‘Ã£ chuáº©n hÃ³a (khoáº£ng 0.1 Ä‘áº¿n 1.0)
            normalized_importance = min(1.0, importance / 10.0)
            adjusted_score *= (0.5 + 0.5 * normalized_importance)  # Há»‡ sá»‘ nhÃ¢n 0.5x Ä‘áº¿n 1.0x
            
            # Cáº­p nháº­t káº¿t quáº£
            result["rank_score"] = adjusted_score
            result["original_rank_score"] = base_rank_score
            result["importance_score"] = importance
        
        return results
    
    async def search_facts_for_conversation(
        self,
        query: str,
        conversation_id: UUID,
        limit: Optional[int] = None,
        memory_type: Optional[str] = None,
    ) -> List[RecalledFact]:
        """
        TÃ¬m kiáº¿m facts liÃªn quan Ä‘áº¿n má»™t cuá»™c há»™i thoáº¡i.
        Sá»­ dá»¥ng entity liÃªn káº¿t vá»›i há»™i thoáº¡i náº¿u cÃ³.
        
        Args:
            query: CÃ¢u truy váº¥n
            conversation_id: UUID cuá»™c há»™i thoáº¡i
            limit: Sá»‘ lÆ°á»£ng tá»‘i Ä‘a
            
        Returns:
            Danh sÃ¡ch facts liÃªn quan
        """
        # Cá»‘ gáº¯ng tÃ¬m entity liÃªn káº¿t vá»›i conversation
        entity_id = await self._get_entity_for_conversation(conversation_id)
        if entity_id:
            return await self.search_facts(query, entity_id=entity_id, limit=limit, memory_type=memory_type)
        
        # Fallback: tÃ¬m kiáº¿m trÃªn toÃ n bá»™ workspace
        if self.config.workspace_id:
            return await self.search_facts_in_workspace(
                query,
                workspace_id=self.config.workspace_id,
                limit=limit,
                memory_type=memory_type,
            )
        
        return []
    
    async def _get_entity_for_conversation(self, conversation_id: UUID) -> Optional[str]:
        """Láº¥y entity ID liÃªn káº¿t vá»›i má»™t conversation."""
        from app.db.models import Conversation, MemoriEntity
        
        try:
            # Láº¥y ngÆ°á»i táº¡o cuá»™c há»™i thoáº¡i
            result = await self.session.execute(
                select(Conversation.created_by).where(
                    Conversation.id == conversation_id
                )
            )
            user_id = result.scalar_one_or_none()
            
            if user_id:
                # Kiá»ƒm tra náº¿u entity tá»“n táº¡i cho user nÃ y
                entity_result = await self.session.execute(
                    select(MemoriEntity.external_id).where(
                        MemoriEntity.external_id == str(user_id),
                        MemoriEntity.workspace_id == self.config.workspace_id,
                    )
                )
                entity_id = entity_result.scalar_one_or_none()
                return entity_id
            
            return None
        except Exception as e:
            logger.warning(f"Lá»—i láº¥y entity cho conversation: {e}")
            return None
    
    async def search_facts_in_workspace(
        self,
        query: str,
        workspace_id: UUID,
        limit: Optional[int] = None,
        memory_type: Optional[str] = None,
    ) -> List[RecalledFact]:
        """
        TÃ¬m kiáº¿m facts trÃªn táº¥t cáº£ entities trong má»™t workspace.
        
        Args:
            query: CÃ¢u truy váº¥n
            workspace_id: UUID workspace
            limit: Sá»‘ lÆ°á»£ng tá»‘i Ä‘a
            
        Returns:
            Danh sÃ¡ch facts liÃªn quan tá»« táº¥t cáº£ entities
        """
        from app.db.models import MemoriEntity, MemoriEntityFact
        
        limit = self.config.recall_facts_limit if limit is None else max(0, limit)
        if limit == 0:
            return []
        
        try:
            # Táº¡o query embedding
            embeddings = await asyncio.to_thread(embed_texts_sync, query)
            if not embeddings:
                return []
            query_embedding = embeddings[0]
            
            # Láº¥y táº¥t cáº£ facts trong workspace
            facts_query = (
                select(
                    MemoriEntityFact.id,
                    MemoriEntityFact.content,
                    MemoriEntityFact.content_embedding,
                    MemoriEntityFact.importance_score,
                    MemoriEntityFact.is_pinned,
                    MemoriEntityFact.memory_type,
                    MemoriEntityFact.source_type,
                    MemoriEntityFact.content_vi,
                    MemoriEntityFact.content_en,
                    MemoriEntityFact.source_language,
                )
                .join(MemoriEntity, MemoriEntityFact.entity_id == MemoriEntity.id)
                .where(MemoriEntity.workspace_id == workspace_id)
                .order_by(MemoriEntityFact.importance_score.desc())
                .limit(self.config.recall_embeddings_limit)
            )
            if memory_type:
                facts_query = facts_query.where(MemoriEntityFact.memory_type == memory_type)

            result = await self.session.execute(facts_query)
            rows = result.fetchall()
            
            if not rows:
                return []
            
            facts_data = [
                {
                    "id": row.id,
                    "content": row.content,
                    "content_embedding": row.content_embedding,
                    "importance_score": row.importance_score if row.importance_score is not None else 1.0,
                    "is_pinned": row.is_pinned,
                    "memory_type": row.memory_type or "memory",
                    "source_type": row.source_type or "manual",
                    "content_vi": row.content_vi,
                    "content_en": row.content_en,
                    "source_language": row.source_language,
                }
                for row in rows
            ]
            
            # Search
            results = search_entity_facts(
                facts_data=facts_data,
                query_embedding=query_embedding,
                limit=limit,
                query_text=query,
            )
            metadata_by_id = {item["id"]: item for item in facts_data}
            for item in results:
                metadata = metadata_by_id.get(item["id"], {})
                item["content_vi"] = metadata.get("content_vi")
                item["content_en"] = metadata.get("content_en")
                item["source_language"] = metadata.get("source_language")
            
            # Filter vÃ  convert
            filtered = [
                r for r in results
                if r.get("similarity", 0) >= self.config.recall_relevance_threshold
            ]
            recalled = [
                RecalledFact(
                    id=r["id"],
                    content=r["content"],
                    similarity=r.get("similarity", 0.0),
                    lexical_score=r.get("lexical_score", 0.0),
                    rank_score=r.get("rank_score", 0.0),
                    importance_score=r.get("importance_score", 1.0),
                    is_pinned=r.get("is_pinned", False),
                    memory_type=r.get("memory_type", "memory"),
                    source_type=r.get("source_type", "manual"),
                    content_vi=r.get("content_vi"),
                    content_en=r.get("content_en"),
                    source_language=r.get("source_language"),
                )
                for r in filtered
            ]
            await self._touch_fact_access([r["id"] for r in filtered])
            return recalled
        except Exception as e:
            logger.warning(f"Lá»—i tÃ¬m kiáº¿m facts trong workspace: {e}")
            return []
    
    def format_facts_for_prompt(self, facts: List[RecalledFact]) -> str:
        """
        Äá»‹nh dáº¡ng facts Ä‘Ã£ recall Ä‘á»ƒ tiÃªm vÃ o LLM prompt.
        Sao chÃ©p tá»« Memori: Táº¡o khá»‘i context cho prompt.
        
        Args:
            facts: Danh sÃ¡ch facts Ä‘Ã£ recall
            
        Returns:
            Chuá»—i Ä‘á»‹nh dáº¡ng Ä‘á»ƒ tiÃªm vÃ o prompt
        """
        if not facts:
            return ""
        
        fact_lines = [f"- {fact.content}" for fact in facts]
        
        return (
            "\n\n<memori_context>\n"
            "Relevant context about the user/topic:\n"
            + "\n".join(fact_lines)
            + "\n</memori_context>"
        )
