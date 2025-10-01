from pydantic import BaseModel, Field
from typing import Optional, Literal


class QueryRequest(BaseModel):
    """
    User's question to the FAQ system.
    
    Example:
        {
            "question": "How do I reset my password?",
            "user_id": "user_123"  # optional, for analytics
        }
    """
    question: str = Field(
        ...,  # Required field (... means no default)
        min_length=1,
        max_length=500,
        description="User's question",
        examples=["How do I reset my password?"]
    )
    user_id: Optional[str] = Field(
        None,
        description="Optional user identifier for analytics"
    )


class FAQMatch(BaseModel):
    """
    A s ingle FAQ match result.
    """
    faq_id: str
    question: str
    answer: str
    category: str
    similarity_score: float = Field(
        ...,
        ge=0.0,  # Greater than or equal to 0
        le=1.0,  # Less than or equal to 1
        description="Cosine similarity score (0-1)"
    )
    confidence: Literal["high", "medium", "low"]


class QueryResponse(BaseModel):
    """
    Response from the FAQ system.
    
    Example:
        {
            "answer": "Click 'Forgot Password' on the login page...",
            "confidence": "high",
            "matches": [...],
            "strategy": "faq_match"
        }
    """
    answer: str = Field(..., description="The answer to provide to the user")
    
    confidence: Literal["high", "medium", "low"] = Field(
        ...,
        description="Confidence level of the answer"
    )
    
    matches: list[FAQMatch] = Field(
        default_factory=list,
        description="Top FAQ matches found"
    )
    
    strategy: Literal["faq_match", "llm_fallback", "no_match"] = Field(
        ...,
        description="Strategy used to generate the answer"
    )
    
    metadata: dict = Field(
        default_factory=dict,
        description="Additional metadata (processing time, etc.)"
    )


class HealthResponse(BaseModel):
    """Health check response."""
    status: Literal["healthy", "unhealthy"]
    version: str = "0.1.0"
    openai_configured: bool

class FAQCreate(BaseModel):
    """Schema for creating a new FAQ."""
    question: str = Field(
        ...,
        min_length=3,
        max_length=1000,
        description="The FAQ question"
    )
    answer: str = Field(
        ...,
        min_length=3,
        max_length=5000,
        description="The FAQ answer"
    )
    category: str = Field(
        default="general",
        max_length=50,
        description="Category for organization"
    )
    is_active: bool = Field(
        default=True,
        description="Whether this FAQ is active"
    )


class FAQUpdate(BaseModel):
    """Schema for updating an existing FAQ."""
    question: Optional[str] = Field(
        None,
        min_length=3,
        max_length=1000,
        description="Updated question"
    )
    answer: Optional[str] = Field(
        None,
        min_length=3,
        max_length=5000,
        description="Updated answer"
    )
    category: Optional[str] = Field(
        None,
        max_length=50,
        description="Updated category"
    )
    is_active: Optional[bool] = Field(
        None,
        description="Updated active status"
    )


class FAQResponse(BaseModel):
    """Schema for FAQ response."""
    id: str
    question: str
    answer: str
    category: str
    is_active: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class FAQListResponse(BaseModel):
    """Schema for list of FAQs."""
    total: int
    faqs: list[FAQResponse]
    categories: list[str]


class FAQBulkImport(BaseModel):
    """Schema for bulk importing FAQs."""
    faqs: list[FAQCreate]
    replace_existing: bool = Field(
        default=False,
        description="If true, delete all existing FAQs before import"
    )


class FAQBulkImportResponse(BaseModel):
    """Response for bulk import."""
    imported: int
    skipped: int
    errors: list[str] = Field(default_factory=list)


class CategoryStats(BaseModel):
    """Statistics for a category."""
    category: str
    count: int
    active_count: int


class StatsResponse(BaseModel):
    """Overall statistics."""
    total_faqs: int
    active_faqs: int
    inactive_faqs: int
    categories: list[CategoryStats]
