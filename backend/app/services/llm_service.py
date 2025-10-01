"""
LLM service using LangChain for OpenAI interactions.

This handles:
- Embedding generation (converting text to vectors)
- LLM fallback responses (when FAQ doesn't match)
- Token counting and cost estimation
"""

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from app.config import get_settings
import numpy as np
from typing import List
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMService:
    
    def __init__(self):
        """Initialize OpenAI clients via LangChain."""
        
        # Embeddings client - converts text to vectors
        self.embeddings = OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL,
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        # Chat client - for generating responses
        self.chat_model = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.3,  # Lower = more deterministic
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        logger.info(f"LLM Service initialized with model: {settings.OPENAI_MODEL}")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Convert text to embedding vector.
        
        Args:
            text: The text to embed
            
        Returns:
            List of floats representing the embedding
            
        Example:
            embedding = await llm_service.generate_embedding("How do I reset my password?")
            # Returns: [0.123, -0.456, 0.789, ...]
        """
        try:
            # LangChain's embed_query is synchronous, but we can make it async-friendly
            embedding = await self.embeddings.aembed_query(text)
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts at once (more efficient).
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embeddings
        """
        try:
            embeddings = await self.embeddings.aembed_documents(texts)
            return embeddings
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise
    
    def calculate_similarity(
        self, 
        embedding1: List[float], 
        embedding2: List[float]
    ) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Cosine similarity ranges from -1 to 1:
        - 1 = identical
        - 0 = orthogonal (unrelated)
        - -1 = opposite
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Similarity score (0-1, we normalize to positive range)
        """
        # Convert to numpy arrays for efficient computation
        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)
        
        # Cosine similarity formula: (A · B) / (||A|| * ||B||)
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        similarity = dot_product / (norm1 * norm2)
        
        # Normalize to 0-1 range (cosine similarity is already -1 to 1)
        # For text embeddings, it's typically 0-1 anyway
        return float(max(0.0, min(1.0, similarity)))
    
    async def generate_fallback_response(
        self, 
        user_question: str,
        context: str = ""
    ) -> str:
        """
        Generate a helpful response when FAQ doesn't have a good match.
        
        This uses the LLM to provide a polite, helpful response that:
        - Acknowledges the question
        - Suggests contacting support
        - Optionally uses context from low-confidence FAQ matches
        
        Args:
            user_question: The user's original question
            context: Optional context from FAQ matches
            
        Returns:
            Generated response string
        """
        
        # Define the prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful customer support assistant.
            
The user asked a question that doesn't match our FAQ database well.

Your task:
1. Acknowledge their question politely
2. Apologize that you don't have a specific answer in the FAQ
3. Suggest they contact support at support@example.com
4. If context is provided, mention it might be related

Keep the response concise (2-3 sentences) and professional.
Do NOT make up information or provide answers you're not certain about."""),
            ("user", "Question: {question}\n\nPossible related context: {context}")
        ])
        
        # Create the chain
        chain = prompt | self.chat_model
        
        try:
            # Invoke the chain
            response = await chain.ainvoke({
                "question": user_question,
                "context": context or "None available"
            })
            
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating fallback response: {e}")
            # Fallback to a static message if LLM fails
            return (
                "I apologize, but I couldn't find a specific answer to your question in our FAQ. "
                "Please contact our support team at support@example.com for personalized assistance."
            )


# Singleton instance
_llm_service: LLMService = None

def get_llm_service() -> LLMService:
    """
    Get or create LLM service instance (Singleton pattern).
    
    Usage:
        llm = get_llm_service()
        embedding = await llm.generate_embedding("some text")
    """
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service