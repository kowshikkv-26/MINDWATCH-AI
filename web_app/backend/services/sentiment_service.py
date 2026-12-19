from typing import Dict

class SentimentService:
    """
    Service to map distinct emotion classifications into a simplified Positive/Neutral/Negative sentiment axis.
    This provides a documented approximation when a dedicated sentiment model is not used.
    """
    
    POSITIVE_EMOTIONS = {"joy"}
    NEGATIVE_EMOTIONS = {"anger", "disgust", "fear", "sadness"}
    NEUTRAL_EMOTIONS = {"neutral", "surprise"}

    @classmethod
    def calculate_sentiment(cls, emotion_scores: Dict[str, float]) -> Dict[str, float]:
        """
        Calculates sentiment based on emotion probabilities.
        
        Args:
            emotion_scores: Dict mapping emotion labels to probability scores (0-1)
            
        Returns:
            Dict containing:
                - 'sentiment': 'positive', 'neutral', or 'negative'
                - 'score': float between -1.0 and 1.0
        """
        if not emotion_scores:
            return {"sentiment": "neutral", "score": 0.0}

        pos_score = sum(score for em, score in emotion_scores.items() if em in cls.POSITIVE_EMOTIONS)
        neg_score = sum(score for em, score in emotion_scores.items() if em in cls.NEGATIVE_EMOTIONS)
        
        # Net score [-1.0 to 1.0]
        net_score = pos_score - neg_score
        
        if net_score > 0.3:
            sentiment = "positive"
        elif net_score < -0.3:
            sentiment = "negative"
        else:
            sentiment = "neutral"
            
        return {
            "sentiment": sentiment,
            "score": net_score
        }
