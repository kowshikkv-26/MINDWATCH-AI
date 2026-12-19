/**
 * Production Frontend Runtime Configuration
 *
 * Leave empty ("") for local development (auto-detects http://127.0.0.1:8000)
 * or when using Vercel reverse-proxy rewrites in vercel.json.
 *
 * For separate Vercel (frontend) + Render (backend) hosting, set this to
 * your Render Web Service URL (without a trailing slash):
 * Example: window.MINDWATCH_API_BASE = "https://mindwatch-ai-api.onrender.com";
 */
window.MINDWATCH_API_BASE = window.MINDWATCH_API_BASE || "";
