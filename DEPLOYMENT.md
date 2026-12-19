# MindWatch AI — Production Deployment Guide (Render + Vercel + Neon)

## 1. Push Code to GitHub
Run in an interactive terminal from the repository root:
```powershell
git push -u origin main
```

---

## 2. Deploy Backend on Render (`web_app/backend`)
1. Go to [Render Dashboard](https://dashboard.render.com/) → **New +** → **Blueprint** (or **Web Service**) and connect `kowshikkv-26/MINDWATCH-AI`.
   - `render.yaml` at the repo root pre-configures the service in **`virginia` (`us-east-1`)** so database latency to Neon PostgreSQL (`us-east-1`) stays under a few milliseconds.
2. Set the required secret environment variables in Render:
   - `DATABASE_URL`: Your Neon PostgreSQL pooled connection string (`postgresql://...` with `?sslmode=require&channel_binding=require`).
   - `GROQ_API_KEY`: Your Groq API key (`AI_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`).
   - `CORS_ORIGINS`: Your Vercel frontend URL (e.g. `https://mindwatch-ai.vercel.app`) — `CORS_ORIGIN_REGEX=https://.*\.vercel\.app` is also preconfigured for Vercel preview URLs.
   - Optional integrations: `YOUTUBE_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
   - Optional 512 MB Free-Tier memory mode: If local PyTorch DistilRoBERTa exceeds Render Free Tier memory, set `EMOTION_PROVIDER=hf_api` and `HF_TOKEN=<your_hf_token>`.
3. Verify health endpoint after deploy:
   - `https://<your-render-service>.onrender.com/health` → `{"status":"ok","model_loaded":...}`

---

## 3. Deploy Frontend on Vercel (`web_app/frontend`)
1. Set your Render backend URL in `web_app/frontend/js/config.js`:
   ```js
   window.MINDWATCH_API_BASE = "https://<your-render-service>.onrender.com";
   ```
   Commit and push that change (or alternatively add Vercel proxy rewrites in `web_app/frontend/vercel.json` for `/api/:path*`, `/analyze/:path*`, and `/health` pointing to your Render URL).
2. In [Vercel Dashboard](https://vercel.com/) → **Add New Project** → import `kowshikkv-26/MINDWATCH-AI`:
   - Recommended **Root Directory**: `web_app/frontend` (Framework Preset: `Other`, Build Command: empty, Output Directory: `.`).
   - Or deploy from repo root directly (root `vercel.json` outputs `web_app/frontend` and `.vercelignore` excludes backend files).
3. Visit your Vercel URL: `/`, `/login`, `/register`, and `/dashboard` will all work with SPA routing.
