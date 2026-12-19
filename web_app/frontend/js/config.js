/**
 * Production Frontend Runtime Configuration
 *
 * Set MINDWATCH_API_BASE in Vercel Environment Variables so generate_config.js
 * injects your Render backend URL at build time, or leave empty ("") for
 * local development (auto-detects http://127.0.0.1:8000 / http://localhost:8000).
 */
window.MINDWATCH_API_BASE = window.MINDWATCH_API_BASE || "";
