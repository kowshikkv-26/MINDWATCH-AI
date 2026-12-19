"""
Model Factory Pattern
Provides abstract base class and factory for emotion analysis models
Allows easy switching between different model implementations
We use the Factory Pattern. 
This means we can easily add other emotion models in the future (like BERT or GPT).
 Each model follows the same interface, so the UI code doesn't change."
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Union
import logging

logger = logging.getLogger(__name__)


class BaseEmotionModel(ABC):
    """Abstract base class for emotion analysis models"""
    
    @abstractmethod
    def load_model(self) -> bool:
        """Load the model"""
        pass
    
    @abstractmethod
    def analyze_single(self, text: str) -> Dict:
        """
        Analyze emotion for a single text
        
        Returns:
            Dict with keys: emotion, confidence, scores, model_name
        """
        pass
    
    @abstractmethod
    def analyze_batch(self, texts: List[str]) -> List[Dict]:
        """
        Analyze emotions for multiple texts
        
        Returns:
            List of dicts with emotion analysis results
        """
        pass
    
    @abstractmethod
    def get_supported_emotions(self) -> List[str]:
        """Return list of emotions this model can detect"""
        pass
    
    @abstractmethod
    def is_loaded(self) -> bool:
        """Check if model is loaded"""
        pass


class ModelFactory:
    """Factory for creating and managing emotion analysis models"""
    
    # Registry of available models
    _registry: Dict[str, type] = {}
    
    # Active model instance
    _current_model = None
    
    @classmethod
    def register(cls, model_name: str, model_class: type):
        """
        Register a new model implementation
        
        Args:
            model_name: Identifier for the model (e.g., 'distilroberta')
            model_class: Class implementing BaseEmotionModel
        """
        if not issubclass(model_class, BaseEmotionModel):
            raise ValueError(f"{model_class} must inherit from BaseEmotionModel")
        
        cls._registry[model_name] = model_class
        logger.info(f"Model '{model_name}' registered")
    
    @classmethod
    def create(cls, model_name: str) -> BaseEmotionModel:
        """
        Create an instance of the specified model
        
        Args:
            model_name: Model identifier
            
        Returns:
            Instance of the requested model
            
        Raises:
            ValueError: If model not found in registry
        """
        if model_name not in cls._registry:
            available = ', '.join(cls._registry.keys())
            raise ValueError(
                f"Model '{model_name}' not found. Available: {available}"
            )
        
        model_class = cls._registry[model_name]
        return model_class()
    
    @classmethod
    def get_model(cls, model_name: str) -> BaseEmotionModel:
        """
        Get or create the specified model
        Uses caching to avoid reloading
        """
        # If the requested model is already cached, reuse the exact instance.
        # Comparing class names to registry keys is incorrect (for example,
        # ``distilroberta`` != ``DistilRoBERTaEmotionAnalyzer``).
        model_class = cls._registry[model_name]
        if cls._current_model is not None and isinstance(cls._current_model, model_class):
            return cls._current_model
        
        # Create new model
        cls._current_model = cls.create(model_name)
        return cls._current_model
    
    @classmethod
    def list_available_models(cls) -> List[str]:
        """Return list of registered model names"""
        return list(cls._registry.keys())
    
    @classmethod
    def get_available_models_info(cls) -> Dict[str, dict]:
        """Return detailed info about all registered models"""
        info = {}
        for model_name, model_class in cls._registry.items():
            try:
                instance = model_class()
                info[model_name] = {
                    'class': model_class.__name__,
                    'supported_emotions': instance.get_supported_emotions(),
                    'description': model_class.__doc__ or 'No description'
                }
            except Exception as e:
                logger.warning(f"Could not get info for model {model_name}: {e}")
                info[model_name] = {'error': str(e)}
        
        return info
