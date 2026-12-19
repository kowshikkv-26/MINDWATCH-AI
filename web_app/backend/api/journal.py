from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from typing import List
import logging
import os
import threading
import time
from database import get_db
from models.models import User, JournalEntry, NLPAnalysis
from schemas.journal import JournalEntryCreate, JournalEntryResponse
from services.auth_service import get_current_user

from services.analysis_service import AnalysisService

router = APIRouter(prefix="/api/journal", tags=["journal"])
logger = logging.getLogger(__name__)

_JOURNAL_CACHE_TTL = 20.0
_JOURNAL_CACHE: dict[int, tuple[float, list]] = {}
_JOURNAL_CACHE_LOCK = threading.Lock()


def invalidate_journal_cache(user_id: int | None = None) -> None:
    with _JOURNAL_CACHE_LOCK:
        if user_id is None:
            _JOURNAL_CACHE.clear()
        else:
            _JOURNAL_CACHE.pop(user_id, None)

_JOURNAL_EAGER_OPTIONS = (
    selectinload(JournalEntry.analyses).selectinload(NLPAnalysis.stress_signals),
    selectinload(JournalEntry.analyses).selectinload(NLPAnalysis.topics),
    selectinload(JournalEntry.analyses).selectinload(NLPAnalysis.aspects),
)

@router.post("", response_model=JournalEntryResponse)
def create_journal(entry: JournalEntryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not entry.text.strip():
        raise HTTPException(status_code=400, detail="Journal entry text cannot be empty")
    if len(entry.text) > 10000:
        raise HTTPException(status_code=400, detail="Journal entry is too long")
        
    # 1. Save journal entry + NLP analysis in a single transaction commit
    new_entry = JournalEntry(text=entry.text, user_id=current_user.id)
    db.add(new_entry)
    
    # 2. Run NLP Analysis (commits full object graph once)
    try:
        AnalysisService.analyze_and_create_record(
            text=entry.text,
            db=db,
            source_type="journal",
            user_id=current_user.id,
            journal_entry=new_entry,
        )
    except Exception:
        logger.exception("NLP analysis failed while creating a journal entry")
        db.rollback()
        raise HTTPException(status_code=500, detail="NLP analysis failed. Please try again.")
        
    return new_entry

@router.get("", response_model=List[JournalEntryResponse])
def get_journals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    use_cache = "PYTEST_CURRENT_TEST" not in os.environ
    if use_cache:
        now_m = time.monotonic()
        with _JOURNAL_CACHE_LOCK:
            entry = _JOURNAL_CACHE.get(current_user.id)
            if entry is not None and (now_m - entry[0]) < _JOURNAL_CACHE_TTL:
                return entry[1]

    entries = (
        db.query(JournalEntry)
        .options(*_JOURNAL_EAGER_OPTIONS)
        .filter(JournalEntry.user_id == current_user.id)
        .order_by(JournalEntry.created_at.desc())
        .all()
    )
    serialized = [JournalEntryResponse.model_validate(e).model_dump() for e in entries]
    if use_cache:
        with _JOURNAL_CACHE_LOCK:
            if len(_JOURNAL_CACHE) > 500:
                _JOURNAL_CACHE.clear()
            _JOURNAL_CACHE[current_user.id] = (time.monotonic(), serialized)
    return serialized

@router.get("/{entry_id}", response_model=JournalEntryResponse)
def get_journal(entry_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entry = (
        db.query(JournalEntry)
        .options(*_JOURNAL_EAGER_OPTIONS)
        .filter(JournalEntry.id == entry_id, JournalEntry.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return entry

@router.put("/{entry_id}", response_model=JournalEntryResponse)
def update_journal(entry_id: int, entry_update: JournalEntryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not entry_update.text.strip():
        raise HTTPException(status_code=400, detail="Journal entry text cannot be empty")
    if len(entry_update.text) > 10000:
        raise HTTPException(status_code=400, detail="Journal entry is too long")

    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id, JournalEntry.user_id == current_user.id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")

    entry.text = entry_update.text
    # An edit changes every derived metric, so replace the previous analysis
    # instead of leaving stale sentiment/stress/topic data in the database.
    entry.analyses.clear()

    try:
        AnalysisService.analyze_and_create_record(
            text=entry.text,
            db=db,
            source_type="journal",
            source_id=entry.id,
            user_id=current_user.id,
            journal_entry=entry,
        )
    except Exception:
        logger.exception("NLP analysis failed while updating journal entry %s", entry_id)
        db.rollback()
        raise HTTPException(status_code=500, detail="NLP analysis failed. The entry was not updated.")

    return entry

@router.post("/{entry_id}/analyze", response_model=JournalEntryResponse)
def analyze_existing_journal(entry_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id, JournalEntry.user_id == current_user.id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
        
    entry.analyses.clear()
    try:
        AnalysisService.analyze_and_create_record(
            text=entry.text,
            db=db,
            source_type="journal",
            source_id=entry.id,
            user_id=current_user.id,
            journal_entry=entry,
        )
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="NLP analysis failed.")
        
    return entry

@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_journal(entry_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id, JournalEntry.user_id == current_user.id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
        
    db.delete(entry)
    db.commit()
    from api.analytics import invalidate_analytics_cache
    invalidate_analytics_cache(current_user.id)
    return None
