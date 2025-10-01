"""
Data cleaning service for FAQ database.
"""

from typing import List, Dict, Tuple
import re
from difflib import SequenceMatcher
import unicodedata
import logging

logger = logging.getLogger(__name__)


class FAQCleaner:
    """Cleans and validates FAQ data."""
    
    def __init__(self):
        self.min_question_length = 5
        self.duplicate_threshold = 0.85
        self.garbage_patterns = [
            r'^[a-z]{5,}$',
            r'^hi+$',
            r'^test',
        ]
    
    @staticmethod
    def normalize_text(text: str) -> str:
        """
        Normalize text to handle unicode characters properly.
        
        Converts special characters to ASCII equivalents:
        - ß → ss
        - é → e
        - ñ → n
        """
        if not text:
            return ""
        
        try:
            # First, ensure it's a string
            text = str(text)
            
            # Normalize unicode (NFKD = compatibility decomposition)
            normalized = unicodedata.normalize('NFKD', text)
            
            # Encode to ASCII, replacing non-ASCII chars
            ascii_text = normalized.encode('ascii', 'ignore').decode('ascii')
            
            return ascii_text.strip()
        except Exception as e:
            logger.error(f"Error normalizing text: {e}")
            # Fallback: remove all non-ASCII
            return ''.join(char for char in text if ord(char) < 128).strip()
    
    def clean(self, raw_faq: List[Dict[str, str]]) -> Tuple[List[Dict[str, str]], Dict[str, any]]:
        """Main cleaning pipeline."""
        
        logger.info(f"Starting FAQ cleaning with {len(raw_faq)} entries")
        
        report = {
            "original_count": len(raw_faq),
            "removed_empty": 0,
            "removed_garbage": 0,
            "removed_duplicates": 0,
            "normalized_unicode": 0,
            "final_count": 0
        }
        
        # STEP 1: Normalize unicode FIRST (most important!)
        logger.info("Step 1: Normalizing unicode characters...")
        faq = []
        for entry in raw_faq:
            normalized_entry = {
                "question": self.normalize_text(entry.get("question", "")),
                "answer": self.normalize_text(entry.get("answer", ""))
            }
            faq.append(normalized_entry)
            
            # Count how many were changed
            if (normalized_entry["question"] != entry.get("question", "") or 
                normalized_entry["answer"] != entry.get("answer", "")):
                report["normalized_unicode"] += 1
        
        logger.info(f"Normalized {report['normalized_unicode']} entries")
        
        # STEP 2: Remove empty questions
        logger.info("Step 2: Removing empty entries...")
        original_count = len(faq)
        faq = self._remove_empty(faq)
        report["removed_empty"] = original_count - len(faq)
        logger.info(f"Removed {report['removed_empty']} empty entries")
        
        # STEP 3: Remove garbage entries
        logger.info("Step 3: Removing garbage entries...")
        original_count = len(faq)
        faq = self._remove_garbage(faq)
        report["removed_garbage"] = original_count - len(faq)
        logger.info(f"Removed {report['removed_garbage']} garbage entries")
        
        # STEP 4: Remove duplicates
        logger.info("Step 4: Removing duplicates...")
        original_count = len(faq)
        faq = self._remove_duplicates(faq)
        report["removed_duplicates"] = original_count - len(faq)
        logger.info(f"Removed {report['removed_duplicates']} duplicates")
        
        # STEP 5: Add metadata
        logger.info("Step 5: Adding metadata...")
        faq = self._add_metadata(faq)
        
        report["final_count"] = len(faq)
        logger.info(f"FAQ cleaning complete: {report['final_count']} entries ready")
        
        return faq, report
    
    def _remove_empty(self, faq: List[Dict]) -> List[Dict]:
        """Remove entries with empty or very short questions."""
        return [
            entry for entry in faq 
            if entry.get("question", "").strip() 
            and len(entry["question"].strip()) >= self.min_question_length
        ]
    
    def _remove_garbage(self, faq: List[Dict]) -> List[Dict]:
        """Remove nonsense entries."""
        cleaned = []
        
        for entry in faq:
            question = entry["question"].lower().strip()
            
            is_garbage = any(
                re.match(pattern, question, re.IGNORECASE) 
                for pattern in self.garbage_patterns
            )
            
            blacklist = [
                "pizza topping",
                "weather",
                "joke"
            ]
            
            is_offtopic = any(term in question for term in blacklist)
            
            if not is_garbage and not is_offtopic:
                cleaned.append(entry)
        
        return cleaned
    
    def _remove_duplicates(self, faq: List[Dict]) -> List[Dict]:
        """Remove duplicate questions using fuzzy matching."""
        seen = []
        
        for entry in faq:
            is_duplicate = False
            
            for seen_entry in seen:
                similarity = self._calculate_similarity(
                    entry["question"], 
                    seen_entry["question"]
                )
                
                if similarity >= self.duplicate_threshold:
                    is_duplicate = True
                    
                    if len(entry["answer"]) > len(seen_entry["answer"]):
                        seen.remove(seen_entry)
                        seen.append(entry)
                    
                    break
            
            if not is_duplicate:
                seen.append(entry)
        
        return seen
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two strings (0-1)."""
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    
    def _add_metadata(self, faq: List[Dict]) -> List[Dict]:
        """Add useful metadata to each FAQ entry."""
        categories = {
            "account": ["username", "account", "profile", "delete account"],
            "security": ["password", "2fa", "two-factor", "biometric", "unauthorized", "security"],
            "billing": ["billing", "payment", "subscription", "invoice"],
            "settings": ["settings", "preferences", "notification", "dark mode", "language", "timezone"],
            "privacy": ["privacy", "data", "export", "third parties"],
            "support": ["support", "help", "bug", "issue", "contact"],
            "mobile": ["mobile", "app", "download"],
        }
        
        enriched = []
        
        for idx, entry in enumerate(faq):
            question_lower = entry["question"].lower()
            
            category = "general"
            for cat, keywords in categories.items():
                if any(keyword in question_lower for keyword in keywords):
                    break
                    category = cat
            
            enriched.append({
                "id": f"faq_{idx + 1:03d}",
                "question": entry["question"],
                "answer": entry["answer"],
                "category": category,
            })
        
        return enriched


def get_cleaned_faq() -> Tuple[List[Dict], Dict]:
    """Returns cleaned FAQ data and cleaning report."""
    from data.faq_database import FAQ_RAW
    
    cleaner = FAQCleaner()
    return cleaner.clean(FAQ_RAW)