"""
Configuration Module
Central configuration for the Emotion Analysis Dashboard
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# =============================================================================
# PATHS
# =============================================================================
BASE_DIR = Path(__file__).parent.parent
# Resolve the environment file from the repository, independent of cwd.
load_dotenv(BASE_DIR / ".env")
ASSETS_DIR = BASE_DIR / "assets"
DOCS_DIR = BASE_DIR / "docs"
MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR", "./models")

# =============================================================================
# API CREDENTIALS
# =============================================================================
class APIConfig:
    """API Keys and credentials"""
    
    # YouTube Data API v3
    YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
    
    @classmethod
    def validate(cls):
        """Check if required API keys are configured"""
        missing = []
        
        if not cls.YOUTUBE_API_KEY:
            missing.append("YOUTUBE_API_KEY")
        
        return missing

# =============================================================================
# MODEL CONFIGURATION
# =============================================================================
class ModelConfig:
    """Emotion analysis model settings"""
    
    # Active model selection
    # Options: 'distilroberta' (currently available)
    # Future: 'roberta-large', 'bert-base', etc.
    ACTIVE_MODEL = os.getenv("ACTIVE_MODEL", "distilroberta")
    
    # Pretrained transformer model
    MODEL_NAME = "j-hartmann/emotion-english-distilroberta-base"
    
    # Supported emotions by the model
    EMOTIONS = [
        "anger",
        "disgust",
        "fear",
        "joy",
        "neutral",
        "sadness",
        "surprise"
    ]
    
    # Emotion color mapping for visualizations
    EMOTION_COLORS = {
        "anger": "#FF4B4B",
        "disgust": "#8B4513",
        "fear": "#9370DB",
        "joy": "#FFD700",
        "neutral": "#808080",
        "sadness": "#4169E1",
        "surprise": "#FF69B4"
    }
    
    # Batch processing
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 32))
    
    # Model cache directory
    CACHE_DIR = MODEL_CACHE_DIR
    
    # Available models (for UI and initialization)
    AVAILABLE_MODELS = {
        'distilroberta': {
            'name': 'DistilRoBERTa (Transformer)',
            'description': 'Lightweight transformer model optimized for emotion analysis',
            'model_id': 'j-hartmann/emotion-english-distilroberta-base'
        }
        # Future models can be added here:
        # 'roberta-large': {
        #     'name': 'RoBERTa Large',
        #     'description': 'Full RoBERTa model for enhanced accuracy',
        #     'model_id': 'roberta-large'
        # }
    }
    
    @classmethod
    def get_model_config(cls, model_name: str = None) -> dict:
        """Get configuration for a specific model"""
        model_name = model_name or cls.ACTIVE_MODEL
        return cls.AVAILABLE_MODELS.get(model_name, {})
    
    @classmethod
    def get_available_models_list(cls) -> list:
        """Get list of available model names"""
        return list(cls.AVAILABLE_MODELS.keys())

# =============================================================================
# APPLICATION LIMITS
# =============================================================================
class LimitsConfig:
    """Rate limits and safety constraints"""
    
    # Maximum items to fetch per platform
    MAX_ITEMS_PER_REQUEST = int(os.getenv("MAX_ITEMS_PER_REQUEST", 10000))
    
    # YouTube specific
    MAX_VIDEOS_PER_CHANNEL = 50
    MAX_COMMENTS_PER_VIDEO = 500
    
    # Text processing
    MIN_TEXT_LENGTH = 3
    MAX_TEXT_LENGTH = 512  # Model token limit

# =============================================================================
# UI CONFIGURATION
# =============================================================================
class UIConfig:
    """Dashboard UI settings"""
    
    # Page configuration
    PAGE_TITLE = "Emotion Analysis Dashboard"
    PAGE_ICON = "📊"
    LAYOUT = "wide"
    INITIAL_SIDEBAR_STATE = "expanded"
    
    # Theme colors
    PRIMARY_COLOR = "#1E88E5"
    BACKGROUND_COLOR = "#FFFFFF"
    SECONDARY_BACKGROUND = "#F0F2F6"
    TEXT_COLOR = "#262730"
    
    # Navigation pages
    PAGES = {
        "Manual Text": "📝",
        "Comparison Tool": "⚖️",
        "Live Chat": "🔴",
        "Audio Analysis": "🎤",
        "Image Analysis": "📸",
        "YouTube Video": "🎥",
        "YouTube Channel": "📺",
        "Final Report": "📊"
    }

# =============================================================================
# EXPORT CONFIGURATION
# =============================================================================
class ExportConfig:
    """Data export settings"""
    
    SUPPORTED_FORMATS = ["CSV", "JSON", "EXCEL"]
    DEFAULT_FORMAT = "CSV"
    
    # Column names for export
    COLUMNS = [
        "platform",
        "source_id",
        "text",
        "emotion",
        "confidence",
        "timestamp"
    ]

# =============================================================================
# DEBUG SETTINGS
# =============================================================================
DEBUG_MODE = os.getenv("DEBUG_MODE", "False").lower() == "true"

# =============================================================================
# VERSION INFO
# =============================================================================
APP_VERSION = "1.0.0"
APP_AUTHOR = "MINDWATCH AI"
APP_DESCRIPTION = "Transformer-Based Emotion Analysis Dashboard for Social Media"