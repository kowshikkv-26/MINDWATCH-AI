"""
Text Processor Utility
Handles text cleaning, preprocessing, and normalization
"""

import re
import emoji
from typing import List
import logging

logger = logging.getLogger(__name__)


class TextProcessor:
    """Text cleaning and preprocessing utilities"""
    
    @staticmethod
    def clean_text(text: str, preserve_emojis: bool = True) -> str:
        """
        Clean and normalize text for emotion analysis
        
        Args:
            text: Raw input text
            preserve_emojis: Whether to keep emojis (converted to text)
            
        Returns:
            Cleaned text string
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Convert emojis to text descriptions
        if preserve_emojis:
            text = emoji.demojize(text, delimiters=(" ", " "))
        else:
            text = emoji.replace_emoji(text, replace='')
        
        # Remove URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text, flags=re.MULTILINE)
        
        # Remove email addresses
        text = re.sub(r'\S+@\S+', '', text)
        
        # Remove mentions (@username)
        text = re.sub(r'@\w+', '', text)
        
        # Remove hashtags but keep the text
        text = re.sub(r'#(\w+)', r'\1', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?\'"-]', ' ', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Strip leading/trailing whitespace
        text = text.strip()
        
        return text
    
    @staticmethod
    def remove_duplicates(texts: List[str]) -> List[str]:
        """
        Remove duplicate texts while preserving order
        
        Args:
            texts: List of text strings
            
        Returns:
            List with duplicates removed
        """
        seen = set()
        result = []
        
        for text in texts:
            text_lower = text.lower().strip()
            if text_lower and text_lower not in seen:
                seen.add(text_lower)
                result.append(text)
        
        return result
    
    @staticmethod
    def filter_short_texts(texts: List[str], min_length: int = 3) -> List[str]:
        """
        Filter out texts shorter than minimum length
        
        Args:
            texts: List of text strings
            min_length: Minimum character length
            
        Returns:
            Filtered list of texts
        """
        return [text for text in texts if len(text.strip()) >= min_length]
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 512) -> str:
        """
        Truncate text to maximum length
        
        Args:
            text: Input text
            max_length: Maximum character length
            
        Returns:
            Truncated text
        """
        if len(text) <= max_length:
            return text
        return text[:max_length].rsplit(' ', 1)[0] + '...'
    
    @staticmethod
    def extract_sentences(text: str) -> List[str]:
        """
        Split text into sentences
        
        Args:
            text: Input text
            
        Returns:
            List of sentences
        """
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    @staticmethod
    def process_batch(
        texts: List[str],
        clean: bool = True,
        remove_duplicates: bool = True,
        filter_short: bool = True,
        min_length: int = 3
    ) -> List[str]:
        """
        Process a batch of texts with multiple cleaning steps
        
        Args:
            texts: List of text strings
            clean: Apply text cleaning
            remove_duplicates: Remove duplicate texts
            filter_short: Filter short texts
            min_length: Minimum length for filtering
            
        Returns:
            Processed list of texts
        """
        if not texts:
            return []
        
        processed = texts
        
        # Clean texts
        if clean:
            processed = [TextProcessor.clean_text(t) for t in processed]
        
        # Remove duplicates
        if remove_duplicates:
            processed = TextProcessor.remove_duplicates(processed)
        
        # Filter short texts
        if filter_short:
            processed = TextProcessor.filter_short_texts(processed, min_length)
        
        return processed
    
    @staticmethod
    def contains_profanity(text: str) -> bool:
        """
        Basic profanity detection (simple implementation)
        
        Args:
            text: Input text
            
        Returns:
            True if potential profanity detected
        """
        # This is a simple placeholder - for production, use a proper profanity filter library
        common_profanity = ['fuck', 'shit', 'damn', 'bitch', 'ass']
        text_lower = text.lower()
        return any(word in text_lower for word in common_profanity)
    
    @staticmethod
    def detect_language(text: str) -> str:
        """
        Simple language detection (English vs non-English)
        
        Args:
            text: Input text
            
        Returns:
            'en' for English, 'other' for non-English
        """
        # Simple heuristic: check for common English words
        english_words = ['the', 'a', 'an', 'is', 'are', 'was', 'were', 'have', 'has', 'had']
        text_lower = text.lower()
        
        english_word_count = sum(1 for word in english_words if word in text_lower)
        
        return 'en' if english_word_count >= 2 else 'other'
    
    @staticmethod
    def get_statistics(texts: List[str]) -> dict:
        """
        Calculate statistics for a batch of texts
        
        Args:
            texts: List of text strings
            
        Returns:
            Dictionary with statistics
        """
        if not texts:
            return {
                'total_count': 0,
                'avg_length': 0,
                'min_length': 0,
                'max_length': 0,
                'total_words': 0
            }
        
        lengths = [len(t) for t in texts]
        word_counts = [len(t.split()) for t in texts]
        
        return {
            'total_count': len(texts),
            'avg_length': sum(lengths) / len(lengths),
            'min_length': min(lengths),
            'max_length': max(lengths),
            'total_words': sum(word_counts),
            'avg_words': sum(word_counts) / len(word_counts)
        }