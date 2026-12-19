from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import case, func
from datetime import datetime, timedelta, timezone
import os
import threading
import time
from typing import Dict, Any, List

from database import get_db
from models.models import User, JournalEntry, NLPAnalysis, StressSignal, Topic, AspectAnalysis, ConversationMessage
from services.auth_service import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

_ANALYTICS_CACHE_TTL = 60.0
_ANALYTICS_CACHE: dict[tuple, tuple[float, Any]] = {}
_ANALYTICS_CACHE_LOCK = threading.Lock()


def invalidate_analytics_cache(user_id: int | None = None) -> None:
    """Drop cached analytics for a user (or all users) after any write."""
    with _ANALYTICS_CACHE_LOCK:
        if user_id is None:
            _ANALYTICS_CACHE.clear()
        else:
            keys = [k for k in _ANALYTICS_CACHE if k[0] == user_id]
            for k in keys:
                _ANALYTICS_CACHE.pop(k, None)
    try:
        from api.activity import invalidate_activity_cache
        invalidate_activity_cache(user_id)
    except Exception:
        pass
    try:
        from api.journal import invalidate_journal_cache
        invalidate_journal_cache(user_id)
    except Exception:
        pass


def _cached_analytics(db: Session, user_id: int, endpoint: str, period: str, source: str, start_date, end_date, compute_fn):
    req_cache = db.info.setdefault("analytics_req_cache", {})
    key = (user_id, endpoint, period, source, start_date.isoformat() if start_date else None, end_date.isoformat() if end_date else None)
    if key in req_cache:
        return req_cache[key]

    use_ttl_cache = period != "custom" and "PYTEST_CURRENT_TEST" not in os.environ
    if use_ttl_cache:
        now_m = time.monotonic()
        with _ANALYTICS_CACHE_LOCK:
            entry = _ANALYTICS_CACHE.get(key)
            if entry is not None and (now_m - entry[0]) < _ANALYTICS_CACHE_TTL:
                req_cache[key] = entry[1]
                return entry[1]

    result = compute_fn()
    req_cache[key] = result
    if use_ttl_cache:
        with _ANALYTICS_CACHE_LOCK:
            if len(_ANALYTICS_CACHE) > 2000:
                _ANALYTICS_CACHE.clear()
            _ANALYTICS_CACHE[key] = (time.monotonic(), result)
    return result

def get_date_threshold(period: str) -> datetime:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if period == "7d":
        return now - timedelta(days=7)
    elif period == "30d":
        return now - timedelta(days=30)
    elif period == "90d":
        return now - timedelta(days=90)
    else:
        raise HTTPException(status_code=400, detail="Invalid period. Use '7d', '30d', '90d', or 'custom'.")

