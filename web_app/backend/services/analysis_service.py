import json
import logging
from sqlalchemy.orm import Session
from app.services.emotion_analyzer import get_emotion_analyzer
from services.sentiment_service import SentimentService
from services.stress_service import StressService
from services.topic_service import TopicService
from services.aspect_service import AspectService
from services.whatsapp_service import WhatsAppAlertService
from models.models import NLPAnalysis, StressSignal, Topic, AspectAnalysis

logger = logging.getLogger("mindwatch.analysis")

class AnalysisService:
    @staticmethod
    def analyze_and_create_record(
        text: str,
        db: Session,
        source_type: str = "journal",
        source_id: int | None = None,
        source_reference: str | None = None,
        content_origin: str = "USER_AUTHORED",
        user_id: int | None = None,
        skip_db_flush: bool = False,
        journal_entry=None,
    ) -> NLPAnalysis:
        """
        Runs the full NLP pipeline on a text and creates all related ORM objects
        using relationship wiring so a single commit persists the whole graph.
        """
        analyzer = get_emotion_analyzer()
        emotion_result = analyzer.analyze_single(text)
        
        if emotion_result.get('emotion') == 'error':
            raise RuntimeError(emotion_result.get('error', 'Unknown NLP Error'))

        all_scores = emotion_result.get('all_scores', {})
        sentiment_result = SentimentService.calculate_sentiment(all_scores)
        
        analysis_record = NLPAnalysis(
            user_id=user_id,
            source_type=source_type,
            source_id=source_id,
            source_reference=source_reference,
            content_origin=content_origin,
            journal_entry_id=source_id if (source_type == "journal" and journal_entry is None) else None,
            journal=journal_entry if (source_type == "journal" and journal_entry is not None) else None,
            conversation_message_id=source_id if source_type == "assistant_chat" else None,
            sentiment=sentiment_result['sentiment'],
            sentiment_score=sentiment_result['score'],
            dominant_emotion=emotion_result['emotion'],
            emotion_confidence=emotion_result['confidence'],
            emotion_scores=json.dumps(all_scores),
            model_name="j-hartmann/emotion-english-distilroberta-base",
            analysis_version="v1"
        )
        db.add(analysis_record)

        stress_data = StressService.calculate_stress(all_scores, sentiment_result['score'], text)
        stress_record = StressSignal(
            analysis=analysis_record,
            stress_score=stress_data["stress_score"],
            stress_level=stress_data["level"],
            signals_json=json.dumps(stress_data["signals"])
        )
        db.add(stress_record)

        topics_data = TopicService.extract_topics(text)
        for t_data in topics_data:
            db.add(Topic(
                analysis=analysis_record,
                topic_name=t_data["topic"],
                score=t_data["score"]
            ))

        aspects_data = AspectService.extract_aspects(text, topics_data, all_scores, sentiment_result['score'])
        for a_data in aspects_data:
            db.add(AspectAnalysis(
                analysis=analysis_record,
                aspect=a_data["aspect"],
                associated_emotion=a_data["associated_emotion"],
                sentiment=a_data["sentiment"],
                score=a_data["score"]
            ))

        if not skip_db_flush:
            try:
                db.commit()
            except Exception:
                logger.exception("Failed to commit NLP analysis record")
            from api.analytics import invalidate_analytics_cache
            invalidate_analytics_cache(user_id)
            try:
                alert_record = WhatsAppAlertService.check_and_send_stress_alert(
                    stress_score=stress_data["stress_score"],
                    dominant_emotion=emotion_result.get("emotion", "neutral"),
                    source=source_type,
                    db=db,
                    user_id=user_id,
                    notes=text[:120],
                )
                analysis_record._alert_record = alert_record
            except Exception:
                logger.exception("Automatic stress alert dispatch failed")
                analysis_record._alert_record = None
        
        return analysis_record

    @staticmethod
    def create_records_from_batch(
        texts: list[str],
        analysis_results: list[dict],
        db: Session,
        source_type: str,
        source_reference: str | None = None,
        content_origin: str = "EXTERNAL_CONTENT",
        user_id: int | None = None
    ):
        records = []
        for text, emotion_result in zip(texts, analysis_results):
            if emotion_result.get('emotion') == 'error':
                continue
                
            all_scores = emotion_result.get('all_scores', {})
            sentiment_result = SentimentService.calculate_sentiment(all_scores)
            
            analysis_record = NLPAnalysis(
                user_id=user_id,
                source_type=source_type,
                source_reference=source_reference,
                content_origin=content_origin,
                sentiment=sentiment_result['sentiment'],
                sentiment_score=sentiment_result['score'],
                dominant_emotion=emotion_result['emotion'],
                emotion_confidence=emotion_result['confidence'],
                emotion_scores=json.dumps(all_scores),
                model_name="j-hartmann/emotion-english-distilroberta-base",
                analysis_version="v1"
            )
            db.add(analysis_record)
            records.append((analysis_record, text, all_scores, sentiment_result))
            
        db.flush()
        
        for analysis_record, text, all_scores, sentiment_result in records:
            stress_data = StressService.calculate_stress(all_scores, sentiment_result['score'], text)
            stress_record = StressSignal(
                analysis_id=analysis_record.id,
                stress_score=stress_data["stress_score"],
                stress_level=stress_data["level"],
                signals_json=json.dumps(stress_data["signals"])
            )
            db.add(stress_record)

            topics_data = TopicService.extract_topics(text)
            for t_data in topics_data:
                t_record = Topic(
                    analysis_id=analysis_record.id,
                    topic_name=t_data["topic"],
                    score=t_data["score"]
                )
                db.add(t_record)

            aspects_data = AspectService.extract_aspects(text, topics_data, all_scores, sentiment_result['score'])
            for a_data in aspects_data:
                a_record = AspectAnalysis(
                    analysis_id=analysis_record.id,
                    aspect=a_data["aspect"],
                    associated_emotion=a_data["associated_emotion"],
                    sentiment=a_data["sentiment"],
                    score=a_data["score"]
                )
                db.add(a_record)
        from api.analytics import invalidate_analytics_cache
        invalidate_analytics_cache(user_id)
        return records
