from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime

class JournalEntryCreate(BaseModel):
    text: str

class StressSignalResponse(BaseModel):
    stress_score: float
    stress_level: str
    signals_json: Optional[str]

    model_config = ConfigDict(from_attributes=True)

class TopicResponse(BaseModel):
    topic_name: str
    score: float

    model_config = ConfigDict(from_attributes=True)

class AspectResponse(BaseModel):
    aspect: str
    associated_emotion: str
    sentiment: str
    score: float

    model_config = ConfigDict(from_attributes=True)

class NLPAnalysisResponse(BaseModel):
    id: int
    sentiment: Optional[str]
    sentiment_score: Optional[float]
    dominant_emotion: Optional[str]
    emotion_confidence: Optional[float]
    emotion_scores: Optional[str]
    model_name: Optional[str]
    created_at: datetime
    
    stress_signals: Optional[StressSignalResponse] = None
    topics: List[TopicResponse] = Field(default_factory=list)
    aspects: List[AspectResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)

class JournalEntryResponse(BaseModel):
    id: int
    text: str
    created_at: datetime
    updated_at: datetime
    analyses: List[NLPAnalysisResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
