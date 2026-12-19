import logging
import sys
import tempfile
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text as sql_text

# Ensure both the repository root and backend package directory are importable
# when launched as `uvicorn web_app.backend.main:app` from the repository root.
backend_dir = Path(__file__).resolve().parent
proj_root = backend_dir.parent.parent
for import_path in (str(backend_dir), str(proj_root)):
    if import_path not in sys.path:
        sys.path.insert(0, import_path)

from app.services.emotion_analyzer import get_emotion_analyzer
from app.services.youtube_service import YouTubeService

from api import auth, journal, analytics, assistant, reports, activity, alerts, consultants
from config import settings
from database import Base, engine, get_db
from sqlalchemy.orm import Session
from services.analysis_service import AnalysisService
import json
from models.models import User, NLPAnalysis, StressSignal, Topic
from services.auth_service import get_current_user
from services.sentiment_service import SentimentService
from services.stress_service import StressService
from services.whatsapp_service import WhatsAppAlertService

logger = logging.getLogger(__name__)
# One shared model instance is used by startup, journal analysis, and tools.
analyzer = get_emotion_analyzer()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Prepare tables, indexes, and warm the model without blocking server startup."""
    Base.metadata.create_all(bind=engine)

    def warm_and_index():
        try:
            index_stmts = (
                "CREATE INDEX IF NOT EXISTS ix_nlp_user_created ON nlp_analyses (user_id, created_at)",
                "CREATE INDEX IF NOT EXISTS ix_journal_user_created ON journal_entries (user_id, created_at)",
                "CREATE INDEX IF NOT EXISTS ix_stress_analysis_id ON stress_signals (analysis_id)",
                "CREATE INDEX IF NOT EXISTS ix_topics_analysis_id ON topics (analysis_id)",
                "CREATE INDEX IF NOT EXISTS ix_aspects_analysis_id ON aspect_analyses (analysis_id)",
                "CREATE INDEX IF NOT EXISTS ix_conv_user_updated ON conversations (user_id, updated_at)",
                "CREATE INDEX IF NOT EXISTS ix_convmsg_conv_id ON conversation_messages (conversation_id)",
            )
            with engine.begin() as conn:
                for stmt in index_stmts:
                    conn.execute(sql_text(stmt))
        except Exception:
            logger.exception("Unable to ensure runtime database indexes")

        try:
            analyzer.load_model()
        except Exception:
            # Keep the API available so authentication and non-NLP screens can
            # show useful errors; individual analysis calls report failures.
            logger.exception("Unable to preload the emotion model")

    threading.Thread(target=warm_and_index, name="mindwatch-model-warmup", daemon=True).start()
    yield


app = FastAPI(title="MINDWATCH AI API", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=500)

# Restrict browser origins to the configured local/development/production frontends.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=(settings.CORS_ORIGIN_REGEX or None),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(journal.router)
app.include_router(analytics.router)
app.include_router(assistant.router)
app.include_router(reports.router)
app.include_router(activity.router)
app.include_router(alerts.router)
app.include_router(consultants.router)

class TextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    source_type: str = "manual_text"

class TextsRequest(BaseModel):
    texts: List[str] = Field(min_length=1, max_length=1000)

class YoutubeVideoRequest(BaseModel):
    url_or_id: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=100, ge=1, le=500)

class YoutubeLiveRequest(BaseModel):
    url_or_id: str = Field(min_length=1, max_length=500)
    max_results: int = Field(default=50, ge=1, le=2000)
    page_token: str | None = None

class YoutubeChannelRequest(BaseModel):
    url_or_id: str = Field(min_length=1, max_length=500)
    max_videos: int = Field(default=5, ge=1, le=25)
    comments_per_video: int = Field(default=20, ge=1, le=100)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "MINDWATCH AI API is running"}


@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": analyzer.is_loaded()}


@app.post("/analyze/text")
def analyze_text(req: TextRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
        
    try:
        from models.models import JournalEntry
        if req.source_type == "journal":
            new_entry = JournalEntry(text=req.text, user_id=current_user.id)
            db.add(new_entry)
            record = AnalysisService.analyze_and_create_record(
                text=req.text,
                db=db,
                source_type="journal",
                content_origin="USER_AUTHORED",
                user_id=current_user.id,
                journal_entry=new_entry,
            )
        else:
            record = AnalysisService.analyze_and_create_record(
                text=req.text,
                db=db,
                source_type=req.source_type,
                content_origin="USER_AUTHORED",
                user_id=current_user.id,
            )
        stress_score = record.stress_signals.stress_score if record.stress_signals else 0.0
        stress_level = record.stress_signals.stress_level if record.stress_signals else "low"
        alert_record = getattr(record, "_alert_record", None)
        return {
            "emotion": record.dominant_emotion,
            "confidence": record.emotion_confidence,
            "all_scores": json.loads(record.emotion_scores),
            "sentiment_label": record.sentiment,
            "sentiment_score": record.sentiment_score,
            "stress_score": stress_score,
            "stress_level": stress_level,
            "pss10_score": StressService.to_pss10_score(stress_score),
            "alert_triggered": bool(alert_record),
            "alert_status": alert_record.status if alert_record else None,
            "alert_provider": alert_record.provider if alert_record else None,
        }
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/texts")
def analyze_texts(req: TextsRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        analysis_results = analyzer.analyze_batch(req.texts)
        AnalysisService.create_records_from_batch(
            texts=req.texts,
            analysis_results=analysis_results,
            db=db,
            source_type="comparison",
            content_origin="MIXED",
            user_id=current_user.id,
        )
        db.commit()
        return [
            {
                "emotion": res.get("emotion", "neutral"),
                "confidence": res.get("confidence", 0.0),
                "all_scores": res.get("all_scores", {}),
            }
            for res in analysis_results
        ]
    except Exception:
        logger.exception("analyze_texts failed")
        raise HTTPException(status_code=500, detail="Analysis failed")

@app.post("/analyze/youtube-video")
def analyze_youtube_video(req: YoutubeVideoRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    yt_service = YouTubeService()
    if not yt_service.validate_connection():
        raise HTTPException(status_code=500, detail="YouTube API key is invalid or missing.")
    
    video_id = yt_service.extract_video_id(req.url_or_id)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL or ID.")
    
    try:
        comments, metadata = yt_service.get_video_comments(video_id, max_results=req.max_results)
        if not comments:
            return {"metadata": metadata, "comments": [], "analysis": []}
            
        texts = [c['text'] for c in comments]
        analysis_results = analyzer.analyze_batch(texts)
        AnalysisService.create_records_from_batch(texts=texts, analysis_results=analysis_results, db=db, source_type="youtube_video", source_reference=video_id, content_origin="EXTERNAL_CONTENT", user_id=current_user.id)
        db.commit()
        
        # Merge comments with analysis
        for i, comment in enumerate(comments):
            comment['emotion_analysis'] = analysis_results[i]
            
        return {
            "metadata": metadata,
            "comments": comments
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("Social analysis request failed")
        raise HTTPException(status_code=500, detail="The social analysis provider could not complete the request.")

@app.post("/analyze/youtube-live")
def analyze_youtube_live(req: YoutubeLiveRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    yt_service = YouTubeService()
    if not yt_service.validate_connection():
        raise HTTPException(status_code=500, detail="YouTube API key is invalid or missing.")
    
    video_id = yt_service.extract_video_id(req.url_or_id)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL or ID.")
        
    try:
        messages, next_token = yt_service.get_live_chat_messages(video_id, max_results=req.max_results, page_token=req.page_token)
        if not messages:
            return {"messages": [], "next_page_token": next_token}
            
        texts = [m['text'] for m in messages]
        analysis_results = analyzer.analyze_batch(texts)
        
        # We save this as EXTERNAL_CONTENT as these are other people's chats.
        AnalysisService.create_records_from_batch(
            texts=texts,
            analysis_results=analysis_results,
            db=db,
            source_type="youtube_live",
            source_reference=video_id,
            content_origin="EXTERNAL_CONTENT",
            user_id=current_user.id
        )
        db.commit()
        
        for i, msg in enumerate(messages):
            msg['emotion_analysis'] = analysis_results[i]
            
        return {
            "messages": messages,
            "next_page_token": next_token
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("YouTube live analysis failed")
        raise HTTPException(status_code=500, detail="Failed to fetch live chat messages.")

@app.post("/analyze/youtube-channel")
def analyze_youtube_channel(req: YoutubeChannelRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    yt_service = YouTubeService()
    if not yt_service.validate_connection():
        raise HTTPException(status_code=500, detail="YouTube API credentials invalid.")
        
    channel_id = yt_service.extract_channel_id(req.url_or_id)
    if not channel_id:
        channel_id = req.url_or_id.strip()
        
    try:
        channel_details = yt_service.get_channel_details(channel_id)
        if not channel_details:
            raise HTTPException(status_code=404, detail="Channel not found.")
            
        videos = yt_service.get_channel_videos(channel_id, max_results=req.max_videos)
        if not videos:
            return {"channel_details": channel_details, "videos": []}
            
        all_videos_data = []
        
        for video in videos:
            vid_id = video['id']
            try:
                comments, meta = yt_service.get_video_comments(vid_id, max_results=req.comments_per_video)
                if comments:
                    texts = [c['text'] for c in comments]
                    analysis_results = analyzer.analyze_batch(texts)
                    
                    AnalysisService.create_records_from_batch(
                        texts=texts,
                        analysis_results=analysis_results,
                        db=db,
                        source_type="youtube_channel",
                        source_reference=vid_id,
                        content_origin="EXTERNAL_CONTENT",
                        user_id=current_user.id
                    )
                    db.commit()
                    
                    for i, comment in enumerate(comments):
                        comment['emotion_analysis'] = analysis_results[i]
                        
                    all_videos_data.append({
                        "video": video,
                        "metadata": meta,
                        "comments": comments
                    })
            except Exception:
                pass
                
        return {
            "channel_details": channel_details,
            "videos_data": all_videos_data
        }
    except HTTPException:
        raise
    except Exception:
        logger.exception("Social analysis request failed")
        raise HTTPException(status_code=500, detail="The social analysis provider could not complete the request.")

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
AUDIO_SUFFIXES = {".wav", ".mp3", ".ogg", ".m4a", ".webm"}
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


async def _save_upload(file: UploadFile, allowed_suffixes: set[str], kind: str) -> Path:
    """Validate an upload and copy it to a collision-free temporary path."""
    original_name = Path(file.filename or "").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in allowed_suffixes:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported {kind} file type. Allowed: {', '.join(sorted(allowed_suffixes))}.",
        )

    temp_path: Path | None = None
    total_bytes = 0
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as buffer:
            temp_path = Path(buffer.name)
            while chunk := await file.read(1024 * 1024):
                total_bytes += len(chunk)
                if total_bytes > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail=f"{kind.title()} file is too large (25 MB maximum).")
                buffer.write(chunk)
        if total_bytes == 0:
            raise HTTPException(status_code=400, detail=f"{kind.title()} file is empty.")
        return temp_path
    except Exception:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        raise


@app.post("/analyze/audio")
async def analyze_audio(file: UploadFile = File(...), db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    temp_file = await _save_upload(file, AUDIO_SUFFIXES, "audio")
    try:
        from app.services.audio_processor import AudioProcessor

        text = AudioProcessor().transcribe_audio(str(temp_file))
        if text.startswith("[Error"):
            raise HTTPException(status_code=400, detail=f"Audio error: {text}")
            
        if not text.strip():
            raise HTTPException(status_code=400, detail="No speech could be detected in the audio recording.")

        from models.models import JournalEntry
        new_entry = JournalEntry(text=text, user_id=current_user.id)
        db.add(new_entry)
        db.flush()

        record = AnalysisService.analyze_and_create_record(
            text=text,
            db=db,
            source_type="audio",
            source_id=new_entry.id,
            content_origin="USER_AUTHORED",
            user_id=current_user.id
        )
        db.commit()
        stress_score = record.stress_signals.stress_score if record.stress_signals else 0.0
        stress_level = record.stress_signals.stress_level if record.stress_signals else "low"
        alert_record = getattr(record, "_alert_record", None)
        
        return {
            "transcription": text,
            "analysis": {
                "emotion": record.dominant_emotion,
                "confidence": record.emotion_confidence,
                "all_scores": json.loads(record.emotion_scores),
                "sentiment_label": record.sentiment,
                "sentiment_score": record.sentiment_score,
                "stress_score": stress_score,
                "stress_level": stress_level,
                "pss10_score": StressService.to_pss10_score(stress_score),
                "alert_triggered": bool(alert_record),
                "alert_status": alert_record.status if alert_record else None,
                "alert_provider": alert_record.provider if alert_record else None,
            }
        }
    except HTTPException:
        raise
    except (RuntimeError, ImportError, ModuleNotFoundError) as exc:
        logger.exception("Audio analysis dependency failure")
        raise HTTPException(status_code=503, detail=f"Audio analysis unavailable: {exc}")
    except Exception:
        logger.exception("Audio analysis failed")
        raise HTTPException(status_code=500, detail="Audio analysis failed. Please try another file.")
    finally:
        temp_file.unlink(missing_ok=True)


@app.post("/analyze/image")
async def analyze_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    temp_file = await _save_upload(file, IMAGE_SUFFIXES, "image")
    try:
        from app.services.image_processor import ImageProcessor

        result = ImageProcessor().detect_emotion(str(temp_file), enforce_detection=True)
        if not result.get("success"):
            error = str(result.get("error", ""))
            if "No face detected" in error:
                detail = "No face detected in the image. Please try another image with a clear view of a face."
            else:
                detail = "Image analysis failed. Please upload a clear JPG, PNG, or WebP image containing a face."
            raise HTTPException(status_code=400, detail=detail)

        # Persist emotion reflection and stress signal into database
        dominant_emotion = str(result.get("dominant_emotion", "neutral")).lower()
        confidence = float(result.get("confidence", 0.85))
        raw_emotions = result.get("emotions", {})
        
        # Normalize emotion scores to 0.0 - 1.0 range
        has_percentage = any(float(v) > 1.0 for v in raw_emotions.values()) if raw_emotions else False
        normalized_emotions = {
            k: float(v) / 100.0 if has_percentage else float(v)
            for k, v in raw_emotions.items()
        } if raw_emotions else {dominant_emotion: confidence}
        
        # Calculate sentiment score
        sentiment_result = SentimentService.calculate_sentiment(normalized_emotions)
        sentiment_label = sentiment_result.get("sentiment", "neutral")
        sentiment_score = sentiment_result.get("score", 0.0)

        # Calibrate stress signal score and level from facial emotion
        if dominant_emotion in ["fear", "anger"]:
            stress_score = round(min(0.98, max(0.68, 0.65 + confidence * 0.3)), 2)
            stress_level = "high"
        elif dominant_emotion in ["sadness", "disgust"]:
            stress_score = round(min(0.64, max(0.42, 0.40 + confidence * 0.22)), 2)
            stress_level = "moderate"
        elif dominant_emotion in ["surprise"]:
            stress_score = round(min(0.60, max(0.40, 0.38 + confidence * 0.20)), 2)
            stress_level = "moderate"
        elif dominant_emotion in ["joy"]:
            stress_score = round(max(0.08, 0.22 - confidence * 0.14), 2)
            stress_level = "low"
        else:  # neutral
            stress_score = 0.20
            stress_level = "low"

        filename_clean = file.filename or "image_upload"
        analysis_record = NLPAnalysis(
            user_id=current_user.id,
            source_type="image_analysis",
            source_reference=filename_clean,
            content_origin="USER_AUTHORED",
            sentiment=sentiment_label,
            sentiment_score=sentiment_score,
            dominant_emotion=dominant_emotion,
            emotion_confidence=confidence,
            emotion_scores=json.dumps(normalized_emotions),
            model_name="deepface-facial-analysis",
            analysis_version="v1",
        )
        db.add(analysis_record)
        db.flush()

        stress_record = StressSignal(
            analysis_id=analysis_record.id,
            stress_score=stress_score,
            stress_level=stress_level,
            signals_json=json.dumps([{
                "type": "facial_emotion_signal",
                "emotion": dominant_emotion,
                "score": stress_score,
                "source": filename_clean,
            }]),
        )
        db.add(stress_record)

        topic_record = Topic(
            analysis_id=analysis_record.id,
            topic_name=f"Image ({dominant_emotion.capitalize()})",
            score=round(confidence, 2),
        )
        db.add(topic_record)
        db.commit()
        from api.analytics import invalidate_analytics_cache
        invalidate_analytics_cache(current_user.id)

        # Send automatic stress alert if threshold >= configured threshold (default 0.68)
        alert_record = None
        try:
            alert_record = WhatsAppAlertService.check_and_send_stress_alert(
                stress_score=stress_score,
                dominant_emotion=dominant_emotion,
                source="image_analysis",
                db=db,
                user_id=current_user.id,
                notes=f"Facial Emotion Analysis ({filename_clean})",
            )
        except Exception:
            logger.exception("Image analysis alert dispatch failed")

        result["sentiment_label"] = sentiment_label
        result["sentiment_score"] = sentiment_score
        result["stress_score"] = stress_score
        result["stress_level"] = stress_level
        result["pss10_score"] = StressService.to_pss10_score(stress_score)
        result["alert_triggered"] = bool(alert_record)
        result["alert_status"] = alert_record.status if alert_record else None
        return result
    except HTTPException:
        raise
    except (RuntimeError, ImportError, ModuleNotFoundError) as exc:
        logger.exception("Image analysis dependency failure")
        raise HTTPException(
            status_code=503,
            detail="Facial emotion image analysis requires optional DeepFace/vision dependencies on this server.",
        )
    except Exception:
        logger.exception("Image analysis failed")
        raise HTTPException(status_code=500, detail="Image analysis failed. Please try another image.")
    finally:
        temp_file.unlink(missing_ok=True)
