/**
 * MINDWATCH AI — Standalone Animated Landing Page
 * Visually separated from the Sage Green + Cream dashboard (#app-container).
 * Uses GSAP + ScrollTrigger, Three.js, Lucide icons, and Chart.js preview.
 */
const LandingView = {
    _threeCleanup: null,
    _gsapCtx: null,
    _scrollHandler: null,
    _previewCharts: [],
    _activeEmotion: 'happiness',
    _activeFeatureIdx: null,
    _stressAnimated: false,

    EMOTIONS: [
        {
            id: 'happiness',
            name: 'Happiness',
            icon: 'smile',
            color: '#22D3EE',
            bg: 'rgba(34, 211, 238, 0.14)',
            border: 'rgba(34, 211, 238, 0.35)',
            glow: 'rgba(34, 211, 238, 0.28)',
            score: '86% Positive Signal',
            desc: 'Reflects warmth, contentment, and emotional uplift. MindWatch tracks positive momentum to highlight habits that nourish calm.'
        },
        {
            id: 'sadness',
            name: 'Sadness',
            icon: 'cloud-rain',
            color: '#60A5FA',
            bg: 'rgba(96, 165, 250, 0.14)',
            border: 'rgba(96, 165, 250, 0.35)',
            glow: 'rgba(96, 165, 250, 0.28)',
            score: 'Reflective Tone',
            desc: 'Captures low mood, fatigue, or heaviness in language and expression, offering gentle coping exercises and supportive check-ins.'
        },
        {
            id: 'anger',
            name: 'Anger',
            icon: 'flame',
            color: '#F87171',
            bg: 'rgba(248, 113, 113, 0.14)',
            border: 'rgba(248, 113, 113, 0.35)',
            glow: 'rgba(248, 113, 113, 0.28)',
            score: 'High-Arousal Signal',
            desc: 'Identifies frustration, tension, or boundary strain so you can spot recurring stressors and decompress before burnout builds.'
        },
        {
            id: 'fear',
            name: 'Fear',
            icon: 'alert-triangle',
            color: '#C084FC',
            bg: 'rgba(192, 132, 252, 0.14)',
            border: 'rgba(192, 132, 252, 0.35)',
            glow: 'rgba(192, 132, 252, 0.28)',
            score: 'Anxiety & Uncertainty',
            desc: 'Detects worry, apprehension, and future-focused overwhelm—contributing strongly to MindWatch weighted stress awareness.'
        },
        {
            id: 'disgust',
            name: 'Disgust',
            icon: 'shield-alert',
            color: '#A78BFA',
            bg: 'rgba(167, 139, 250, 0.14)',
            border: 'rgba(167, 139, 250, 0.35)',
            glow: 'rgba(167, 139, 250, 0.28)',
            score: 'Aversion Signal',
            desc: 'Recognizes strong rejection, discomfort, or emotional aversion in text and visual cues to map triggers in daily environments.'
        },
        {
            id: 'surprise',
            name: 'Surprise',
            icon: 'zap',
            color: '#FBBF24',
            bg: 'rgba(251, 191, 36, 0.14)',
            border: 'rgba(251, 191, 36, 0.35)',
            glow: 'rgba(251, 191, 36, 0.28)',
            score: 'Sudden Shift',
            desc: 'Highlights unexpected events or sharp emotional transitions in journals, audio clips, and media reactions.'
        },
        {
            id: 'neutral',
            name: 'Neutral',
            icon: 'minus-circle',
            color: '#94A3B8',
            bg: 'rgba(148, 163, 184, 0.14)',
            border: 'rgba(148, 163, 184, 0.35)',
            glow: 'rgba(148, 163, 184, 0.24)',
            score: 'Balanced Baseline',
            desc: 'Represents steady, grounded, factual expression—vital as a calm baseline for comparing shifts across weeks.'
        }
    ],

    FEATURES: [
        {
            title: 'AI-Based Emotion Detection',
            icon: 'brain',
            summary: 'DistilRoBERTa transformer classification across 7 distinct emotion states.',
            detail: 'Evaluates journal entries, notes, and reflections using j-hartmann/emotion-english-distilroberta-base with calibrated confidence probabilities.'
        },
        {
            title: 'NLP and Sentiment Analysis',
            icon: 'sparkles',
            summary: 'Polarized sentiment scoring from -1.0 to +1.0 with aspect & topic extraction.',
            detail: 'Identifies recurring themes (work, sleep, academics, relationships) and links emotional sentiment directly to each topic.'
        },
        {
            title: 'Facial Expression Analysis',
            icon: 'scan-face',
            summary: 'Camera & image emotion recognition powered by DeepFace + YuNet.',
            detail: 'Analyzes uploaded images or live webcam frames to detect facial emotional cues and correlate them with stress signals.'
        },
        {
            title: 'Voice Emotion Analysis',
            icon: 'mic',
            summary: 'Speech-to-text transcription paired with deep emotion & stress scoring.',
            detail: 'Transcribes uploaded voice notes cleanly and runs full NLP, sentiment, and stress-language evaluation automatically.'
        },
        {
            title: 'YouTube Video Analysis',
            icon: 'youtube',
            summary: 'Measure audience & comment emotional tone on any YouTube video.',
            detail: 'Fetches video comments via YouTube Data API v3 and summarizes emotional distribution and sentiment shifts.'
        },
        {
            title: 'YouTube Channel Analysis',
            icon: 'tv',
            summary: 'Aggregate emotional themes across recent channel uploads.',
            detail: 'Inspects recent channel videos and comment threads to reveal overarching emotional tone and community mood.'
        },
        {
            title: 'Automated PDF Wellness Reports',
            icon: 'file-text',
            summary: 'Export 7-day, 30-day, 90-day, or custom PDF & JSON summaries.',
            detail: 'Generates formatted clinical-style wellness reports with emotion charts, topic breakdowns, and AI-assisted reflections.'
        },
        {
            title: 'WhatsApp High-Stress Alerts',
            icon: 'bell-ring',
            summary: 'Instant Telegram & WhatsApp notifications when stress crosses threshold.',
            detail: 'Dispatches proactive alerts via Telegram Bot or Twilio WhatsApp when your stress score enters the PSS-10 high-stress band (≥ 0.68).'
        },
        {
            title: 'Secure Personal Journaling',
            icon: 'lock',
            summary: 'Private JWT-authenticated journals stored safely in Neon PostgreSQL.',
            detail: 'Per-user isolated journal history with instant edit/re-analyze support; raw entries are never exposed to external LLMs.'
        },
        {
            title: 'Real-Time Emotion Dashboard',
            icon: 'activity',
            summary: 'Interactive charts, trend lines, insights, and relaxation support.',
            detail: 'Tracks daily sentiment trends, dominant emotions, stress bands, and connects directly to MindWatch AI Assistant & support tools.'
        }
    ],

    dispose() {
        if (this._threeCleanup) {
            this._threeCleanup();
            this._threeCleanup = null;
        }
        if (this._gsapCtx) {
            try { this._gsapCtx.revert(); } catch (_) {}
            this._gsapCtx = null;
        }
        if (this._scrollHandler) {
            window.removeEventListener('scroll', this._scrollHandler);
            this._scrollHandler = null;
        }
        this._previewCharts.forEach(ch => {
            try { ch?.destroy(); } catch (_) {}
        });
        this._previewCharts = [];
        this._stressAnimated = false;
    },

    getStartAction() {
        if (typeof Auth !== 'undefined' && Auth.user) {
            App.navigate('dashboard');
        } else {
            App.navigate('login');
        }
    },

    scrollToSection(sectionId) {
        const el = document.getElementById(sectionId);
        if (!el) return;
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
        const nav = document.getElementById('lp-navbar');
        if (nav) nav.classList.remove('menu-open');
    },

    render(container) {
        this.dispose();
        const isLoggedIn = typeof Auth !== 'undefined' && Boolean(Auth.user);

        container.innerHTML = `
            <div class="lp-grid-bg"></div>
            <div class="lp-orb" data-parallax="0.18" style="width:420px;height:420px;background:rgba(124,92,252,0.28);top:-60px;left:-120px;"></div>
            <div class="lp-orb" data-parallax="-0.14" style="width:360px;height:360px;background:rgba(34,211,238,0.20);top:360px;right:-100px;"></div>
            <div class="lp-orb" data-parallax="0.12" style="width:380px;height:380px;background:rgba(96,165,250,0.16);top:1650px;left:-100px;"></div>

            <!-- Sticky Transparent-to-Glass Navbar -->
            <header class="lp-navbar" id="lp-navbar">
                <div class="lp-container lp-nav-inner">
                    <a href="/" class="lp-brand" onclick="event.preventDefault(); window.scrollTo({top:0,behavior:'smooth'});">
                        <div class="lp-brand-icon"><i data-lucide="brain" style="width:20px;height:20px;"></i></div>
                        <span>MindWatch <span class="lp-gradient-text">AI</span></span>
                    </a>

                    <nav class="lp-nav-links" aria-label="Primary navigation">
                        <a href="#about-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('about-section');">About</a>
                        <a href="#how-it-works-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('how-it-works-section');">How It Works</a>
                        <a href="#emotions-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('emotions-section');">Emotions</a>
                        <a href="#features-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('features-section');">Features</a>
                        <a href="#preview-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('preview-section');">Preview</a>
                    </nav>

                    <div class="lp-nav-actions">
                        ${isLoggedIn
                            ? `<button type="button" class="lp-btn lp-btn-primary" style="padding:10px 18px;" onclick="App.navigate('dashboard')">
                                <i data-lucide="layout-dashboard" style="width:16px;height:16px;"></i> Dashboard
                               </button>`
                            : `<button type="button" class="lp-btn lp-btn-secondary" style="padding:9px 16px;" onclick="App.navigate('login')">Sign In</button>
                               <button type="button" class="lp-btn lp-btn-primary" style="padding:10px 18px;" onclick="LandingView.getStartAction()">Get Started</button>`
                        }
                        <button type="button" class="lp-mobile-toggle" aria-label="Toggle menu" onclick="document.getElementById('lp-navbar')?.classList.toggle('menu-open')">
                            <i data-lucide="menu" style="width:20px;height:20px;"></i>
                        </button>
                    </div>
                </div>
            </header>

            <!-- 2. HERO SECTION -->
            <section class="lp-hero" id="hero-section">
                <div class="lp-container">
                    <div class="lp-hero-grid">
                        <div class="lp-hero-copy">
                            <div class="lp-pill lp-reveal">
                                <span class="lp-pulse-dot" style="background:#22D3EE;"></span>
                                AI Mental Health Monitoring • NLP &amp; Sentiment Intelligence
                            </div>
                            <h1 class="lp-hero-title lp-reveal">
                                Understand Your Mind. <span class="lp-gradient-text">Take Control of Your Wellbeing.</span>
                            </h1>
                            <p class="lp-hero-sub lp-reveal">
                                Your personal AI-powered mental wellness companion. Understand your emotions, monitor stress patterns, and take meaningful steps toward a healthier mind.
                            </p>
                            <div class="lp-reveal" style="display:flex;gap:14px;flex-wrap:wrap;">
                                <button type="button" class="lp-btn lp-btn-primary" onclick="LandingView.getStartAction()">
                                    <span>${isLoggedIn ? 'Open Dashboard' : 'Get Started'}</span>
                                    <i data-lucide="arrow-right" style="width:18px;height:18px;"></i>
                                </button>
                                <button type="button" class="lp-btn lp-btn-secondary" onclick="LandingView.scrollToSection('features-section')">
                                    <i data-lucide="sparkles" style="width:17px;height:17px;color:#22D3EE;"></i>
                                    <span>Explore Features</span>
                                </button>
                            </div>
                            <div class="lp-reveal" style="display:flex;gap:24px;flex-wrap:wrap;margin-top:34px;font-size:13px;color:#94A3B8;">
                                <span style="display:inline-flex;align-items:center;gap:7px;"><i data-lucide="cpu" style="width:15px;height:15px;color:#A78BFA;"></i> DistilRoBERTa 7-Emotion NLP</span>
                                <span style="display:inline-flex;align-items:center;gap:7px;"><i data-lucide="shield-check" style="width:15px;height:15px;color:#22D3EE;"></i> Private JWT Isolation</span>
                                <span style="display:inline-flex;align-items:center;gap:7px;"><i data-lucide="activity" style="width:15px;height:15px;color:#60A5FA;"></i> PSS-10 Stress Scoring</span>
                            </div>
                        </div>

                        <!-- Right: 3D Abstract Brain + Floating Emotion & Stress Cards -->
                        <div class="lp-hero-visual lp-reveal">
                            <canvas id="lp-brain-canvas" aria-label="Interactive 3D neural brain illustration"></canvas>

                            <div class="lp-float-card" style="top:18px;left:18px;">
                                <div class="lp-icon-badge" style="width:36px;height:36px;border-radius:10px;">
                                    <i data-lucide="smile" style="width:18px;height:18px;color:#22D3EE;"></i>
                                </div>
                                <div>
                                    <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em;">Emotion Signal</div>
                                    <div style="font-size:13.5px;font-weight:700;color:#F8FAFC;">Calm &amp; Joy • 84%</div>
                                </div>
                            </div>

                            <div class="lp-float-card delay-1" style="top:96px;right:18px;">
                                <span class="lp-pulse-dot" style="background:#34D399;"></span>
                                <div>
                                    <div style="font-size:11px;color:#94A3B8;">Stress Indicator</div>
                                    <div style="font-size:13px;font-weight:700;color:#34D399;">0.24 • Low Stress (10/40)</div>
                                </div>
                            </div>

                            <div class="lp-float-card delay-2" style="bottom:20px;left:20px;right:20px;justify-content:space-between;">
                                <div style="display:flex;align-items:center;gap:10px;">
                                    <i data-lucide="sparkles" style="width:18px;height:18px;color:#C4B5FD;"></i>
                                    <div>
                                        <div style="font-size:12px;font-weight:600;color:#F8FAFC;">AI Insight • Reflection Ready</div>
                                        <div style="font-size:11.5px;color:#94A3B8;">Sentiment improved +0.18 over last 7 days</div>
                                    </div>
                                </div>
                                <span style="font-size:11px;padding:4px 10px;border-radius:9999px;background:rgba(124,92,252,0.25);color:#C4B5FD;font-weight:600;">Live NLP</span>
                            </div>
                        </div>
                    </div>
                </div>

                <a href="#about-section" class="lp-scroll-cue" onclick="event.preventDefault(); LandingView.scrollToSection('about-section');">
                    <span>Scroll</span>
                    <i data-lucide="chevron-down" style="width:18px;height:18px;"></i>
                </a>
            </section>

            <!-- 4. ABOUT MINDWATCH SECTION -->
            <section class="lp-section" id="about-section">
                <div class="lp-container">
                    <div class="lp-about-grid">
                        <div class="lp-glass lp-parallax-img" style="padding:32px;position:relative;overflow:hidden;">
                            <div style="position:absolute;inset:0;background:radial-gradient(circle at 30% 20%, rgba(124,92,252,0.22), transparent 65%);pointer-events:none;"></div>
                            <svg viewBox="0 0 420 340" width="100%" aria-hidden="true" style="position:relative;z-index:1;">
                                <defs>
                                    <linearGradient id="lpLineGrad" x1="0" y1="0" x2="1" y2="1">
                                        <stop offset="0%" stop-color="#7C5CFC"/>
                                        <stop offset="50%" stop-color="#60A5FA"/>
                                        <stop offset="100%" stop-color="#22D3EE"/>
                                    </linearGradient>
                                </defs>
                                <circle cx="210" cy="170" r="126" fill="none" stroke="rgba(196,181,253,0.14)" stroke-width="1.5" stroke-dasharray="6 6"/>
                                <circle cx="210" cy="170" r="88" fill="none" stroke="url(#lpLineGrad)" stroke-width="2" opacity="0.7"/>
                                <path d="M55 210 Q 125 110, 210 170 T 365 130" fill="none" stroke="url(#lpLineGrad)" stroke-width="3.5" stroke-linecap="round"/>
                                <path d="M55 245 Q 140 205, 210 170 T 365 195" fill="none" stroke="rgba(34,211,238,0.45)" stroke-width="2" stroke-linecap="round"/>
                                <circle cx="210" cy="170" r="24" fill="rgba(124,92,252,0.3)" stroke="#C4B5FD" stroke-width="2"/>
                                <circle cx="210" cy="170" r="9" fill="#22D3EE"/>
                                <circle cx="122" cy="150" r="7" fill="#60A5FA"/>
                                <circle cx="298" cy="156" r="7" fill="#C4B5FD"/>
                                <circle cx="155" cy="222" r="6" fill="#22D3EE"/>
                                <circle cx="272" cy="212" r="6" fill="#7C5CFC"/>
                                <text x="24" y="34" fill="#94A3B8" font-size="11" font-family="Plus Jakarta Sans, sans-serif">EMOTION SPECTRUM • NLP PIPELINE</text>
                                <text x="24" y="320" fill="#22D3EE" font-size="11" font-family="Plus Jakarta Sans, sans-serif">7 EMOTIONS + WEIGHTED STRESS INDEX</text>
                            </svg>
                        </div>

                        <div>
                            <div class="lp-pill lp-reveal">About MindWatch AI</div>
                            <h2 class="lp-section-title lp-reveal" style="text-align:left;margin-top:16px;">
                                Your Mental Wellness, <span class="lp-gradient-text">Powered by Intelligence.</span>
                            </h2>
                            <p class="lp-reveal" style="font-size:16px;line-height:1.7;">
                                MindWatch AI combines artificial intelligence, natural language processing, and emotion analysis to transform everyday reflections, voice notes, and digital interactions into clear, compassionate wellbeing insights.
                            </p>

                            <div class="lp-about-cards">
                                <div class="lp-glass lp-feature-row lp-stagger">
                                    <div class="lp-icon-badge"><i data-lucide="heart-pulse" style="width:22px;height:22px;"></i></div>
                                    <div>
                                        <h3 style="font-size:17px;margin-bottom:4px;">Emotion Detection</h3>
                                        <p style="font-size:14px;margin:0;">Understand emotional patterns using AI-powered NLP and sentiment analysis.</p>
                                    </div>
                                </div>
                                <div class="lp-glass lp-feature-row lp-stagger">
                                    <div class="lp-icon-badge"><i data-lucide="gauge" style="width:22px;height:22px;color:#22D3EE;"></i></div>
                                    <div>
                                        <h3 style="font-size:17px;margin-bottom:4px;">Stress Monitoring</h3>
                                        <p style="font-size:14px;margin:0;">Estimate stress levels through intelligent emotional analysis.</p>
                                    </div>
                                </div>
                                <div class="lp-glass lp-feature-row lp-stagger">
                                    <div class="lp-icon-badge"><i data-lucide="file-bar-chart" style="width:22px;height:22px;color:#60A5FA;"></i></div>
                                    <div>
                                        <h3 style="font-size:17px;margin-bottom:4px;">Personalized Wellness Insights</h3>
                                        <p style="font-size:14px;margin:0;">Generate reports and insights to help users understand their emotional wellbeing.</p>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 5. HOW IT WORKS SECTION -->
            <section class="lp-section" id="how-it-works-section">
                <div class="lp-container">
                    <div class="lp-section-head">
                        <div class="lp-pill lp-reveal">How It Works</div>
                        <h2 class="lp-section-title lp-reveal">From Everyday Expression to <span class="lp-gradient-text">Clear Self-Understanding</span></h2>
                        <p class="lp-reveal">Three transparent stages turn raw words, voice, or facial cues into structured emotional trends.</p>
                    </div>

                    <div class="lp-steps-wrap">
                        <div class="lp-steps-connector" aria-hidden="true">
                            <div class="lp-steps-connector-fill" id="lp-step-line"></div>
                        </div>

                        <div class="lp-glass lp-step-card lp-stagger">
                            <div class="lp-step-num">01</div>
                            <h3 style="font-size:20px;margin-bottom:12px;">Share Your Input</h3>
                            <ul style="display:flex;flex-direction:column;gap:10px;color:#CBD5E1;font-size:14px;list-style:none;padding:0;margin:0;">
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="book-open" style="width:16px;height:16px;color:#22D3EE;"></i> Text journal entries</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="mic" style="width:16px;height:16px;color:#60A5FA;"></i> Voice input</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="scan-face" style="width:16px;height:16px;color:#C4B5FD;"></i> Facial emotion analysis</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="share-2" style="width:16px;height:16px;color:#A78BFA;"></i> Supported social media content analysis</li>
                            </ul>
                        </div>

                        <div class="lp-glass lp-step-card lp-stagger">
                            <div class="lp-step-num">02</div>
                            <h3 style="font-size:20px;margin-bottom:12px;">AI Emotion Analysis</h3>
                            <ul style="display:flex;flex-direction:column;gap:10px;color:#CBD5E1;font-size:14px;list-style:none;padding:0;margin:0;">
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="cpu" style="width:16px;height:16px;color:#22D3EE;"></i> NLP processing</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="layers" style="width:16px;height:16px;color:#60A5FA;"></i> DistilRoBERTa emotion classification</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="grid" style="width:16px;height:16px;color:#C4B5FD;"></i> Seven emotion categories</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="sliders" style="width:16px;height:16px;color:#A78BFA;"></i> Weighted stress score calculation</li>
                            </ul>
                        </div>

                        <div class="lp-glass lp-step-card lp-stagger">
                            <div class="lp-step-num">03</div>
                            <h3 style="font-size:20px;margin-bottom:12px;">Personalized Insights</h3>
                            <ul style="display:flex;flex-direction:column;gap:10px;color:#CBD5E1;font-size:14px;list-style:none;padding:0;margin:0;">
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="bar-chart-3" style="width:16px;height:16px;color:#22D3EE;"></i> Emotion visualization</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="activity" style="width:16px;height:16px;color:#60A5FA;"></i> Stress monitoring</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="file-text" style="width:16px;height:16px;color:#C4B5FD;"></i> Wellness reports</li>
                                <li style="display:flex;align-items:center;gap:9px;"><i data-lucide="compass" style="width:16px;height:16px;color:#A78BFA;"></i> Personalized recommendations</li>
                            </ul>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 6. EMOTION INTELLIGENCE SECTION (7 Emotions) -->
            <section class="lp-section" id="emotions-section">
                <div class="lp-container">
                    <div class="lp-section-head">
                        <div class="lp-pill lp-reveal">Emotion Intelligence</div>
                        <h2 class="lp-section-title lp-reveal">Seven Core Emotions, <span class="lp-gradient-text">Decoded in Real Time</span></h2>
                        <p class="lp-reveal">Hover or tap any emotion card to inspect how MindWatch AI interprets subtle emotional cues.</p>
                    </div>

                    <div class="lp-emotions-grid" id="lp-emotions-grid">
                        ${this.EMOTIONS.map(em => `
                            <button type="button" class="lp-glass lp-emotion-card ${em.id === this._activeEmotion ? 'active' : ''}"
                                data-emotion="${em.id}"
                                style="--emo-color:${em.color};--emo-bg:${em.bg};--emo-border:${em.border};--emo-glow:${em.glow};"
                                onmouseenter="LandingView.selectEmotion('${em.id}')"
                                onclick="LandingView.selectEmotion('${em.id}')">
                                <div class="lp-emotion-orb"><i data-lucide="${em.icon}" style="width:24px;height:24px;"></i></div>
                                <div style="font-size:15px;font-weight:700;color:#F8FAFC;">${em.name}</div>
                                <div style="font-size:11.5px;color:${em.color};margin-top:4px;font-weight:600;">${em.score}</div>
                            </button>
                        `).join('')}
                    </div>

                    <div class="lp-glass lp-emotion-popup" id="lp-emotion-popup" aria-live="polite"></div>
                </div>
            </section>

            <!-- 7. STRESS MONITORING SECTION -->
            <section class="lp-section" id="stress-section">
                <div class="lp-container">
                    <div class="lp-section-head">
                        <div class="lp-pill lp-reveal">Stress Monitoring</div>
                        <h2 class="lp-section-title lp-reveal">PSS-10 Inspired <span class="lp-gradient-text">Stress Signal Tracking</span></h2>
                        <p class="lp-reveal">Weighted emotion probabilities, sentiment polarity, and stress vocabulary combine into a 0.00–1.00 score mapped to PSS-10 bands.</p>
                    </div>

                    <div class="lp-stress-grid">
                        ${this.renderStressRingCard('low', 'Low Stress', 25, '0–13 / 40 PSS-10', '< 0.35 Score', '#34D399', 'Grounded emotional balance with minimal stress-language markers.')}
                        ${this.renderStressRingCard('moderate', 'Moderate Stress', 54, '14–26 / 40 PSS-10', '0.35 – 0.67 Score', '#FBBF24', 'Elevated pressure or fatigue signals; ideal moment for gentle recovery.')}
                        ${this.renderStressRingCard('high', 'High Stress', 82, '27–40 / 40 PSS-10', '≥ 0.68 Score', '#F87171', 'Sustained distress markers trigger proactive Telegram/WhatsApp alerts & support options.')}
                    </div>

                    <div class="lp-glass lp-reveal" style="margin-top:24px;padding:16px 22px;display:flex;align-items:center;gap:12px;border-color:rgba(96,165,250,0.28);">
                        <i data-lucide="info" style="width:18px;height:18px;color:#60A5FA;flex-shrink:0;"></i>
                        <span style="font-size:13px;color:#CBD5E1;line-height:1.5;">
                            <strong>Disclaimer:</strong> AI-generated stress estimates are informational language and pattern indicators only—they are not clinical measurements or psychiatric diagnoses.
                        </span>
                    </div>
                </div>
            </section>

            <!-- 8. FEATURES SECTION (12 Interactive Cards) -->
            <section class="lp-section" id="features-section">
                <div class="lp-container">
                    <div class="lp-section-head">
                        <div class="lp-pill lp-reveal">Platform Capabilities</div>
                        <h2 class="lp-section-title lp-reveal">Everything You Need to <span class="lp-gradient-text">Track &amp; Reflect</span></h2>
                        <p class="lp-reveal">Hover or tap any capability card to view how it integrates with your MindWatch workspace.</p>
                    </div>

                    <div class="lp-features-grid">
                        ${this.FEATURES.map((f, idx) => `
                            <div class="lp-glass lp-feature-tile lp-stagger" tabindex="0"
                                onmouseenter="LandingView.showFeatureDetail(${idx})"
                                onclick="LandingView.toggleFeatureDetail(${idx})"
                                onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();LandingView.toggleFeatureDetail(${idx});}">
                                <div class="lp-icon-badge" style="width:42px;height:42px;margin-bottom:14px;">
                                    <i data-lucide="${f.icon}" style="width:20px;height:20px;color:#22D3EE;"></i>
                                </div>
                                <h3 style="font-size:15.5px;font-weight:700;margin-bottom:6px;">${f.title}</h3>
                                <p style="font-size:13px;line-height:1.55;margin:0;">${f.summary}</p>
                                <div class="lp-feature-tooltip" id="lp-feat-tip-${idx}" style="display:none;">
                                    ${f.detail}
                                </div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </section>

            <!-- 9. DASHBOARD PREVIEW SECTION -->
            <section class="lp-section" id="preview-section">
                <div class="lp-container">
                    <div class="lp-section-head">
                        <div class="lp-pill lp-reveal">Live Interface Preview</div>
                        <h2 class="lp-section-title lp-reveal">Inside the <span class="lp-gradient-text">MindWatch AI Dashboard</span></h2>
                        <p class="lp-reveal">An illustrative look at the real analytics workspace using clearly marked sample demonstration data.</p>
                    </div>

                    <div class="lp-browser-frame lp-reveal">
                        <div class="lp-browser-bar">
                            <div class="lp-browser-dots">
                                <span style="background:#F87171;"></span>
                                <span style="background:#FBBF24;"></span>
                                <span style="background:#34D399;"></span>
                            </div>
                            <div style="font-size:12px;color:#94A3B8;background:rgba(255,255,255,0.05);padding:5px 14px;border-radius:9999px;">
                                app.mindwatch.ai/dashboard
                            </div>
                            <span style="font-size:11px;font-weight:700;padding:4px 10px;border-radius:9999px;background:rgba(34,211,238,0.16);color:#22D3EE;border:1px solid rgba(34,211,238,0.35);">
                                SAMPLE DEMONSTRATION DATA
                            </span>
                        </div>

                        <div class="lp-preview-body">
                            <div class="lp-preview-kpis">
                                <div class="lp-glass" style="padding:16px;">
                                    <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;">Average Sentiment</div>
                                    <div style="font-size:22px;font-weight:700;color:#34D399;margin-top:4px;">Positive (+0.42)</div>
                                    <div style="font-size:11.5px;color:#94A3B8;margin-top:2px;">+0.18 vs prior week</div>
                                </div>
                                <div class="lp-glass" style="padding:16px;">
                                    <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;">Stress Score</div>
                                    <div style="font-size:22px;font-weight:700;color:#FBBF24;margin-top:4px;">0.38 (PSS-10: 15/40)</div>
                                    <div style="font-size:11.5px;color:#94A3B8;margin-top:2px;">Moderate band • Below 0.68 alert</div>
                                </div>
                                <div class="lp-glass" style="padding:16px;">
                                    <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;">Dominant Emotion</div>
                                    <div style="font-size:22px;font-weight:700;color:#22D3EE;margin-top:4px;">Joy (46%)</div>
                                    <div style="font-size:11.5px;color:#94A3B8;margin-top:2px;">Across 14 sample entries</div>
                                </div>
                                <div class="lp-glass" style="padding:16px;">
                                    <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;">Top Topics</div>
                                    <div style="font-size:14px;font-weight:600;color:#F8FAFC;margin-top:6px;">Sleep • Focus • Work</div>
                                    <div style="font-size:11.5px;color:#94A3B8;margin-top:4px;">Extracted automatically</div>
                                </div>
                            </div>

                            <div class="lp-preview-charts">
                                <div class="lp-glass" style="padding:18px;min-width:0;overflow:hidden;">
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:8px;flex-wrap:wrap;">
                                        <h4 style="font-size:14.5px;margin:0;">Weekly Emotional Trends (Sample)</h4>
                                        <span style="font-size:11px;color:#22D3EE;white-space:nowrap;">7-Day Curve</span>
                                    </div>
                                    <div style="height:210px;"><canvas id="lp-preview-trend-chart"></canvas></div>
                                </div>
                                <div class="lp-glass" style="padding:18px;min-width:0;overflow:hidden;">
                                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;gap:8px;flex-wrap:wrap;">
                                        <h4 style="font-size:14.5px;margin:0;">Emotion Distribution (Sample)</h4>
                                        <span style="font-size:11px;color:#C4B5FD;white-space:nowrap;">7 Categories</span>
                                    </div>
                                    <div style="height:210px;"><canvas id="lp-preview-emotion-chart"></canvas></div>
                                </div>
                            </div>

                            <div class="lp-preview-bottom">
                                <div class="lp-glass" style="padding:18px;">
                                    <h4 style="font-size:14.5px;margin-bottom:12px;">Recent Journal Entries (Sample)</h4>
                                    <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;">
                                        <div style="padding:10px 12px;border-radius:10px;background:rgba(255,255,255,0.03);border-left:3px solid #34D399;">
                                            <div style="display:flex;justify-content:space-between;color:#94A3B8;font-size:11px;margin-bottom:3px;"><span>Sample Entry • Joy</span><span>0.19 Low Stress</span></div>
                                            <div style="color:#E2E8F0;">"Took a 30-minute walk without my phone and finished my sprint ahead of schedule."</div>
                                        </div>
                                        <div style="padding:10px 12px;border-radius:10px;background:rgba(255,255,255,0.03);border-left:3px solid #FBBF24;">
                                            <div style="display:flex;justify-content:space-between;color:#94A3B8;font-size:11px;margin-bottom:3px;"><span>Sample Entry • Sadness</span><span>0.48 Moderate</span></div>
                                            <div style="color:#E2E8F0;">"Slept only five hours before the presentation and felt stretched thin by afternoon."</div>
                                        </div>
                                    </div>
                                </div>
                                <div class="lp-glass" style="padding:18px;">
                                    <h4 style="font-size:14.5px;margin-bottom:12px;">AI-Generated Insights (Sample)</h4>
                                    <div style="display:flex;flex-direction:column;gap:10px;font-size:13px;color:#CBD5E1;">
                                        <div style="display:flex;gap:10px;align-items:flex-start;">
                                            <i data-lucide="sparkles" style="width:16px;height:16px;color:#22D3EE;flex-shrink:0;margin-top:2px;"></i>
                                            <span>Your sentiment score climbed by <strong>+0.18</strong> on days mentioning outdoor breaks and regular sleep.</span>
                                        </div>
                                        <div style="display:flex;gap:10px;align-items:flex-start;">
                                            <i data-lucide="trending-up" style="width:16px;height:16px;color:#C4B5FD;flex-shrink:0;margin-top:2px;"></i>
                                            <span>"Work" and "deadlines" appeared most often alongside moderate afternoon stress markers.</span>
                                        </div>
                                        <div style="display:flex;gap:10px;align-items:flex-start;">
                                            <i data-lucide="shield-check" style="width:16px;height:16px;color:#34D399;flex-shrink:0;margin-top:2px;"></i>
                                            <span>Automated high-stress alerts remain ready at <strong>≥ 0.68</strong> (PSS-10: 27/40).</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 10. FINAL CTA SECTION -->
            <section class="lp-section" id="cta-section" style="padding-top:40px;">
                <div class="lp-container">
                    <div class="lp-glass lp-cta-box lp-reveal">
                        <div class="lp-orb" style="width:280px;height:280px;background:rgba(124,92,252,0.35);top:-90px;left:-60px;"></div>
                        <div class="lp-orb" style="width:260px;height:260px;background:rgba(34,211,238,0.28);bottom:-90px;right:-60px;"></div>
                        <div style="position:relative;z-index:2;max-width:640px;margin:0 auto;">
                            <h2 style="font-size:clamp(30px,4vw,46px);font-weight:800;letter-spacing:-0.02em;margin-bottom:14px;">
                                Your Mind Deserves <span class="lp-gradient-text">Attention.</span>
                            </h2>
                            <p style="font-size:17px;line-height:1.65;color:#CBD5E1;margin-bottom:30px;">
                                Start understanding your emotions and take your first step toward better mental wellness.
                            </p>
                            <button type="button" class="lp-btn lp-btn-primary" style="padding:15px 32px;font-size:15.5px;" onclick="LandingView.getStartAction()">
                                <span>Get Started Now</span>
                                <i data-lucide="arrow-right" style="width:18px;height:18px;"></i>
                            </button>
                        </div>
                    </div>
                </div>
            </section>

            <!-- 11. FOOTER -->
            <footer class="lp-footer">
                <div class="lp-container lp-footer-inner">
                    <div class="lp-brand">
                        <div class="lp-brand-icon" style="width:32px;height:32px;"><i data-lucide="brain" style="width:17px;height:17px;"></i></div>
                        <span style="font-size:16px;">MindWatch <span class="lp-gradient-text">AI</span></span>
                    </div>

                    <div class="lp-footer-links">
                        <a href="#about-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('about-section');">About</a>
                        <a href="#features-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('features-section');">Features</a>
                        <a href="#how-it-works-section" class="lp-nav-link" onclick="event.preventDefault(); LandingView.scrollToSection('how-it-works-section');">How It Works</a>
                        <a href="#privacy" class="lp-nav-link" onclick="event.preventDefault(); LandingView.openInfoModal('privacy');">Privacy Policy</a>
                        <a href="#contact" class="lp-nav-link" onclick="event.preventDefault(); LandingView.openInfoModal('contact');">Contact</a>
                    </div>

                    <div style="font-size:13px;color:#64748B;">
                        &copy; ${new Date().getFullYear()} MindWatch AI. All rights reserved.
                    </div>
                </div>
            </footer>

            <!-- Lightweight Privacy / Contact Info Modal -->
            <div id="lp-info-modal" style="display:none;position:fixed;inset:0;z-index:120;background:rgba(2,6,23,0.75);backdrop-filter:blur(6px);align-items:center;justify-content:center;padding:20px;">
                <div class="lp-glass" style="max-width:480px;width:100%;padding:28px;background:rgba(11,16,38,0.95);">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
                        <h3 id="lp-info-title" style="font-size:19px;margin:0;">Privacy Policy</h3>
                        <button type="button" onclick="document.getElementById('lp-info-modal').style.display='none'" style="color:#94A3B8;background:none;border:none;font-size:20px;cursor:pointer;">&times;</button>
                    </div>
                    <p id="lp-info-body" style="font-size:14px;line-height:1.65;margin-bottom:20px;"></p>
                    <button type="button" class="lp-btn lp-btn-primary" style="width:100%;" onclick="document.getElementById('lp-info-modal').style.display='none'">Close</button>
                </div>
            </div>
        `;

        if (typeof lucide !== 'undefined') {
            lucide.createIcons();
        }
        this.selectEmotion(this._activeEmotion);
        this.initNavbarScroll();
        this.initThreeBrain();
        this.initScrollAnimations();
        this.initPreviewCharts();
    },

    renderStressRingCard(key, label, pct, pssRange, normRange, color, desc) {
        const radius = 54;
        const circ = 2 * Math.PI * radius;
        return `
            <div class="lp-glass lp-stress-card lp-stagger">
                <div class="lp-ring-wrap">
                    <svg width="136" height="136" viewBox="0 0 136 136">
                        <circle cx="68" cy="68" r="${radius}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="10"/>
                        <circle class="lp-stress-ring" id="lp-ring-${key}" cx="68" cy="68" r="${radius}" fill="none"
                            stroke="${color}" stroke-width="10" stroke-linecap="round"
                            stroke-dasharray="${circ}" stroke-dashoffset="${circ}" data-target="${pct}" data-circ="${circ}"/>
                    </svg>
                    <div class="lp-ring-center">
                        <span class="lp-stress-num" id="lp-num-${key}" data-target="${pct}" style="font-size:26px;font-weight:800;color:${color};">0%</span>
                        <span style="font-size:11px;color:#94A3B8;">${normRange}</span>
                    </div>
                </div>
                <h3 style="font-size:19px;margin-bottom:4px;">${label}</h3>
                <div style="font-size:12.5px;font-weight:600;color:${color};margin-bottom:10px;">${pssRange}</div>
                <p style="font-size:13.5px;line-height:1.55;margin:0;">${desc}</p>
            </div>
        `;
    },

    selectEmotion(id) {
        this._activeEmotion = id;
        const em = this.EMOTIONS.find(item => item.id === id) || this.EMOTIONS[0];
        document.querySelectorAll('.lp-emotion-card').forEach(card => {
            card.classList.toggle('active', card.dataset.emotion === id);
        });
        const popup = document.getElementById('lp-emotion-popup');
        if (popup) {
            popup.style.borderColor = em.border;
            popup.innerHTML = `
                <div style="display:flex;align-items:center;gap:14px;flex:1;min-width:240px;">
                    <div class="lp-emotion-orb" style="margin:0;width:48px;height:48px;background:${em.bg};color:${em.color};border-color:${em.border};">
                        <i data-lucide="${em.icon}" style="width:22px;height:22px;"></i>
                    </div>
                    <div>
                        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">
                            <strong style="font-size:17px;color:#F8FAFC;">${em.name}</strong>
                            <span style="font-size:11.5px;padding:3px 10px;border-radius:9999px;background:${em.bg};color:${em.color};font-weight:600;">${em.score}</span>
                        </div>
                        <p style="font-size:13.5px;margin:6px 0 0;color:#CBD5E1;">${em.desc}</p>
                    </div>
                </div>
                <button type="button" class="lp-btn lp-btn-secondary" style="padding:9px 16px;font-size:13px;" onclick="LandingView.getStartAction()">
                    Try Live Analysis
                </button>
            `;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    },

    showFeatureDetail(idx) {
        document.querySelectorAll('.lp-feature-tile').forEach((tile, i) => {
            const tip = document.getElementById(`lp-feat-tip-${i}`);
            const show = i === idx;
            tile.classList.toggle('active', show);
            if (tip) tip.style.display = show ? 'block' : 'none';
        });
        this._activeFeatureIdx = idx;
    },

    toggleFeatureDetail(idx) {
        if (this._activeFeatureIdx === idx) {
            this._activeFeatureIdx = null;
            const tile = document.querySelectorAll('.lp-feature-tile')[idx];
            const tip = document.getElementById(`lp-feat-tip-${idx}`);
            if (tile) tile.classList.remove('active');
            if (tip) tip.style.display = 'none';
        } else {
            this.showFeatureDetail(idx);
        }
    },

    openInfoModal(kind) {
        const modal = document.getElementById('lp-info-modal');
        const title = document.getElementById('lp-info-title');
        const body = document.getElementById('lp-info-body');
        if (!modal || !title || !body) return;
        if (kind === 'privacy') {
            title.textContent = 'Privacy Policy';
            body.textContent = 'MindWatch AI scopes all journals, emotional analyses, alerts, and wellness reports strictly to your authenticated account. Raw journal text is never sent to external AI assistant LLMs—only aggregated wellness summaries are shared when using the AI Assistant.';
        } else {
            title.textContent = 'Contact MindWatch AI';
            body.textContent = 'Have questions about MindWatch AI or wellness integrations? Reach out at support@mindwatch.ai or sign in to access Professional Support resources inside the dashboard.';
        }
        modal.style.display = 'flex';
    },

    initNavbarScroll() {
        const nav = document.getElementById('lp-navbar');
        const orbs = document.querySelectorAll('.lp-orb[data-parallax]');
        this._scrollHandler = () => {
            const y = window.scrollY || window.pageYOffset || 0;
            if (nav) nav.classList.toggle('scrolled', y > 24);
            orbs.forEach(orb => {
                const factor = parseFloat(orb.dataset.parallax || '0.1');
                orb.style.transform = `translate3d(0, ${Math.round(y * factor)}px, 0)`;
            });
        };
        window.addEventListener('scroll', this._scrollHandler, { passive: true });
        this._scrollHandler();
    },

    initScrollAnimations() {
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (reduced) {
            this.animateStressRings(true);
            return;
        }

        if (typeof gsap !== 'undefined' && typeof ScrollTrigger !== 'undefined') {
            gsap.registerPlugin(ScrollTrigger);
            this._gsapCtx = gsap.context(() => {
                gsap.from('.lp-hero-copy .lp-reveal', {
                    y: 28,
                    opacity: 0,
                    duration: 0.8,
                    stagger: 0.1,
                    ease: 'power3.out'
                });
                gsap.from('.lp-hero-visual', {
                    scale: 0.94,
                    opacity: 0,
                    duration: 0.9,
                    delay: 0.15,
                    ease: 'power3.out'
                });

                gsap.utils.toArray('.lp-section .lp-reveal').forEach(el => {
                    gsap.from(el, {
                        y: 30,
                        opacity: 0,
                        duration: 0.75,
                        ease: 'power2.out',
                        scrollTrigger: { trigger: el, start: 'top 86%', once: true }
                    });
                });

                gsap.utils.toArray('.lp-section').forEach(sec => {
                    const cards = sec.querySelectorAll('.lp-stagger');
                    if (cards.length) {
                        gsap.from(cards, {
                            y: 28,
                            opacity: 0,
                            scale: 0.97,
                            duration: 0.65,
                            stagger: 0.08,
                            ease: 'power2.out',
                            scrollTrigger: { trigger: sec, start: 'top 80%', once: true }
                        });
                    }
                });

                const line = document.getElementById('lp-step-line');
                if (line) {
                    gsap.from(line, {
                        scaleX: 0,
                        duration: 1.1,
                        ease: 'power2.out',
                        scrollTrigger: { trigger: '#how-it-works-section', start: 'top 75%', once: true }
                    });
                }

                const parImg = document.querySelector('.lp-parallax-img');
                if (parImg) {
                    gsap.to(parImg, {
                        y: -26,
                        ease: 'none',
                        scrollTrigger: { trigger: '#about-section', start: 'top bottom', end: 'bottom top', scrub: 0.8 }
                    });
                }

                ScrollTrigger.create({
                    trigger: '#stress-section',
                    start: 'top 78%',
                    once: true,
                    onEnter: () => this.animateStressRings(false)
                });
            }, document.getElementById('landing-shell'));
        } else {
            this.animateStressRings(false);
        }
    },

    animateStressRings(instant) {
        if (this._stressAnimated) return;
        this._stressAnimated = true;
        document.querySelectorAll('.lp-stress-ring').forEach(circle => {
            const target = Number(circle.dataset.target || 0);
            const circ = Number(circle.dataset.circ || 339.29);
            const offset = circ * (1 - target / 100);
            if (instant) {
                circle.style.strokeDashoffset = String(offset);
            } else {
                circle.style.transition = 'stroke-dashoffset 1.4s cubic-bezier(0.22, 1, 0.36, 1)';
                requestAnimationFrame(() => { circle.style.strokeDashoffset = String(offset); });
            }
        });
        document.querySelectorAll('.lp-stress-num').forEach(el => {
            const target = Number(el.dataset.target || 0);
            if (instant) { el.textContent = `${target}%`; return; }
            const start = performance.now();
            const dur = 1200;
            const tick = now => {
                const p = Math.min(1, (now - start) / dur);
                const eased = 1 - Math.pow(1 - p, 3);
                el.textContent = `${Math.round(target * eased)}%`;
                if (p < 1) requestAnimationFrame(tick);
            };
            requestAnimationFrame(tick);
        });
    },

    initThreeBrain() {
        const canvas = document.getElementById('lp-brain-canvas');
        if (!canvas || typeof THREE === 'undefined') return;
        const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        let renderer;
        try {
            renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
        } catch (_) {
            return;
        }
        const parent = canvas.parentElement;
        const width = parent?.clientWidth || 480;
        const height = parent?.clientHeight || 500;
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        renderer.setSize(width, height, false);

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100);
        camera.position.z = 5.4;

        const group = new THREE.Group();
        scene.add(group);

        const outerGeo = new THREE.IcosahedronGeometry(1.55, 2);
        const outerMat = new THREE.MeshBasicMaterial({
            color: 0x7C5CFC,
            wireframe: true,
            transparent: true,
            opacity: 0.42
        });
        group.add(new THREE.Mesh(outerGeo, outerMat));

        const innerGeo = new THREE.IcosahedronGeometry(1.05, 1);
        const innerMat = new THREE.MeshBasicMaterial({
            color: 0x22D3EE,
            wireframe: true,
            transparent: true,
            opacity: 0.34
        });
        group.add(new THREE.Mesh(innerGeo, innerMat));

        const count = 140;
        const pos = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
            const theta = Math.random() * Math.PI * 2;
            const phi = Math.acos(2 * Math.random() - 1);
            const r = 1.65 + Math.random() * 1.1;
            pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
            pos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
            pos[i * 3 + 2] = r * Math.cos(phi);
        }
        const pGeo = new THREE.BufferGeometry();
        pGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        const pMat = new THREE.PointsMaterial({ color: 0xC4B5FD, size: 0.045, transparent: true, opacity: 0.85 });
        const points = new THREE.Points(pGeo, pMat);
        group.add(points);

        let targetX = 0;
        let targetY = 0;
        const onMove = e => {
            const rect = canvas.getBoundingClientRect();
            const nx = ((e.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1;
            const ny = ((e.clientY - rect.top) / Math.max(rect.height, 1)) * 2 - 1;
            targetY = nx * 0.45;
            targetX = ny * 0.35;
        };
        canvas.addEventListener('mousemove', onMove);

        const onResize = () => {
            if (!parent) return;
            const w = parent.clientWidth || 480;
            const h = parent.clientHeight || 500;
            camera.aspect = w / h;
            camera.updateProjectionMatrix();
            renderer.setSize(w, h, false);
        };
        window.addEventListener('resize', onResize);

        let frameId = null;
        const animate = () => {
            if (!reduced) {
                group.rotation.y += 0.004 + (targetY - group.rotation.y) * 0.03;
                group.rotation.x += (targetX - group.rotation.x) * 0.04;
                points.rotation.y -= 0.0018;
            }
            renderer.render(scene, camera);
            if (!reduced) frameId = requestAnimationFrame(animate);
        };
        animate();

        this._threeCleanup = () => {
            if (frameId) cancelAnimationFrame(frameId);
            canvas.removeEventListener('mousemove', onMove);
            window.removeEventListener('resize', onResize);
            outerGeo.dispose(); outerMat.dispose();
            innerGeo.dispose(); innerMat.dispose();
            pGeo.dispose(); pMat.dispose();
            renderer.dispose();
        };
    },

    initPreviewCharts() {
        if (typeof Chart === 'undefined') return;
        const tCtx = document.getElementById('lp-preview-trend-chart');
        if (tCtx) {
            this._previewCharts.push(new Chart(tCtx, {
                type: 'line',
                data: {
                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                    datasets: [{
                        label: 'Sample Sentiment',
                        data: [0.12, -0.18, 0.05, 0.28, 0.22, 0.48, 0.56],
                        borderColor: '#22D3EE',
                        backgroundColor: 'rgba(34, 211, 238, 0.14)',
                        pointBackgroundColor: '#C4B5FD',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { min: -1, max: 1, grid: { color: 'rgba(148,163,184,0.1)' }, ticks: { color: '#94A3B8' } },
                        x: { grid: { display: false }, ticks: { color: '#94A3B8' } }
                    }
                }
            }));
        }

        const eCtx = document.getElementById('lp-preview-emotion-chart');
        if (eCtx) {
            this._previewCharts.push(new Chart(eCtx, {
                type: 'doughnut',
                data: {
                    labels: ['Happiness', 'Neutral', 'Surprise', 'Sadness', 'Fear'],
                    datasets: [{
                        data: [46, 22, 14, 11, 7],
                        backgroundColor: ['#22D3EE', '#94A3B8', '#FBBF24', '#60A5FA', '#C084FC'],
                        borderWidth: 0
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { color: '#CBD5E1', boxWidth: 10, padding: 10, font: { size: 11 } } }
                    }
                }
            }));
        }
    }
};
