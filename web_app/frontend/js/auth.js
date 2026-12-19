const Auth = {
    user: null,
    _checkGeneration: 0,

    init() {
        this.bindEvents();
        this.checkState();
        window.addEventListener('authStateChanged', () => this.checkState());
    },

    bindEvents() {
        const profileBtn = document.getElementById('profile-btn');
        const logoutBtn = document.getElementById('nav-logout');
        const authModal = document.getElementById('auth-modal');
        const closeBtn = document.getElementById('close-auth-modal');
        const toggleMode = document.getElementById('toggle-auth-mode');
        const submitBtn = document.getElementById('auth-submit-btn');
        const authForm = document.getElementById('auth-form');
        let isLogin = true;

        profileBtn?.addEventListener('click', () => {
            if (!this.user) this.showModal();
        });

        logoutBtn?.addEventListener('click', event => {
            event.preventDefault();
            this.logout();
        });

        closeBtn?.addEventListener('click', () => this.hideModal());
        authModal?.addEventListener('click', event => {
            if (event.target === authModal) this.hideModal();
        });

        toggleMode?.addEventListener('click', event => {
            event.preventDefault();
            isLogin = !isLogin;
            document.getElementById('auth-title').textContent = isLogin ? 'Welcome back' : 'Create an account';
            submitBtn.textContent = isLogin ? 'Sign In' : 'Sign Up';
            toggleMode.textContent = isLogin ? "Don't have an account? Create one" : "Already have an account? Sign in";
            document.getElementById('auth-name-group').classList.toggle('hidden', isLogin);
            this.hideError();
        });

        const submit = async event => {
            event?.preventDefault();
            const email = document.getElementById('auth-email').value.trim();
            const password = document.getElementById('auth-password').value;
            const name = document.getElementById('auth-name').value.trim();

            if (!email || !password) {
                this.showError('Email and password are required.');
                return;
            }
            if (!isLogin && !name) {
                this.showError('Please enter your name.');
                return;
            }

            const originalText = submitBtn.textContent;
            submitBtn.textContent = 'Loading...';
            submitBtn.disabled = true;

            try {
                if (!isLogin) {
                    await ApiClient.post('/api/auth/register', { email, password, name });
                }
                const params = new URLSearchParams();
                params.append('username', email);
                params.append('password', password);
                const data = await ApiClient.postForm('/api/auth/login', params);
                localStorage.setItem('mindwatch_token', data.access_token);
                this.hideModal();
                await this.checkState();
            } catch (error) {
                this.showError(error.message || 'Authentication failed.');
            } finally {
                submitBtn.textContent = originalText;
                submitBtn.disabled = false;
            }
        };

        authForm?.addEventListener('submit', submit);
    },

    async checkState() {
        const generation = ++this._checkGeneration;
        const token = localStorage.getItem('mindwatch_token');
        const usernameEl = document.getElementById('topbar-username');
        const logoutLink = document.getElementById('nav-logout');

        if (!token) {
            this.user = null;
            if (usernameEl) usernameEl.textContent = 'Sign In';
            logoutLink?.classList.add('hidden');
            window.dispatchEvent(new CustomEvent('authResolved', { detail: { isAuthenticated: false } }));
            return;
        }

        try {
            const user = await ApiClient.get('/api/auth/me');
            if (generation !== this._checkGeneration || localStorage.getItem('mindwatch_token') !== token) return;
            this.user = user;
            if (usernameEl) usernameEl.textContent = user.name || user.email.split('@')[0];
            logoutLink?.classList.remove('hidden');
            window.dispatchEvent(new CustomEvent('authResolved', { detail: { isAuthenticated: true, user } }));
        } catch (error) {
            if (generation !== this._checkGeneration) return;
            this.user = null;
            localStorage.removeItem('mindwatch_token');
            if (usernameEl) usernameEl.textContent = 'Sign In';
            logoutLink?.classList.add('hidden');
            window.dispatchEvent(new CustomEvent('authResolved', { detail: { isAuthenticated: false } }));
        }
    },

    logout() {
        localStorage.removeItem('mindwatch_token');
        this.user = null;
        window.dispatchEvent(new Event('authStateChanged'));
    },

    showModal() {
        document.getElementById('auth-modal')?.classList.add('active');
        this.hideError();
        setTimeout(() => document.getElementById('auth-email')?.focus(), 0);
    },

    hideModal() {
        document.getElementById('auth-modal')?.classList.remove('active');
    },

    showError(message) {
        const element = document.getElementById('auth-error');
        if (!element) return;
        element.textContent = message;
        element.classList.remove('hidden');
    },

    hideError() {
        document.getElementById('auth-error')?.classList.add('hidden');
    }
};
