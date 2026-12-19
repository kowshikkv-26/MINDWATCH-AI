/**
 * Production Frontend Runtime Configuration
 *
 * Locally (localhost / 127.0.0.1), leaves MINDWATCH_API_BASE empty so api.js
 * automatically routes to http://127.0.0.1:8000 / http://localhost:8000.
 * In deployed production (Vercel), defaults to the live Render backend URL.
 */
(function () {
    const isLocal = ["localhost", "127.0.0.1", ""].includes(window.location.hostname);
    if (!window.MINDWATCH_API_BASE && !isLocal) {
        window.MINDWATCH_API_BASE = "https://mindwatch-ai-3czm.onrender.com";
    }
})();