def _to_naive_utc(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value

def get_period_range(
    period: str,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> tuple[datetime, datetime]:
    if period == "custom":
        if start_date is None or end_date is None:
            raise HTTPException(
                status_code=400,
                detail="Custom periods require both start_date and end_date.",
            )
        start_date = _to_naive_utc(start_date)
        end_date = _to_naive_utc(end_date)
        if start_date >= end_date:
            raise HTTPException(status_code=400, detail="Start date must be before end date.")
        return start_date, end_date

    threshold = get_date_threshold(period)
    return threshold, datetime.now(timezone.utc).replace(tzinfo=None)

def apply_source_filters(query, source: str):
    if source == "all":
        return query
    if source in ["screen_screening", "screen_analysis"]:
        return query.filter(NLPAnalysis.source_type.in_(["screen_screening", "screen_analysis"]))
    if source in ["image", "image_analysis"]:
        return query.filter(NLPAnalysis.source_type.in_(["image", "image_analysis"]))
    if source in ["audio", "audio_analysis"]:
        return query.filter(NLPAnalysis.source_type.in_(["audio", "audio_analysis"]))
    if source in ["youtube", "youtube_video", "youtube_channel", "youtube_live"]:
        if source == "youtube":
            return query.filter(NLPAnalysis.source_type.in_(["youtube_video", "youtube_channel", "youtube_live"]))
        return query.filter(NLPAnalysis.source_type == source)
    if source in ["comparison", "text_comparison", "texts"]:
        return query.filter(NLPAnalysis.source_type.in_(["comparison", "text_comparison", "texts"]))
    return query.filter(NLPAnalysis.source_type == source)

@router.get("/trends")
def get_trends(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        s_date, e_date = get_period_range(period, start_date, end_date)
        query = db.query(NLPAnalysis, NLPAnalysis.created_at, StressSignal).outerjoin(StressSignal).filter(
            NLPAnalysis.user_id == current_user.id,
            NLPAnalysis.created_at >= s_date,
            NLPAnalysis.created_at <= e_date
        )
        query = apply_source_filters(query, source)
        results = query.order_by(NLPAnalysis.created_at.asc()).all()

        data = []
        for analysis, created_at, stress in results:
            data.append({
                "date": created_at.strftime("%Y-%m-%d"),
                "display_time": created_at.strftime("%b %d, %H:%M"),
                "sentiment_score": analysis.sentiment_score,
                "dominant_emotion": analysis.dominant_emotion,
                "stress_score": stress.stress_score if stress else 0.0,
                "stress_level": stress.stress_level if stress else "low",
                "source": analysis.source_type
            })

        source_counts = {"all": len(data)}
        for r in data:
            t = r["source"]
            source_counts[t] = source_counts.get(t, 0) + 1

        return {"period": period, "data": data, "sources": source_counts}

    return _cached_analytics(db, current_user.id, "trends", period, source, start_date, end_date, _compute)

@router.get("/emotions")
def get_emotions(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        s_date, e_date = get_period_range(period, start_date, end_date)
        query = db.query(
            NLPAnalysis.dominant_emotion,
            NLPAnalysis.source_type,
            func.count(NLPAnalysis.id).label('count')
        ).filter(
            NLPAnalysis.user_id == current_user.id,
            NLPAnalysis.created_at >= s_date,
            NLPAnalysis.created_at <= e_date
        )
        query = apply_source_filters(query, source)
        emotions_count = query.group_by(NLPAnalysis.dominant_emotion, NLPAnalysis.source_type).all()

        total_entries = sum(count for _, _, count in emotions_count)
        emotions_dict = {}
        for emotion, source_type, count in emotions_count:
            if emotion:
                if emotion not in emotions_dict:
                    emotions_dict[emotion] = {"count": 0}
                emotions_dict[emotion]["count"] += count
                emotions_dict[emotion][source_type] = emotions_dict[emotion].get(source_type, 0) + count

        emotions = []
        for emotion, counts in emotions_dict.items():
            counts["emotion"] = emotion
            counts["percentage"] = round((counts["count"] / total_entries) * 100, 1) if total_entries > 0 else 0
            emotions.append(counts)

        emotions.sort(key=lambda x: x["count"], reverse=True)
        return {"total_entries": total_entries, "emotions": emotions}

    return _cached_analytics(db, current_user.id, "emotions", period, source, start_date, end_date, _compute)

@router.get("/sentiment")
def get_sentiment(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        current_threshold, now = get_period_range(period, start_date, end_date)
        period_length = now - current_threshold
        previous_threshold = current_threshold - period_length

        bucket_expr = case(
            (NLPAnalysis.created_at >= current_threshold, "curr"),
            else_="prev",
        )
        q = db.query(
            bucket_expr.label("bucket"),
            NLPAnalysis.sentiment,
            NLPAnalysis.source_type,
            func.count(NLPAnalysis.id).label("count"),
            func.sum(NLPAnalysis.sentiment_score).label("sum_score"),
        ).filter(
            NLPAnalysis.user_id == current_user.id,
            NLPAnalysis.created_at >= previous_threshold,
            NLPAnalysis.created_at < now,
        )
        q = apply_source_filters(q, source)
        rows = q.group_by(bucket_expr, NLPAnalysis.sentiment, NLPAnalysis.source_type).all()

        buckets = {
            "curr": {"counts": {"positive": 0, "neutral": 0, "negative": 0}, "sources": {}, "sum": 0.0, "total": 0},
            "prev": {"counts": {"positive": 0, "neutral": 0, "negative": 0}, "sources": {}, "sum": 0.0, "total": 0},
        }
        for bucket_key, sentiment, source_type, count, sum_score in rows:
            b = buckets[bucket_key]
            if sentiment in b["counts"]:
                b["counts"][sentiment] += count
            b["sources"][source_type] = b["sources"].get(source_type, 0) + count
            b["total"] += count
            if sum_score is not None:
                b["sum"] += float(sum_score)

        def _format(b):
            c = b["counts"]
            cnt_total = sum(c.values())
            return {
                "positive": c["positive"],
                "neutral": c["neutral"],
                "negative": c["negative"],
                "average_score": round(b["sum"] / b["total"], 2) if b["total"] > 0 else 0.0,
                "total": cnt_total,
                "sources": b["sources"],
            }

        current_stats = _format(buckets["curr"])
        previous_stats = _format(buckets["prev"])

        if current_stats["total"] == 0:
            return {"status": "insufficient_data", "current": current_stats, "previous": previous_stats}
        return {"status": "ok", "current": current_stats, "previous": previous_stats}

    return _cached_analytics(db, current_user.id, "sentiment", period, source, start_date, end_date, _compute)

@router.get("/stress")
def get_stress_analytics(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        import json
        s_date, e_date = get_period_range(period, start_date, end_date)
        q = db.query(StressSignal, NLPAnalysis.source_type).join(NLPAnalysis).filter(
            NLPAnalysis.user_id == current_user.id,
            NLPAnalysis.created_at >= s_date,
            NLPAnalysis.created_at <= e_date
        )
        q = apply_source_filters(q, source)
        results = q.all()

        total = len(results)
        if total == 0:
            return {"status": "insufficient_data", "average_score": 0, "distribution": {}, "common_signals": [], "sources": {}}

        avg_score = sum(r[0].stress_score for r in results) / total
        dist = {"high": 0, "moderate": 0, "low": 0}
        source_avg = {}
        signal_counts = {}

        for r, s_type in results:
            if r.stress_level in dist:
                dist[r.stress_level] += 1
            if s_type not in source_avg:
                source_avg[s_type] = {"total": 0, "sum": 0}
            source_avg[s_type]["total"] += 1
            source_avg[s_type]["sum"] += r.stress_score
            if r.signals_json:
                try:
                    for s in json.loads(r.signals_json):
                        typ = s["type"]
                        signal_counts[typ] = signal_counts.get(typ, 0) + 1
                except Exception:
                    pass

        common_signals = [{"type": k, "count": v} for k, v in sorted(signal_counts.items(), key=lambda item: item[1], reverse=True)]
        sources = {k: round(v["sum"] / v["total"], 2) if v["total"] > 0 else 0 for k, v in source_avg.items()}

        return {
            "status": "ok",
            "average_score": round(avg_score, 2),
            "distribution": dist,
            "common_signals": common_signals,
            "sources": sources,
        }

    return _cached_analytics(db, current_user.id, "stress", period, source, start_date, end_date, _compute)

@router.get("/topics")
def get_topic_analytics(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        s_date, e_date = get_period_range(period, start_date, end_date)
        q = db.query(
            Topic.topic_name,
            func.count(Topic.id).label('count'),
            func.avg(Topic.score).label('avg_score'),
            NLPAnalysis.source_type
        ).join(NLPAnalysis).filter(
            NLPAnalysis.user_id == current_user.id,
            NLPAnalysis.created_at >= s_date,
            NLPAnalysis.created_at <= e_date
        )
        q = apply_source_filters(q, source)
        topic_counts_raw = q.group_by(Topic.topic_name, NLPAnalysis.source_type).all()

        if not topic_counts_raw:
            return {"status": "insufficient_data", "topics": []}

        aggregated = {}
        for t_name, count, avg_score, s_type in topic_counts_raw:
            if t_name not in aggregated:
                aggregated[t_name] = {"count": 0, "sum_score": 0}
            aggregated[t_name]["count"] += count
            aggregated[t_name]["sum_score"] += (avg_score * count)
            aggregated[t_name][s_type] = aggregated[t_name].get(s_type, 0) + count

        top_t_names = sorted(aggregated.keys(), key=lambda k: aggregated[k]["count"], reverse=True)[:10]

        emotions_by_topic: Dict[str, List[Dict[str, Any]]] = {name: [] for name in top_t_names}
        stress_by_topic: Dict[str, float] = {}
        if top_t_names:
            q_asp = db.query(
                AspectAnalysis.aspect,
                AspectAnalysis.associated_emotion,
                func.count(AspectAnalysis.id).label('e_count')
            ).join(NLPAnalysis).filter(
                NLPAnalysis.user_id == current_user.id,
                NLPAnalysis.created_at >= s_date,
                NLPAnalysis.created_at <= e_date,
                AspectAnalysis.aspect.in_(top_t_names)
            )
            q_asp = apply_source_filters(q_asp, source)
            for t_name, emotion, e_count in q_asp.group_by(AspectAnalysis.aspect, AspectAnalysis.associated_emotion).all():
                emotions_by_topic.setdefault(t_name, []).append({"emotion": emotion, "count": e_count})

            q_str = db.query(
                Topic.topic_name,
                func.avg(StressSignal.stress_score)
            ).join(NLPAnalysis, Topic.analysis_id == NLPAnalysis.id).join(
                StressSignal, StressSignal.analysis_id == NLPAnalysis.id
            ).filter(
                NLPAnalysis.user_id == current_user.id,
                NLPAnalysis.created_at >= s_date,
                NLPAnalysis.created_at <= e_date,
                Topic.topic_name.in_(top_t_names)
            )
            q_str = apply_source_filters(q_str, source)
            for t_name, stress_avg in q_str.group_by(Topic.topic_name).all():
                stress_by_topic[t_name] = round(stress_avg, 2) if stress_avg else 0.0

        topics_list = []
        for t_name in top_t_names:
            agg = aggregated[t_name]
            t_data = {
                "topic": t_name,
                "frequency": agg["count"],
                "average_relevance": round(agg["sum_score"] / agg["count"], 2) if agg["count"] else 0,
                "associated_emotions": emotions_by_topic.get(t_name, []),
                "average_stress": stress_by_topic.get(t_name, 0.0),
            }
            for k, v in agg.items():
                if k not in ["count", "sum_score"]:
                    t_data[k] = v
            topics_list.append(t_data)

        return {"status": "ok", "topics": topics_list}

    return _cached_analytics(db, current_user.id, "topics", period, source, start_date, end_date, _compute)

def _build_insights_from_parts(sentiment_data: dict, emotion_data: dict, stress_data: dict, topic_data: dict) -> dict:
    insights = []
    if sentiment_data["status"] == "insufficient_data":
        insights.append("Add more entries or conversations to generate meaningful trends.")
        return {"insights": insights}

    curr = sentiment_data["current"]
    prev = sentiment_data["previous"]

    if curr["negative"] > curr["positive"]:
        insights.append("Negative sentiment was more common than positive sentiment during this period.")
    elif curr["positive"] > curr["negative"]:
        insights.append("Positive sentiment was more common than negative sentiment during this period.")

    if prev["total"] > 0:
        if curr["average_score"] > prev["average_score"] + 0.1:
            insights.append("Your average sentiment score increased compared with the previous period.")
        elif curr["average_score"] < prev["average_score"] - 0.1:
            insights.append("Your average sentiment score decreased compared with the previous period.")

    emotions_list = emotion_data["emotions"]
    if emotions_list:
        dominant = emotions_list[0]
        insights.append(f"{dominant['emotion'].capitalize()} was the most frequently detected emotion.")

    if stress_data["status"] == "ok" and stress_data["distribution"].get("high", 0) > 0:
        insights.append("High stress-related language was detected in some recent entries/messages.")

    if topic_data["status"] == "ok" and topic_data["topics"]:
        top_topic = topic_data["topics"][0]
        if top_topic["average_stress"] > 0.5:
            insights.append(f"Entries mentioning '{top_topic['topic']}' were frequently associated with higher stress-related language.")
        else:
            insights.append(f"'{top_topic['topic'].capitalize()}' was your most frequently discussed topic.")

    if not insights:
        insights.append("Your emotional patterns have been stable this period.")

    return {"insights": insights}


def compute_all_analytics(
    db: Session,
    user_id: int,
    period: str = "7d",
    source: str = "all",
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> dict:
    """Compute sentiment, emotions, trends, stress, topics, and insights in minimal SQL round-trips."""
    use_ttl_cache = period != "custom" and "PYTEST_CURRENT_TEST" not in os.environ
    dash_key = (user_id, "dashboard", period, source, start_date.isoformat() if start_date else None, end_date.isoformat() if end_date else None)
    if use_ttl_cache:
        now_m = time.monotonic()
        with _ANALYTICS_CACHE_LOCK:
            entry = _ANALYTICS_CACHE.get(dash_key)
            if entry is not None and (now_m - entry[0]) < _ANALYTICS_CACHE_TTL:
                return entry[1]

    import json as _json
    current_threshold, now = get_period_range(period, start_date, end_date)
    period_length = now - current_threshold
    previous_threshold = current_threshold - period_length

    # Single query fetches both current and previous period rows with optional StressSignal
    q = db.query(
        NLPAnalysis.id,
        NLPAnalysis.created_at,
        NLPAnalysis.sentiment,
        NLPAnalysis.sentiment_score,
        NLPAnalysis.dominant_emotion,
        NLPAnalysis.source_type,
        StressSignal.stress_score,
        StressSignal.stress_level,
        StressSignal.signals_json,
    ).outerjoin(StressSignal, StressSignal.analysis_id == NLPAnalysis.id).filter(
        NLPAnalysis.user_id == user_id,
        NLPAnalysis.created_at >= previous_threshold,
        NLPAnalysis.created_at <= now,
    )
    q = apply_source_filters(q, source)
    rows = q.order_by(NLPAnalysis.created_at.asc()).all()

    buckets = {
        "curr": {"counts": {"positive": 0, "neutral": 0, "negative": 0}, "sources": {}, "sum": 0.0, "total": 0},
        "prev": {"counts": {"positive": 0, "neutral": 0, "negative": 0}, "sources": {}, "sum": 0.0, "total": 0},
    }
    emotions_dict: Dict[str, Dict[str, Any]] = {}
    total_curr_emotions = 0
    trends_list = []
    trends_sources = {"all": 0}
    stress_total = 0
    stress_sum = 0.0
    stress_dist = {"high": 0, "moderate": 0, "low": 0}
    stress_source_avg: Dict[str, Dict[str, Any]] = {}
    signal_counts: Dict[str, int] = {}
    curr_ids: List[int] = []

    for a_id, created_at, sentiment, sent_score, dom_emotion, s_type, str_score, str_level, sig_json in rows:
        is_curr = created_at >= current_threshold
        b = buckets["curr"] if (is_curr and created_at < now) else (buckets["prev"] if created_at < current_threshold else None)
        if b is not None:
            if sentiment in b["counts"]:
                b["counts"][sentiment] += 1
            b["sources"][s_type] = b["sources"].get(s_type, 0) + 1
            b["total"] += 1
            if sent_score is not None:
                b["sum"] += float(sent_score)

        if is_curr:
            curr_ids.append(a_id)
            if dom_emotion:
                total_curr_emotions += 1
                if dom_emotion not in emotions_dict:
                    emotions_dict[dom_emotion] = {"count": 0}
                emotions_dict[dom_emotion]["count"] += 1
                emotions_dict[dom_emotion][s_type] = emotions_dict[dom_emotion].get(s_type, 0) + 1

            trends_list.append({
                "date": created_at.strftime("%Y-%m-%d"),
                "display_time": created_at.strftime("%b %d, %H:%M"),
                "sentiment_score": sent_score,
                "dominant_emotion": dom_emotion,
                "stress_score": str_score if str_score is not None else 0.0,
                "stress_level": str_level if str_level is not None else "low",
                "source": s_type,
            })
            trends_sources["all"] += 1
            trends_sources[s_type] = trends_sources.get(s_type, 0) + 1

            if str_score is not None:
                stress_total += 1
                stress_sum += float(str_score)
                if str_level in stress_dist:
                    stress_dist[str_level] += 1
                sa = stress_source_avg.setdefault(s_type, {"total": 0, "sum": 0.0})
                sa["total"] += 1
                sa["sum"] += float(str_score)
                if sig_json:
                    try:
                        for sig in _json.loads(sig_json):
                            typ = sig["type"]
                            signal_counts[typ] = signal_counts.get(typ, 0) + 1
                    except Exception:
                        pass

    def _fmt_sent(b):
        c = b["counts"]
        cnt_total = sum(c.values())
        return {
            "positive": c["positive"],
            "neutral": c["neutral"],
            "negative": c["negative"],
            "average_score": round(b["sum"] / b["total"], 2) if b["total"] > 0 else 0.0,
            "total": cnt_total,
            "sources": b["sources"],
        }

    curr_stats = _fmt_sent(buckets["curr"])
    prev_stats = _fmt_sent(buckets["prev"])
    sentiment_data = {
        "status": "insufficient_data" if curr_stats["total"] == 0 else "ok",
        "current": curr_stats,
        "previous": prev_stats,
    }

    emotions_list = []
    for emotion, counts in emotions_dict.items():
        row_e = dict(counts)
        row_e["emotion"] = emotion
        row_e["percentage"] = round((counts["count"] / total_curr_emotions) * 100, 1) if total_curr_emotions > 0 else 0
        emotions_list.append(row_e)
    emotions_list.sort(key=lambda x: x["count"], reverse=True)
    emotions_data = {"total_entries": total_curr_emotions, "emotions": emotions_list}

    trends_data = {"period": period, "data": trends_list, "sources": trends_sources}

    if stress_total == 0:
        stress_data = {"status": "insufficient_data", "average_score": 0, "distribution": {}, "common_signals": [], "sources": {}}
    else:
        stress_data = {
            "status": "ok",
            "average_score": round(stress_sum / stress_total, 2),
            "distribution": stress_dist,
            "common_signals": [{"type": k, "count": v} for k, v in sorted(signal_counts.items(), key=lambda i: i[1], reverse=True)],
            "sources": {k: round(v["sum"] / v["total"], 2) if v["total"] > 0 else 0 for k, v in stress_source_avg.items()},
        }

    # Fetch topics only when current analyses exist (0 extra queries when empty!)
    if not curr_ids:
        topics_data = {"status": "insufficient_data", "topics": []}
    else:
        topic_counts_raw = (
            db.query(Topic.topic_name, func.count(Topic.id), func.avg(Topic.score), NLPAnalysis.source_type)
            .join(NLPAnalysis, Topic.analysis_id == NLPAnalysis.id)
            .filter(Topic.analysis_id.in_(curr_ids))
            .group_by(Topic.topic_name, NLPAnalysis.source_type)
            .all()
        )
        if not topic_counts_raw:
            topics_data = {"status": "insufficient_data", "topics": []}
        else:
            aggregated = {}
            for t_name, count, avg_score, s_type in topic_counts_raw:
                agg = aggregated.setdefault(t_name, {"count": 0, "sum_score": 0.0})
                agg["count"] += count
                agg["sum_score"] += (avg_score or 0.0) * count
                agg[s_type] = agg.get(s_type, 0) + count

            top_t_names = sorted(aggregated.keys(), key=lambda k: aggregated[k]["count"], reverse=True)[:10]
            emotions_by_topic: Dict[str, List[Dict[str, Any]]] = {name: [] for name in top_t_names}
            stress_by_topic: Dict[str, float] = {}
            if top_t_names:
                for t_name, emotion, e_count in (
                    db.query(AspectAnalysis.aspect, AspectAnalysis.associated_emotion, func.count(AspectAnalysis.id))
                    .filter(AspectAnalysis.analysis_id.in_(curr_ids), AspectAnalysis.aspect.in_(top_t_names))
                    .group_by(AspectAnalysis.aspect, AspectAnalysis.associated_emotion)
                    .all()
                ):
                    emotions_by_topic.setdefault(t_name, []).append({"emotion": emotion, "count": e_count})

                for t_name, stress_avg in (
                    db.query(Topic.topic_name, func.avg(StressSignal.stress_score))
                    .join(StressSignal, StressSignal.analysis_id == Topic.analysis_id)
                    .filter(Topic.analysis_id.in_(curr_ids), Topic.topic_name.in_(top_t_names))
                    .group_by(Topic.topic_name)
                    .all()
                ):
                    stress_by_topic[t_name] = round(stress_avg, 2) if stress_avg else 0.0

            topics_list = []
            for t_name in top_t_names:
                agg = aggregated[t_name]
                t_data = {
                    "topic": t_name,
                    "frequency": agg["count"],
                    "average_relevance": round(agg["sum_score"] / agg["count"], 2) if agg["count"] else 0,
                    "associated_emotions": emotions_by_topic.get(t_name, []),
                    "average_stress": stress_by_topic.get(t_name, 0.0),
                }
                for k, v in agg.items():
                    if k not in ("count", "sum_score"):
                        t_data[k] = v
                topics_list.append(t_data)
            topics_data = {"status": "ok", "topics": topics_list}

    insights_data = _build_insights_from_parts(sentiment_data, emotions_data, stress_data, topics_data)
    payload = {
        "sentiment": sentiment_data,
        "emotions": emotions_data,
        "trends": trends_data,
        "stress": stress_data,
        "topics": topics_data,
        "insights": insights_data,
    }

    if use_ttl_cache:
        stamp = time.monotonic()
        s_iso = start_date.isoformat() if start_date else None
        e_iso = end_date.isoformat() if end_date else None
        with _ANALYTICS_CACHE_LOCK:
            if len(_ANALYTICS_CACHE) > 2000:
                _ANALYTICS_CACHE.clear()
            for ep_name, ep_val in (
                ("dashboard", payload),
                ("sentiment", sentiment_data),
                ("emotions", emotions_data),
                ("trends", trends_data),
                ("stress", stress_data),
                ("topics", topics_data),
                ("insights", insights_data),
            ):
                _ANALYTICS_CACHE[(user_id, ep_name, period, source, s_iso, e_iso)] = (stamp, ep_val)

    return payload


@router.get("/dashboard")
def get_dashboard_bundle(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    return compute_all_analytics(db, current_user.id, period, source, start_date, end_date)


@router.get("/insights")
def get_insights(
    period: str = Query("7d"),
    source: str = Query("all"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    def _compute():
        sentiment_data = get_sentiment(period, source, db, current_user, start_date, end_date)
        emotion_data = get_emotions(period, source, db, current_user, start_date, end_date)
        stress_data = get_stress_analytics(period, source, db, current_user, start_date, end_date)
        topic_data = get_topic_analytics(period, source, db, current_user, start_date, end_date)
        return _build_insights_from_parts(sentiment_data, emotion_data, stress_data, topic_data)

    return _cached_analytics(db, current_user.id, "insights", period, source, start_date, end_date, _compute)
