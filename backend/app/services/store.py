"""
Vector store service using LangChain's PostgreSQL integration.
"""

from langchain_postgres import PGVector
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from app.config import get_settings
from typing import List, Dict, Tuple, Optional
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorStoreService:
    """Service for managing FAQ embeddings in PostgreSQL with pgvector."""
    
    def __init__(self):
        """Initialize the vector store."""
        self.embeddings = OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL,
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        self.collection_name = "faq_embeddings"
        
        # Initialize PGVector store with async connection
        # Use the connection string directly (not connection= parameter)
        self.vector_store = PGVector(
            embeddings=self.embeddings,
            collection_name=self.collection_name,
            connection=settings.async_database_url,
            use_jsonb=True,
            async_mode=True,  # Enable async mode
        )
        
        logger.info(f"Vector store initialized with collection: {self.collection_name}")
    
    async def initialize(self):
        """
        Initialize the vector store (create tables, extensions, etc.).
        
        Call this once at startup.
        """
        try:
            # This will create the necessary tables and extensions
            await self.vector_store.acreate_tables_if_not_exists()
            logger.info("Vector store tables initialized")
        except Exception as e:
            logger.error(f"Error initializing vector store: {e}")
            raise
    
    async def add_faq(
        self,
        question: str,
        answer: str,
        category: str = "general",
        metadata: Optional[Dict] = None
    ) -> str:
        """Add a single FAQ to the vector store."""
        meta = {
            "question": question,
            "answer": answer,
            "category": category,
            "is_active": True,
            **(metadata or {})
        }
        
        doc = Document(
            page_content=question,
            metadata=meta
        )
        
        ids = await self.vector_store.aadd_documents([doc])
        
        logger.info(f"Added FAQ: {question[:50]}... (ID: {ids[0]})")
        return ids[0]
    
    async def add_faqs_batch(self, faqs: List[Dict]) -> List[str]:
        """Add multiple FAQs in batch."""
        documents = []
        
        for faq in faqs:
            doc = Document(
                page_content=faq["question"],
                metadata={
                    "question": faq["question"],
                    "answer": faq["answer"],
                    "category": faq.get("category", "general"),
                    "is_active": True,
                    "faq_id": faq.get("id", ""),
                }
            )
            documents.append(doc)
        
        ids = await self.vector_store.aadd_documents(documents)
        
        logger.info(f"Added {len(ids)} FAQs to vector store")
        return ids
    
    async def search_similar(
        self,
        query: str,
        k: int = 3,
        filter_dict: Optional[Dict] = None
    ) -> List[Tuple[Document, float]]:
        """Search for similar FAQs using vector similarity."""
        results = await self.vector_store.asimilarity_search_with_score(
            query=query,
            k=k,
        )
        filter=filter_dict
        
        logger.info(f"Found {len(results)} similar FAQs for query: {query[:50]}...")
        return results
    
    async def get_all_faqs(self, active_only: bool = True) -> List[Dict]:
        """Get all FAQs from the database."""
        from sqlalchemy import create_engine, text
        
        engine = create_engine(settings.database_url)
        
        try:
            with engine.connect() as conn:
                query_str = """
                    SELECT 
                        lpe.id::text as id,
                        lpe.document as question,
                        lpe.cmetadata->>'answer' as answer,
                        lpe.cmetadata->>'category' as category,
                        lpe.cmetadata->>'faq_id' as faq_id,
                        COALESCE((lpe.cmetadata->>'is_active')::boolean, true) as is_active
                    FROM langchain_pg_embedding lpe
                    JOIN langchain_pg_collection lpc ON lpe.collection_id = lpc.uuid
                    WHERE lpc.name = :collection_name
                """
                
                if active_only:
                    query_str += " AND COALESCE((lpe.cmetadata->>'is_active')::boolean, true) = true"
                
                query = text(query_str)
                result = conn.execute(query, {"collection_name": self.collection_name})
                
                faqs = []
                for row in result:
                    faqs.append({
                        "id": row.id,
                        "question": row.question or "",
                        "answer": row.answer or "",
                        "category": row.category or "general",
                        "faq_id": row.faq_id or "",
                        "is_active": row.is_active if row.is_active is not None else True,
                    })
                
                return faqs
        except Exception as e:
            logger.error(f"Error getting FAQs: {e}")
            return []
    
    async def update_faq(
        self,
        doc_id: str,
        question: Optional[str] = None,
        answer: Optional[str] = None,
        category: Optional[str] = None,
        is_active: Optional[bool] = None
    ):
        """Update an existing FAQ."""
        from sqlalchemy import create_engine, text
        
        engine = create_engine(settings.database_url)
        
        with engine.connect() as conn:
            query = text("""
                SELECT 
                    lpe.document,
                    lpe.cmetadata
                FROM langchain_pg_embedding lpe
                WHERE lpe.id::text = :doc_id
            """)
            
            result = conn.execute(query, {"doc_id": doc_id}).fetchone()
            
            if not result:
                raise ValueError(f"FAQ with ID {doc_id} not found")
            
            current_question = result.document
            current_meta = result.cmetadata or {}
            
            new_question = question or current_question
            new_answer = answer or current_meta.get("answer", "")
            new_category = category or current_meta.get("category", "general")
            new_is_active = is_active if is_active is not None else current_meta.get("is_active", True)
        
        await self.vector_store.adelete([doc_id])
        
        new_id = await self.add_faq(
            question=new_question,
            answer=new_answer,
            category=new_category,
            metadata={"is_active": new_is_active}
        )
        
        logger.info(f"Updated FAQ {doc_id} -> {new_id}")
        return new_id
    
    async def delete_faq(self, doc_id: str):
        """Delete an FAQ from the vector store."""
        await self.vector_store.adelete([doc_id])
        logger.info(f"Deleted FAQ: {doc_id}")
    
    async def soft_delete_faq(self, doc_id: str):
        """Soft delete (mark as inactive)."""
        await self.update_faq(doc_id, is_active=False)
        logger.info(f"Soft deleted FAQ: {doc_id}")


# Singleton
_vector_store: Optional[VectorStoreService] = None


async def get_vector_store() -> VectorStoreService:
    """Get or create vector store instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStoreService()
        await _vector_store.initialize()  # Initialize tables
    return _vector_store