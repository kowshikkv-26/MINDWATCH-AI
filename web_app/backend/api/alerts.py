from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import get_db
from models.models import User, UserSettings, AlertLog, utcnow
from services.auth_service import get_current_user, get_optional_current_user, invalidate_user_cache
from services.whatsapp_service import WhatsAppAlertService

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


class AlertConfigUpdate(BaseModel):
    whatsapp_enabled: Optional[bool] = True
    whatsapp_number: Optional[str] = Field(default="", max_length=50)
    stress_alert_threshold: Optional[float] = Field(default=0.68, ge=0.0, le=1.0)
    whatsapp_provider: Optional[str] = Field(default="twilio", max_length=50)
    twilio_account_sid: Optional[str] = Field(default="", max_length=100)
    twilio_auth_token: Optional[str] = Field(default="", max_length=100)
    twilio_from_number: Optional[str] = Field(default="whatsapp:+14155238886", max_length=50)
    twilio_content_sid: Optional[str] = Field(default="", max_length=100)
    callmebot_api_key: Optional[str] = Field(default="", max_length=100)
    telegram_bot_token: Optional[str] = Field(default="", max_length=150)
    telegram_chat_id: Optional[str] = Field(default="", max_length=100)


class TestAlertRequest(BaseModel):
    phone_number: Optional[str] = None
    custom_message: Optional[str] = None


