"""
Emotion Analyzer Service
Handles pretrained transformer model for emotion classification
Uses: j-hartmann/emotion-english-distilroberta-base
"The DistilRoBERTa analyzer is a lightweight transformer model from HuggingFace. 
It can detect 7 emotions: anger, disgust, fear, joy, neutral, sadness, surprise."
"""

import os
os.environ["USE_TF"] = "0"
os.environ["USE_PT"] = "1"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
os.environ["KERAS_BACKEND"] = "torch"

try:
    import torch
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    _TORCH_AVAILABLE = True
except ImportError:
    torch = None
    pipeline = None
    AutoTokenizer = None
    AutoModelForSequenceClassification = None
    _TORCH_AVAILABLE = False

import httpx
from typing import List, Dict, Union
import logging
import threading
from app.config import ModelConfig
from app.services.model_factory import BaseEmotionModel, ModelFactory

logger = logging.getLogger(__name__)


class DistilRoBERTaEmotionAnalyzer(BaseEmotionModel):
    """
    Emotion analysis using pretrained DistilRoBERTa model
    Supports batch inference for scalability
    Model: j-hartmann/emotion-english-distilroberta-base
    """
    
    def __init__(self):
        """Initialize the emotion analysis pipeline"""
        self.model_name = "j-hartmann/emotion-english-distilroberta-base"
        self.device = 0 if (_TORCH_AVAILABLE and torch.cuda.is_available()) else -1
        self.pipeline = None
        self.tokenizer = None
        self.model = None
        self._is_loaded = False
        self._load_lock = threading.Lock()
        self._hf_client = None

    @staticmethod
    def _use_hf_api() -> bool:
        mode = os.getenv("EMOTION_PROVIDER", "local").strip().lower()
        return mode in {"hf", "hf_api", "huggingface"} or not _TORCH_AVAILABLE

    def _analyze_via_hf_api(self, text: str) -> Dict[str, Union[str, float, Dict]]:
        token = (os.getenv("HF_TOKEN") or "").strip()
        if not token:
            raise RuntimeError("EMOTION_PROVIDER=hf_api requires HF_TOKEN to be set.")
        if self._hf_client is None:
            self._hf_client = httpx.Client(timeout=20.0)
        url = f"https://router.huggingface.co/hf-inference/models/{self.model_name}"
        resp = self._hf_client.post(
            url,
            headers={"Authorization": f"Bearer {token}"},
            json={"inputs": text[:512]},
        )
        resp.raise_for_status()
        payload = resp.json()
        results = payload[0] if (isinstance(payload, list) and payload and isinstance(payload[0], list)) else payload
        top_emotion = max(results, key=lambda x: x["score"])
        all_scores = {item["label"]: float(item["score"]) for item in results}
        return {
            "emotion": top_emotion["label"],
            "confidence": float(top_emotion["score"]),
            "all_scores": all_scores,
        }
    
    def is_loaded(self) -> bool:
        """Check if model is loaded"""
        return self._is_loaded
    
    def get_supported_emotions(self) -> List[str]:
        """Return list of emotions this model can detect"""
        return [
            "anger",
            "disgust",
            "fear",
            "joy",
            "neutral",
            "sadness",
            "surprise"
        ]
        
    def load_model(self):
        """Load the model once, even when startup and requests race."""
        if self._is_loaded and self.pipeline:
            return True

        with self._load_lock:
            if self._is_loaded and (self.pipeline or self._use_hf_api()):
                return True
            if self._use_hf_api():
                self._is_loaded = True
                logger.info("Using remote Hugging Face Inference API for emotion model: %s", self.model_name)
                return True
            try:
                logger.info("Loading model: %s", self.model_name)
                self.tokenizer = AutoTokenizer.from_pretrained(
                    self.model_name,
                    cache_dir=ModelConfig.CACHE_DIR
                )
                self.model = AutoModelForSequenceClassification.from_pretrained(
                    self.model_name,
                    cache_dir=ModelConfig.CACHE_DIR
                )
                self.pipeline = pipeline(
                    "text-classification",
                    model=self.model,
                    tokenizer=self.tokenizer,
                    device=self.device,
                    top_k=None,
                    truncation=True,
                    max_length=512
                )
                self._is_loaded = True
                logger.info("Model loaded successfully")
                return True
            except Exception as error:
                logger.error("Error loading model: %s", error)
                self._is_loaded = False
                raise RuntimeError(f"Failed to load emotion analysis model: {error}")
    
    def analyze_single(self, text: str) -> Dict[str, Union[str, float, Dict]]:
        """
        Analyze emotion for a single text
        
        Args:
            text: Input text string
            
        Returns:
            Dictionary with emotion, confidence, and all scores
        """
        try:
            if not text or len(text.strip()) < 3:
                return {
                    'emotion': 'neutral',
                    'confidence': 0.0,
                    'all_scores': {}
                }

            if self._use_hf_api():
                self._is_loaded = True
                return self._analyze_via_hf_api(text)

            if not self.pipeline or not self._is_loaded:
                self.load_model()
            
            # Get predictions
            results = self.pipeline(text[:512])[0]  # Truncate to model limit
            
            # Extract emotion with highest score
            top_emotion = max(results, key=lambda x: x['score'])
            
            # Create scores dictionary
            all_scores = {item['label']: item['score'] for item in results}
            
            return {
                'emotion': top_emotion['label'],
                'confidence': top_emotion['score'],
                'all_scores': all_scores
            }
            
        except Exception as e:
            logger.error(f"Error analyzing text: {str(e)}")
            return {
                'emotion': 'error',
                'confidence': 0.0,
                'all_scores': {},
                'error': str(e)
            }
    
    def analyze_batch(
        self, 
        texts: List[str], 
        batch_size: int = None,
        progress_callback=None
    ) -> List[Dict[str, Union[str, float, Dict]]]:
        """
        Analyze emotions for multiple texts with batching
        
        Args:
            texts: List of text strings
            batch_size: Batch size for processing (default from config)
            progress_callback: Optional callback function for progress updates
            
        Returns:
            List of emotion analysis results
        """
        texts = list(texts or [])
        total = len(texts)
        results = []

        try:
            if not self.pipeline or not self._is_loaded:
                self.load_model()

            if not texts:
                return []

            batch_size = batch_size or ModelConfig.BATCH_SIZE
            if batch_size < 1:
                raise ValueError("batch_size must be at least 1")
            
            # Process in batches
            for i in range(0, total, batch_size):
                batch = texts[i:i + batch_size]
                
                # Clean and truncate texts
                cleaned_batch = [
                    text[:512] if text and len(text.strip()) >= 3 else ""
                    for text in batch
                ]
                
                # Get predictions for batch
                batch_results = self.pipeline(cleaned_batch)
                
                # Process results
                for text, pred_list in zip(batch, batch_results):
                    if not text or len(text.strip()) < 3:
                        results.append({
                            'emotion': 'neutral',
                            'confidence': 0.0,
                            'all_scores': {}
                        })
                    else:
                        top_emotion = max(pred_list, key=lambda x: x['score'])
                        all_scores = {item['label']: item['score'] for item in pred_list}
                        
                        results.append({
                            'emotion': top_emotion['label'],
                            'confidence': top_emotion['score'],
                            'all_scores': all_scores
                        })
                
                # Update progress
                if progress_callback:
                    progress_callback(min(i + batch_size, total), total)
            
            return results
            
        except Exception as e:
            logger.error(f"Error in batch analysis: {str(e)}")
            # Return error results for remaining items
            return results + [
                {'emotion': 'error', 'confidence': 0.0, 'all_scores': {}, 'error': str(e)}
                for _ in range(total - len(results))
            ]
    
    def get_emotion_distribution(self, results: List[Dict]) -> Dict[str, int]:
        """
        Calculate emotion distribution from results
        
        Args:
            results: List of analysis results
            
        Returns:
            Dictionary mapping emotions to counts
        """
        distribution = {emotion: 0 for emotion in ModelConfig.EMOTIONS}
        
        for result in results:
            emotion = result.get('emotion', 'neutral')
            if emotion in distribution:
                distribution[emotion] += 1
        
        return distribution
    
    def get_average_confidence(self, results: List[Dict]) -> float:
        """
        Calculate average confidence score
        
        Args:
            results: List of analysis results
            
        Returns:
            Average confidence score
        """
        if not results:
            return 0.0
        
        confidences = [r.get('confidence', 0.0) for r in results]
        return sum(confidences) / len(confidences)
    
    def get_dominant_emotion(self, results: List[Dict]) -> str:
        """
        Get the most frequent emotion
        
        Args:
            results: List of analysis results
            
        Returns:
            Most common emotion label
        """
        distribution = self.get_emotion_distribution(results)
        return max(distribution, key=distribution.get) if distribution else 'neutral'
    
    @staticmethod
    def get_emotion_color(emotion: str) -> str:
        """
        Get color code for emotion
        
        Args:
            emotion: Emotion label
            
        Returns:
            Hex color code
        """
        return ModelConfig.EMOTION_COLORS.get(emotion, "#808080")


# Register the model with the factory
ModelFactory.register('distilroberta', DistilRoBERTaEmotionAnalyzer)


# Convenience function for backward compatibility 
"""This function is called from every page. 
It creates the emotion analyzer and loads it. 
The UI calls this once per session"""
def get_emotion_analyzer() -> DistilRoBERTaEmotionAnalyzer:
    """
    Get singleton instance of emotion analyzer
    
    Returns:
        DistilRoBERTaEmotionAnalyzer instance
    """
    analyzer = ModelFactory.get_model('distilroberta')
    if analyzer is None:
        analyzer = DistilRoBERTaEmotionAnalyzer()
        ModelFactory._current_model = analyzer
    return analyzer