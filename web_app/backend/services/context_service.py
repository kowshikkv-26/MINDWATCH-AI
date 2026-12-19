from sqlalchemy.orm import Session
from models.models import User
import json
from datetime import datetime

class ContextService:
    @staticmethod
    def build_analytics_context(
        db: Session,
        user: User,
        period: str = "7d",
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict:
        """
        Gathers analytics for the user and formats them into a lightweight dict
        suitable for feeding to an LLM context window.
        """
        # Import inside to avoid circular dependency if api/analytics imports this later
        from api.analytics import compute_all_analytics

        bundle = compute_all_analytics(db, user.id, period, "all", start_date, end_date)
        sentiment_data = bundle["sentiment"]
        emotion_data = bundle["emotions"]
        stress_data = bundle["stress"]
        topic_data = bundle["topics"]

        context = {
            "period": period,
            "user_authored_content_analyzed": {
                "journal_entries": 0,
                "assistant_messages": 0,
                "total": 0
            },
            "average_sentiment": 0,
            "dominant_emotion": "unknown",
            "stress_level": "unknown",
            "top_topics": [],
            "source_distribution": {
                "journal": "0%",
                "assistant_chat": "0%"
            }
        }

        if sentiment_data.get("status") == "ok":
            curr = sentiment_data.get("current", {})
            total = curr.get("total", 0)
            sources = curr.get("sources", {})
            j_count = sources.get("journal", 0)
            a_count = sources.get("assistant_chat", 0)
            
            context["user_authored_content_analyzed"]["journal_entries"] = j_count
            context["user_authored_content_analyzed"]["assistant_messages"] = a_count
            context["user_authored_content_analyzed"]["total"] = total
            
            if total > 0:
                context["source_distribution"]["journal"] = f"{int(round((j_count/total)*100))}%"
                context["source_distribution"]["assistant_chat"] = f"{int(round((a_count/total)*100))}%"
                
            context["average_sentiment"] = curr.get("average_score", 0)

        if emotion_data.get("emotions"):
            emotions = emotion_data["emotions"]
            if emotions:
                dominant = max(emotions, key=lambda x: x["count"])
                context["dominant_emotion"] = dominant["emotion"]

        if stress_data.get("status") == "ok":
            from services.stress_service import StressService
            avg_score = stress_data.get("average_score", 0)
            context["stress_level"] = StressService.classify_stress_level(avg_score)
            context["common_stress_signals"] = [s["type"] for s in stress_data.get("common_signals", [])[:3]]

        if topic_data.get("status") == "ok":
            topics = topic_data.get("topics", [])
            context["top_topics"] = [t["topic"] for t in topics[:5]]

        return context
