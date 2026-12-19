from decimal import Decimal, ROUND_HALF_UP
import re
import json

class StressService:
    """
    Stress Signal Detection Engine.
    Combines emotion probabilities, sentiment scores, and linguistic features to compute a normalized stress signal score.
    Classifies 0.0-1.0 scores proportionally to PSS-10 (0-40) descriptive bands:
      - Low:      0-13 / 40  (< 0.35)
      - Moderate: 14-26 / 40 (0.35 to < 0.675)
      - High:     27-40 / 40 (>= 0.675, displayed >= 0.68)
    """

    PSS10_MODERATE_THRESHOLD = 0.35
    PSS10_HIGH_THRESHOLD = 0.675
    DEFAULT_HIGH_ALERT_THRESHOLD = 0.68

    @staticmethod
    def to_pss10_score(stress_score: float) -> int:
        """Map a normalized 0.0-1.0 stress score onto the 0-40 PSS-10 scale."""
        clamped = min(max(float(stress_score or 0.0), 0.0), 1.0)
        return int(round(clamped * 40))

    @classmethod
    def classify_stress_level(cls, stress_score: float) -> str:
        """Classify a 0.0-1.0 stress score using PSS-10 proportional bands."""
        score = float(stress_score or 0.0)
        if score >= cls.PSS10_HIGH_THRESHOLD:
            return "high"
        if score >= cls.PSS10_MODERATE_THRESHOLD:
            return "moderate"
        return "low"

    # Linguistic dictionaries for stress indicators
    STRESS_DICTIONARIES = {
        "work_pressure": ["work", "boss", "deadline", "office", "manager", "meeting", "overworked", "project"],
        "academic_pressure": ["exam", "exams", "assignment", "assignments", "school", "grade", "grades", "professor", "study", "studying", "class", "classes", "university", "college"],
        "sleep_related": ["sleep", "insomnia", "tired", "exhausted", "fatigue", "awake", "nightmare", "can't sleep", "wake up"],
        "relationship_pressure": ["partner", "boyfriend", "girlfriend", "spouse", "marriage", "divorce", "breakup", "fight", "arguing", "lonely"],
        "financial_pressure": ["money", "debt", "bills", "rent", "paycheck", "broke", "expensive", "cost"],
        "overwhelm": ["overwhelmed", "too much", "can't keep up", "give up", "pressure", "stressed", "stressing", "burnout", "burnt out"],
        "uncertainty": ["worried", "uncertain", "future", "anxious", "scared", "don't know", "lost"]
    }

    @staticmethod
    def calculate_stress(emotion_scores, sentiment_score, text):
        """
        Calculates a stress signal score (0.0 to 1.0) and identifies specific stress signals.
        
        Methodology:
        - Emotion contribution (40%): Sum of negative-valence high-arousal emotions (fear, anger, sadness)
        - Sentiment contribution (30%): Degree of negativity
        - Linguistic contribution (30%): Frequency of stress-related vocabulary
        """
        
        text_lower = text.lower()
        
        # 1. Emotion Component (Max 0.4)
        # We consider fear, sadness, and anger as stress-related emotions.
        fear_score = emotion_scores.get('fear', 0)
        sadness_score = emotion_scores.get('sadness', 0)
        anger_score = emotion_scores.get('anger', 0)
        
        emotion_component = (fear_score + sadness_score + anger_score) * 0.4
        
        # 2. Sentiment Component (Max 0.3)
        # Sentiment score goes from -1 (negative) to 1 (positive).
        # We invert it so -1 becomes 1 (high stress), 1 becomes 0 (low stress).
        # normalized_negativity = ( -sentiment_score + 1 ) / 2
        normalized_negativity = (-sentiment_score + 1) / 2
        sentiment_component = normalized_negativity * 0.3
        
        # 3. Linguistic Component (Max 0.3) & Signal Extraction
        signals = []
        linguistic_hits = 0
        total_possible_hits_cap = 5 # Cap at 5 hits for max score
        
        for category, words in StressService.STRESS_DICTIONARIES.items():
            category_score = 0
            for word in words:
                # Simple word boundary regex to avoid partial matches
                if re.search(r'\b' + re.escape(word) + r'\b', text_lower):
                    category_score += 1
                    linguistic_hits += 1
            
            if category_score > 0:
                # Normalize category score for the signal object
                normalized_cat_score = min(category_score / 3.0, 1.0)
                signals.append({
                    "type": category,
                    "score": round(normalized_cat_score, 2)
                })
        
        linguistic_component = min((linguistic_hits / total_possible_hits_cap), 1.0) * 0.3
        
        # Total Score
        total_stress_score = emotion_component + sentiment_component + linguistic_component
        total_stress_score = min(max(total_stress_score, 0.0), 1.0)
        
        # Level Classification (PSS-10 proportional bands)
        level = StressService.classify_stress_level(total_stress_score)
            
        return {
            "stress_score": float(Decimal(str(total_stress_score)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
            "level": level,
            "signals": signals
        }
