"""Extract conversation facts into the manual-review queue.

This compatibility service never activates long-term memory directly. Approved
candidates are persisted and graph-enriched by the Memori API workflow.
"""

import asyncio
import logging
import re
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class AutoCognifyService:
    """
    Extract reviewable knowledge candidates from conversations.

    Pipeline:
    1. Extract durable facts from a message.
    2. Resolve the owning workspace.
    3. Stage de-duplicated candidates for explicit user approval.
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self._ai_provider = None
    
    async def _get_ai_provider(self):
        """Lazy load AI provider for LLM extraction."""
        if self._ai_provider is None:
            try:
                from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
                self._ai_provider = get_ai_provider_manager()
            except ImportError as e:
                logger.warning(f"AIProviderManager not available: {e}")
        return self._ai_provider
    
    async def cognify_message(
        self,
        message: str,
        role: str,
        conversation_id: UUID,
        user_id: UUID,
        workspace_id: Optional[UUID] = None,
    ) -> Dict[str, Any]:
        """
        Process một message để extract knowledge.
        Được gọi async (non-blocking) sau mỗi message.
        
        Args:
            message: Nội dung tin nhắn
            role: "user" hoặc "assistant"
            conversation_id: ID cuộc hội thoại
            user_id: ID người dùng
            workspace_id: ID workspace (optional)
            
        Returns:
            Dict với số lượng facts và triples đã extract
        """
        if not message or len(message.strip()) < 10:
            return {"facts": 0, "triples": 0, "skipped": True}
        
        logger.info(f"🧠 Auto-cognify: Processing {role} message ({len(message)} chars)")
        
        result = {"facts": 0, "pending": 0, "triples": 0, "errors": []}
        
        try:
            # 1. Extract facts từ message
            facts = await self._extract_facts(message, role, str(user_id))
            result["facts"] = len(facts)
            
            if not facts:
                logger.debug("No facts extracted from message")
                return result
            
            if workspace_id is None:
                from sqlalchemy import select
                from app.db.models import Conversation

                workspace_id = await self.session.scalar(
                    select(Conversation.workspace_id).where(
                        Conversation.id == conversation_id,
                    )
                )
            if workspace_id is None:
                result["errors"].append("Conversation workspace not found")
                return result

            from app.services.memori.pending_fact_service import PendingFactService

            candidate_ids = await PendingFactService(self.session).create_candidates(
                entity_id=str(user_id),
                workspace_id=workspace_id,
                conversation_id=conversation_id,
                facts=facts,
            )
            result["pending"] = len(candidate_ids)
            logger.info(
                "Auto-cognify staged %s conversation facts for user review",
                len(candidate_ids),
            )
                
        except Exception as e:
            logger.warning(f"Auto-cognify error: {e}")
            result["errors"].append(str(e))
        
        return result
    
    async def _extract_facts(self, message: str, role: str, user_id: str) -> List[str]:
        """
        Trích xuất facts quan trọng từ message.
        Sử dụng LLM hoặc rule-based extraction.
        
        Args:
            message: Nội dung tin nhắn
            role: "user" hoặc "assistant"
            
        Returns:
            List các facts đã trích xuất
        """
        # Thử LLM extraction trước
        llm_facts = await self._extract_facts_with_llm(message, role, user_id)
        if llm_facts:
            return llm_facts
        
        # Fallback: Rule-based extraction
        return self._extract_facts_rule_based(message, role)
    
    async def _extract_facts_with_llm(self, message: str, role: str, user_id: str) -> List[str]:
        """Sử dụng LLM để extract facts."""
        try:
            ai = await self._get_ai_provider()
            if not ai:
                return []
            
            prompt = f"""Analyze this {role} message and extract important facts that should be remembered.
Focus on:
- Personal information (name, age, job, location, preferences)
- Important statements about themselves or their work
- Specific details that would be useful to remember later

Message: "{message}"

Return ONLY the facts as a JSON array of strings, no explanation.
Example: ["User's name is John", "User works as a developer", "User prefers Python"]

