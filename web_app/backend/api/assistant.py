from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models.models import User, Conversation, ConversationMessage
from services.auth_service import get_current_user
from services.assistant_service import AssistantService
from schemas.assistant import ChatRequest, ChatResponse, ConversationResponse, ConversationMessageResponse
import logging
import time
import threading

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/assistant", tags=["assistant"])
assistant_service = AssistantService()

# Simple in-memory rate limiting dictionary (user_id -> last_request_time)
# In production, use Redis or slowapi
RATE_LIMIT_CACHE = {}
RATE_LIMIT_LOCK = threading.Lock()

@router.post("/chat", response_model=ChatResponse)
def chat_with_assistant(request: ChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Validate before consuming the rate-limit window. Invalid requests should not
    # prevent users from correcting and resubmitting their message.
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if len(request.message) > 1000:
        raise HTTPException(status_code=400, detail="Message is too long")

    # Rate limiting: max 1 valid request per 2 seconds. ``monotonic`` avoids
    # unexpected throttling if the host clock changes.
    now = time.monotonic()
    with RATE_LIMIT_LOCK:
        last_req = RATE_LIMIT_CACHE.get(current_user.id)
        if last_req is not None and now - last_req < 2.0:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded. Please wait a moment.")
        RATE_LIMIT_CACHE[current_user.id] = now
        if len(RATE_LIMIT_CACHE) > 10000:
            RATE_LIMIT_CACHE.clear()

    try:
        result = assistant_service.process_message(db, current_user, request.conversation_id, request.message)
        return ChatResponse(
            conversation_id=result["conversation_id"],
            message=result["message"],
            context_used=result["context_used"]
        )
    except ValueError as e:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        db.rollback()
        logger.exception("Chat processing failed: %s", e)
        raise HTTPException(status_code=500, detail="An error occurred processing the chat.")

@router.get("/conversations", response_model=List[ConversationResponse])
def get_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversations = db.query(Conversation).filter(Conversation.user_id == current_user.id).order_by(Conversation.updated_at.desc()).all()
    return conversations

@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation

@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
        
    db.delete(conversation)
    db.commit()
    return None
