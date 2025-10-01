"""Tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

# Create test client
client = TestClient(app)


def test_root():
    """Test root endpoint."""
    response = client.get("/")
    
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data


def test_health():
    """Test health check."""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert isinstance(data["openai_configured"], bool)


def test_ask_valid_question():
    """Test asking a valid question."""
    response = client.post(
        "/ask",
        json={"question": "How do I reset my password?"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "confidence" in data
    assert data["confidence"] in ["high", "medium", "low"]
    assert "strategy" in data
    assert "matches" in data


def test_ask_empty_question():
    """Test asking an empty question."""
    response = client.post(
        "/ask",
        json={"question": ""}
    )
    
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data
    # Validation error details
    assert any("question" in str(error).lower() for error in data["detail"])

def test_ask_whitespace_only():
    """Test asking a question with only whitespace."""
    response = client.post(
        "/ask",
        json={"question": "   "}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["confidence"] == "low"
    assert data["strategy"] == "no_match"


def test_ask_very_short_question():
    """Test asking a very short question (< 3 chars)."""
    response = client.post(
        "/ask",
        json={"question": "hi"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["confidence"] == "low"
    assert data["strategy"] == "no_match"


def test_ask_short_question():
    """Test asking a very short question."""
    response = client.post(
        "/ask",
        json={"question": "hi"}
    )
    
    assert response.status_code == 200
    data = response.json()
    # Short questions should still be processed but likely low confidence
    assert data["confidence"] in ["low", "medium", "high"]


def test_ask_nonsense_question():
    """Test asking a nonsense question."""
    response = client.post(
        "/ask",
        json={"question": "asdfghjkl zxcvbnm"}
    )
    
    assert response.status_code == 200
    data = response.json()
    # Nonsense should trigger LLM fallback
    assert data["strategy"] in ["llm_fallback", "no_match"]


def test_list_faqs():
    """Test listing all FAQs."""
    response = client.get("/faqs")
    
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "faqs" in data
    assert data["total"] > 0
    assert isinstance(data["faqs"], list)