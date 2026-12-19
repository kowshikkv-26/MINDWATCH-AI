import logging
import json
import os
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
import httpx

from config import settings
from models.models import User, UserSettings, AlertLog, utcnow

logger = logging.getLogger("mindwatch.whatsapp")

# In-memory cooldown tracker: (user_id, source) -> (last_alert_time, last_score)
_RECENT_ALERTS: Dict[str, Tuple[datetime, float]] = {}
_SETTINGS_CACHE_TTL = 60.0
_SETTINGS_CACHE: Dict[int, Tuple[float, Dict[str, Any]]] = {}
_SETTINGS_CACHE_LOCK = threading.Lock()
_TELEGRAM_CLIENT = httpx.Client(
    timeout=httpx.Timeout(10.0, connect=5.0),
    headers={"User-Agent": "MindWatch-Alert-Service/1.0"},
)
ALERT_COOLDOWN_SECONDS = 60  # Cooldown for continuous live-polling sources
_POLLING_COOLDOWN_SOURCES = {
    "screen_analysis",
    "screen_screening",
    "webcam_reaction",
    "desktop_activity",
    "activity_monitor",
}


def _format_phone_for_twilio(phone: str) -> str:
    """Ensures phone number has international + and whatsapp: prefix."""
    cleaned = phone.strip()
    if not cleaned.startswith("whatsapp:"):
        if not cleaned.startswith("+"):
            cleaned = f"+{cleaned}"
        cleaned = f"whatsapp:{cleaned}"
    return cleaned


