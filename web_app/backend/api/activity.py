import base64
import io
import json
import os
import tempfile
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

import logging
from database import get_db
from models.models import User, ActivityLog, AgentHeartbeat, NLPAnalysis, StressSignal, Topic, utcnow
from services.auth_service import get_optional_current_user
from services.analysis_service import AnalysisService
from services.whatsapp_service import WhatsAppAlertService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/activity", tags=["activity"])


class ActivityHeartbeat(BaseModel):
    app_name: str = Field(..., max_length=100)
    window_title: Optional[str] = Field(default="", max_length=500)
    category: str = Field(default="other", max_length=50)
    is_idle: bool = False
    screens_count: int = Field(default=1, ge=1)
    active_windows: Optional[List[Dict[str, Any]]] = None


class ActivityLogCreate(BaseModel):
    app_name: str = Field(..., max_length=100)
    window_title: Optional[str] = Field(default="", max_length=500)
    category: str = Field(default="other", max_length=50)
    duration_seconds: int = Field(default=0, ge=0)
    idle_seconds: int = Field(default=0, ge=0)
    notes: Optional[str] = Field(default=None, max_length=2000)


def to_iso_utc(dt: Optional[datetime]) -> Optional[str]:
    """Ensures datetime is explicitly stamped with UTC timezone for unambiguous ISO serialization."""
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def resolve_user_id(db: Session, user: Optional[User]) -> Optional[int]:
    """Resolves active user id or falls back to first registered user for seamless single-user activity sync."""
    if user and user.id:
        return user.id
    first_user = db.query(User).order_by(User.id.asc()).first()
    return first_user.id if first_user else None


