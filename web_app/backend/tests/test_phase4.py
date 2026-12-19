import pytest
from services.stress_service import StressService
from services.topic_service import TopicService
from services.aspect_service import AspectService

def test_stress_service_low():
    # 1. Low stress example
    text = "I had a wonderful relaxing day with my friends."
    # Fake emotion scores pointing to joy
    emotions = {"joy": 0.9, "fear": 0.0, "sadness": 0.0, "anger": 0.0}
    sentiment = 0.8
    result = StressService.calculate_stress(emotions, sentiment, text)
    
    assert result["level"] == "low"
    assert result["stress_score"] < 0.4
    assert len(result["signals"]) == 0

def test_stress_service_high():
    # 2. High stress example
    text = "I have three exams tomorrow and I am extremely worried about finishing everything."
    emotions = {"fear": 0.8, "sadness": 0.1, "anger": 0.0}
    sentiment = -0.7
    result = StressService.calculate_stress(emotions, sentiment, text)
    
    assert result["level"] == "high" or result["level"] == "moderate"
    # We should have hits for 'exams' and 'worried'
    assert len(result["signals"]) > 0
    signal_types = [s["type"] for s in result["signals"]]
    assert "academic_pressure" in signal_types
    assert "uncertainty" in signal_types

def test_topic_service():
    text = "I am exhausted because I have been working late every night."
    topics = TopicService.extract_topics(text)
    
    # words: exhausted, working, late, night
    topic_names = [t["topic"] for t in topics]
    assert "exhausted" in topic_names or "working" in topic_names

    text2 = "exams are exams and homeworks are assignments"
    topics2 = TopicService.extract_topics(text2)
    # Should normalize 'exams' to 'exam' and 'homeworks'/'assignments'
    topic_names2 = [t["topic"] for t in topics2]
    assert "exam" in topic_names2
    assert "assignment" in topic_names2

def test_aspect_service():
    text = "I am stressed about exams but my friends are helping me."
    topics = [{"topic": "exam", "score": 1.0}, {"topic": "friend", "score": 1.0}]
    emotions = {"fear": 0.7}
    sentiment = -0.5
    
    aspects = AspectService.extract_aspects(text, topics, emotions, sentiment)
    # lightweight version just links sentence to dominant emotion
    assert len(aspects) == 2
    assert aspects[0]["aspect"] == "exam"
    assert aspects[0]["associated_emotion"] == "fear"
    assert aspects[0]["sentiment"] == "negative"
