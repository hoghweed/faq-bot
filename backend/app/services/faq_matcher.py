"""
FAQ Matcher Service - Now using PostgreSQL vector store.
"""

from typing import List, Tuple, Optional
from app.services.data_cleaner import FAQCleaner
from app.services.llm_service import get_llm_service
from app.models.schemas import FAQMatch, QueryResponse
from app.config import get_settings
from data.faq_database import FAQ_RAW
import logging
import time

logger = logging.getLogger(__name__)
settings = get_settings()


class FAQMatcher:
    """FAQ matching service using PostgreSQL vector store."""
    
    def __init__(self):
        """Initialize the FAQ matcher."""
        self.vector_store = None  # Will be set in initialize()
        self.llm_service = get_llm_service()
        self.is_initialized = False
        
        logger.info("FAQ Matcher initialized")
    
    async def initialize(self):
        """Initialize the FAQ database."""
        if self.is_initialized:
            logger.info("FAQ Matcher already initialized")
            return
        
        logger.info("Initializing FAQ Matcher...")
        start_time = time.time()
        
        # Import here to avoid circular dependency
        from app.services.store import get_vector_store
        
        # Get vector store (this will initialize it)
        self.vector_store = await get_vector_store()
        
        # Check if we have FAQs in database
        existing_faqs = await self.vector_store.get_all_faqs()
        
        if not existing_faqs:
            logger.info("No FAQs found in database, loading from file...")
            
            cleaner = FAQCleaner()
            cleaned_faqs, cleaning_report = cleaner.clean(FAQ_RAW)
            
            logger.info(f"FAQ cleaning report: {cleaning_report}")
            
            await self.vector_store.add_faqs_batch(cleaned_faqs)
            
            logger.info(f"Loaded {len(cleaned_faqs)} FAQs into database")
        else:
            logger.info(f"Found {len(existing_faqs)} existing FAQs in database")
        
        elapsed = time.time() - start_time
        logger.info(f"FAQ Matcher initialized in {elapsed:.2f}s")
        
        self.is_initialized = True
    
    async def find_best_matches(
        self,
        user_question: str,
        top_k: int = 3,
        category: Optional[str] = None
    ) -> List[Tuple[dict, float]]:
        """Find the best matching FAQs using vector similarity."""
        if not self.is_initialized:
            await self.initialize()
        
        # Build filter
        filter_dict = {"is_active": True}
        if category:
            filter_dict["category"] = category
        
        # Search vector store
        results = await self.vector_store.search_similar(
            query=user_question,
            k=top_k,
            filter_dict=filter_dict
        )
        
        # Convert to our format
        matches = []
        for doc, score in results:
            # Convert distance to similarity
            similarity = 1 - score if score < 1 else score
            
            faq_dict = {
                "id": doc.metadata.get("faq_id", ""),
                "question": doc.metadata.get("question", doc.page_content),
                "answer": doc.metadata.get("answer", ""),
                "category": doc.metadata.get("category", "general"),
            }
            
            matches.append((faq_dict, similarity))
        
        return matches
    
    def determine_confidence(self, similarity_score: float) -> str:
        """Determine confidence level based on similarity score."""
        if similarity_score >= settings.SIMILARITY_THRESHOLD_HIGH:
            return "high"
        elif similarity_score >= settings.SIMILARITY_THRESHOLD_MEDIUM:
            return "medium"
        else:
            return "low"
    
    async def answer_question(self, user_question: str, category: Optional[str] = None) -> QueryResponse:
        """Main entry point: Answer a user's question."""
        start_time = time.time()
        
        # Handle edge cases
        if not user_question:
            return QueryResponse(
                answer="Please provide a valid question.",
                confidence="low",
                matches=[],
                strategy="no_match",
                metadata={"processing_time_ms": 0}
            )
        
        user_question = user_question.strip()
        
        if len(user_question) < 3:
            return QueryResponse(
                answer="Please provide a valid question with at least 3 characters.",
                confidence="low",
                matches=[],
                strategy="no_match",
                metadata={"processing_time_ms": int((time.time() - start_time) * 1000)}
            )
        
        # Find best matches
        matches = await self.find_best_matches(user_question, top_k=3, category=category)
        
        if not matches:
            return QueryResponse(
                answer="I couldn't find any relevant information. Please contact support@example.com.",
                confidence="low",
                matches=[],
                strategy="no_match",
                metadata={"processing_time_ms": int((time.time() - start_time) * 1000)}
            )
        
        # Get the best match
        best_faq, best_score = matches[0]
        confidence = self.determine_confidence(best_score)
        
        # Convert matches to FAQMatch objects
        faq_matches = [
            FAQMatch(
                faq_id=faq["id"],
                question=faq["question"],
                answer=faq["answer"],
                category=faq["category"],
                similarity_score=score,
                confidence=self.determine_confidence(score)
            )
            for faq, score in matches
        ]
        
        # Decision logic based on confidence
        if confidence == "high":
            answer = best_faq["answer"]
            strategy = "faq_match"
            
        elif confidence == "medium":
            answer = (
                f"{best_faq['answer']}\n\n"
                f"💡 Note: This answer is based on a similar question. "
                f"If this doesn't fully address your question, please contact support@example.com."
            )
            strategy = "faq_match"
            
        else:
            logger.info(f"Low confidence match ({best_score:.2f}), using LLM fallback")
            
            context = "\n".join([
                f"- {faq['question']}: {faq['answer'][:100]}..."
                for faq, _ in matches[:2]
            ])
            
            answer = await self.llm_service.generate_fallback_response(
                user_question,
                context=context
            )
            strategy = "llm_fallback"
        
        processing_time = int((time.time() - start_time) * 1000)
        
        return QueryResponse(
            answer=answer,
            confidence=confidence,
            matches=faq_matches,
            strategy=strategy,
            metadata={
                "processing_time_ms": processing_time,
                "best_similarity_score": best_score,
            }
        )


# Singleton instance
_faq_matcher: Optional[FAQMatcher] = None


async def get_faq_matcher() -> FAQMatcher:
    """Get or create FAQ matcher instance."""
    global _faq_matcher
    if _faq_matcher is None:
        _faq_matcher = FAQMatcher()
        await _faq_matcher.initialize()
    return _faq_matcher