class WhatsAppAlertService:
    """
    Industry-standard WhatsApp alerting service using Twilio WhatsApp Business API
    with CallMeBot fallback and local simulation audit logs.
    Triggers when stress signal crosses the PSS-10 high-stress threshold (default 0.68 / 27+ on 0-40 scale).
    """

    @classmethod
    def invalidate_config_cache(cls, user_id: Optional[int] = None) -> None:
        with _SETTINGS_CACHE_LOCK:
            if user_id is None:
                _SETTINGS_CACHE.clear()
            else:
                _SETTINGS_CACHE.pop(user_id, None)

    @classmethod
    def get_effective_config(cls, db: Session, user_id: Optional[int] = None) -> Dict[str, Any]:
        """Merges environment variables with user-specific preferences (with short-TTL cache)."""
        cache_key = user_id or 0
        use_cache = "PYTEST_CURRENT_TEST" not in os.environ
        if use_cache:
            now_m = time.monotonic()
            with _SETTINGS_CACHE_LOCK:
                entry = _SETTINGS_CACHE.get(cache_key)
                if entry is not None and (now_m - entry[0]) < _SETTINGS_CACHE_TTL:
                    return dict(entry[1])

        user_settings = None
        if user_id:
            user_settings = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
        if not user_settings:
            user_settings = db.query(UserSettings).order_by(UserSettings.id.asc()).first()

        enabled = True
        if user_settings and user_settings.whatsapp_enabled is not None:
            enabled = bool(user_settings.whatsapp_enabled)
        elif hasattr(settings, "WHATSAPP_ENABLED"):
            enabled = bool(settings.WHATSAPP_ENABLED)

        threshold = 0.68
        if user_settings and user_settings.stress_alert_threshold:
            threshold = float(user_settings.stress_alert_threshold)
        elif hasattr(settings, "WHATSAPP_ALERT_THRESHOLD"):
            threshold = float(settings.WHATSAPP_ALERT_THRESHOLD)

        to_number = (user_settings.whatsapp_number if user_settings and user_settings.whatsapp_number else None) or getattr(settings, "WHATSAPP_TO_NUMBER", None) or ""
        provider = (user_settings.whatsapp_provider if user_settings and user_settings.whatsapp_provider else None) or getattr(settings, "WHATSAPP_PROVIDER", "twilio")

        # Validate Twilio SID (must start with AC or SK, ignore browser autofill emails)
        db_sid = user_settings.twilio_account_sid.strip() if (user_settings and user_settings.twilio_account_sid) else ""
        if db_sid and (db_sid.startswith("AC") or db_sid.startswith("SK")):
            twilio_sid = db_sid
        else:
            twilio_sid = getattr(settings, "TWILIO_ACCOUNT_SID", "") or ""

        db_token = user_settings.twilio_auth_token.strip() if (user_settings and user_settings.twilio_auth_token) else ""
        if db_token and len(db_token) >= 20 and db_sid.startswith("AC"):
            twilio_token = db_token
        else:
            twilio_token = getattr(settings, "TWILIO_AUTH_TOKEN", "") or ""

        twilio_from = (user_settings.twilio_from_number if user_settings and user_settings.twilio_from_number else None) or getattr(settings, "TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
        twilio_content_sid = (user_settings.twilio_content_sid if user_settings and user_settings.twilio_content_sid else None) or getattr(settings, "TWILIO_CONTENT_SID", "") or ""
        callmebot_key = (user_settings.callmebot_api_key if user_settings and user_settings.callmebot_api_key else None) or getattr(settings, "CALLMEBOT_API_KEY", None) or ""
        telegram_token = (user_settings.telegram_bot_token if user_settings and user_settings.telegram_bot_token else None) or getattr(settings, "TELEGRAM_BOT_TOKEN", None) or ""
        telegram_chat = (user_settings.telegram_chat_id if user_settings and user_settings.telegram_chat_id else None) or getattr(settings, "TELEGRAM_CHAT_ID", None) or ""

        result = {
            "enabled": enabled,
            "threshold": threshold,
            "to_number": to_number.strip(),
            "provider": provider.lower().strip(),
            "twilio_sid": twilio_sid.strip(),
            "twilio_token": twilio_token.strip(),
            "twilio_from": twilio_from.strip(),
            "twilio_content_sid": twilio_content_sid.strip(),
            "callmebot_key": callmebot_key.strip(),
            "telegram_token": telegram_token.strip(),
            "telegram_chat": telegram_chat.strip(),
            "is_twilio_configured": bool(twilio_sid and twilio_token),
            "is_callmebot_configured": bool(callmebot_key),
            "is_telegram_configured": bool(telegram_token and telegram_chat),
        }
        if use_cache:
            with _SETTINGS_CACHE_LOCK:
                if len(_SETTINGS_CACHE) > 2000:
                    _SETTINGS_CACHE.clear()
                _SETTINGS_CACHE[cache_key] = (time.monotonic(), result)
        return dict(result)

    @classmethod
    def format_alert_message(
        cls,
        stress_score: float,
        dominant_emotion: str,
        source: str,
        threshold: float = 0.68,
        notes: Optional[str] = None
    ) -> str:
        """Formats the custom WhatsApp high stress alert message."""
        pss_score = int(round(min(max(float(stress_score or 0.0), 0.0), 1.0) * 40))
        pss_threshold = int(round(min(max(float(threshold or 0.0), 0.0), 1.0) * 40))
        msg = (
            f"🚨 HIGH STRESS ALERT\n\n"
            f"Your stress monitoring system has detected a high stress level.\n\n"
            f"📊 Stress Score: {stress_score:.2f} (PSS-10: {pss_score}/40)\n"
            f"⚠️ Status: High Stress\n"
            f"🔔 Alert Threshold: {threshold:.2f} (PSS-10: {pss_threshold}/40)\n\n"
            f"Please take a short break and consider practicing a relaxation exercise.\n\n"
            f"Mental Health Monitoring System 💙"
        )
        return msg

    @classmethod
    def send_via_twilio(
        cls,
        account_sid: str,
        auth_token: str,
        from_number: str,
        to_number: str,
        body: str,
        content_sid: Optional[str] = None,
        content_variables: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str, Optional[str]]:
        """Sends WhatsApp message via Twilio official REST API using Body or Content Template."""
        try:
            formatted_to = _format_phone_for_twilio(to_number)
            formatted_from = _format_phone_for_twilio(from_number)

            url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
            data = {
                "From": formatted_from,
                "To": formatted_to,
            }
            if content_sid:
                data["ContentSid"] = content_sid
                if content_variables:
                    data["ContentVariables"] = json.dumps(content_variables)
            else:
                data["Body"] = body

            with httpx.Client(timeout=10.0) as client:
                resp = client.post(url, data=data, auth=(account_sid, auth_token))
                if resp.status_code in (200, 201):
                    res_json = resp.json()
                    msg_sid = res_json.get("sid", "")
                    return True, f"Dispatched via Twilio (SID: {msg_sid})", msg_sid
                else:
                    err_detail = resp.text
                    try:
                        err_json = resp.json()
                        err_code = err_json.get("code")
                        err_txt = err_json.get("message", "")
                        if err_code in (21608, 572002):
                            err_detail = (
                                f"Twilio Sandbox Action Needed (Code {err_code}): "
                                f"Recipient '{to_number}' has not joined the Twilio WhatsApp Sandbox yet. "
                                f"Open WhatsApp on your phone and send 'join <sandbox-code>' to {from_number} "
                                f"(find your code in Twilio Console under Messaging > Try it out > WhatsApp)."
                            )
                        elif err_code == 21654:
                            err_detail = (
                                "Twilio Template Notice (Code 21654): ContentSid Required. "
                                "Outbound messages from this sender require an approved template. "
                                "In the Twilio Console (under 'Try out WhatsApp'), click the '[API]' tab next to '[Preview]', "
                                "copy the 'HX...' ContentSid, and paste it into Settings > Twilio Content SID."
                            )
                        elif err_code == 20003:
                            err_detail = "Twilio Authentication Error (Code 20003): Invalid Twilio Account SID or Auth Token."
                        elif err_code == 63007:
                            err_detail = f"Twilio Error (Code 63007): 'From' number {from_number} is not WhatsApp-enabled."
                        else:
                            err_detail = f"Twilio API Error {resp.status_code} (Code {err_code}): {err_txt}"
                    except Exception:
                        err_detail = f"Twilio API Error {resp.status_code}: {resp.text}"

                    logger.error(err_detail)
                    return False, err_detail, None
        except Exception as e:
            err_msg = f"Twilio request failed: {str(e)}"
            logger.error(err_msg)
            return False, err_msg, None

    @classmethod
    def send_via_callmebot(
        cls,
        phone: str,
        api_key: str,
        body: str
    ) -> Tuple[bool, str, Optional[str]]:
        """Sends WhatsApp alert via CallMeBot API."""
        try:
            cleaned_phone = phone.replace("+", "").replace(" ", "").replace("-", "")
            url = "https://api.callmebot.com/whatsapp.php"
            params = {
                "phone": cleaned_phone,
                "text": body,
                "apikey": api_key,
            }
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 200:
                    return True, "Dispatched via CallMeBot", None
                else:
                    return False, f"CallMeBot Error {resp.status_code}: {resp.text}", None
        except Exception as e:
            return False, f"CallMeBot request failed: {str(e)}", None

    @classmethod
    def send_via_telegram(
        cls,
        bot_token: str,
        chat_id: str,
        body: str
    ) -> Tuple[bool, str, Optional[str]]:
        """Sends rich alert message via official Telegram Bot API with automatic retry."""
        clean_token = bot_token.strip()
        clean_chat = chat_id.strip()
        url = f"https://api.telegram.org/bot{clean_token}/sendMessage"
        payload = {
            "chat_id": clean_chat,
            "text": body,
        }
        last_error = ""
        for attempt in range(2):
            try:
                resp = _TELEGRAM_CLIENT.post(url, json=payload)
                if resp.status_code == 200:
                    res_json = resp.json()
                    msg_id = str(res_json.get("result", {}).get("message_id", ""))
                    return True, f"Dispatched via Telegram Bot (Message ID: {msg_id})", msg_id
                else:
                    err_detail = resp.text
                    try:
                        err_json = resp.json()
                        desc = err_json.get("description", "")
                        err_detail = f"Telegram API Error {resp.status_code}: {desc}"
                    except Exception:
                        pass
                    logger.error(err_detail)
                    return False, err_detail, None
            except Exception as e:
                last_error = str(e)
                logger.warning("Telegram attempt %d failed: %s", attempt + 1, e)

        err_msg = f"Telegram request failed: {last_error}"
        logger.error(err_msg)
        return False, err_msg, None

    @classmethod
    def check_and_send_stress_alert(
        cls,
        stress_score: float,
        dominant_emotion: str,
        source: str,
        db: Session,
        user_id: Optional[int] = None,
        notes: Optional[str] = None,
        force: bool = False
    ) -> Optional[AlertLog]:
        """
        Evaluates whether stress_score crosses the configured threshold (default 0.68).
        If yes, applies cooldown, creates an audit AlertLog record, and sends WhatsApp alert.
        """
        conf = cls.get_effective_config(db, user_id)
        if not conf["enabled"]:
            return None

        threshold = conf["threshold"]
        if stress_score < threshold and not force:
            return None

        # Anti-spam cooldown applies to continuous live-polling sources (screen/webcam/desktop),
        # while explicit user submissions (manual_text, journal, audio, image) alert immediately.
        cache_key = f"{user_id or 1}_{source or 'default'}"
        source_normalized = (source or "").strip().lower()
        is_polling_source = source_normalized in _POLLING_COOLDOWN_SOURCES or source_normalized.startswith("integrated camera")
        now = datetime.now(timezone.utc)
        if not force and is_polling_source and cache_key in _RECENT_ALERTS:
            last_time, last_score = _RECENT_ALERTS[cache_key]
            seconds_elapsed = (now - last_time).total_seconds()
            # Suppress if within cooldown and stress didn't surge by >= 0.25
            if seconds_elapsed < ALERT_COOLDOWN_SECONDS and (stress_score - last_score < 0.25):
                return None

        message_content = cls.format_alert_message(
            stress_score=stress_score,
            dominant_emotion=dominant_emotion,
            source=source,
            threshold=threshold,
            notes=notes
        )

        to_num = conf["to_number"]
        provider = conf["provider"]
        status = "simulated"
        provider_id = None
        error_msg = None

        if provider == "telegram" and conf["is_telegram_configured"]:
            success, detail, sid = cls.send_via_telegram(
                bot_token=conf["telegram_token"],
                chat_id=conf["telegram_chat"],
                body=message_content
            )
            status = "sent" if success else "failed"
            provider_id = sid
            error_msg = None if success else detail
            provider = "telegram"
            recipient_label = f"tg:{conf['telegram_chat']}"
        elif to_num and conf["is_twilio_configured"] and provider == "twilio":
            content_sid = conf.get("twilio_content_sid") or None
            content_vars = {"1": f"{stress_score:.2f}", "2": f"{threshold:.2f}", "3": dominant_emotion or "High Stress"} if content_sid else None
            success, detail, sid = cls.send_via_twilio(
                account_sid=conf["twilio_sid"],
                auth_token=conf["twilio_token"],
                from_number=conf["twilio_from"],
                to_number=to_num,
                body=message_content,
                content_sid=content_sid,
                content_variables=content_vars,
            )
            status = "sent" if success else "failed"
            provider_id = sid
            error_msg = None if success else detail
            provider = "twilio"
            recipient_label = to_num
        elif to_num and conf["is_callmebot_configured"] and provider == "callmebot":
            success, detail, sid = cls.send_via_callmebot(
                phone=to_num,
                api_key=conf["callmebot_key"],
                body=message_content
            )
            status = "sent" if success else "failed"
            error_msg = None if success else detail
            provider = "callmebot"
            recipient_label = to_num
        else:
            # Fallback based on whichever is configured
            if conf["is_telegram_configured"]:
                success, detail, sid = cls.send_via_telegram(
                    bot_token=conf["telegram_token"],
                    chat_id=conf["telegram_chat"],
                    body=message_content
                )
                status = "sent" if success else "failed"
                provider_id = sid
                error_msg = None if success else detail
                provider = "telegram"
                recipient_label = f"tg:{conf['telegram_chat']}"
            elif to_num and conf["is_twilio_configured"]:
                content_sid = conf.get("twilio_content_sid") or None
                content_vars = {"1": f"{stress_score:.2f}", "2": f"{threshold:.2f}", "3": dominant_emotion or "High Stress"} if content_sid else None
                success, detail, sid = cls.send_via_twilio(
                    account_sid=conf["twilio_sid"],
                    auth_token=conf["twilio_token"],
                    from_number=conf["twilio_from"],
                    to_number=to_num,
                    body=message_content,
                    content_sid=content_sid,
                    content_variables=content_vars,
                )
                status = "sent" if success else "failed"
                provider_id = sid
                error_msg = None if success else detail
                provider = "twilio"
                recipient_label = to_num
            else:
                status = "simulated"
                error_msg = "No live Telegram/WhatsApp credentials configured yet. Alert logged in database."
                recipient_label = to_num or "simulated_local"

        # Record in database for transparent user audit
        alert_record = AlertLog(
            user_id=user_id,
            alert_type="stress_threshold",
            stress_score=round(stress_score, 2),
            threshold=round(threshold, 2),
            source=source or "activity_monitor",
            dominant_emotion=dominant_emotion or "neutral",
            recipient=recipient_label,
            provider=provider,
            status=status,
            message_content=message_content,
            provider_message_id=provider_id,
            error_message=error_msg,
            created_at=utcnow(),
        )
        db.add(alert_record)
        try:
            db.commit()
        except Exception:
            db.rollback()

        if status == "sent":
            _RECENT_ALERTS[cache_key] = (now, stress_score)

        return alert_record
