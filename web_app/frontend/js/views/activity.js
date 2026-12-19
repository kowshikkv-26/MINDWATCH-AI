const ActivityView = {
    title: 'Activity Monitor',
    pollInterval: null,
    statusData: null,
    statsData: null,
    recentData: [],

    // Real-Time Screen Streamer state
    screenStream: null,
    streamInterval: null,
    isScreening: false,
    selectedScreenName: 'Screen 1',

    render(container) {
        container.innerHTML = `
            <div style="margin-bottom: var(--space-6); display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px;">
                <div>
                    <h1 style="font-size: 28px; margin-bottom: 4px; display: flex; align-items: center; gap: 10px;">
                        <i class="fas fa-desktop" style="color: var(--primary);"></i> Real-Time Multi-Screen & Activity Monitor
                    </h1>
                    <p style="color: var(--text-muted);">Live screen capture, multi-monitor window analysis, and emotional stress correlation.</p>
                </div>
                <div style="display: flex; gap: 10px; align-items: center; flex-wrap: wrap;">
                    <div id="agent-badge" style="display: flex; align-items: center; gap: 8px; padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 600; background: rgba(148, 163, 184, 0.1); color: var(--text-muted); border: 1px solid var(--border);">
                        <span id="agent-dot" style="width: 8px; height: 8px; border-radius: 50%; background: #94a3b8; display: inline-block;"></span>
                        <span id="agent-text">Checking Agent...</span>
                    </div>
                    <button class="btn btn-primary" id="btn-toggle-screen" onclick="ActivityView.toggleCapture('screen')" style="display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-desktop"></i> <span>Screen Analysis</span>
                    </button>
                    <button class="btn btn-secondary" id="btn-toggle-camera" onclick="ActivityView.toggleCapture('camera')" style="display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-camera"></i> <span>Webcam Reaction</span>
                    </button>
                    <button class="btn btn-secondary" onclick="ActivityView.showCheckinModal()" style="display: flex; align-items: center; gap: 6px;">
                        <i class="fas fa-heart-pulse"></i> Check-in Mood
                    </button>
                    <button class="btn btn-ghost" onclick="ActivityView.loadData()" title="Refresh Data">
                        <i class="fas fa-sync-alt"></i>
                    </button>
                </div>
            </div>

            <!-- LIVE SCREEN STREAMING HERO SECTION (Web Screen API) -->
            <div id="screen-stream-container" class="card" style="margin-bottom: var(--space-6); display: none; background: var(--card); border: 1px solid var(--primary); box-shadow: var(--shadow-md);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span id="screen-stream-badge" style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 12px; background: rgba(239, 68, 68, 0.2); color: #ef4444; font-size: 12px; font-weight: 700; text-transform: uppercase;">
                            <span style="width: 8px; height: 8px; border-radius: 50%; background: #ef4444; animation: pulse 1.5s infinite;"></span> <span id="stream-type-text">LIVE SCREEN STREAM</span>
                        </span>
                        <span id="screen-res-badge" style="font-size: 12px; color: var(--text-muted);">1920x1080</span>
                    </div>
                    <div style="display: flex; gap: 8px;">
                        <button class="btn btn-ghost" onclick="ActivityView.toggleScreenCapture()" style="padding: 4px 10px; font-size: 13px; color: var(--danger);">
                            <i class="fas fa-stop"></i> Stop Stream
                        </button>
                    </div>
                </div>

                <div style="display: grid; grid-template-columns: minmax(300px, 1.8fr) minmax(260px, 1.2fr); gap: 16px; align-items: start;">
                    <!-- Video Preview -->
                    <div style="position: relative; border-radius: 8px; overflow: hidden; background: #000; aspect-ratio: 16/9; display: flex; align-items: center; justify-content: center; border: 1px solid rgba(255, 255, 255, 0.1);">
                        <video id="live-screen-video" autoplay playsinline muted style="width: 100%; height: 100%; object-fit: contain;"></video>
                        <canvas id="live-screen-canvas" style="display: none;"></canvas>
                    </div>

                    <!-- Real-Time Analysis Feed -->
                    <div style="display: flex; flex-direction: column; gap: 12px; background: var(--background); padding: 14px; border-radius: 8px; border: 1px solid var(--border);">
                        <h4 style="font-size: 14px; text-transform: uppercase; color: var(--text-muted); margin: 0; display: flex; align-items: center; gap: 6px;">
                            <i class="fas fa-brain" style="color: var(--primary);"></i> Real-Time Emotional State
                        </h4>
                        
                        <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                            <span style="font-size: 13px; color: var(--text-muted);">Dominant Emotion:</span>
                            <div style="display: flex; align-items: center; gap: 8px;">
                                <span id="live-stream-emotion" style="font-size: 18px; font-weight: 700; color: var(--primary); text-transform: capitalize;">Detecting...</span>
                                <span id="live-stream-mode"></span>
                            </div>
                        </div>

                        <div style="display: flex; align-items: center; justify-content: space-between;">
                            <span style="font-size: 13px; color: var(--text-muted);">Emotional Sentiment:</span>
                            <span id="live-stream-sentiment" style="font-size: 14px; font-weight: 600; color: var(--text-main);">Neutral (0.0)</span>
                        </div>

                        <div style="display: flex; align-items: center; justify-content: space-between;">
                            <span style="font-size: 13px; color: var(--text-muted);">Estimated Stress Level:</span>
                            <span id="live-stream-stress" style="font-size: 13px; font-weight: 600; padding: 2px 8px; border-radius: 10px; background: rgba(16, 185, 129, 0.2); color: #10b981;">Low</span>
                        </div>

                        <div style="margin-top: 6px;">
                            <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
                                <span style="color: var(--text-muted);">Analysis Confidence</span>
                                <span id="live-stream-conf" style="font-weight: 600;">85%</span>
                            </div>
                            <div style="height: 6px; border-radius: 3px; background: var(--soft-green); overflow: hidden;">
                                <div id="live-stream-conf-bar" style="height: 100%; width: 85%; background: var(--primary); transition: width 0.3s ease;"></div>
                            </div>
                        </div>

                        <div style="margin-top: 4px;">
                            <label style="font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); display: block; margin-bottom: 4px;">
                                Context / Video Title (Optional)
                            </label>
                            <input id="stream-content-title" type="text" class="input-field" placeholder="e.g. Movie / trailer title, video topic..." style="font-size: 12px; padding: 6px 10px; width: 100%; border-radius: 6px;" />
                            <div style="font-size: 11px; color: var(--text-muted); margin-top: 3px;">
                                Enhances sentiment analysis when watching trailers or gameplay.
                            </div>
                        </div>

                        <div style="display: flex; gap: 8px; margin-top: 4px;">
                            <button class="btn btn-secondary" onclick="ActivityView.snapshotCurrentFrame()" style="font-size: 12px; padding: 6px 10px; width: 100%; display: flex; align-items: center; justify-content: center; gap: 6px;">
                                <i class="fas fa-camera"></i> Save Snapshot to Log
                            </button>
                        </div>

                        <div style="font-size: 11px; color: var(--text-muted); padding: 6px 8px; background: var(--soft-green); border-radius: 6px; margin-top: 4px;">
                            <i class="fas fa-info-circle"></i> Analyzes screen & facial expressions every 3s. Emotional peaks auto-save to log.
                        </div>
                    </div>
                </div>
            </div>

            <!-- Foreground Window & Multi-Screen Status Card -->
            <div class="card" style="margin-bottom: var(--space-6); background: var(--card); border: 1px solid var(--border);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
                    <span style="font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--primary);">
                        <i class="fas fa-satellite-dish" style="margin-right: 6px;"></i> Active System Window & Displays
                    </span>
                    <div style="display: flex; gap: 8px; align-items: center;">
                        <span id="live-screens-count" style="font-size: 12px; padding: 3px 10px; border-radius: 12px; background: rgba(13, 148, 136, 0.15); color: var(--primary); font-weight: 600;">
                            1 Display
                        </span>
                        <span id="live-idle-badge" style="font-size: 12px; padding: 3px 10px; border-radius: 12px; background: rgba(16, 185, 129, 0.15); color: #10b981; font-weight: 600;">
                            Active
                        </span>
                    </div>
                </div>

                <div style="display: flex; align-items: center; gap: 18px; flex-wrap: wrap;">
                    <div id="live-app-icon" style="width: 54px; height: 54px; border-radius: 14px; background: rgba(13, 148, 136, 0.15); color: var(--primary); display: flex; align-items: center; justify-content: center; font-size: 26px; border: 1px solid rgba(13, 148, 136, 0.3);">
                        <i class="fas fa-window-maximize"></i>
                    </div>
                    <div style="flex: 1; min-width: 220px;">
                        <h2 id="live-app-name" style="font-size: 20px; font-weight: 700; margin-bottom: 4px; color: var(--text-main);">Connecting to Agent...</h2>
                        <p id="live-window-title" style="color: var(--text-muted); font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 700px;">
                            For full desktop & multi-window tracking, launch: <code style="background:var(--soft-green); color:#22D3EE; border:1px solid var(--border); padding:2px 6px; border-radius:4px;">start_agent.bat</code>
                        </p>
                    </div>
                    <div style="text-align: right;">
                        <span style="font-size: 12px; color: var(--text-muted); display: block;">Category</span>
                        <span id="live-category" style="font-size: 14px; font-weight: 600; text-transform: capitalize; color: var(--text-main);">—</span>
                    </div>
                </div>
            </div>

            <!-- MULTI-SCREEN OPEN WINDOWS SECTION -->
            <div id="multi-windows-card" class="card" style="margin-bottom: var(--space-6); display: none;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4);">
                    <h3 style="font-size: 17px; display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-table-columns" style="color: var(--primary);"></i> Open Windows Across All Screens
                    </h3>
                    <span id="open-windows-badge" style="font-size: 12px; color: var(--text-muted);">0 windows active</span>
                </div>
                <div id="open-windows-grid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px;">
                    <!-- Populated dynamically -->
                </div>
            </div>

            <!-- Metric Cards -->
            <div class="grid-dashboard" style="grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); margin-bottom: var(--space-6);">
                <div class="card">
                    <p class="input-label" style="font-size:11px; margin-bottom:var(--space-2);">TOTAL ACTIVE WORK (7D)</p>
                    <h3 id="stat-active-time" style="font-size: 26px; color: var(--text-main); margin-bottom: 4px;">0h 0m</h3>
                    <small style="color: var(--text-muted);"><i class="fas fa-keyboard"></i> Active PC work</small>
                </div>
                <div class="card">
                    <p class="input-label" style="font-size:11px; margin-bottom:var(--space-2);">TOTAL IDLE TIME</p>
                    <h3 id="stat-idle-time" style="font-size: 26px; color: var(--text-main); margin-bottom: 4px;">0h 0m</h3>
                    <small style="color: var(--text-muted);"><i class="fas fa-coffee"></i> Away from keyboard</small>
                </div>
                <div class="card">
                    <p class="input-label" style="font-size:11px; margin-bottom:var(--space-2);">TOP FOCUS CATEGORY</p>
                    <h3 id="stat-top-category" style="font-size: 26px; color: var(--primary); margin-bottom: 4px; text-transform: capitalize;">—</h3>
                    <small style="color: var(--text-muted);"><i class="fas fa-bullseye"></i> Primary workflow</small>
                </div>
                <div class="card">
                    <p class="input-label" style="font-size:11px; margin-bottom:var(--space-2);">SCREENINGS & CHECK-INS</p>
                    <h3 id="stat-mood-count" style="font-size: 26px; color: var(--text-main); margin-bottom: 4px;">0</h3>
                    <small style="color: var(--text-muted);"><i class="fas fa-heart"></i> Emotional reflections</small>
                </div>
            </div>

            <!-- Two Column Layout: Categories & Top Apps -->
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: var(--space-6); margin-bottom: var(--space-6);">
                <div class="card">
                    <h3 style="margin-bottom: var(--space-4); font-size: 17px; display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-chart-pie" style="color: var(--primary);"></i> Activity Breakdown
                    </h3>
                    <div id="category-bars" style="display: flex; flex-direction: column; gap: 14px;">
                        <p style="color: var(--text-muted); font-size: 14px;">No activity logged yet.</p>
                    </div>
                </div>

                <div class="card">
                    <h3 style="margin-bottom: var(--space-4); font-size: 17px; display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-layer-group" style="color: var(--primary);"></i> Top Applications
                    </h3>
                    <div id="top-apps-list" style="display: flex; flex-direction: column; gap: 12px;">
                        <p style="color: var(--text-muted); font-size: 14px;">No application data recorded yet.</p>
                    </div>
                </div>
            </div>

            <!-- Recent Activity Timeline -->
            <div class="card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: var(--space-4); flex-wrap: wrap; gap: 8px;">
                    <h3 style="font-size: 17px; display: flex; align-items: center; gap: 8px; margin: 0;">
                        <i class="fas fa-history" style="color: var(--primary);"></i> Activity Log & Emotion History
                    </h3>
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="font-size: 12px; color: var(--text-muted);">Real-time log events</span>
                        <button class="btn btn-ghost" onclick="ActivityView.clearAllActivities()" title="Clear all activity history" style="font-size: 12px; color: var(--danger); padding: 4px 10px; display: inline-flex; align-items: center; gap: 6px; border: 1px solid rgba(239, 68, 68, 0.2); border-radius: 6px;">
                            <i class="fas fa-trash-alt"></i> Clear All
                        </button>
                    </div>
                </div>
                <div id="activity-timeline" style="display: flex; flex-direction: column; gap: 10px;">
                    <p style="color: var(--text-muted); font-size: 14px;">Loading activity history...</p>
                </div>
            </div>

            <!-- Modal for Quick Mood Check-In -->
            <div id="activity-checkin-modal" class="modal" style="display:none; position:fixed; inset:0; background:rgba(0,0,0,0.7); z-index:9999; align-items:center; justify-content:center; padding:16px;">
                <div class="card" style="max-width:480px; width:100%; border:1px solid rgba(255,255,255,0.15); box-shadow:0 20px 40px rgba(0,0,0,0.5);">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4);">
                        <h3 style="font-size:18px; margin:0;"><i class="fas fa-heart-pulse" style="color:var(--primary); margin-right:8px;"></i> Quick Mood Check-In</h3>
                        <button onclick="ActivityView.hideCheckinModal()" class="btn btn-ghost" style="padding:4px 8px;"><i class="fas fa-times"></i></button>
                    </div>
                    <p style="color:var(--text-muted); font-size:13px; margin-bottom:var(--space-4);">
                        Share what you are feeling while working across your screens. Our NLP model analyzes the emotional tone and links it to your active task.
                    </p>
                    <textarea id="checkin-notes-input" class="input-field" rows="3" placeholder="e.g., Working on multiple screens, feeling focused on code but slightly overwhelmed by messages..."></textarea>
                    <div style="display:flex; justify-content:flex-end; gap:10px; margin-top:var(--space-4);">
                        <button class="btn btn-ghost" onclick="ActivityView.hideCheckinModal()">Cancel</button>
                        <button class="btn btn-primary" id="btn-submit-checkin" onclick="ActivityView.submitCheckin()">Analyze & Save</button>
                    </div>
                </div>
            </div>
        `;

        this.loadData();
        if (this.pollInterval) clearInterval(this.pollInterval);
        this.pollInterval = setInterval(() => this.pollStatus(), 3500);
    },

    dispose() {
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }
        this.stopScreenCapture();
    },

    // --- REAL-TIME SCREEN CAPTURE (Web Display Media API) ---
    captureMode: 'screen',
    streamStartTime: null,

    async toggleCapture(mode = 'screen') {
        if (this.isScreening) {
            if (this.captureMode === mode) {
                this.stopScreenCapture();
                return;
            }
            this.stopScreenCapture();
        }
        await this.startCapture(mode);
    },

    toggleScreenCapture() {
        this.toggleCapture(this.captureMode || 'screen');
    },

    async startCapture(mode = 'screen') {
        this.captureMode = mode;
        try {
            let stream;
            if (mode === 'camera') {
                if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                    alert('Camera access is not supported by your browser.');
                    return;
                }
                stream = await navigator.mediaDevices.getUserMedia({
                    video: { width: { ideal: 1280 }, height: { ideal: 720 } },
                    audio: false
                });
                this.selectedScreenName = 'Webcam (My Reaction)';
            } else {
                if (!navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
                    alert('Your browser does not support screen capture. Please use Chrome, Edge, or Firefox on desktop.');
                    return;
                }
                stream = await navigator.mediaDevices.getDisplayMedia({
                    video: { cursor: 'always', displaySurface: 'monitor' },
                    audio: false
                });
                this.selectedScreenName = 'Screen 1';
            }

            this.screenStream = stream;
            this.isScreening = true;
            this.streamStartTime = Date.now();

            const container = document.getElementById('screen-stream-container');
            const video = document.getElementById('live-screen-video');
            const btnScreen = document.getElementById('btn-toggle-screen');
            const btnCamera = document.getElementById('btn-toggle-camera');
            const resBadge = document.getElementById('screen-res-badge');
            const typeText = document.getElementById('stream-type-text');

            if (container) container.style.display = 'block';
            if (video) video.srcObject = stream;
            if (typeText) typeText.textContent = mode === 'camera' ? 'LIVE WEBCAM REACTION' : 'LIVE SCREEN STREAM';

            if (mode === 'camera') {
                if (btnCamera) btnCamera.innerHTML = '<i class="fas fa-stop" style="color:#ef4444;"></i> <span>Stop Webcam</span>';
                if (btnScreen) btnScreen.innerHTML = '<i class="fas fa-desktop"></i> <span>Screen Analysis</span>';
            } else {
                if (btnScreen) btnScreen.innerHTML = '<i class="fas fa-stop" style="color:#ef4444;"></i> <span>Stop Screening</span>';
                if (btnCamera) btnCamera.innerHTML = '<i class="fas fa-camera"></i> <span>Webcam Reaction</span>';
            }

            const videoTrack = stream.getVideoTracks()[0];
            if (videoTrack) {
                const settings = videoTrack.getSettings();
                if (resBadge && settings.width && settings.height) {
                    resBadge.textContent = `${settings.width}x${settings.height}`;
                }
                // Auto-detect trailer title from shared browser tab if present
                const label = videoTrack.label || '';
                const clean = label.replace(/^(tab|window|screen):\s*/i, '').trim();
                const titleInput = document.getElementById('stream-content-title');
                if (titleInput && clean && !clean.match(/^\d+:\d+$/)) {
                    titleInput.value = clean;
                }
                videoTrack.onended = () => {
                    this.stopScreenCapture();
                };
            }

            // Start periodic real-time frame analysis every 3 seconds
            if (this.streamInterval) clearInterval(this.streamInterval);
            this.streamInterval = setInterval(() => this.captureAndAnalyzeFrame(), 3000);
            this.captureAndAnalyzeFrame();

        } catch (err) {
            console.warn('Capture cancelled or denied:', err);
        }
    },

    stopScreenCapture() {
        if (this.screenStream) {
            this.screenStream.getTracks().forEach(track => track.stop());
            this.screenStream = null;
        }
        if (this.streamInterval) {
            clearInterval(this.streamInterval);
            this.streamInterval = null;
        }
        this.isScreening = false;
        this.streamStartTime = null;

        const container = document.getElementById('screen-stream-container');
        const video = document.getElementById('live-screen-video');
        const btnScreen = document.getElementById('btn-toggle-screen');
        const btnCamera = document.getElementById('btn-toggle-camera');

        if (container) container.style.display = 'none';
        if (video) video.srcObject = null;
        if (btnScreen) btnScreen.innerHTML = '<i class="fas fa-desktop"></i> <span>Screen Analysis</span>';
        if (btnCamera) btnCamera.innerHTML = '<i class="fas fa-camera"></i> <span>Webcam Reaction</span>';
    },

    async captureAndAnalyzeFrame(forceSave = false) {
        const video = document.getElementById('live-screen-video');
        const canvas = document.getElementById('live-screen-canvas');
        if (!video || !canvas || video.readyState < 2) return;

        canvas.width = 960;
        canvas.height = 540;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        const imageBase64 = canvas.toDataURL('image/jpeg', 0.7);

        const titleInput = document.getElementById('stream-content-title');
        let contentTitle = titleInput ? titleInput.value.trim() : '';
        if (!contentTitle && this.statusData?.window_title) {
            const win = this.statusData.window_title;
            const winLower = win.toLowerCase();
            if (!winLower.includes('offline') && !winLower.includes('standby') && !winLower.includes('desktop agent')) {
                contentTitle = win;
            }
        }

        const elapsedSeconds = Math.max(5, Math.round((Date.now() - (this.streamStartTime || Date.now())) / 1000));

        try {
            const res = await fetch(`${ApiClient.baseUrl}/api/activity/analyze-screen`, {
                method: 'POST',
                headers: ApiClient.getHeaders(true),
                body: JSON.stringify({
                    screen_name: this.selectedScreenName,
                    window_title: contentTitle || (this.captureMode === 'camera' ? 'Webcam Reaction' : 'Live Screen Analysis Stream'),
                    content_title: contentTitle || null,
                    image_base64: imageBase64,
                    category: this.captureMode === 'camera' ? 'webcam_reaction' : 'screen_screening',
                    duration_seconds: elapsedSeconds,
                    save_log: forceSave === true
                })
            });

            if (res.ok) {
                const data = await res.json();
                this.updateLiveStreamUI(data);
                // Refresh activity log if an emotional peak was recorded or snapshot saved
                if (forceSave || (data.dominant_emotion && data.dominant_emotion !== 'neutral')) {
                    this.loadData();
                }
            }
        } catch (e) {
            console.debug('Frame analysis cycle error', e);
        }
    },

    updateLiveStreamUI(data) {
        const emotionElem = document.getElementById('live-stream-emotion');
        const sentimentElem = document.getElementById('live-stream-sentiment');
        const stressElem = document.getElementById('live-stream-stress');
        const confElem = document.getElementById('live-stream-conf');
        const confBar = document.getElementById('live-stream-conf-bar');

        const emotion = data.dominant_emotion || 'neutral';
        const confPct = Math.round((data.confidence || 0.8) * 100);

        if (emotionElem) emotionElem.textContent = emotion;
        if (sentimentElem) {
            const label = data.sentiment_label || 'Neutral';
            const score = typeof data.sentiment_score === 'number' ? data.sentiment_score.toFixed(2) : '0.00';
            sentimentElem.textContent = `${label} (${score})`;
        }

        if (stressElem) {
            if (['anger', 'fear', 'disgust'].includes(emotion)) {
                stressElem.textContent = 'High';
                stressElem.style.background = 'rgba(239, 68, 68, 0.2)';
                stressElem.style.color = '#ef4444';
            } else if (emotion === 'sadness') {
                stressElem.textContent = 'Moderate';
                stressElem.style.background = 'rgba(234, 179, 8, 0.2)';
                stressElem.style.color = '#eab308';
            } else {
                stressElem.textContent = 'Low';
                stressElem.style.background = 'rgba(16, 185, 129, 0.2)';
                stressElem.style.color = '#10b981';
            }
        }

        if (confElem) confElem.textContent = `${confPct}%`;
        if (confBar) confBar.style.width = `${confPct}%`;

        const modeElem = document.getElementById('live-stream-mode');
        if (modeElem && data.analysis_mode) {
            if (data.analysis_mode === 'facial_detection') {
                modeElem.innerHTML = '<span style="font-size:11px; padding:2px 8px; border-radius:10px; background:rgba(13,148,136,0.25); color:#2dd4bf; font-weight:600;"><i class="fas fa-smile"></i> Face Detected</span>';
            } else if (data.analysis_mode === 'visual_scene_mood') {
                modeElem.innerHTML = '<span style="font-size:11px; padding:2px 8px; border-radius:10px; background:rgba(168,85,247,0.25); color:#c084fc; font-weight:600;"><i class="fas fa-film"></i> Cinematic Scene Mood</span>';
            } else if (data.analysis_mode === 'nlp_context') {
                modeElem.innerHTML = '<span style="font-size:11px; padding:2px 8px; border-radius:10px; background:rgba(59,130,246,0.25); color:#60a5fa; font-weight:600;"><i class="fas fa-font"></i> Trailer Context NLP</span>';
            }
        }
    },

    formatLocalTime(isoStr) {
        if (!isoStr) return '';
        const hasTz = isoStr.endsWith('Z') || isoStr.includes('+') || (isoStr.includes('-') && isoStr.length > 19);
        const date = new Date(hasTz ? isoStr : isoStr + 'Z');
        if (isNaN(date.getTime())) return '';
        const now = new Date();
        const isToday = date.toDateString() === now.toDateString();
        const time = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        return isToday ? `Today, ${time}` : `${date.toLocaleDateString([], { month: 'short', day: 'numeric' })}, ${time}`;
    },

    getEmotionIcon(emotion) {
        switch ((emotion || '').toLowerCase()) {
            case 'joy': return '😄';
            case 'fear': return '😱';
            case 'surprise': return '😲';
            case 'anger': return '😠';
            case 'sadness': return '😢';
            case 'disgust': return '🤢';
            default: return '😐';
        }
    },

    formatDuration(seconds) {
        if (!seconds || seconds <= 0) return '0s';
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        if (h > 0) return `${h}h ${m}m`;
        if (m > 0) return `${m}m ${s > 0 ? s + 's' : ''}`.trim();
        return `${s}s`;
    },

    getAppIcon(category) {
        switch (category) {
            case 'development': return 'fa-code';
            case 'browsing': return 'fa-compass';
            case 'communication': return 'fa-comments';
            case 'entertainment': return 'fa-play-circle';
            case 'documents': return 'fa-file-lines';
            default: return 'fa-window-maximize';
        }
    },

    async pollStatus() {
        try {
            const res = await fetch(`${ApiClient.baseUrl}/api/activity/status`);
            if (!res.ok) return;
            const data = await res.json();
            this.statusData = data;

            const badge = document.getElementById('agent-badge');
            const dot = document.getElementById('agent-dot');
            const text = document.getElementById('agent-text');
            const liveApp = document.getElementById('live-app-name');
            const liveWindow = document.getElementById('live-window-title');
            const liveCat = document.getElementById('live-category');
            const idleBadge = document.getElementById('live-idle-badge');
            const screensCountBadge = document.getElementById('live-screens-count');
            const iconDiv = document.getElementById('live-app-icon');

            if (data.is_online) {
                if (badge) {
                    badge.style.background = 'rgba(16, 185, 129, 0.15)';
                    badge.style.color = '#10b981';
                    badge.style.borderColor = 'rgba(16, 185, 129, 0.3)';
                }
                if (dot) dot.style.background = '#10b981';
                if (text) text.textContent = 'Agent Connected';
                if (liveApp) liveApp.textContent = data.app_name || 'Active Task';
                if (liveWindow) liveWindow.textContent = data.window_title || 'Active Window';
                if (liveCat) liveCat.textContent = data.category || '—';

                if (screensCountBadge) {
                    const count = data.screens_count || 1;
                    screensCountBadge.textContent = `${count} Display${count > 1 ? 's' : ''}`;
                }

                if (idleBadge) {
                    idleBadge.style.display = 'inline-block';
                    if (data.is_idle) {
                        idleBadge.textContent = 'Idle';
                        idleBadge.style.background = 'rgba(234, 179, 8, 0.15)';
                        idleBadge.style.color = '#eab308';
                    } else {
                        idleBadge.textContent = 'Active';
                        idleBadge.style.background = 'rgba(16, 185, 129, 0.15)';
                        idleBadge.style.color = '#10b981';
                    }
                }

                if (iconDiv) {
                    iconDiv.innerHTML = `<i class="fas ${this.getAppIcon(data.category)}"></i>`;
                }

                // Render Open Windows if available
                this.renderOpenWindows(data.active_windows);
            } else {
                if (badge) {
                    badge.style.background = 'rgba(148, 163, 184, 0.1)';
                    badge.style.color = 'var(--text-muted)';
                    badge.style.borderColor = 'var(--border)';
                }
                if (dot) dot.style.background = '#94a3b8';
                if (text) text.textContent = 'Agent Standby';
                if (liveApp && !this.isScreening) liveApp.textContent = 'Desktop Agent in Standby';
                if (liveWindow && !this.isScreening) {
                    liveWindow.innerHTML = 'Click <strong>Start Live Screening</strong> above, or launch <code style="background:rgba(255,255,255,0.08); padding:2px 6px; border-radius:4px;">start_agent.bat</code> on your desktop.';
                }
                if (idleBadge) idleBadge.style.display = 'none';
            }
        } catch (e) {
            console.warn('Failed to poll activity status', e);
        }
    },

    renderOpenWindows(windows) {
        const card = document.getElementById('multi-windows-card');
        const grid = document.getElementById('open-windows-grid');
        const badge = document.getElementById('open-windows-badge');

        if (!windows || windows.length === 0) {
            if (card) card.style.display = 'none';
            return;
        }

        if (card) card.style.display = 'block';
        if (badge) badge.textContent = `${windows.length} window${windows.length > 1 ? 's' : ''} across displays`;

        if (grid) {
            grid.innerHTML = windows.map(w => `
                <div style="padding: 10px 12px; background: var(--background); border: 1px solid var(--border); border-radius: 8px; display: flex; align-items: center; gap: 10px;">
                    <div style="width: 34px; height: 34px; border-radius: 8px; background: var(--soft-green); color: var(--primary); display: flex; align-items: center; justify-content: center; font-size: 15px;">
                        <i class="fas ${this.getAppIcon(w.category)}"></i>
                    </div>
                    <div style="flex: 1; min-width: 0;">
                        <div style="font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--text-main);">
                            ${escapeHtml(w.app_name)}
                        </div>
                        <div style="font-size: 12px; color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                            ${escapeHtml(w.title)}
                        </div>
                    </div>
                    <span style="font-size: 11px; padding: 2px 6px; border-radius: 6px; background: var(--soft-green); color: var(--text-muted); text-transform: capitalize;">
                        ${escapeHtml(w.category)}
                    </span>
                </div>
            `).join('');
        }
    },

    async loadData() {
        await this.pollStatus();
        try {
            const [statsRes, recentRes] = await Promise.all([
                fetch(`${ApiClient.baseUrl}/api/activity/stats?days=7`, { headers: ApiClient.getHeaders(false) }),
                fetch(`${ApiClient.baseUrl}/api/activity/recent?limit=25`, { headers: ApiClient.getHeaders(false) })
            ]);

            if (statsRes.ok) {
                const stats = await statsRes.json();
                this.statsData = stats;
                this.renderStats(stats);
            }

            if (recentRes.ok) {
                const recent = await recentRes.json();
                this.recentData = recent;
                this.renderRecent(recent);
            }
        } catch (e) {
            console.error('Error loading activity data:', e);
        }
    },

    renderStats(stats) {
        const activeElem = document.getElementById('stat-active-time');
        const idleElem = document.getElementById('stat-idle-time');
        const topCatElem = document.getElementById('stat-top-category');
        const moodElem = document.getElementById('stat-mood-count');

        if (activeElem) activeElem.textContent = this.formatDuration(stats.total_active_seconds);
        if (idleElem) idleElem.textContent = this.formatDuration(stats.total_idle_seconds);

        let topCat = '—';
        let maxSec = -1;
        for (const [cat, sec] of Object.entries(stats.categories || {})) {
            if (sec > maxSec) {
                maxSec = sec;
                topCat = cat;
            }
        }
        if (topCatElem) topCatElem.textContent = topCat;

        const totalMoods = stats.total_entries || 0;
        if (moodElem) moodElem.textContent = totalMoods;

        // Render Category Progress Bars
        const catContainer = document.getElementById('category-bars');
        if (catContainer && stats.categories && Object.keys(stats.categories).length > 0) {
            const totalSec = stats.total_active_seconds || 1;
            catContainer.innerHTML = Object.entries(stats.categories).map(([cat, sec]) => {
                const pct = Math.min(100, Math.round((sec / totalSec) * 100));
                return `
                    <div>
                        <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px;">
                            <span style="font-weight:600; text-transform:capitalize; display:flex; align-items:center; gap:6px;">
                                <i class="fas ${this.getAppIcon(cat)}" style="color:var(--primary); font-size:12px;"></i> ${escapeHtml(cat)}
                            </span>
                            <span style="color:var(--text-muted);">${this.formatDuration(sec)} (${pct}%)</span>
                        </div>
                        <div style="height:8px; border-radius:4px; background:var(--soft-green); overflow:hidden;">
                            <div style="height:100%; width:${pct}%; background:var(--primary); border-radius:4px; transition:width 0.4s ease;"></div>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Render Top Apps List
        const appsContainer = document.getElementById('top-apps-list');
        if (appsContainer && stats.top_apps && stats.top_apps.length > 0) {
            appsContainer.innerHTML = stats.top_apps.map(item => `
                <div style="display:flex; align-items:center; justify-content:space-between; padding:8px 12px; background:var(--background); border-radius:8px; border:1px solid var(--border);">
                    <div style="display:flex; align-items:center; gap:10px;">
                        <i class="fas fa-cube" style="color:var(--primary); font-size:14px;"></i>
                        <span style="font-weight:600; font-size:14px;">${escapeHtml(item.app)}</span>
                    </div>
                    <span style="color:var(--text-muted); font-size:13px; font-weight:500;">${this.formatDuration(item.seconds)}</span>
                </div>
            `).join('');
        }
    },

    renderRecent(activities) {
        const container = document.getElementById('activity-timeline');
        if (!container) return;

        if (!activities || activities.length === 0) {
            container.innerHTML = '<p style="color:var(--text-muted); font-size:14px;">No activities recorded yet. Start live screening or launch the agent to begin logging.</p>';
            return;
        }

        container.innerHTML = activities.map(item => {
            const timeStr = this.formatLocalTime(item.created_at);
            const emotionBadge = item.dominant_emotion ? `
                <span style="font-size:12px; padding:3px 8px; border-radius:12px; background:rgba(13,148,136,0.15); color:var(--primary); font-weight:600; text-transform:capitalize;">
                    ${this.getEmotionIcon(item.dominant_emotion)} ${escapeHtml(item.dominant_emotion)}
                </span>
            ` : '';

            const notesSection = item.notes ? `
                <div style="margin-top:6px; font-size:13px; color:var(--text-main); font-style:italic; background:var(--soft-green); padding:6px 10px; border-radius:6px; border-left:3px solid var(--primary);">
                    "${escapeHtml(item.notes)}"
                </div>
            ` : '';

            return `
                <div style="padding:12px 14px; background:var(--background); border:1px solid var(--border); border-radius:8px; display:flex; flex-direction:column; gap:4px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <div style="display:flex; align-items:center; gap:8px;">
                            <i class="fas ${this.getAppIcon(item.category)}" style="color:var(--primary);"></i>
                            <strong style="font-size:14px;">${escapeHtml(item.app_name)}</strong>
                            <span style="font-size:12px; color:var(--text-muted); text-transform:capitalize;">• ${escapeHtml(item.category)}</span>
                            ${emotionBadge}
                        </div>
                        <div style="display:flex; align-items:center; gap:10px;">
                            <span style="font-size:13px; font-weight:600; color:var(--text-main);">${this.formatDuration(item.duration_seconds)}</span>
                            <span style="font-size:12px; color:var(--text-muted);">${timeStr}</span>
                            <button class="btn btn-ghost" onclick="ActivityView.deleteActivity(${item.id})" title="Delete entry" style="padding:4px 8px; font-size:12px; color:var(--text-muted); border-radius:4px; line-height:1;" onmouseover="this.style.color='#ef4444'" onmouseout="this.style.color='var(--text-muted)'">
                                <i class="fas fa-trash-alt"></i>
                            </button>
                        </div>
                    </div>
                    <div style="font-size:13px; color:var(--text-muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                        ${escapeHtml(item.window_title || item.app_name)}
                    </div>
                    ${notesSection}
                </div>
            `;
        }).join('');
    },

    showCheckinModal() {
        const modal = document.getElementById('activity-checkin-modal');
        if (modal) {
            modal.style.display = 'flex';
            document.getElementById('checkin-notes-input')?.focus();
        }
    },

    hideCheckinModal() {
        const modal = document.getElementById('activity-checkin-modal');
        if (modal) modal.style.display = 'none';
        const input = document.getElementById('checkin-notes-input');
        if (input) input.value = '';
    },

    async submitCheckin() {
        const input = document.getElementById('checkin-notes-input');
        const notes = input ? input.value.trim() : '';
        if (!notes) {
            alert('Please enter a note or thought about how you feel.');
            return;
        }

        const btn = document.getElementById('btn-submit-checkin');
        if (btn) btn.disabled = true;

        try {
            const currentApp = this.statusData?.app_name && this.statusData.app_name !== 'Offline' ? this.statusData.app_name : 'Manual Check-In';
            const currentTitle = this.statusData?.window_title || 'Web Dashboard Mood Check-In';
            const currentCat = this.statusData?.category || 'other';

            const res = await fetch(`${ApiClient.baseUrl}/api/activity/log`, {
                method: 'POST',
                headers: ApiClient.getHeaders(true),
                body: JSON.stringify({
                    app_name: currentApp,
                    window_title: currentTitle,
                    category: currentCat,
                    duration_seconds: 60,
                    idle_seconds: 0,
                    notes: notes
                })
            });

            if (res.ok) {
                const data = await res.json();
                this.hideCheckinModal();
                await this.loadData();
                if (data.emotion) {
                    alert(`Check-in recorded! Dominant emotion: ${data.emotion}`);
                }
            } else {
                alert('Failed to save mood check-in.');
            }
        } catch (e) {
            console.error('Checkin failed:', e);
            alert('Error communicating with backend.');
        } finally {
            if (btn) btn.disabled = false;
        }
    },

    async snapshotCurrentFrame() {
        if (!this.isScreening) {
            alert('Please start live screening first.');
            return;
        }
        await this.captureAndAnalyzeFrame(true);
        await this.loadData();
    },

    async deleteActivity(id) {
        if (!id) return;
        try {
            const res = await fetch(`${ApiClient.baseUrl}/api/activity/${id}`, {
                method: 'DELETE',
                headers: ApiClient.getHeaders(true)
            });
            if (res.ok) {
                await this.loadData();
            } else {
                alert('Could not delete activity entry.');
            }
        } catch (e) {
            console.error('Delete activity error:', e);
            alert('Error deleting activity entry.');
        }
    },

    async clearAllActivities() {
        if (!confirm('Are you sure you want to clear all activity and emotion history logs?')) return;
        try {
            const res = await fetch(`${ApiClient.baseUrl}/api/activity/clear/all`, {
                method: 'DELETE',
                headers: ApiClient.getHeaders(true)
            });
            if (res.ok) {
                await this.loadData();
            } else {
                alert('Could not clear activity history.');
            }
        } catch (e) {
            console.error('Clear activities error:', e);
            alert('Error clearing activity history.');
        }
    }
};