@router.get("/config")
def get_alert_config(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Retrieves current WhatsApp alert configuration and integration readiness."""
    user_id = current_user.id if current_user else 1
    config = WhatsAppAlertService.get_effective_config(db, user_id)
    return {
        "status": "ok",
        "config": config,
    }


@router.get("/telegram/detect-chat-id")
def detect_telegram_chat_id(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Checks Telegram getUpdates for the most recent message to auto-detect chat_id."""
    user_id = current_user.id if current_user else 1
    conf = WhatsAppAlertService.get_effective_config(db, user_id)
    token = conf.get("telegram_token", "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="Telegram bot token is not configured yet.")

    try:
        import httpx
        url = f"https://api.telegram.org/bot{token}/getUpdates"
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                raise HTTPException(status_code=400, detail=f"Telegram API error: {resp.text}")
            updates = resp.json().get("result", [])
            if not updates:
                raise HTTPException(
                    status_code=404,
                    detail="No messages found yet. Please open your bot in Telegram (@Mindwatch_bot) and send /start or any message first!",
                )
            for update in reversed(updates):
                msg = update.get("message") or update.get("channel_post") or update.get("edited_message")
                if msg and "chat" in msg and "id" in msg["chat"]:
                    chat_id = str(msg["chat"]["id"])
                    sender_name = msg["chat"].get("first_name", "Telegram User")
                    user = current_user or db.query(User).filter(User.id == user_id).first()
                    if user:
                        settings_record = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
                        if settings_record:
                            settings_record.telegram_chat_id = chat_id
                            settings_record.updated_at = utcnow()
                            db.commit()
                            WhatsAppAlertService.invalidate_config_cache(user.id)
                            invalidate_user_cache(user_id=user.id)
                    return {
                        "status": "ok",
                        "chat_id": chat_id,
                        "sender_name": sender_name,
                        "message": f"Successfully detected Chat ID ({chat_id}) for {sender_name}!"
                    }
            raise HTTPException(status_code=404, detail="Could not find chat ID in recent messages.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@router.post("/config")
def update_alert_config(
    req: AlertConfigUpdate,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Updates WhatsApp alert settings, destination phone number, and threshold."""
    user = current_user or db.query(User).order_by(User.id.asc()).first()
    if not user:
        user = User(id=1, email="user@mindwatch.ai", name="User", password_hash="placeholder")
        db.add(user)
        db.commit()
        db.refresh(user)

    settings_record = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not settings_record:
        settings_record = UserSettings(user_id=user.id)
        db.add(settings_record)

    if req.whatsapp_enabled is not None:
        settings_record.whatsapp_enabled = req.whatsapp_enabled
    if req.whatsapp_number is not None:
        settings_record.whatsapp_number = req.whatsapp_number.strip()
    if req.stress_alert_threshold is not None:
        settings_record.stress_alert_threshold = req.stress_alert_threshold
    if req.whatsapp_provider is not None:
        settings_record.whatsapp_provider = req.whatsapp_provider
    if req.twilio_account_sid is not None:
        raw_sid = req.twilio_account_sid.strip()
        if raw_sid.startswith("AC") or raw_sid.startswith("SK"):
            settings_record.twilio_account_sid = raw_sid
        elif not raw_sid:
            settings_record.twilio_account_sid = None
        # Ignore any browser autofill email addresses

    if req.twilio_auth_token is not None:
        raw_token = req.twilio_auth_token.strip()
        if len(raw_token) >= 20 and not raw_token.startswith("•"):
            settings_record.twilio_auth_token = raw_token
        elif not raw_token:
            settings_record.twilio_auth_token = None

    if req.twilio_from_number is not None and req.twilio_from_number.strip():
        settings_record.twilio_from_number = req.twilio_from_number.strip()
    if req.twilio_content_sid is not None:
        settings_record.twilio_content_sid = req.twilio_content_sid.strip()
    if req.callmebot_api_key is not None:
        raw_key = req.callmebot_api_key.strip()
        settings_record.callmebot_api_key = raw_key if raw_key else None
    if req.telegram_bot_token is not None:
        raw_tg_token = req.telegram_bot_token.strip()
        settings_record.telegram_bot_token = raw_tg_token if raw_tg_token else None
    if req.telegram_chat_id is not None:
        raw_tg_chat = req.telegram_chat_id.strip()
        settings_record.telegram_chat_id = raw_tg_chat if raw_tg_chat else None

    settings_record.updated_at = utcnow()
    db.commit()
    WhatsAppAlertService.invalidate_config_cache(user.id)
    WhatsAppAlertService.invalidate_config_cache(0)
    invalidate_user_cache(user_id=user.id)

    effective = WhatsAppAlertService.get_effective_config(db, user.id)
    return {
        "status": "ok",
        "message": "WhatsApp alert configuration saved successfully.",
        "config": effective,
    }


@router.post("/test")
def send_test_alert(
    req: TestAlertRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Dispatches a test WhatsApp stress alert immediately to verify connectivity."""
    user_id = current_user.id if current_user else 1
    conf = WhatsAppAlertService.get_effective_config(db, user_id)
    target_phone = req.phone_number or conf["to_number"]

    # Use custom message or standard stress alert template
    message = req.custom_message or WhatsAppAlertService.format_alert_message(
        stress_score=0.78,
        dominant_emotion="FEAR",
        source="MINDWATCH Alert Test",
        threshold=conf["threshold"],
        notes="Connectivity Verification Test"
    )

    provider = conf["provider"]
    success = False
    detail = ""
    provider_id = None
    recipient_dest = target_phone or "simulated_local"

    if provider == "telegram" or (not conf["is_twilio_configured"] and conf["is_telegram_configured"]):
        if not conf["is_telegram_configured"]:
            raise HTTPException(
                status_code=400,
                detail="Please specify both Telegram Bot Token and Chat ID in Settings.",
            )
        success, detail, sid = WhatsAppAlertService.send_via_telegram(
            bot_token=conf["telegram_token"],
            chat_id=conf["telegram_chat"],
            body=message,
        )
        provider = "telegram"
        provider_id = sid
        recipient_dest = f"tg:{conf['telegram_chat']}"
    elif conf["is_twilio_configured"] and provider != "callmebot":
        if not target_phone:
            raise HTTPException(
                status_code=400,
                detail="Please specify a WhatsApp destination phone number with country code (e.g. +919876543210).",
            )
        content_sid = conf.get("twilio_content_sid") or None
        content_vars = {"1": "0.78", "2": f"{conf['threshold']:.2f}", "3": "MINDWATCH Test"} if content_sid else None
        success, detail, sid = WhatsAppAlertService.send_via_twilio(
            account_sid=conf["twilio_sid"],
            auth_token=conf["twilio_token"],
            from_number=conf["twilio_from"],
            to_number=target_phone,
            body=message,
            content_sid=content_sid,
            content_variables=content_vars,
        )
        provider = "twilio"
        provider_id = sid
        recipient_dest = target_phone
    elif conf["is_callmebot_configured"] and provider == "callmebot":
        if not target_phone:
            raise HTTPException(
                status_code=400,
                detail="Please specify a WhatsApp destination phone number with country code (e.g. +919876543210).",
            )
        success, detail, sid = WhatsAppAlertService.send_via_callmebot(
            phone=target_phone,
            api_key=conf["callmebot_key"],
            body=message
        )
        provider = "callmebot"
        recipient_dest = target_phone
    elif conf["is_telegram_configured"]:
        success, detail, sid = WhatsAppAlertService.send_via_telegram(
            bot_token=conf["telegram_token"],
            chat_id=conf["telegram_chat"],
            body=message,
        )
        provider = "telegram"
        provider_id = sid
        recipient_dest = f"tg:{conf['telegram_chat']}"
    else:
        # Simulated mode
        success = True
        detail = "Alert simulated and logged. Configure Telegram Bot or WhatsApp credentials for direct delivery."
        provider = "simulated"
        recipient_dest = target_phone or "simulated_local"

    alert_log = AlertLog(
        user_id=user_id,
        alert_type="test_alert",
        stress_score=0.78,
        threshold=conf["threshold"],
        source="Test Dispatch",
        dominant_emotion="FEAR",
        recipient=recipient_dest,
        provider=provider,
        status="sent" if success and provider != "simulated" else ("simulated" if provider == "simulated" else "failed"),
        message_content=message,
        provider_message_id=provider_id,
        error_message=None if success else detail,
        created_at=utcnow(),
    )
    db.add(alert_log)
    db.commit()
    db.refresh(alert_log)

    return {
        "status": "ok" if success else "error",
        "detail": detail,
        "provider": provider,
        "recipient": recipient_dest,
        "alert_log_id": alert_log.id,
    }


@router.get("/history")
def get_alert_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Retrieves recent WhatsApp stress alerts dispatched."""
    query = db.query(AlertLog)
    if current_user:
        query = query.filter((AlertLog.user_id == current_user.id) | (AlertLog.user_id.is_(None)))
    logs = query.order_by(desc(AlertLog.created_at)).limit(limit).all()

    return [
        {
            "id": l.id,
            "alert_type": l.alert_type,
            "stress_score": l.stress_score,
            "threshold": l.threshold,
            "source": l.source,
            "dominant_emotion": l.dominant_emotion,
            "recipient": l.recipient,
            "provider": l.provider,
            "status": l.status,
            "message_content": l.message_content,
            "error_message": l.error_message,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        }
        for l in logs
    ]
