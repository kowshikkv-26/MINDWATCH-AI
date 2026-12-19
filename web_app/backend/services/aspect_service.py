import re

class AspectService:
    """
    Lightweight Aspect-Based Analysis Service.
    Maps identified topics back to the sentence they appear in, and assigns the general sentiment/emotion 
    of the text to that aspect (simplified ABSA).
    """

    @staticmethod
    def extract_aspects(text, topics, emotion_scores, sentiment_score):
        """
        For each topic, finds the context (sentence) it appears in.
        In this lightweight version, we associate the dominant entry emotion and sentiment 
        with the aspect. In a more advanced ABSA, we would re-run inference on the specific sentence.
        """
        if not topics:
            return []

        # Find dominant emotion for the overall entry
        dominant_emotion = "neutral"
        if emotion_scores:
            dominant_emotion = max(emotion_scores.items(), key=lambda x: x[1])[0]

        sentiment_label = "neutral"
        if sentiment_score > 0.3:
            sentiment_label = "positive"
        elif sentiment_score < -0.3:
            sentiment_label = "negative"

        aspects = []
        
        # Split text into rough sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip().lower() for s in sentences if s.strip()]

        for t in topics:
            topic_name = t["topic"]
            
            # Find sentences containing the topic or its normalized variants
            # For simplicity, we just look for the topic string
            associated_sentences = [s for s in sentences if topic_name in s]
            
            # If the topic was found in a sentence, we record an aspect association
            if associated_sentences:
                aspects.append({
                    "aspect": topic_name,
                    "associated_emotion": dominant_emotion,  # Assuming uniform emotion for lightweight version
                    "sentiment": sentiment_label,            # Assuming uniform sentiment
                    "score": t["score"]
                })
        
        return aspects
