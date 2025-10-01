from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.models.schemas import (
    QueryRequest, QueryResponse, HealthResponse,
    FAQCreate, FAQUpdate, FAQResponse, FAQListResponse,
    FAQBulkImport, FAQBulkImportResponse, StatsResponse, CategoryStats
)
from app.services.faq_matcher import get_faq_matcher, FAQMatcher
from app.services.store import get_vector_store, VectorStoreService
from app.config import get_settings
import logging
import tomli
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

settings = get_settings()

# Read metadata from pyproject.toml
def get_project_metadata():
    """Read project metadata from pyproject.toml."""
    pyproject_path = Path(__file__).parent.parent / "pyproject.toml"
    
    try:
        with open(pyproject_path, "rb") as f:
            pyproject_data = tomli.load(f)
        
        poetry_section = pyproject_data.get("tool", {}).get("poetry", {})
        
        return {
            "title": poetry_section.get("name").replace("-", " ").title(),
            "description": poetry_section.get("description", "AI-powered FAQ matching system"),
            "version": poetry_section.get("version"),
        }
    except Exception as e:
        logger.warning(f"Could not read pyproject.toml: {e}. Using defaults.")
        return {
            "title": "FAQ Assistant API",
            "description": "AI-powered FAQ matching system",
            "version": "0.1.0",
        }

metadata = get_project_metadata()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize FAQ matcher
    logger.info("Starting up FAQ Assistant API...")
    matcher = await get_faq_matcher()
    logger.info("FAQ Assistant API ready!")
    
    yield  # Application runs here
    
    # Shutdown
    logger.info("Shutting down FAQ Assistant API...")


# Create FastAPI app
app = FastAPI(
    title=metadata["title"],
    description=metadata["description"],
    version=metadata["version"],
    lifespan=lifespan
)