def sync_activity_reflection_to_dashboard(
    activity: ActivityLog,
    dominant_emotion: str,
    confidence: float,
    sentiment_score: Optional[float],
    all_scores: Optional[Dict[str, float]],
    db: Session,
    user: Optional[User] = None,
) -> Optional[NLPAnalysis]:
    """
    Propagates an emotional reflection from the activity monitor directly into
    NLPAnalysis and StressSignal tables so the main Dashboard metrics (Stress Signal,
    Average Sentiment, Dominant Emotion, Trends) upgrade in real time.
    """
    if not dominant_emotion:
        return None

    user_id = resolve_user_id(db, user)
    if activity and not activity.user_id and user_id:
        activity.user_id = user_id

    # Normalize sentiment label to lowercase for analytics aggregations
    score = sentiment_score if sentiment_score is not None else 0.0
    if score > 0.05:
        sentiment_label = "positive"
    elif score < -0.05:
        sentiment_label = "negative"
    else:
        sentiment_label = "neutral"

    # Ensure emotion scores map
    scores_dict = all_scores if (all_scores and isinstance(all_scores, dict)) else {}
    dom_lower = dominant_emotion.lower()
    conf = float(confidence) if confidence is not None else 0.85
    if not scores_dict:
        scores_dict = {
            "joy": 0.05, "sadness": 0.05, "anger": 0.05,
            "fear": 0.05, "surprise": 0.05, "disgust": 0.05, "neutral": 0.05
        }
        scores_dict[dom_lower] = round(conf, 2)

    # Calibrate stress signal from emotional reflection
    # Fear and anger indicate high stress arousal (e.g. intense horror/action or distress)
    # Sadness, disgust, surprise indicate moderate stress
    # Joy and neutral indicate low stress
    if dom_lower in ["fear", "anger"]:
        stress_score = round(min(0.98, max(0.68, 0.65 + conf * 0.3)), 2)
        stress_level = "high"
    elif dom_lower in ["sadness", "disgust"]:
        stress_score = round(min(0.64, max(0.42, 0.40 + conf * 0.22)), 2)
        stress_level = "moderate"
    elif dom_lower in ["surprise"]:
        stress_score = round(min(0.60, max(0.40, 0.38 + conf * 0.20)), 2)
        stress_level = "moderate"
    elif dom_lower in ["joy"]:
        stress_score = round(max(0.08, 0.22 - conf * 0.14), 2)
        stress_level = "low"
    else:  # neutral
        stress_score = 0.20
        stress_level = "low"

    source_type = activity.category or "screen_screening"

    # Find existing or create new NLPAnalysis record for this activity
    nlp_record = db.query(NLPAnalysis).filter(
        (NLPAnalysis.source_id == activity.id) |
        (NLPAnalysis.source_reference == f"activity_{activity.id}")
    ).first()

    if not nlp_record:
        nlp_record = NLPAnalysis(
            user_id=user_id,
            source_type=source_type,
            source_id=activity.id,
            source_reference=f"activity_{activity.id}",
            content_origin="USER_AUTHORED",
            sentiment=sentiment_label,
            sentiment_score=round(score, 2),
            dominant_emotion=dom_lower,
            emotion_confidence=round(conf, 2),
            emotion_scores=json.dumps(scores_dict),
            model_name="vision-multimodal-activity",
            analysis_version="v1",
            created_at=activity.created_at or utcnow(),
        )
        db.add(nlp_record)
        db.flush()
    else:
        nlp_record.user_id = user_id
        nlp_record.source_type = source_type
        nlp_record.sentiment = sentiment_label
        nlp_record.sentiment_score = round(score, 2)
        nlp_record.dominant_emotion = dom_lower
        nlp_record.emotion_confidence = round(conf, 2)
        nlp_record.emotion_scores = json.dumps(scores_dict)

    # Sync StressSignal record
    stress_record = db.query(StressSignal).filter(StressSignal.analysis_id == nlp_record.id).first()
    stress_signals_data = [{
        "type": "screen_activity_reflection",
        "emotion": dom_lower,
        "score": stress_score,
        "source": activity.window_title or activity.app_name or source_type
    }]
    if not stress_record:
        stress_record = StressSignal(
            analysis_id=nlp_record.id,
            stress_score=stress_score,
            stress_level=stress_level,
            signals_json=json.dumps(stress_signals_data),
            created_at=activity.created_at or utcnow(),
        )
        db.add(stress_record)
    else:
        stress_record.stress_score = stress_score
        stress_record.stress_level = stress_level
        stress_record.signals_json = json.dumps(stress_signals_data)

    # Sync Topic if window title or notes have descriptive content
    title_text = activity.window_title or activity.notes or ""
    clean_title = title_text.split("(")[0].strip()
    if clean_title and len(clean_title) >= 3 and not any(ign in clean_title.lower() for ign in ["standby", "desktop agent", "screen 1"]):
        topic_name = clean_title[:45]
        existing_topic = db.query(Topic).filter(
            Topic.analysis_id == nlp_record.id,
            Topic.topic_name == topic_name
        ).first()
        if not existing_topic:
            db.add(Topic(
                analysis_id=nlp_record.id,
                topic_name=topic_name,
                score=round(conf, 2)
            ))

    db.commit()
    from api.analytics import invalidate_analytics_cache
    invalidate_analytics_cache(user_id)

    # Trigger WhatsApp alert if stress signal crosses threshold
    try:
        WhatsAppAlertService.check_and_send_stress_alert(
            stress_score=stress_score,
            dominant_emotion=dom_lower,
            source=activity.window_title or activity.app_name or source_type,
            db=db,
            user_id=user_id,
            notes=activity.notes,
        )
    except Exception as e:
        logger.warning("WhatsApp stress alert dispatch skipped: %s", e)

    return nlp_record


class ScreenAnalysisRequest(BaseModel):
    screen_name: str = Field(default="Screen 1", max_length=100)
    window_title: Optional[str] = Field(default="Active Window", max_length=500)
    content_title: Optional[str] = Field(default=None, max_length=500)
    text_content: Optional[str] = Field(default=None, max_length=5000)
    image_base64: Optional[str] = Field(default=None)
    category: str = Field(default="screen_analysis", max_length=50)
    duration_seconds: int = Field(default=5, ge=0)
    save_log: bool = Field(default=False)


