/**
 * MINDWATCH AI - Welcome & Introduction View
 * Features:
 * - Interactive 3D Brain Bundles (Neural Tracts, Hemispheres & Synaptic Pulses in Three.js)
 * - Parallax Floating Elements & Depth Motion
 * - Viewport Scroll Animations (IntersectionObserver Reveal)
 * - Interactive Emotion Frequency State Switches
 */
const WelcomeView = {
    title: 'Welcome to MINDWATCH AI',
    _animationFrameId: null,
    _renderer: null,
    _scene: null,
    _camera: null,
    _brainGroup: null,
    _fibers: [],
    _synapseParticles: [],
    _observer: null,
    _scrollHandler: null,
    _mouseMoveHandler: null,
    _resizeHandler: null,
    _targetRotationX: 0,
    _targetRotationY: 0,
    _currentRotationX: 0,
    _currentRotationY: 0,
    _currentScrollY: 0,

    dispose() {
        if (this._animationFrameId) {
            cancelAnimationFrame(this._animationFrameId);
            this._animationFrameId = null;
        }
        if (this._scrollHandler) {
            window.removeEventListener('scroll', this._scrollHandler);
            const mainWrapper = document.querySelector('.main-wrapper') || document.querySelector('.content-area');
            if (mainWrapper) mainWrapper.removeEventListener('scroll', this._scrollHandler);
            this._scrollHandler = null;
        }
        if (this._mouseMoveHandler) {
            window.removeEventListener('mousemove', this._mouseMoveHandler);
            this._mouseMoveHandler = null;
        }
        if (this._resizeHandler) {
            window.removeEventListener('resize', this._resizeHandler);
            this._resizeHandler = null;
        }
        if (this._observer) {
            this._observer.disconnect();
            this._observer = null;
        }
        if (this._renderer) {
            try {
                this._renderer.dispose();
                const dom = this._renderer.domElement;
                if (dom && dom.parentNode) dom.parentNode.removeChild(dom);
            } catch (e) {
                console.warn('Three.js cleanup error:', e);
            }
            this._renderer = null;
        }
        this._scene = null;
        this._camera = null;
        this._brainGroup = null;
        this._fibers = [];
        this._synapseParticles = [];
    },

    render(container) {
        this.dispose();

        const userName = Auth.user?.name || (Auth.user?.email ? Auth.user.email.split('@')[0] : 'Friend');
        const isLoggedIn = Boolean(Auth.user);

        container.innerHTML = `
            <style>
                /* Scroll Reveal & Parallax Animations */
                .welcome-container {
                    perspective: 1200px;
                    overflow-x: hidden;
                }
                .reveal-elem {
                    opacity: 0;
                    transform: translateY(40px) scale(0.98);
                    transition: opacity 0.8s cubic-bezier(0.16, 1, 0.3, 1), transform 0.8s cubic-bezier(0.16, 1, 0.3, 1);
                    will-change: opacity, transform;
                }
                .reveal-elem.visible {
                    opacity: 1;
                    transform: translateY(0) scale(1);
                }
                .reveal-delay-1 { transition-delay: 0.1s; }
                .reveal-delay-2 { transition-delay: 0.2s; }
                .reveal-delay-3 { transition-delay: 0.3s; }
                .reveal-delay-4 { transition-delay: 0.4s; }

                /* Floating Parallax Badges */
                .parallax-badge {
                    position: absolute;
                    background: rgba(17, 24, 39, 0.75);
                    backdrop-filter: blur(12px);
                    -webkit-backdrop-filter: blur(12px);
                    border: 1px solid rgba(124, 92, 252, 0.35);
                    border-radius: var(--radius-md);
                    padding: 10px 14px;
                    font-size: 12px;
                    font-weight: 500;
                    color: var(--text-main);
                    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
                    display: flex;
                    align-items: center;
                    gap: 10px;
                    transition: transform 0.2s cubic-bezier(0.2, 0, 0.1, 1);
                    z-index: 5;
                    pointer-events: none;
                }

                /* 3D Brain Canvas Container */
                .brain-3d-wrapper {
                    position: relative;
                    width: 100%;
                    min-height: 440px;
                    height: 480px;
                    border-radius: var(--radius-lg);
                    background: radial-gradient(circle at center, rgba(124, 92, 252, 0.12) 0%, rgba(13, 18, 32, 0.6) 70%, transparent 100%);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    overflow: hidden;
                    border: 1px solid rgba(124, 92, 252, 0.25);
                }

                #brain-canvas-mount {
                    position: absolute;
                    top: 0;
                    left: 0;
                    width: 100%;
                    height: 100%;
                    cursor: grab;
                }
                #brain-canvas-mount:active {
                    cursor: grabbing;
                }

                .brain-state-pill {
                    padding: 5px 12px;
                    border-radius: var(--radius-full);
                    background: rgba(255, 255, 255, 0.05);
                    border: 1px solid var(--border);
                    color: var(--text-muted);
                    font-size: 11.5px;
                    cursor: pointer;
                    transition: all 0.2s ease;
                }
                .brain-state-pill:hover, .brain-state-pill.active {
                    background: var(--primary-light);
                    border-color: var(--primary);
                    color: var(--primary);
                    box-shadow: 0 0 15px rgba(124, 92, 252, 0.4);
                }

                /* Glow pulse background orb */
                .parallax-glow-orb {
                    position: absolute;
                    border-radius: 50%;
                    filter: blur(80px);
                    pointer-events: none;
                    opacity: 0.35;
                    transition: transform 0.15s ease-out;
                    will-change: transform;
                }
            </style>

            <div class="welcome-container" style="display:flex; flex-direction:column; gap:var(--space-6); max-width:1240px; margin:0 auto; padding-bottom:var(--space-8); position:relative;">
                
                <!-- Ambient Glowing Parallax Orbs -->
                <div class="parallax-glow-orb" id="orb-1" style="width:340px; height:340px; background:#7C5CFC; top:40px; left:-100px;"></div>
                <div class="parallax-glow-orb" id="orb-2" style="width:300px; height:300px; background:#22D3A6; top:200px; right:-80px;"></div>

                <!-- Hero Section: Split 2-Column with 3D Brain Bundles -->
                <div class="card reveal-elem" style="background: linear-gradient(135deg, rgba(21, 28, 44, 0.85) 0%, rgba(13, 18, 32, 0.95) 100%); border: 1px solid rgba(124, 92, 252, 0.3); border-radius: var(--radius-lg); padding: var(--space-6); position: relative; overflow: hidden; backdrop-filter: blur(10px);">
                    
                    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap:var(--space-6); align-items:center;">
                        
                        <!-- Left: Introduction & Call to Actions -->
                        <div style="z-index: 2;">
                            <div style="display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:var(--radius-full); background:rgba(124,92,252,0.18); border:1px solid rgba(124,92,252,0.45); color:var(--text-main); font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.8px; margin-bottom:var(--space-4);">
                                <i class="fas fa-sparkles" style="color:var(--accent);"></i> AI Emotional Intelligence & Wellness
                            </div>

                            <h1 style="font-size: clamp(28px, 3.8vw, 42px); line-height: 1.2; margin-bottom: var(--space-3); color: var(--text-main); font-weight: 700;">
                                Decode Your Emotions.<br>
                                <span style="background: linear-gradient(135deg, #7C5CFC, #22D3A6); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">Nurture Inner Calm.</span>
                            </h1>

                            <p style="font-size: 15.5px; line-height: 1.65; color: var(--text-muted); margin-bottom: var(--space-5);">
                                Welcome${isLoggedIn ? `, <strong style="color:var(--text-main);">${escapeHtml(userName)}</strong>` : ''}! 
                                MINDWATCH integrates deep learning neural tractography, real-time DistilRoBERTa emotion classification, and continuous stress safeguards to bring clinical clarity to your mental state.
                            </p>

                            <!-- CTAs -->
                            <div style="display: flex; gap: var(--space-3); flex-wrap: wrap; align-items: center; margin-bottom: var(--space-5);">
                                <button class="btn btn-primary" onclick="App.navigate('dashboard')" style="padding: 12px 26px; font-size: 15px; font-weight: 600; box-shadow: 0 4px 20px rgba(124,92,252,0.4);">
                                    <i class="fas fa-chart-pie"></i> Enter Dashboard
                                </button>

                                <button class="btn btn-secondary" onclick="App.navigate('journal')" style="padding: 12px 22px; font-size: 15px;">
                                    <i class="fas fa-feather-alt"></i> Reflection Journal
                                </button>

                                <button class="btn btn-secondary" onclick="App.navigate('analysis')" style="padding: 12px 20px; font-size: 15px;">
                                    <i class="fas fa-brain"></i> Multi-Modal Tools
                                </button>
                            </div>

                            <!-- Live Metric Badges -->
                            <div style="display:flex; gap:16px; flex-wrap:wrap; border-top:1px solid var(--border); padding-top:var(--space-4);">
                                <div>
                                    <div style="font-size:18px; font-weight:700; color:var(--text-main);">7 Dimensions</div>
                                    <div style="font-size:11.5px; color:var(--text-muted);">Discrete Emotion Vectors</div>
                                </div>
                                <div style="width:1px; background:var(--border); height:32px;"></div>
                                <div>
                                    <div style="font-size:18px; font-weight:700; color:var(--accent);">&lt; 30ms Latency</div>
                                    <div style="font-size:11.5px; color:var(--text-muted);">On-Device Inference</div>
                                </div>
                                <div style="width:1px; background:var(--border); height:32px;"></div>
                                <div>
                                    <div style="font-size:18px; font-weight:700; color:#25D366;">100% Private</div>
                                    <div style="font-size:11.5px; color:var(--text-muted);">Per-User JWT Isolation</div>
                                </div>
                            </div>
                        </div>

                        <!-- Right: Interactive 3D Brain Bundles Canvas -->
                        <div style="position:relative; width:100%;">
                            
                            <div class="brain-3d-wrapper">
                                <div id="brain-canvas-mount"></div>

                                <!-- Floating Parallax Badges Over Brain -->
                                <div class="parallax-badge" id="badge-stress" style="top:25px; left:20px;">
                                    <div style="width:10px; height:10px; border-radius:50%; background:#10B981; box-shadow:0 0 10px #10B981; animation:pulse 2s infinite;"></div>
                                    <div>
                                        <div style="font-size:10px; text-transform:uppercase; color:var(--text-dim); letter-spacing:0.5px;">Neural Balance</div>
                                        <div style="font-size:12.5px; font-weight:600; color:var(--text-main);">Homeostasis Optimal</div>
                                    </div>
                                </div>

                                <div class="parallax-badge" id="badge-tracts" style="bottom:70px; right:20px;">
                                    <i class="fas fa-network-wired" style="color:var(--primary); font-size:14px;"></i>
                                    <div>
                                        <div style="font-size:10px; text-transform:uppercase; color:var(--text-dim); letter-spacing:0.5px;">Axonal Bundles</div>
                                        <div style="font-size:12.5px; font-weight:600; color:var(--text-main);">1,280 Neural Fibers</div>
                                    </div>
                                </div>

                                <!-- Bottom Brain Controller Strip -->
                                <div style="position:absolute; bottom:14px; left:0; right:0; display:flex; justify-content:center; gap:8px; z-index:10; padding:0 12px; flex-wrap:wrap;">
                                    <span style="font-size:11px; color:var(--text-dim); display:flex; align-items:center; margin-right:4px;">
                                        <i class="fas fa-wave-square" style="margin-right:4px;"></i> Frequency:
                                    </span>
                                    <button class="brain-state-pill active" onclick="WelcomeView.setBrainMode('calm', this)">Calm Alpha</button>
                                    <button class="brain-state-pill" onclick="WelcomeView.setBrainMode('focus', this)">Focus Beta</button>
                                    <button class="brain-state-pill" onclick="WelcomeView.setBrainMode('joy', this)">High Joy</button>
                                    <button class="brain-state-pill" onclick="WelcomeView.setBrainMode('flow', this)">Neuro Flow</button>
                                </div>
                            </div>
                            
                            <div style="display:flex; justify-content:space-between; align-items:center; margin-top:8px; padding:0 8px;">
                                <span style="font-size:11px; color:var(--text-dim);"><i class="fas fa-mouse"></i> Click & drag to rotate • Scroll to observe tract depth</span>
                                <span style="font-size:11px; color:var(--text-muted);"><i class="fas fa-microchip" style="color:var(--accent);"></i> WebGL 3D Bundles Engine</span>
                            </div>
                        </div>

                    </div>
                </div>

                <!-- 4 Core Pillars Grid (Scroll Reveal with Staggered Delays) -->
                <div>
                    <div class="reveal-elem" style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:var(--space-4); flex-wrap:wrap; gap:8px;">
                        <div>
                            <h2 style="font-size: 22px; font-weight: 600; color: var(--text-main); margin: 0 0 4px 0; display: flex; align-items: center; gap: 8px;">
                                <i class="fas fa-cubes" style="color: var(--primary);"></i> Intelligent Wellness Architecture
                            </h2>
                            <p style="color:var(--text-muted); font-size:14px; margin:0;">Scientific tools built for daily mindfulness, emotion tracking, and safety.</p>
                        </div>
                    </div>

                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: var(--space-4);">
                        
                        <!-- Pillar 1 -->
                        <div class="card reveal-elem reveal-delay-1" style="border-top: 3px solid var(--primary); transition: transform 0.25s, box-shadow 0.25s;">
                            <div style="width: 44px; height: 44px; border-radius: 12px; background: var(--primary-light); color: var(--primary); display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: var(--space-3);">
                                <i class="fas fa-heartbeat"></i>
                            </div>
                            <h3 style="font-size: 17px; margin-bottom: 8px;">Multi-Modal Emotion AI</h3>
                            <p style="font-size: 13.5px; color: var(--text-muted); line-height: 1.5; margin-bottom: var(--space-4);">
                                Analyzes complex psychological states from text journals, speech audio, camera facial expressions, and live video feeds with deep confidence scores.
                            </p>
                            <a href="#" onclick="App.navigate('analysis'); return false;" style="font-size: 13px; color: var(--primary); font-weight: 600; text-decoration: none; display:inline-flex; align-items:center; gap:6px;">
                                Open Analysis Suite <i class="fas fa-arrow-right"></i>
                            </a>
                        </div>

                        <!-- Pillar 2 -->
                        <div class="card reveal-elem reveal-delay-2" style="border-top: 3px solid #25D366; transition: transform 0.25s, box-shadow 0.25s;">
                            <div style="width: 44px; height: 44px; border-radius: 12px; background: rgba(37, 211, 102, 0.15); color: #25D366; display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: var(--space-3);">
                                <i class="fab fa-whatsapp"></i>
                            </div>
                            <h3 style="font-size: 17px; margin-bottom: 8px;">Automated Stress Safeguards</h3>
                            <p style="font-size: 13.5px; color: var(--text-muted); line-height: 1.5; margin-bottom: var(--space-4);">
                                Automated intervention alerts sent directly to Telegram or WhatsApp whenever cognitive stress signals exceed baseline thresholds, offering instant coping resets.
                            </p>
                            <a href="#" onclick="App.navigate('settings'); return false;" style="font-size: 13px; color: #25D366; font-weight: 600; text-decoration: none; display:inline-flex; align-items:center; gap:6px;">
                                Configure Alerts <i class="fas fa-arrow-right"></i>
                            </a>
                        </div>

                        <!-- Pillar 3 -->
                        <div class="card reveal-elem reveal-delay-3" style="border-top: 3px solid var(--accent); transition: transform 0.25s, box-shadow 0.25s;">
                            <div style="width: 44px; height: 44px; border-radius: 12px; background: rgba(34, 211, 166, 0.15); color: var(--accent); display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: var(--space-3);">
                                <i class="fas fa-chart-line"></i>
                            </div>
                            <h3 style="font-size: 17px; margin-bottom: 8px;">Longitudinal Trends & Reports</h3>
                            <p style="font-size: 13.5px; color: var(--text-muted); line-height: 1.5; margin-bottom: var(--space-4);">
                                Monitor emotional momentum over 7, 30, and 90 days with interactive Chart.js visualizations. Export certified PDF clinical reports for personal progress or medical review.
                            </p>
                            <a href="#" onclick="App.navigate('trends'); return false;" style="font-size: 13px; color: var(--accent); font-weight: 600; text-decoration: none; display:inline-flex; align-items:center; gap:6px;">
                                Explore Analytics <i class="fas fa-arrow-right"></i>
                            </a>
                        </div>

                        <!-- Pillar 4 -->
                        <div class="card reveal-elem reveal-delay-4" style="border-top: 3px solid var(--warning); transition: transform 0.25s, box-shadow 0.25s;">
                            <div style="width: 44px; height: 44px; border-radius: 12px; background: rgba(245, 158, 11, 0.15); color: var(--warning); display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: var(--space-3);">
                                <i class="fas fa-user-md"></i>
                            </div>
                            <h3 style="font-size: 17px; margin-bottom: 8px;">Professional Support & Games</h3>
                            <p style="font-size: 13.5px; color: var(--text-muted); line-height: 1.5; margin-bottom: var(--space-4);">
                                Decompress with focus puzzles (Tetris, Sudoku, 2048) or schedule 1-on-1 confidential tele-health consultations with licensed psychologists and psychiatrists.
                            </p>
                            <a href="#" onclick="App.navigate('support'); return false;" style="font-size: 13px; color: var(--warning); font-weight: 600; text-decoration: none; display:inline-flex; align-items:center; gap:6px;">
                                Consult Specialists <i class="fas fa-arrow-right"></i>
                            </a>
                        </div>

                    </div>
                </div>

                <!-- 3-Step Interactive Walkthrough (Scroll Reveal) -->
                <div class="card reveal-elem" style="padding: var(--space-6); background:var(--surface-1); border:1px solid var(--border);">
                    <div style="margin-bottom: var(--space-5);">
                        <div style="display:inline-block; font-size:12px; font-weight:700; color:var(--secondary); text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;">Workflow</div>
                        <h2 style="font-size: 22px; font-weight: 600; color: var(--text-main); margin: 0 0 6px 0;">
                            How MINDWATCH Operates in 3 Simple Steps
                        </h2>
                        <p style="color: var(--text-muted); font-size: 14px; margin: 0;">Designed from the ground up for seamless, private personal reflection.</p>
                    </div>

                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: var(--space-5);">
                        
                        <div style="background: var(--surface-2); padding: 22px; border-radius: var(--radius-md); border-left: 4px solid var(--primary); position:relative;">
                            <div style="position:absolute; right:16px; top:16px; font-size:28px; font-weight:800; color:rgba(255,255,255,0.06);">01</div>
                            <div style="font-size: 12px; font-weight: 700; color: var(--primary); text-transform: uppercase; margin-bottom: 8px;">Step 1</div>
                            <h4 style="font-size: 17px; margin-bottom: 8px; color: var(--text-main);">Express & Capture</h4>
                            <p style="font-size: 13px; color: var(--text-muted); line-height: 1.6; margin: 0;">
                                Write freely in your private journal, speak into your microphone, upload a snapshot, or run the multi-screen activity background monitor while you work.
                            </p>
                        </div>

                        <div style="background: var(--surface-2); padding: 22px; border-radius: var(--radius-md); border-left: 4px solid var(--accent); position:relative;">
                            <div style="position:absolute; right:16px; top:16px; font-size:28px; font-weight:800; color:rgba(255,255,255,0.06);">02</div>
                            <div style="font-size: 12px; font-weight: 700; color: var(--accent); text-transform: uppercase; margin-bottom: 8px;">Step 2</div>
                            <h4 style="font-size: 17px; margin-bottom: 8px; color: var(--text-main);">Deep Neural Extraction</h4>
                            <p style="font-size: 13px; color: var(--text-muted); line-height: 1.6; margin: 0;">
                                DistilRoBERTa tokenizers and sentiment engines compute multi-dimensional emotional weightings, cognitive themes, and stress volatility.
                            </p>
                        </div>

                        <div style="background: var(--surface-2); padding: 22px; border-radius: var(--radius-md); border-left: 4px solid var(--secondary); position:relative;">
                            <div style="position:absolute; right:16px; top:16px; font-size:28px; font-weight:800; color:rgba(255,255,255,0.06);">03</div>
                            <div style="font-size: 12px; font-weight: 700; color: var(--secondary); text-transform: uppercase; margin-bottom: 8px;">Step 3</div>
                            <h4 style="font-size: 17px; margin-bottom: 8px; color: var(--text-main);">Reflect & De-escalate</h4>
                            <p style="font-size: 13px; color: var(--text-muted); line-height: 1.6; margin: 0;">
                                Receive tailored wellness advice from your AI companion, track longitudinal patterns, or take a quick cognitive reset break with soothing neuro-games.
                            </p>
                        </div>

                    </div>
                </div>

                <!-- Feature Launchpad Directory (Scroll Reveal) -->
                <div class="card reveal-elem" style="padding: var(--space-5);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: 8px;">
                        <div>
                            <h3 style="font-size: 18px; margin: 0; color: var(--text-main);">Quick Feature Directory</h3>
                            <p style="font-size: 13px; color: var(--text-muted); margin: 2px 0 0;">Jump straight into any MINDWATCH module:</p>
                        </div>
                    </div>

                    <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: var(--space-3);">
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('dashboard')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-home" style="color:var(--primary); width:20px;"></i> Dashboard
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('journal')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-book" style="color:var(--accent); width:20px;"></i> Journal
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('assistant')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-robot" style="color:var(--secondary); width:20px;"></i> AI Assistant
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('trends')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-chart-line" style="color:var(--info); width:20px;"></i> Emotional Trends
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('activity')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-desktop" style="color:var(--warning); width:20px;"></i> Activity Monitor
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('games')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-gamepad" style="color:#22D3A6; width:20px;"></i> Mind Games
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('support')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-user-md" style="color:#F43F5E; width:20px;"></i> Tele-Health Support
                        </button>
                        <button type="button" class="btn btn-secondary" onclick="App.navigate('reports')" style="justify-content: flex-start; padding: 12px 14px;">
                            <i class="fas fa-file-pdf" style="color:var(--danger); width:20px;"></i> PDF Reports
                        </button>
                    </div>
                </div>

                <!-- Footer Strip with Privacy & HIPAA Seal -->
                <div class="reveal-elem" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; padding:14px 20px; border-radius:var(--radius-md); background:rgba(255,255,255,0.03); border:1px solid var(--border);">
                    <div style="display:flex; align-items:center; gap:10px; font-size:13px; color:var(--text-muted);">
                        <i class="fas fa-user-shield" style="color:var(--success); font-size:16px;"></i>
                        <span><strong>Confidential & Encrypted:</strong> All journal reflections and emotion metrics are strictly isolated per user account.</span>
                    </div>
                    <div style="font-size:12px; color:var(--text-dim);">
                        MINDWATCH AI v2.4 • Emotional Intelligence Engine
                    </div>
                </div>

            </div>
        `;

        // Initialize Three.js 3D Brain Bundles and Scroll & Parallax Systems
        this.initThreeBrain();
        this.initScrollReveal();
        this.initParallax();
    },

    /**
     * Initializes the interactive 3D Brain Bundles in Three.js
     * Constructs point cloud hemispheres, axonal fiber bundles, and traveling synapse particles.
     */
    initThreeBrain() {
        const mount = document.getElementById('brain-canvas-mount');
        if (!mount) return;

        // If Three.js isn't ready on CDN yet, retry in 100ms
        if (typeof THREE === 'undefined') {
            setTimeout(() => this.initThreeBrain(), 150);
            return;
        }

        const width = mount.clientWidth || 500;
        const height = mount.clientHeight || 440;

        const scene = new THREE.Scene();
        this._scene = scene;

        const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
        camera.position.set(0, 0, 7.5);
        this._camera = camera;

        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(width, height);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        mount.appendChild(renderer.domElement);
        this._renderer = renderer;

        // Master Brain Group
        const brainGroup = new THREE.Group();
        scene.add(brainGroup);
        this._brainGroup = brainGroup;

        // Build procedural 3D Brain Model (Hemispheres + Axonal Tract Bundles)
        this.buildBrainModel(brainGroup);

        // Interaction Listeners (Mouse drag / tilt)
        let isDragging = false;
        let prevMouseX = 0;
        let prevMouseY = 0;

        const onPointerDown = (e) => {
            isDragging = true;
            prevMouseX = e.clientX || (e.touches && e.touches[0].clientX) || 0;
            prevMouseY = e.clientY || (e.touches && e.touches[0].clientY) || 0;
        };

        const onPointerMove = (e) => {
            const clientX = e.clientX || (e.touches && e.touches[0].clientX) || 0;
            const clientY = e.clientY || (e.touches && e.touches[0].clientY) || 0;

            if (isDragging) {
                const deltaX = clientX - prevMouseX;
                const deltaY = clientY - prevMouseY;
                this._targetRotationY += deltaX * 0.008;
                this._targetRotationX += deltaY * 0.008;
                prevMouseX = clientX;
                prevMouseY = clientY;
            } else {
                // Gentle mouse hover tilt
                const rect = mount.getBoundingClientRect();
                const normX = (clientX - rect.left) / rect.width - 0.5;
                const normY = (clientY - rect.top) / rect.height - 0.5;
                this._targetRotationY = normX * 0.6;
                this._targetRotationX = normY * 0.5;
            }
        };

        const onPointerUp = () => { isDragging = false; };

        mount.addEventListener('mousedown', onPointerDown);
        mount.addEventListener('mousemove', onPointerMove);
        window.addEventListener('mouseup', onPointerUp);
        mount.addEventListener('touchstart', onPointerDown, { passive: true });
        mount.addEventListener('touchmove', onPointerMove, { passive: true });
        window.addEventListener('touchend', onPointerUp);

        // Resize Listener
        this._resizeHandler = () => {
            if (!mount || !this._renderer || !this._camera) return;
            const newW = mount.clientWidth;
            const newH = mount.clientHeight;
            if (newW && newH) {
                this._camera.aspect = newW / newH;
                this._camera.updateProjectionMatrix();
                this._renderer.setSize(newW, newH);
            }
        };
        window.addEventListener('resize', this._resizeHandler);

        // Animation Loop
        let clock = new THREE.Clock();
        const animate = () => {
            this._animationFrameId = requestAnimationFrame(animate);
            const delta = clock.getDelta();
            const time = clock.getElapsedTime();

            // Smooth rotational damping (LERP)
            this._currentRotationX += (this._targetRotationX - this._currentRotationX) * 0.08;
            this._currentRotationY += (this._targetRotationY - this._currentRotationY) * 0.08;

            // Idle floating oscillation + scroll coupled rotation
            brainGroup.rotation.y = this._currentRotationY + (time * 0.15) + (this._currentScrollY * 0.001);
            brainGroup.rotation.x = this._currentRotationX + Math.sin(time * 0.8) * 0.05;
            brainGroup.position.y = Math.sin(time * 1.2) * 0.12 - (this._currentScrollY * 0.0003);

            // Animate traveling synapse pulses along bundles
            this.animateSynapses(time);

            renderer.render(scene, camera);
        };
        animate();
    },

    /**
     * Builds the procedural 3D brain hemispheres & neural fiber bundles
     */
    buildBrainModel(brainGroup) {
        // 1. Particle Cloud: Left & Right Cerebral Hemispheres
        const particleCount = 2800;
        const positions = new Float32Array(particleCount * 3);
        const colors = new Float32Array(particleCount * 3);

        const colorLeft = new THREE.Color('#7C5CFC');   // MINDWATCH Primary Violet
        const colorRight = new THREE.Color('#22D3A6');  // MINDWATCH Accent Teal
        const colorCore = new THREE.Color('#A855F7');   // Secondary Purple

        let idx = 0;
        for (let i = 0; i < particleCount; i++) {
            // Brain ellipsoidal shape with hemisphere split
            const isRight = Math.random() > 0.5;
            const u = Math.random();
            const v = Math.random();
            const theta = u * 2.0 * Math.PI;
            const phi = Math.acos(2.0 * v - 1.0);
            const r = Math.cbrt(Math.random()) * 1.8;

            // Shape modulation for lobes: frontal, parietal, occipital, temporal
            let x = r * Math.sin(phi) * Math.cos(theta) * 0.95;
            let y = r * Math.sin(phi) * Math.sin(theta) * 0.85;
            let z = r * Math.cos(phi) * 1.25;

            // Hemisphere separation
            const sep = 0.22;
            if (isRight) {
                x = Math.abs(x) + sep;
            } else {
                x = -Math.abs(x) - sep;
            }

            // Brain curvature tweaks: flatten bottom, bulge temporal lobes
            if (y < -0.3) y *= 0.7;
            if (z > 0.5 && y < 0) x *= 1.15; // Temporal bulge

            positions[idx] = x;
            positions[idx + 1] = y;
            positions[idx + 2] = z;

            // Gradient coloring
            const mixedColor = isRight 
                ? colorRight.clone().lerp(colorCore, Math.abs(y) * 0.5)
                : colorLeft.clone().lerp(colorCore, Math.abs(y) * 0.5);

            colors[idx] = mixedColor.r;
            colors[idx + 1] = mixedColor.g;
            colors[idx + 2] = mixedColor.b;

            idx += 3;
        }

        const pointGeo = new THREE.BufferGeometry();
        pointGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        pointGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

        const pointMat = new THREE.PointsMaterial({
            size: 0.052,
            vertexColors: true,
            transparent: true,
            opacity: 0.85,
            blending: THREE.AdditiveBlending
        });

        const brainPoints = new THREE.Points(pointGeo, pointMat);
        brainGroup.add(brainPoints);

        // 2. Axonal Fiber Bundles (Neural Tracts)
        this._fibers = [];
        this._synapseParticles = [];
        const bundleCount = 38;

        for (let b = 0; b < bundleCount; b++) {
            // Generate spline curve across hemispheres and longitudinal tracts
            const startX = (Math.random() - 0.5) * 2.2;
            const startY = (Math.random() - 0.5) * 1.2;
            const startZ = (Math.random() - 0.5) * 2.0;

            const midX = (Math.random() - 0.5) * 0.5;
            const midY = (Math.random() - 0.2) * 1.4;
            const midZ = (Math.random() - 0.5) * 0.8;

            const endX = -startX * 0.9 + (Math.random() - 0.5) * 0.4;
            const endY = startY * 0.8 + (Math.random() - 0.5) * 0.3;
            const endZ = -startZ * 0.8 + (Math.random() - 0.5) * 0.4;

            const curve = new THREE.CatmullRomCurve3([
                new THREE.Vector3(startX, startY, startZ),
                new THREE.Vector3(midX, midY, midZ),
                new THREE.Vector3(endX, endY, endZ)
            ]);

            const curvePoints = curve.getPoints(35);
            const lineGeo = new THREE.BufferGeometry().setFromPoints(curvePoints);
            const lineMat = new THREE.LineBasicMaterial({
                color: b % 2 === 0 ? 0x7C5CFC : 0x22D3A6,
                transparent: true,
                opacity: 0.35,
                blending: THREE.AdditiveBlending,
                linewidth: 1
            });

            const fiberLine = new THREE.Line(lineGeo, lineMat);
            brainGroup.add(fiberLine);
            this._fibers.push({ line: fiberLine, curve, speed: 0.2 + Math.random() * 0.3 });

            // Traveling Action-Potential Synapse Pulse
            const pulseGeo = new THREE.SphereGeometry(0.04, 8, 8);
            const pulseMat = new THREE.MeshBasicMaterial({
                color: b % 2 === 0 ? 0x22D3A6 : 0xFFFFFF,
                transparent: true,
                opacity: 0.95
            });
            const pulseMesh = new THREE.Mesh(pulseGeo, pulseMat);
            brainGroup.add(pulseMesh);
            this._synapseParticles.push({
                mesh: pulseMesh,
                curve,
                offset: Math.random(),
                speed: 0.25 + Math.random() * 0.4
            });
        }
    },

    /**
     * Animates action-potential synapse pulses traveling along neural tract bundles
     */
    animateSynapses(time) {
        if (!this._synapseParticles || !this._synapseParticles.length) return;

        this._synapseParticles.forEach(p => {
            const t = (time * p.speed + p.offset) % 1.0;
            const point = p.curve.getPoint(t);
            if (point) {
                p.mesh.position.copy(point);
                // Pulse size
                const s = 0.8 + Math.sin(t * Math.PI) * 0.6;
                p.mesh.scale.set(s, s, s);
            }
        });
    },

    /**
     * Changes Brain State / Frequency (Calm, Focus, Joy, Flow)
     */
    setBrainMode(mode, btnElement) {
        if (btnElement) {
            document.querySelectorAll('.brain-state-pill').forEach(b => b.classList.remove('active'));
            btnElement.classList.add('active');
        }

        const badgeStress = document.getElementById('badge-stress');
        const badgeTracts = document.getElementById('badge-tracts');

        let speedMultiplier = 1.0;
        let colorHex = 0x7C5CFC;

        if (mode === 'calm') {
            speedMultiplier = 0.6;
            colorHex = 0x22D3A6;
            if (badgeStress) badgeStress.innerHTML = `
                <div style="width:10px; height:10px; border-radius:50%; background:#10B981; box-shadow:0 0 10px #10B981;"></div>
                <div><div style="font-size:10px; color:var(--text-dim);">Alpha Waves</div><div style="font-size:12.5px; font-weight:600; color:var(--text-main);">Deep Relaxation</div></div>
            `;
        } else if (mode === 'focus') {
            speedMultiplier = 1.8;
            colorHex = 0x3B82F6;
            if (badgeStress) badgeStress.innerHTML = `
                <div style="width:10px; height:10px; border-radius:50%; background:#3B82F6; box-shadow:0 0 10px #3B82F6;"></div>
                <div><div style="font-size:10px; color:var(--text-dim);">Beta Activity</div><div style="font-size:12.5px; font-weight:600; color:var(--text-main);">Cognitive Focus</div></div>
            `;
        } else if (mode === 'joy') {
            speedMultiplier = 1.5;
            colorHex = 0xF59E0B;
            if (badgeStress) badgeStress.innerHTML = `
                <div style="width:10px; height:10px; border-radius:50%; background:#F59E0B; box-shadow:0 0 10px #F59E0B;"></div>
                <div><div style="font-size:10px; color:var(--text-dim);">Dopamine Valence</div><div style="font-size:12.5px; font-weight:600; color:var(--text-main);">Positive Arousal</div></div>
            `;
        } else if (mode === 'flow') {
            speedMultiplier = 2.2;
            colorHex = 0xA855F7;
            if (badgeStress) badgeStress.innerHTML = `
                <div style="width:10px; height:10px; border-radius:50%; background:#A855F7; box-shadow:0 0 10px #A855F7;"></div>
                <div><div style="font-size:10px; color:var(--text-dim);">Gamma Sync</div><div style="font-size:12.5px; font-weight:600; color:var(--text-main);">Total Flow State</div></div>
            `;
        }

        // Adjust speed & particle glow on the fly
        this._synapseParticles.forEach((p, idx) => {
            p.speed = (0.2 + (idx % 3) * 0.15) * speedMultiplier;
            p.mesh.material.color.setHex(colorHex);
        });
    },

    /**
     * Initializes Scroll Reveal Animations via IntersectionObserver
     */
    initScrollReveal() {
        const elems = document.querySelectorAll('.reveal-elem');
        if (!elems.length) return;

        // Fallback if IntersectionObserver is not supported
        if (!('IntersectionObserver' in window)) {
            elems.forEach(el => el.classList.add('visible'));
            return;
        }

        this._observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                }
            });
        }, {
            threshold: 0.12,
            rootMargin: '0px 0px -40px 0px'
        });

        elems.forEach(el => this._observer.observe(el));
    },

    /**
     * Initializes Parallel Parallax Scroll & Mouse Movement Animation
     */
    initParallax() {
        const orb1 = document.getElementById('orb-1');
        const orb2 = document.getElementById('orb-2');
        const badgeStress = document.getElementById('badge-stress');
        const badgeTracts = document.getElementById('badge-tracts');

        // Mouse Parallax on Hero elements
        this._mouseMoveHandler = (e) => {
            const x = (e.clientX / window.innerWidth) - 0.5;
            const y = (e.clientY / window.innerHeight) - 0.5;

            if (orb1) orb1.style.transform = `translate(${x * 50}px, ${y * 50}px)`;
            if (orb2) orb2.style.transform = `translate(${-x * 40}px, ${-y * 40}px)`;
            if (badgeStress) badgeStress.style.transform = `translate(${x * 18}px, ${y * 18}px)`;
            if (badgeTracts) badgeTracts.style.transform = `translate(${-x * 14}px, ${-y * 14}px)`;
        };
        window.addEventListener('mousemove', this._mouseMoveHandler, { passive: true });

        // Scroll Parallax Coupled Handler
        const scrollTarget = document.querySelector('.content-area') || window;
        this._scrollHandler = () => {
            const scrollY = (scrollTarget === window) ? window.scrollY : scrollTarget.scrollTop;
            this._currentScrollY = scrollY;

            // Parallax shift for glowing background orbs
            if (orb1) orb1.style.top = `${40 + scrollY * 0.18}px`;
            if (orb2) orb2.style.top = `${200 + scrollY * 0.12}px`;
        };

        scrollTarget.addEventListener('scroll', this._scrollHandler, { passive: true });
    }
};
