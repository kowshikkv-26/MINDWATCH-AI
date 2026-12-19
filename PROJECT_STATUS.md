# Project Status: MINDWATCH AI

## 1. Project Overview
MINDWATCH AI is a premium, AI-powered mental wellness monitoring & emotional intelligence platform. It processes personal journal entries to extract emotional states, linguistic stress signals, and thematic topics without fabricating clinical diagnoses. The system features a context-aware AI Assistant and professional PDF wellness reporting.

## 2. Current Architecture
- **Frontend**: Single Page Application (HTML/CSS/Vanilla JS) at `web_app/frontend/`.
- **Backend**: FastAPI at `web_app/backend/main.py`.
- **Database**: SQLite with SQLAlchemy ORM, tracking User, Journal, Analysis, Context, and Report histories.
- **NLP**: HuggingFace transformers (`j-hartmann/emotion-english-distilroberta-base`) combined with custom heuristic layers for sentiment, stress, and topics.
- **Assistant LLM**: Optional Hugging Face OpenAI-compatible provider using `openai/gpt-oss-120b` at `https://router.huggingface.co/v1`; the local fallback remains available when it is not configured or fails.
- **PDF Generation**: ReportLab (`reportlab`).
- **Deployment**: Local python execution (uvicorn backend, http.server frontend).

## 3. Features Implemented (Phases 1 - 7)
| Feature | Status | Description |
|---|---|---|
| Authentication & Database | Complete | JWT secured endpoints with complete user-isolated SQLite mappings. |
| Premium UX Transformation | Complete | Rebuilt the SPA into a commercial-grade, multi-view dashboard application. |
| Real NLP Pipeline | Complete | Fully automated journal analysis triggering Sentiments, Emotions, and Trends. |
| Stress & Topic Signals | Complete | Language-based extraction mapping themes (Work, Sleep) to stress metrics. |
| AI Wellness Assistant | Integrated | Persistent, isolated chat threads with a pre-LLM safety gate, bounded aggregated context, optional Hugging Face LLM responses, and deterministic local fallback. |
| Professional Reports | Complete | Secure PDF/JSON export generation with fixed and custom date ranges. |
| Analysis Tools | Complete | Manual, comparison, live text, audio, image, YouTube, Reddit, and X/Twitter tools with authenticated APIs. |

## 4. Current ML/NLP Models
**DistilRoBERTa Emotion Model**
- **Model name**: `j-hartmann/emotion-english-distilroberta-base`
- **Architecture**: DistilRoBERTa
- **Status**: IMPLEMENTED. Heavily utilized in `AnalysisService`.

## 5. Security & Privacy
- Zero cross-user data bleed. All Database relationships and file downloads strictly enforce `.filter(user_id == current_user.id)`.
- Pre-LLM Safety Pipeline routes urgent/concerning language to controlled responses before any external provider call. The classifier is rule-based and is not a clinically validated assessment.
- `HF_TOKEN` is backend-only, `.env` is ignored, and the provider sends only bounded aggregate context plus limited conversation history rather than raw journal history.

## 6. Testing Status
- Backend suite: `46 passed, 1 skipped` with `python -m pytest -q`.
- The skipped test is the opt-in real Hugging Face integration; it requires `HF_TOKEN` and `RUN_HF_INTEGRATION=1`.
- Mocked tests cover provider success, missing credentials, timeout/API/network/empty/malformed responses, HTTP failure categories, fallback activation, safety ordering, prompt boundaries, history limits, persistence, report reflection, rate limiting, and user isolation.
- `python -m pip check` reports `No broken requirements found`; Python compilation, Alembic schema consistency, and JavaScript syntax checks completed successfully.
- `HF_TOKEN` was not configured in the current environment, so a real external model response has not been claimed or measured.

## 7. Current Project Phase
- **Phase 6: Professional Wellness Reports**: COMPLETE.
- **Phase 7: Hugging Face Assistant Integration**: IMPLEMENTED and locally verified with mocks; live-provider verification remains pending an available `HF_TOKEN`.
- The system is functional with the local fallback when Hugging Face is not configured. This status does not assert production readiness or clinical validation.