@router.post("/heartbeat")
def record_heartbeat(
    req: ActivityHeartbeat,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Called periodically by the desktop agent to report active windows and screen status."""
    heartbeat = db.query(AgentHeartbeat).filter(AgentHeartbeat.id == 1).first()
    if not heartbeat:
        heartbeat = AgentHeartbeat(id=1)
        db.add(heartbeat)

    heartbeat.app_name = req.app_name
    heartbeat.window_title = req.window_title or ""
    heartbeat.category = req.category
    heartbeat.is_idle = req.is_idle
    heartbeat.screens_count = req.screens_count
    heartbeat.active_windows_json = json.dumps(req.active_windows or [])
    heartbeat.last_seen = utcnow()
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning("Heartbeat commit failed: %s", e)
        return {"status": "error", "detail": "locked"}
    return {"status": "ok"}


@router.post("/log")
def log_activity(
    req: ActivityLogCreate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Saves a completed activity duration segment and runs emotion analysis if notes/mood are attached."""
    dominant_emotion = None
    sentiment_score = None

    if req.notes and req.notes.strip():
        try:
            record = AnalysisService.analyze_and_create_record(
                text=req.notes.strip(),
                db=db,
                source_type="desktop_activity",
                content_origin="USER_AUTHORED",
                user_id=current_user.id if current_user else None,
            )
            dominant_emotion = record.dominant_emotion
            sentiment_score = record.sentiment_score
        except Exception:
            pass

    activity = ActivityLog(
        user_id=current_user.id if current_user else None,
        app_name=req.app_name,
        window_title=req.window_title,
        category=req.category,
        duration_seconds=req.duration_seconds,
        idle_seconds=req.idle_seconds,
        dominant_emotion=dominant_emotion,
        sentiment_score=sentiment_score,
        notes=req.notes,
        created_at=utcnow(),
    )
    db.add(activity)

    heartbeat = db.query(AgentHeartbeat).filter(AgentHeartbeat.id == 1).first()
    if not heartbeat:
        heartbeat = AgentHeartbeat(id=1)
        db.add(heartbeat)
    heartbeat.app_name = req.app_name
    heartbeat.window_title = req.window_title or ""
    heartbeat.category = req.category
    heartbeat.last_seen = utcnow()

    db.commit()
    db.refresh(activity)

    if dominant_emotion:
        sync_activity_reflection_to_dashboard(
            activity=activity,
            dominant_emotion=dominant_emotion,
            confidence=0.85,
            sentiment_score=sentiment_score,
            all_scores=None,
            db=db,
            user=current_user,
        )

    return {
        "status": "ok",
        "id": activity.id,
        "emotion": dominant_emotion,
        "sentiment_score": sentiment_score,
    }


@router.post("/analyze-screen")
def analyze_screen(
    req: ScreenAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Analyzes a live screen or webcam frame (facial emotion, visual scene atmosphere, text context, and stress)."""
    face_detected = False
    dominant_emotion = "neutral"
    confidence = 0.85
    sentiment_label = "Neutral"
    sentiment_score = 0.0
    all_scores: Dict[str, float] = {"neutral": 0.85}
    analysis_mode = "screen"

    # 1. Try facial emotion analysis if an image frame is sent
    tmp_path = None
    if req.image_base64 and len(req.image_base64) > 100:
        try:
            clean_b64 = req.image_base64
            if "," in clean_b64:
                clean_b64 = clean_b64.split(",", 1)[1]
            img_bytes = base64.b64decode(clean_b64)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
                tmp.write(img_bytes)
                tmp_path = tmp.name

            try:
                from app.services.image_processor import ImageProcessor
                processor = ImageProcessor()
                face_result = processor.detect_emotion(tmp_path, enforce_detection=False)
                if face_result.get("success") and face_result.get("face_detected", True):
                    face_detected = True
                    dominant_emotion = face_result.get("dominant_emotion", "neutral")
                    all_scores = face_result.get("emotions", {})
                    confidence = float(face_result.get("confidence", 0.85))
                    analysis_mode = "facial_detection"

                # 2. Cinematic Visual Scene Mood Fallback when face is absent or neutral
                if not face_detected or dominant_emotion == "neutral":
                    scene_result = processor.analyze_scene_mood(tmp_path)
                    if scene_result.get("success") and scene_result.get("dominant_emotion") != "neutral":
                        dominant_emotion = scene_result.get("dominant_emotion", dominant_emotion)
                        all_scores = scene_result.get("emotions", all_scores)
                        confidence = float(scene_result.get("confidence", confidence))
                        analysis_mode = "visual_scene_mood"
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception:
            pass

    # 3. Analyze trailer title or text content (if no face detected or to contextualize)
    analysis_text = req.content_title or req.text_content
    if not analysis_text and req.window_title:
        title_lower = req.window_title.lower()
        if not any(generic in title_lower for generic in ["active window", "live screen analysis stream", "desktop agent is not connected"]):
            analysis_text = req.window_title

    if analysis_text and (not face_detected or dominant_emotion == "neutral"):
        try:
            record = AnalysisService.analyze_and_create_record(
                text=analysis_text[:2000],
                db=db,
                source_type="screen_analysis",
                content_origin="USER_AUTHORED",
                user_id=current_user.id if current_user else None,
            )
            if record.dominant_emotion and record.dominant_emotion != "neutral":
                dominant_emotion = record.dominant_emotion
                confidence = record.emotion_confidence
                sentiment_label = record.sentiment
                sentiment_score = record.sentiment_score
                all_scores = json.loads(record.emotion_scores) if record.emotion_scores else {}
                analysis_mode = "nlp_context"
        except Exception:
            pass

    # Map dominant emotion to sentiment score if still Neutral
    if sentiment_label == "Neutral":
        if dominant_emotion in ["joy"]:
            sentiment_label = "Positive"
            sentiment_score = confidence
        elif dominant_emotion in ["fear", "anger", "sadness", "disgust"]:
            sentiment_label = "Negative"
            sentiment_score = -confidence
        elif dominant_emotion in ["surprise"]:
            sentiment_label = "Elevated"
            sentiment_score = 0.25

    # Only record an ActivityLog entry if save_log was explicitly requested, OR if a non-neutral emotion was detected!
    is_emotion_peak = dominant_emotion in ["joy", "fear", "surprise", "anger", "sadness", "disgust"]
    logged_id = None
    if req.save_log or is_emotion_peak:
        notes_str = f"Live screening: {dominant_emotion.capitalize()} ({analysis_mode})"
        if req.content_title:
            notes_str = f"{req.content_title} ({dominant_emotion})"

        activity = ActivityLog(
            user_id=current_user.id if current_user else None,
            app_name=req.screen_name,
            window_title=req.content_title or req.window_title,
            category=req.category,
            duration_seconds=req.duration_seconds,
            idle_seconds=0,
            dominant_emotion=dominant_emotion,
            sentiment_score=sentiment_score,
            notes=notes_str,
            created_at=utcnow(),
        )
        db.add(activity)
        db.commit()
        db.refresh(activity)
        logged_id = activity.id

        # Propagate emotional reflection directly into dashboard metrics
        sync_activity_reflection_to_dashboard(
            activity=activity,
            dominant_emotion=dominant_emotion,
            confidence=confidence,
            sentiment_score=sentiment_score,
            all_scores=all_scores,
            db=db,
            user=current_user,
        )

    # Also update heartbeat to indicate screen streaming is active
    heartbeat = db.query(AgentHeartbeat).filter(AgentHeartbeat.id == 1).first()
    if not heartbeat:
        heartbeat = AgentHeartbeat(id=1)
        db.add(heartbeat)
    heartbeat.app_name = req.screen_name
    heartbeat.window_title = req.content_title or req.window_title or "Live Screening Active"
    heartbeat.category = req.category
    heartbeat.last_seen = utcnow()

    db.commit()

    return {
        "status": "ok",
        "face_detected": face_detected,
        "dominant_emotion": dominant_emotion,
        "confidence": confidence,
        "sentiment_label": sentiment_label,
        "sentiment_score": sentiment_score,
        "all_scores": all_scores,
        "screen_name": req.screen_name,
        "window_title": req.content_title or req.window_title,
        "analysis_mode": analysis_mode,
        "logged_id": logged_id,
        "created_at": to_iso_utc(utcnow()),
    }


@router.delete("/clear/all")
def clear_all_activities(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Deletes all activity history records and cleans up linked dashboard reflections."""
    query = db.query(ActivityLog)
    if current_user:
        query = query.filter((ActivityLog.user_id == current_user.id) | (ActivityLog.user_id.is_(None)))
    
    activity_ids = [a.id for a in query.all()]
    if activity_ids:
        analyses = db.query(NLPAnalysis.id).filter(
            (NLPAnalysis.source_id.in_(activity_ids)) |
            (NLPAnalysis.source_reference.in_([f"activity_{i}" for i in activity_ids]))
        ).all()
        analysis_ids = [a[0] for a in analyses]
        if analysis_ids:
            db.query(StressSignal).filter(StressSignal.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
            db.query(Topic).filter(Topic.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
            db.query(NLPAnalysis).filter(NLPAnalysis.id.in_(analysis_ids)).delete(synchronize_session=False)

    count = query.delete(synchronize_session=False)
    db.commit()
    from api.analytics import invalidate_analytics_cache
    invalidate_analytics_cache(current_user.id if current_user else None)
    return {"status": "ok", "deleted_count": count}


@router.delete("/{activity_id}")
def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Deletes a single activity history record by id and removes linked dashboard reflection."""
    query = db.query(ActivityLog).filter(ActivityLog.id == activity_id)
    if current_user:
        query = query.filter((ActivityLog.user_id == current_user.id) | (ActivityLog.user_id.is_(None)))
    item = query.first()
    if not item:
        raise HTTPException(status_code=404, detail="Activity item not found")

    # Clean up linked NLP analysis, stress signal, and topic records
    analyses = db.query(NLPAnalysis.id).filter(
        (NLPAnalysis.source_id == activity_id) |
        (NLPAnalysis.source_reference == f"activity_{activity_id}")
    ).all()
    analysis_ids = [a[0] for a in analyses]
    if analysis_ids:
        db.query(StressSignal).filter(StressSignal.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
        db.query(Topic).filter(Topic.analysis_id.in_(analysis_ids)).delete(synchronize_session=False)
        db.query(NLPAnalysis).filter(NLPAnalysis.id.in_(analysis_ids)).delete(synchronize_session=False)

    db.delete(item)
    db.commit()
    from api.analytics import invalidate_analytics_cache
    invalidate_analytics_cache(current_user.id if current_user else None)
    return {"status": "ok", "deleted_id": activity_id}


@router.get("/status")
def get_activity_status(db: Session = Depends(get_db)):
    """Checks whether the desktop agent is currently active, what app is in foreground, and active windows."""
    heartbeat = db.query(AgentHeartbeat).filter(AgentHeartbeat.id == 1).first()
    is_online = False
    if heartbeat and heartbeat.last_seen:
        diff = (utcnow() - heartbeat.last_seen).total_seconds()
        is_online = diff <= 60

    active_windows = []
    if heartbeat and heartbeat.active_windows_json:
        try:
            active_windows = json.loads(heartbeat.active_windows_json)
        except Exception:
            active_windows = []

    if not heartbeat or not is_online:
        return {
            "is_online": False,
            "app_name": "Offline",
            "window_title": "Desktop agent is not connected",
            "category": "offline",
            "screens_count": 1,
            "active_windows": [],
            "is_idle": False,
            "last_seen": to_iso_utc(heartbeat.last_seen) if heartbeat and heartbeat.last_seen else None,
        }

    return {
        "is_online": True,
        "app_name": heartbeat.app_name,
        "window_title": heartbeat.window_title,
        "category": heartbeat.category,
        "screens_count": heartbeat.screens_count or 1,
        "active_windows": active_windows,
        "is_idle": heartbeat.is_idle,
        "last_seen": to_iso_utc(heartbeat.last_seen),
    }


_ACTIVITY_CACHE_TTL = 20.0
_ACTIVITY_CACHE: dict[tuple, tuple[float, list]] = {}
_ACTIVITY_CACHE_LOCK = threading.Lock()


def invalidate_activity_cache(user_id: Optional[int] = None) -> None:
    with _ACTIVITY_CACHE_LOCK:
        if user_id is None:
            _ACTIVITY_CACHE.clear()
        else:
            for k in [k for k in _ACTIVITY_CACHE if k[0] == user_id]:
                _ACTIVITY_CACHE.pop(k, None)


@router.get("/recent")
def get_recent_activities(
    limit: int = 30,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Retrieves recent activity history and tool analyses."""
    uid = current_user.id if current_user else None
    use_cache = "PYTEST_CURRENT_TEST" not in os.environ
    cache_key = (uid, limit)
    if use_cache:
        now_m = time.monotonic()
        with _ACTIVITY_CACHE_LOCK:
            entry = _ACTIVITY_CACHE.get(cache_key)
            if entry is not None and (now_m - entry[0]) < _ACTIVITY_CACHE_TTL:
                return entry[1]

    query = db.query(
        ActivityLog.id,
        ActivityLog.app_name,
        ActivityLog.window_title,
        ActivityLog.category,
        ActivityLog.duration_seconds,
        ActivityLog.idle_seconds,
        ActivityLog.dominant_emotion,
        ActivityLog.sentiment_score,
        ActivityLog.notes,
        ActivityLog.created_at,
    )
    if current_user:
        query = query.filter((ActivityLog.user_id == current_user.id) | (ActivityLog.user_id.is_(None)))
    activities = query.order_by(desc(ActivityLog.created_at)).limit(limit).all()

    results = [
        {
            "id": a_id,
            "app_name": app_name,
            "window_title": window_title,
            "category": category,
            "duration_seconds": duration_seconds,
            "idle_seconds": idle_seconds,
            "dominant_emotion": dominant_emotion,
            "sentiment_score": sentiment_score,
            "notes": notes,
            "created_at": to_iso_utc(created_at),
        }
        for a_id, app_name, window_title, category, duration_seconds, idle_seconds, dominant_emotion, sentiment_score, notes, created_at in activities
    ]

    # Include recent standalone NLP analyses from tools (image, audio, youtube, comparison, manual text)
    nlp_query = db.query(
        NLPAnalysis.id,
        NLPAnalysis.source_type,
        NLPAnalysis.source_reference,
        NLPAnalysis.dominant_emotion,
        NLPAnalysis.sentiment_score,
        NLPAnalysis.created_at,
    ).filter(
        NLPAnalysis.journal_entry_id.is_(None),
        (NLPAnalysis.source_reference.is_(None) | (~NLPAnalysis.source_reference.like("activity_%")))
    )
    if current_user:
        nlp_query = nlp_query.filter((NLPAnalysis.user_id == current_user.id) | (NLPAnalysis.user_id.is_(None)))
    nlp_records = nlp_query.order_by(desc(NLPAnalysis.created_at)).limit(limit).all()

    tool_titles = {
        "image_analysis": "Image Analysis",
        "image": "Image Analysis",
        "audio": "Audio Analysis",
        "youtube_video": "YouTube Video",
        "youtube_channel": "YouTube Channel",
        "youtube_live": "YouTube Live Chat",
        "comparison": "Comparison Tool",
        "manual_text": "Manual Text",
    }

    for nlp_id, source_type, source_reference, dominant_emotion, sentiment_score, created_at in nlp_records:
        title = tool_titles.get(source_type, source_type.replace("_", " ").title())
        ref = source_reference or title
        results.append({
            "id": f"nlp_{nlp_id}",
            "app_name": title,
            "window_title": ref,
            "category": source_type,
            "duration_seconds": 0,
            "idle_seconds": 0,
            "dominant_emotion": dominant_emotion,
            "sentiment_score": sentiment_score,
            "notes": f"{title}: {dominant_emotion.capitalize() if dominant_emotion else 'Neutral'}",
            "created_at": to_iso_utc(created_at),
        })

    results.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    final_results = results[:limit]
    if use_cache:
        with _ACTIVITY_CACHE_LOCK:
            if len(_ACTIVITY_CACHE) > 500:
                _ACTIVITY_CACHE.clear()
            _ACTIVITY_CACHE[cache_key] = (time.monotonic(), final_results)
    return final_results


@router.get("/stats")
def get_activity_stats(
    days: int = 7,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Aggregates active time, categories, top applications, and correlated emotions."""
    since = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    query = db.query(ActivityLog).filter(ActivityLog.created_at >= since)
    if current_user:
        query = query.filter((ActivityLog.user_id == current_user.id) | (ActivityLog.user_id.is_(None)))

    activities = query.all()

    total_active_seconds = sum(a.duration_seconds for a in activities)
    total_idle_seconds = sum(a.idle_seconds for a in activities)

    category_time: Dict[str, int] = {}
    app_time: Dict[str, int] = {}
    emotions_count: Dict[str, int] = {}

    for a in activities:
        category_time[a.category] = category_time.get(a.category, 0) + a.duration_seconds
        app_time[a.app_name] = app_time.get(a.app_name, 0) + a.duration_seconds
        if a.dominant_emotion:
            emotions_count[a.dominant_emotion] = emotions_count.get(a.dominant_emotion, 0) + 1

    top_apps = sorted([{"app": k, "seconds": v} for k, v in app_time.items()], key=lambda x: x["seconds"], reverse=True)[:8]

    return {
        "period_days": days,
        "total_active_seconds": total_active_seconds,
        "total_idle_seconds": total_idle_seconds,
        "categories": category_time,
        "top_apps": top_apps,
        "emotions": emotions_count,
        "total_entries": len(activities),
    }