If no important facts found, return: []"""

            response, _provider, _model = await ai.generate_completion([
                {"role": "system", "content": "You extract facts from messages. Return only JSON array."},
                {"role": "user", "content": prompt}
            ], max_tokens=500, temperature=0.1, user_id=user_id)
            
            # Parse JSON response
            import json
            # Clean response - extract JSON array
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]
            
            facts = json.loads(response)
            if isinstance(facts, list):
                return [f for f in facts if isinstance(f, str) and len(f) > 5]
            
        except Exception as e:
            logger.debug(f"LLM fact extraction failed: {e}")
        
        return []
    
    def _extract_facts_rule_based(self, message: str, role: str) -> List[str]:
        """Rule-based fact extraction (fallback)."""
        facts = []
        
        # Pattern matching cho các thông tin quan trọng
        patterns = [
            # Tên
            (r"(?:tên\s+(?:tôi|mình|em)\s+là|i(?:'?m| am)\s+called?)\s+([A-ZÀ-Ỹa-zà-ỹ]+)", "Tên là {}"),
            # Tuổi
            (r"(?:tôi|mình|em|i(?:'?m| am))\s+(\d{1,3})\s*(?:tuổi|years? old)", "Tuổi: {}"),
            # Nghề nghiệp
            (r"(?:tôi|mình|em)\s+(là\s+[a-zà-ỹ\s]+(?:developer|kỹ sư|bác sĩ|giáo viên|sinh viên))", "Nghề nghiệp: {}"),
            # Làm việc tại
            (r"(?:làm việc|work)\s+(?:tại|ở|at)\s+(.+?)(?:\.|,|$)", "Làm việc tại {}"),
            # Sở thích
            (r"(?:tôi|mình|em)\s+(?:thích|yêu thích|love|like)\s+(.+?)(?:\.|,|$)", "Sở thích: {}"),
        ]
        
        for pattern, template in patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            for match in matches:
                fact = template.format(match.strip())
                if fact not in facts:
                    facts.append(fact)
        
        # Nếu là message dài và có dấu chấm, trích xuất câu quan trọng
        if len(message) > 100 and role == "user":
            sentences = re.split(r'[.!?]', message)
            important_keywords = ['tôi', 'tên', 'tuổi', 'làm việc', 'học', 'sống', 'yêu thích']
            
            for sentence in sentences:
                sentence = sentence.strip()
                if len(sentence) > 20 and any(kw in sentence.lower() for kw in important_keywords):
                    if sentence not in facts:
                        facts.append(sentence)
        
        return facts[:5]  # Limit to 5 facts per message
    
    async def _score_facts_importance(self, facts: List[str]) -> List[float]:
        """
        Chấm điểm importance cho mỗi fact.
        
        Args:
            facts: List các facts
            
        Returns:
            List importance scores (0.0 - 10.0)
        """
        scores = []
        
        # Heuristic scoring
        high_importance_keywords = ['tên', 'name', 'tuổi', 'age', 'làm việc', 'work', 'sống', 'live']
        medium_importance_keywords = ['thích', 'like', 'yêu', 'love', 'học', 'study']
        
        for fact in facts:
            fact_lower = fact.lower()
            
            if any(kw in fact_lower for kw in high_importance_keywords):
                scores.append(8.5)
            elif any(kw in fact_lower for kw in medium_importance_keywords):
                scores.append(6.5)
            else:
                scores.append(5.0)
        
        return scores
    
    async def cognify_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
        messages: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Process toàn bộ conversation để extract knowledge.
        Dùng cho batch processing hoặc khi cần rebuild knowledge.
        
        Args:
            conversation_id: ID cuộc hội thoại
            user_id: ID người dùng
            messages: List các message dicts với 'role' và 'content'
            
        Returns:
            Dict với tổng số facts và triples
        """
        total_facts = 0
        total_triples = 0
        
        for msg in messages:
            result = await self.cognify_message(
                message=msg.get("content", ""),
                role=msg.get("role", "user"),
                conversation_id=conversation_id,
                user_id=user_id,
            )
            total_facts += result.get("facts", 0)
            total_triples += result.get("triples", 0)
        
        logger.info(
            f"🧠 Conversation cognify complete: {total_facts} facts, {total_triples} triples"
        )
        
        return {"facts": total_facts, "triples": total_triples}
