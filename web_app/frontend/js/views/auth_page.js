/**
 * MINDWATCH AI — Dedicated /login and /register Page View
 * Reuses the existing ApiClient + Auth.checkState() JWT flow without mocking.
 */
const AuthPageView = {
    _ambientCleanup: null,

    dispose() {
        if (this._ambientCleanup) {
            this._ambientCleanup();
            this._ambientCleanup = null;
        }
    },

    render(container, mode = 'login') {
        this.dispose();
        if (typeof Auth !== 'undefined' && Auth.user) {
            App.navigate('dashboard', { replace: true });
            return;
        }
        const isRegister = mode === 'register';
        container.innerHTML = `
            <div class="lp-grid-bg"></div>
            <canvas id="ap-ambient-canvas" style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:0;"></canvas>
            <div class="lp-orb" style="width:360px;height:360px;background:rgba(124,92,252,0.28);top:-60px;left:-80px;animation:mwFloatSoft 7s ease-in-out infinite;"></div>
            <div class="lp-orb" style="width:320px;height:320px;background:rgba(34,211,238,0.20);bottom:-60px;right:-80px;animation:mwFloatSoft 8.5s ease-in-out infinite reverse;"></div>

            <div class="lp-glass lp-auth-card mw-popup-enter">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
                    <a href="/" class="lp-brand" onclick="event.preventDefault(); App.navigate('landing');" style="font-size:17px;">
                        <div class="lp-brand-icon" style="width:34px;height:34px;"><i data-lucide="brain" style="width:18px;height:18px;"></i></div>
                        <span>MindWatch <span class="lp-gradient-text">AI</span></span>
                    </a>
                    <a href="/" class="lp-nav-link" style="font-size:13px;" onclick="event.preventDefault(); App.navigate('landing');">
                        ← Back to Home
                    </a>
                </div>

                <h1 style="font-size:26px;font-weight:700;margin-bottom:6px;">
                    ${isRegister ? 'Create your MindWatch account' : 'Welcome back'}
                </h1>
                <p style="font-size:14px;margin-bottom:24px;">
                    ${isRegister
                        ? 'Start private emotion journaling, stress monitoring, and AI wellness insights.'
                        : 'Sign in to access your private emotional wellness dashboard.'}
                </p>

                <div id="auth-page-error" class="hidden" style="margin-bottom:16px;padding:11px 14px;border-radius:10px;background:rgba(248,113,113,0.14);border:1px solid rgba(248,113,113,0.4);color:#FCA5A5;font-size:13.5px;"></div>

                <form id="auth-page-form" style="display:flex;flex-direction:column;gap:16px;">
                    ${isRegister ? `
                        <div>
                            <label style="display:block;font-size:12.5px;color:#CBD5E1;margin-bottom:6px;">Full Name</label>
                            <input type="text" id="ap-name" class="lp-auth-input" placeholder="How should we call you?" autocomplete="name" required>
                        </div>
                    ` : ''}
                    <div>
                        <label style="display:block;font-size:12.5px;color:#CBD5E1;margin-bottom:6px;">Email</label>
                        <input type="email" id="ap-email" class="lp-auth-input" placeholder="you@example.com" autocomplete="email" required>
                    </div>
                    <div>
                        <label style="display:block;font-size:12.5px;color:#CBD5E1;margin-bottom:6px;">Password</label>
                        <input type="password" id="ap-password" class="lp-auth-input" placeholder="••••••••" autocomplete="${isRegister ? 'new-password' : 'current-password'}" required>
                    </div>

                    <button type="submit" id="ap-submit-btn" class="lp-btn lp-btn-primary" style="width:100%;margin-top:6px;">
                        ${isRegister ? 'Create Account' : 'Sign In'}
                    </button>
                </form>

                <div style="text-align:center;margin-top:22px;font-size:13.5px;color:#94A3B8;">
                    ${isRegister
                        ? `Already have an account? <a href="/login" style="color:#22D3EE;font-weight:600;" onclick="event.preventDefault(); App.navigate('login');">Sign In</a>`
                        : `Don't have an account? <a href="/register" style="color:#22D3EE;font-weight:600;" onclick="event.preventDefault(); App.navigate('register');">Create one</a>`}
                </div>
            </div>
        `;

        if (typeof lucide !== 'undefined') lucide.createIcons();

        const apCanvas = document.getElementById('ap-ambient-canvas');
        if (apCanvas && typeof App !== 'undefined' && App.startAmbientParticles) {
            this._ambientCleanup = App.startAmbientParticles(
                apCanvas,
                () => document.getElementById('auth-page-shell')?.classList.contains('hidden'),
                55
            );
        }

        if (typeof App !== 'undefined' && !App.prefersReducedMotion?.() && typeof gsap !== 'undefined') {
            gsap.fromTo('.lp-auth-card',
                { y: 24, scale: 0.94, opacity: 0 },
                { y: 0, scale: 1, opacity: 1, duration: 0.45, ease: 'back.out(1.4)', clearProps: 'transform,opacity' }
            );
            gsap.fromTo('#auth-page-form > div, #ap-submit-btn',
                { y: 14, opacity: 0 },
                { y: 0, opacity: 1, duration: 0.38, stagger: 0.06, delay: 0.1, ease: 'power2.out', clearProps: 'transform,opacity' }
            );
        }

        const form = document.getElementById('auth-page-form');
        const errEl = document.getElementById('auth-page-error');
        const submitBtn = document.getElementById('ap-submit-btn');

        form?.addEventListener('submit', async e => {
            e.preventDefault();
            const email = document.getElementById('ap-email')?.value.trim() || '';
            const password = document.getElementById('ap-password')?.value || '';
            const name = document.getElementById('ap-name')?.value.trim() || '';

            if (!email || !password || (isRegister && !name)) {
                errEl.textContent = 'Please complete all required fields.';
                errEl.classList.remove('hidden');
                return;
            }
            errEl.classList.add('hidden');
            const orig = submitBtn.textContent;
            submitBtn.textContent = isRegister ? 'Creating account...' : 'Signing in...';
            submitBtn.disabled = true;

            try {
                if (isRegister) {
                    await ApiClient.post('/api/auth/register', { email, password, name });
                }
                const params = new URLSearchParams();
                params.append('username', email);
                params.append('password', password);
                const data = await ApiClient.postForm('/api/auth/login', params);
                localStorage.setItem('mindwatch_token', data.access_token);
                await Auth.checkState();
                App.navigate('dashboard', { replace: true });
            } catch (err) {
                errEl.textContent = err.message || 'Authentication failed.';
                errEl.classList.remove('hidden');
            } finally {
                if (submitBtn.isConnected) {
                    submitBtn.textContent = orig;
                    submitBtn.disabled = false;
                }
            }
        });
    }
};
