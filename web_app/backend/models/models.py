from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Float, Index
import json
from sqlalchemy.orm import relationship
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Return a naive UTC value compatible with SQLite DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    journals = relationship("JournalEntry", back_populates="user", cascade="all, delete")
    settings = relationship("UserSettings", back_populates="user", uselist=False, cascade="all, delete")


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    monitoring_enabled = Column(Boolean, default=True)
    notifications_enabled = Column(Boolean, default=False)
    include_ai_in_analytics = Column(Boolean, default=False)

    # WhatsApp Alert Settings
    whatsapp_enabled = Column(Boolean, default=True)
    whatsapp_number = Column(String, default="")
    stress_alert_threshold = Column(Float, default=0.68)
    whatsapp_provider = Column(String, default="twilio")
    twilio_account_sid = Column(String, default="")
    twilio_auth_token = Column(String, default="")
    twilio_from_number = Column(String, default="whatsapp:+14155238886")
    twilio_content_sid = Column(String, default="")
    callmebot_api_key = Column(String, default="")
    telegram_enabled = Column(Boolean, default=True)
    telegram_bot_token = Column(String, default="")
    telegram_chat_id = Column(String, default="")

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="settings")


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    alert_type = Column(String, default="stress_threshold")
    stress_score = Column(Float, nullable=False)
    threshold = Column(Float, default=0.68)
    source = Column(String, nullable=True)
    dominant_emotion = Column(String, nullable=True)
    recipient = Column(String, nullable=True)
    provider = Column(String, default="twilio")
    status = Column(String, default="sent")  # 'sent', 'simulated', 'failed'
    message_content = Column(String, nullable=False)
    provider_message_id = Column(String, nullable=True)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow, index=True)

    user = relationship("User", backref="alert_logs")


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    __table_args__ = (Index("ix_journal_user_created", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    text = Column(String, nullable=False)
    created_at = Column(DateTime, default=utcnow, index=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="journals")
    analyses = relationship("NLPAnalysis", back_populates="journal", cascade="all, delete")


class NLPAnalysis(Base):
    __tablename__ = "nlp_analyses"
    __table_args__ = (Index("ix_nlp_user_created", "user_id", "created_at"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=True)
    source_type = Column(String, default="journal", index=True) # "journal" or "assistant_chat"
    source_id = Column(Integer, index=True, nullable=True)
    source_reference = Column(String, index=True, nullable=True)
    content_origin = Column(String, default="USER_AUTHORED", index=True)
    analysis_version = Column(String, default="v1")
    
    journal_entry_id = Column(Integer, ForeignKey("journal_entries.id"), nullable=True, index=True)
    conversation_message_id = Column(Integer, ForeignKey("conversation_messages.id"), nullable=True, index=True)
    
    sentiment = Column(String)
    sentiment_score = Column(Float)
    dominant_emotion = Column(String)
    emotion_confidence = Column(Float)
    emotion_scores = Column(String) # Stored as JSON string
    model_name = Column(String)
    created_at = Column(DateTime, default=utcnow, index=True)

    user = relationship("User", backref="analyses")
    journal = relationship("JournalEntry", back_populates="analyses")
    conversation_message = relationship("ConversationMessage", back_populates="analyses")
    stress_signals = relationship("StressSignal", back_populates="analysis", cascade="all, delete", uselist=False)
    topics = relationship("Topic", back_populates="analysis", cascade="all, delete")
    aspects = relationship("AspectAnalysis", back_populates="analysis", cascade="all, delete")


class StressSignal(Base):
    __tablename__ = "stress_signals"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("nlp_analyses.id"), index=True)
    stress_score = Column(Float)
    stress_level = Column(String)  # 'low', 'moderate', 'high'
    signals_json = Column(String)  # Stored as JSON string
    created_at = Column(DateTime, default=utcnow)

    analysis = relationship("NLPAnalysis", back_populates="stress_signals")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("nlp_analyses.id"), index=True)
    topic_name = Column(String, index=True)
    score = Column(Float)
    created_at = Column(DateTime, default=utcnow)

    analysis = relationship("NLPAnalysis", back_populates="topics")


class AspectAnalysis(Base):
    __tablename__ = "aspect_analyses"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("nlp_analyses.id"), index=True)
    aspect = Column(String, index=True)
    associated_emotion = Column(String)
    sentiment = Column(String)
    score = Column(Float)
    created_at = Column(DateTime, default=utcnow)

    analysis = relationship("NLPAnalysis", back_populates="aspects")

class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    title = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, index=True)

    user = relationship("User", backref="conversations")
    messages = relationship("ConversationMessage", back_populates="conversation", cascade="all, delete", order_by="ConversationMessage.id")

class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    role = Column(String, nullable=False) # 'user', 'assistant', 'system'
    content = Column(String, nullable=False)
    context_json = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    @property
    def context(self):
        if not self.context_json:
            return None
        try:
            return json.loads(self.context_json)
        except (TypeError, ValueError):
            return None

    conversation = relationship("Conversation", back_populates="messages")
    analyses = relationship("NLPAnalysis", back_populates="conversation_message", cascade="all, delete")

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    report_type = Column(String(50), nullable=False) # '7d', '30d', '90d', 'custom'
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    generated_at = Column(DateTime, default=utcnow)
    metadata_json = Column(String) # JSON of the report data
    file_path = Column(String, nullable=True) # PDF file path
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", backref="reports")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    app_name = Column(String(100), index=True)
    window_title = Column(String(500), nullable=True)
    category = Column(String(50), index=True, default="other")
    duration_seconds = Column(Integer, default=0)
    idle_seconds = Column(Integer, default=0)
    dominant_emotion = Column(String(50), nullable=True)
    sentiment_score = Column(Float, nullable=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow, index=True)

    user = relationship("User", backref="activities")


class AgentHeartbeat(Base):
    __tablename__ = "agent_heartbeats"

    id = Column(Integer, primary_key=True, default=1)
    app_name = Column(String(100), default="Offline")
    window_title = Column(String(500), default="")
    category = Column(String(50), default="offline")
    screens_count = Column(Integer, default=1)
    active_windows_json = Column(String, default="[]")
    is_idle = Column(Boolean, default=False)
    last_seen = Column(DateTime, default=utcnow)

