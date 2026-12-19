const isLocalHost = ['localhost', '127.0.0.1', ''].includes(window.location.hostname);
const configuredApiBase = (window.MINDWATCH_API_BASE || document.querySelector('meta[name="mindwatch-api-base"]')?.content || '').trim();
const defaultApiBase = (isLocalHost && ['8080', '8081', '8082'].includes(window.location.port))
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : window.location.origin;
const API_BASE_URL = (configuredApiBase || defaultApiBase).replace(/\/$/, '');

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

class ApiClient {
    static _getCache = new Map();
    static _inflight = new Map();
    static _CACHE_TTL_MS = 15000;

    static invalidateCache() {
        this._getCache.clear();
    }

    static get baseUrl() {
        return API_BASE_URL;
    }

    static getHeaders(includeContent = true) {
        const token = localStorage.getItem('mindwatch_token');
        const headers = {};
        if (includeContent) headers['Content-Type'] = 'application/json';
        if (token) headers['Authorization'] = `Bearer ${token}`;
        return headers;
    }

    static formatErrorDetail(detail, status) {
        if (typeof detail === 'string') return detail;
        if (Array.isArray(detail)) {
            return detail.map(item => item.msg || item.message || JSON.stringify(item)).join('; ') || `Request failed with status ${status}`;
        }
        if (detail && typeof detail === 'object') return detail.message || JSON.stringify(detail);
        return `Request failed with status ${status}`;
    }

    static async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        try {
            const response = await fetch(url, options);
            if (!response.ok) {
                if (response.status === 401) {
                    localStorage.removeItem('mindwatch_token');
                    window.dispatchEvent(new Event('authStateChanged'));
                    throw new Error('Session expired. Please log in again.');
                }
                const errData = await response.json().catch(() => ({}));
                throw new Error(this.formatErrorDetail(errData.detail, response.status));
            }
            if (response.status === 204) return null;
            return await response.json();
        } catch (error) {
            console.error(`API Error on ${endpoint}:`, error);
            throw error;
        }
    }

    static async requestBlob(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        const response = await fetch(url, options);
        if (!response.ok) {
            if (response.status === 401) {
                localStorage.removeItem('mindwatch_token');
                window.dispatchEvent(new Event('authStateChanged'));
            }
            const errData = await response.json().catch(() => ({}));
            throw new Error(this.formatErrorDetail(errData.detail, response.status));
        }
        return response.blob();
    }

    static get(endpoint, { fresh = false } = {}) {
        const token = localStorage.getItem('mindwatch_token') || 'anon';
        const cacheKey = `${token}:${endpoint}`;
        if (!fresh) {
            const cached = this._getCache.get(cacheKey);
            if (cached && (Date.now() - cached.ts) < this._CACHE_TTL_MS) {
                return Promise.resolve(structuredClone ? structuredClone(cached.data) : JSON.parse(JSON.stringify(cached.data)));
            }
            if (this._inflight.has(cacheKey)) {
                return this._inflight.get(cacheKey);
            }
        }
        const promise = this.request(endpoint, { method: 'GET', headers: this.getHeaders() })
            .then(data => {
                if (this._getCache.size > 200) this._getCache.clear();
                this._getCache.set(cacheKey, { ts: Date.now(), data });
                return data;
            })
            .finally(() => {
                this._inflight.delete(cacheKey);
            });
        this._inflight.set(cacheKey, promise);
        return promise;
    }

    static post(endpoint, data) {
        this.invalidateCache();
        return this.request(endpoint, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
    }

    static postForm(endpoint, formData) {
        this.invalidateCache();
        return this.request(endpoint, {
            method: 'POST',
            headers: this.getHeaders(false),
            body: formData
        });
    }

    static postMultipart(endpoint, formData) {
        this.invalidateCache();
        // Do not set Content-Type manually: the browser must add the multipart boundary.
        return this.request(endpoint, {
            method: 'POST',
            headers: this.getHeaders(false),
            body: formData
        });
    }

    static put(endpoint, data) {
        this.invalidateCache();
        return this.request(endpoint, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
    }

    static delete(endpoint) {
        this.invalidateCache();
        return this.request(endpoint, { method: 'DELETE', headers: this.getHeaders() });
    }

    static download(endpoint, filename) {
        return this.requestBlob(endpoint, { method: 'GET', headers: this.getHeaders(false) })
            .then(blob => {
                const url = URL.createObjectURL(blob);
                const anchor = document.createElement('a');
                anchor.href = url;
                anchor.download = filename;
                document.body.appendChild(anchor);
                anchor.click();
                anchor.remove();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
            });
    }
}

window.addEventListener('authStateChanged', () => ApiClient.invalidateCache());
