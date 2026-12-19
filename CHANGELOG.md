# Changelog

## [Unreleased]

### Hugging Face assistant integration
- Added the backend-only `HuggingFaceProvider` for `openai/gpt-oss-120b` through the Hugging Face OpenAI-compatible API.
- Added centralized `HF_TOKEN`, `HF_MODEL`, `HF_BASE_URL`, and `HF_TIMEOUT` settings and an `openai` client dependency.
- Kept `FallbackProvider` active for missing credentials, timeouts, network/API errors, rate limits, malformed responses, and empty responses.
- Added a dedicated non-diagnostic system prompt, bounded user-scoped aggregate context, five-message conversation history, and prompt-injection protections.
- Preserved the pre-provider safety gate, authentication, user isolation, conversation persistence, and existing API/frontend response contracts; report reflections use the same safety/provider seam.
- Added mocked provider tests and an opt-in real-provider integration test; the normal suite does not call Hugging Face.

### Reliability and security fixes
- Fixed assistant validation/rate-limit ordering and persisted assistant context with conversations.
- Fixed journal edits to rerun NLP analysis instead of retaining stale metrics.
- Fixed custom report date ranges, report download authentication, analytics topic joins, and report storage paths.
- Added authenticated media uploads with size/type validation and guaranteed temporary-file cleanup.
- Made DeepFace image analysis lazy, Windows-safe, YuNet-based, and JSON-serializable.
- Hardened CORS, JWT secret defaults, dependency isolation, and frontend account-state resets.
- Repaired SPA routing, tool request contracts, report downloads, responsive layouts, and live text analysis.

### Phase 6 — Professional Reports & Export
- **Automated Report Generation**: Single-click generation for Weekly, Monthly, 90-Day, and Custom reports.
- **PDF Render Engine**: Implemented `reportlab` backend to structure professional, non-clinical wellness PDFs.
- **JSON Export**: Structured data exports for portability.
- **Report History**: Track, view, download, and delete previously generated reports directly from the UI.
- **Strict Data Access**: Secure Blob-based authenticated file transfers protecting report privacy.
- **AI Reflection**: Optional LLM-powered context summaries embedded directly into generated reports.

### Phase 5 — Conversational Wellness Assistant
- **Context-aware AI Assistant**: Built a conversational agent UI connected to user analytics.
- **Fallback Provider**: Engineered a deterministic fallback if external LLMs are disconnected.
- **Safety Pipeline**: Implemented a keyword-based pre-classifier to catch URGENT/CONCERNING language.
- **Conversation Persistence**: SQL-backed memory scoping messages securely to individual users.

### Phase 4 — Stress, Topics & Aspects
- **Stress Detection Service**: Language-based stress signals identifying academic, work, and uncertainty pressures.
- **Topic Extraction Service**: Heuristic pipeline extracting dynamic common themes (e.g. sleep, work).
- **Aspect Analysis**: Associated surrounding sentiments closely with derived topics.
- **Analytics Visualization**: Mapped Stress and Topics into the Dashboard and interactive Trends tabs.

### Phase 3 — Real NLP Analytics & Trend Engine
- **Real Journal Analysis Pipeline**: Automatic DistilRoBERTa analysis triggered on journal creation.
- **Sentiment Model Mapping**: Documented and implemented `SentimentService` to convert emotion distributions to positive/neutral/negative.
- **Database Enhancement**: Updated `NLPAnalysis` model with `emotion_scores` and `model_name` via Alembic migrations.
- **Trend APIs**: Implemented `/api/analytics/trends`, `/api/analytics/emotions`, `/api/analytics/sentiment`, and `/api/analytics/insights`.
- **Dashboard & Trends**: Replaced all mocked frontend Chart.js data with real REST API endpoints.

### Phase 2 — Premium UX
- **Design System**: Created complete token-based CSS architecture adhering to premium SaaS standards.
- **SPA Router**: Developed robust Vanilla JS client-side router (`app.js`).
- **Authentication UX**: Added modal-based login/signup flows with proper API bindings.
- **Core Views**: Dashboard, Journal, Emotional Analysis, Trends, Tools.

### Phase 1 — Foundation
- FastAPI backend, SQLite + SQLAlchemy, User Models, JWT Auth.
