"""Tests for data cleaner."""

from app.services.data_cleaner import FAQCleaner


def test_normalize_text():
    """Test unicode normalization."""
    cleaner = FAQCleaner()
    
    # Test special characters
    assert cleaner.normalize_text("café") == "cafe"
    assert cleaner.normalize_text("naïve") == "naive"
    assert cleaner.normalize_text("Zürich") == "Zurich"
    
    # Test empty string
    assert cleaner.normalize_text("") == ""
    assert cleaner.normalize_text(None) == ""


def test_remove_empty():
    """Test empty entry removal."""
    cleaner = FAQCleaner()
    
    faq = [
        {"question": "Valid question?", "answer": "Valid answer"},
        {"question": "", "answer": "No question"},
        {"question": "Hi", "answer": "Too short"},  # Less than 5 chars
        {"question": "Another valid?", "answer": "Another answer"}
    ]
    
    result = cleaner._remove_empty(faq)
    
    assert len(result) == 2
    assert result[0]["question"] == "Valid question?"
    assert result[1]["question"] == "Another valid?"


def test_remove_garbage():
    """Test garbage entry removal."""
    cleaner = FAQCleaner()
    
    faq = [
        {"question": "Valid question?", "answer": "Valid answer"},
        {"question": "asdfghjkl", "answer": "Garbage"},
        {"question": "What's the best pizza topping?", "answer": "Off-topic"},
        {"question": "Another valid?", "answer": "Another answer"}
    ]
    
    result = cleaner._remove_garbage(faq)
    
    assert len(result) == 2
    assert all("pizza" not in q["question"].lower() for q in result)