# Add CORS middleware (allows Streamlit frontend to call this API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information."""
    return {
        "name": metadata["title"],
        "version": metadata["version"],
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint."""
    db_connected = True
    try:
        vector_store = await get_vector_store()
        await vector_store.get_all_faqs()
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_connected = False
        
    return HealthResponse(
        status="healthy" if db_connected else "unhealthy",
        version=metadata["version"],
        database_connected=db_connected,
        openai_configured=bool(settings.OPENAI_API_KEY),
    )

@app.post("/ask", response_model=QueryResponse, tags=["FAQ"])
async def ask_question(
    request: QueryRequest,
    matcher: FAQMatcher = Depends(get_faq_matcher)
):
    """
    Answer a user's question using the FAQ database.
    
    This is the main endpoint that:
    1. Takes a user question
    2. Finds matching FAQs using semantic search
    3. Returns an answer with confidence level
    
    Args:
        request: QueryRequest with user's question
        
    Returns:
        QueryResponse with answer and metadata
        
    Example:
        POST /ask
        {
            "question": "How do I reset my password?"
        }
        
        Response:
        {
            "answer": "Click 'Forgot Password' on the login page...",
            "confidence": "high",
            "matches": [...],
            "strategy": "faq_match",
            "metadata": {...}
        }
    """
    try:
        logger.info(f"Received question: {request.question}")
        
        # Get answer from FAQ matcher
        response = await matcher.answer_question(request.question)
        
        logger.info(
            f"Answered with {response.confidence} confidence "
            f"using {response.strategy} strategy"
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Error processing question: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing your question. Please try again."
        )


@app.get("/faqs", tags=["FAQ"])
async def list_faqs(matcher: FAQMatcher = Depends(get_faq_matcher)):
    """
    List all available FAQs (for debugging/admin).
    
    Returns:
        List of all FAQs in the database
    """
    return {
        "total": len(matcher.faq_data),
        "faqs": matcher.faq_data
    }

@app.get("/admin/faqs", response_model=FAQListResponse, tags=["Admin"])
async def list_all_faqs(
    active_only: bool = False,
    category: Optional[str] = None,
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    List all FAQs with optional filtering.
    
    Args:
        category: Filter by category
        active_only: Only return active FAQs
    """
    try:
        faqs = await vector_store.get_all_faqs(active_only=active_only)
        
        # Filter by category if specified
        if category:
            faqs = [faq for faq in faqs if faq["category"] == category]
        
        # Get unique categories
        categories = list(set(faq["category"] for faq in faqs))
        categories.sort()
        
        # Convert to response format
        faq_responses = [
            FAQResponse(
                id=faq["id"],
                question=faq["question"],
                answer=faq["answer"],
                category=faq["category"],
                is_active=faq["is_active"]
            )
            for faq in faqs
        ]
        
        return FAQListResponse(
            total=len(faq_responses),
            faqs=faq_responses,
            categories=categories
        )
        
    except Exception as e:
        logger.error(f"Error listing FAQs: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/faqs", response_model=FAQResponse, tags=["Admin"])
async def create_faq(
    faq: FAQCreate,
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    Create a new FAQ.
    """
    try:
        doc_id = await vector_store.add_faq(
            question=faq.question,
            answer=faq.answer,
            category=faq.category,
            metadata={"is_active": faq.is_active}
        )
        
        return FAQResponse(
            id=doc_id,
            question=faq.question,
            answer=faq.answer,
            category=faq.category,
            is_active=faq.is_active
        )
        
    except Exception as e:
        logger.error(f"Error creating FAQ: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/admin/faqs/{faq_id}", response_model=FAQResponse, tags=["Admin"])
async def update_faq(
    faq_id: str,
    faq: FAQUpdate,
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    Update an existing FAQ.
    """
    try:
        new_id = await vector_store.update_faq(
            doc_id=faq_id,
            question=faq.question,
            answer=faq.answer,
            category=faq.category,
            is_active=faq.is_active
        )
        
        # Get updated FAQ
        faqs = await vector_store.get_all_faqs(active_only=False)
        updated_faq = next((f for f in faqs if f["id"] == new_id), None)
        
        if not updated_faq:
            raise HTTPException(status_code=404, detail="FAQ not found after update")
        
        return FAQResponse(
            id=updated_faq["id"],
            question=updated_faq["question"],
            answer=updated_faq["answer"],
            category=updated_faq["category"],
            is_active=updated_faq["is_active"]
        )
    except ValueError as e:
        
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating FAQ: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/admin/faqs/{faq_id}", tags=["Admin"])
async def delete_faq(
    faq_id: str,
    soft_delete: bool = True,
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    Delete an FAQ.
    
    Args:
        faq_id: FAQ ID to delete
        soft_delete: If true, mark as inactive instead of deleting
    """
    try:
        if soft_delete:
            await vector_store.soft_delete_faq(faq_id)
            return {"message": "FAQ marked as inactive", "id": faq_id}
        else:
            await vector_store.delete_faq(faq_id)
            return {"message": "FAQ deleted permanently", "id": faq_id}
        
    except Exception as e:
        logger.error(f"Error deleting FAQ: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/admin/faqs/bulk-import", response_model=FAQBulkImportResponse, tags=["Admin"])
async def bulk_import_faqs(
    import_data: FAQBulkImport,
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    Bulk import FAQs from a list.
    """
    try:
        imported = 0
        skipped = 0
        errors = []
        
        # If replace_existing, delete all FAQs first
        if import_data.replace_existing:
            existing_faqs = await vector_store.get_all_faqs(active_only=False)
            for faq in existing_faqs:
                await vector_store.delete_faq(faq["id"])
            logger.info(f"Deleted {len(existing_faqs)} existing FAQs")
        
        # Import new FAQs
        faqs_to_import = [
            {
                "question": faq.question,
                "answer": faq.answer,
                "category": faq.category,
                "is_active": faq.is_active
            }
            for faq in import_data.faqs
        ]
        
        try:
            ids = await vector_store.add_faqs_batch(faqs_to_import)
            imported = len(ids)
        except Exception as e:
            errors.append(f"Batch import failed: {str(e)}")
            logger.error(f"Bulk import error: {e}", exc_info=True)
        
        return FAQBulkImportResponse(
            imported=imported,
            skipped=skipped,
            errors=errors
        )
        
    except Exception as e:
        logger.error(f"Error in bulk import: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/admin/stats", response_model=StatsResponse, tags=["Admin"])
async def get_stats(
    vector_store: VectorStoreService = Depends(get_vector_store)
):
    """
    Get statistics about FAQs.
    """
    try:
        all_faqs = await vector_store.get_all_faqs(active_only=False)
        
        total_faqs = len(all_faqs)
        active_faqs = sum(1 for faq in all_faqs if faq["is_active"])
        inactive_faqs = total_faqs - active_faqs
        
        # Category stats
        category_counts = {}
        for faq in all_faqs:
            cat = faq["category"]
            if cat not in category_counts:
                category_counts[cat] = {"total": 0, "active": 0}
            category_counts[cat]["total"] += 1
            if faq["is_active"]:
                category_counts[cat]["active"] += 1
        
        category_stats = [
            CategoryStats(
                category=cat,
                count=counts["total"],
                active_count=counts["active"]
            )
            for cat, counts in category_counts.items()
        ]
        
        return StatsResponse(
            total_faqs=total_faqs,
            active_faqs=active_faqs,
            inactive_faqs=inactive_faqs,
            categories=category_stats
        )
        
    except Exception as e:
        logger.error(f"Error getting stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# For development: run with `uvicorn app.main:app --reload`
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True
    )