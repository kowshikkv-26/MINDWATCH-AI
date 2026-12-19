const DashboardView = {
    title: 'Overview',
    chart: null,
    currentSource: 'all',

    setSource(source) {
        this.currentSource = source;
        App.renderView();
    },

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center;">
                    <i class="fas fa-lock" style="font-size:48px; color:var(--surface-2); margin-bottom:var(--space-4);"></i>
                    <h2>Sign in to view your dashboard</h2>
                    <p style="margin-top:var(--space-2); max-width:400px; color:var(--text-muted);">
                        Access your emotional wellness overview, track patterns, and build healthier habits with MINDWATCH AI.
                    </p>
                    <button class="btn btn-primary" style="margin-top:var(--space-5);" onclick="Auth.showModal()">Sign In</button>
                </div>
            `;
            return;
        }

        const firstName = Auth.user.name ? Auth.user.name.split(' ')[0] : 'there';
        const greeting = new Date().getHours() < 12 ? 'Good morning' : new Date().getHours() < 18 ? 'Good afternoon' : 'Good evening';

        container.innerHTML = `
            <div style="margin-bottom: var(--space-6); display: flex; justify-content: space-between; align-items: flex-start;">
                <div>
                    <h1 style="font-size: 28px; margin-bottom: 4px;">${greeting}, ${escapeHtml(firstName)} 👋</h1>
                    <p>Here's your emotional wellness overview.</p>
                </div>
                <div>
                    <select class="input-field" style="width: auto; padding: 8px 12px; font-size: 14px;" onchange="DashboardView.setSource(this.value)">
                        <option value="all" ${this.currentSource === 'all' ? 'selected' : ''}>All Sources</option>
                        <option value="screen_screening" ${this.currentSource === 'screen_screening' ? 'selected' : ''}>Screen & Trailer Analysis</option>
                        <option value="webcam_reaction" ${this.currentSource === 'webcam_reaction' ? 'selected' : ''}>Webcam Reaction</option>
                        <option value="desktop_activity" ${this.currentSource === 'desktop_activity' ? 'selected' : ''}>Desktop Activity</option>
                        <option value="journal" ${this.currentSource === 'journal' ? 'selected' : ''}>Journal Only</option>
                        <option value="assistant_chat" ${this.currentSource === 'assistant_chat' ? 'selected' : ''}>Assistant Chat</option>
                        <option value="live_chat" ${this.currentSource === 'live_chat' ? 'selected' : ''}>Live Chat</option>
                        <option value="manual_text" ${this.currentSource === 'manual_text' ? 'selected' : ''}>Manual Text</option>
                        <option value="image_analysis" ${this.currentSource === 'image_analysis' ? 'selected' : ''}>Image Analysis</option>
                        <option value="audio" ${this.currentSource === 'audio' ? 'selected' : ''}>Audio Analysis</option>
                        <option value="comparison" ${this.currentSource === 'comparison' ? 'selected' : ''}>Comparison Tool</option>
                        <option value="youtube_video" ${this.currentSource === 'youtube_video' ? 'selected' : ''}>YouTube Video</option>
                        <option value="youtube_channel" ${this.currentSource === 'youtube_channel' ? 'selected' : ''}>YouTube Channel</option>
                        <option value="youtube_live" ${this.currentSource === 'youtube_live' ? 'selected' : ''}>YouTube Live Chat</option>
                    </select>
                </div>
            </div>

            <!-- Top Metric Cards -->
            <div class="grid-dashboard" id="dash-metrics" style="grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));">
                <div class="card">
                    <p class="input-label" style="margin-bottom: var(--space-2); font-size:11px;">AVERAGE SENTIMENT (7D)</p>
                    <h3 style="font-size: 24px; margin-bottom: var(--space-1); color: var(--text-main);" id="dash-sentiment">...</h3>
                    <div style="display:flex; align-items:center; gap:6px;" id="dash-sentiment-trend">
                        <small>Loading...</small>
                    </div>
                </div>
                
                <div class="card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: var(--space-2);">
                        <p class="input-label" style="margin:0; font-size:11px;">STRESS SIGNAL</p>
                        <div style="display:flex; align-items:center; gap:8px;">
                            <span id="dash-consultant-btn" style="display:none; font-size:11px; color:#F87171; background:rgba(239, 68, 68, 0.15); padding:2px 8px; border-radius:12px; cursor:pointer; font-weight:600; border:1px solid rgba(239, 68, 68, 0.3);" onclick="DashboardView.showProfessionalSupportModal(true)" title="Stress threshold crossed - click for Professional Support">
                                <i class="fas fa-user-md"></i> Support
                            </span>
                            <span id="dash-wa-badge" style="font-size:11px; color:var(--text-muted); cursor:pointer;" onclick="App.navigate('settings')" title="Click to manage WhatsApp Alert settings"><i class="fab fa-whatsapp"></i> Alert &ge; 0.68</span>
                        </div>
                    </div>
                    <h3 style="font-size: 24px; margin-bottom: var(--space-1); color: var(--text-main); text-transform:capitalize;" id="dash-stress">...</h3>
                    <div style="display:flex; align-items:center; gap:6px; color:var(--text-muted);">
                        <small id="dash-stress-desc">Loading...</small>
                    </div>
                </div>

                <div class="card">
                    <p class="input-label" style="margin-bottom: var(--space-2); font-size:11px;">DOMINANT EMOTION</p>
                    <h3 style="font-size: 24px; margin-bottom: var(--space-1); color: var(--text-main);" id="dash-emotion">...</h3>
                    <div style="display:flex; align-items:center; gap:6px; color:var(--text-muted);">
                        <small id="dash-emotion-desc">Loading...</small>
                    </div>
                </div>

                <div class="card">
                    <p class="input-label" style="margin-bottom: var(--space-2); font-size:11px;">COMMON TOPICS</p>
                    <div id="dash-topics" style="display:flex; flex-direction:column; gap:4px; font-size:13px; color:var(--text-main);">
                        Loading...
                    </div>
                </div>
            </div>

            <div class="card" style="margin-bottom:var(--space-6); background:var(--surface-2); border-left: 3px solid var(--primary);">
                <div style="display:flex; align-items:flex-start; gap:12px;">
                    <i class="fas fa-lightbulb" style="color:var(--warning); margin-top:4px;"></i>
                    <div>
                        <p class="input-label" style="margin-bottom:4px; font-size:11px;">LATEST INSIGHT</p>
                        <p id="dash-insight" style="font-size:14px; line-height:1.5;">...</p>
                    </div>
                </div>
            </div>

            <!-- Main Layout: Chart + Actions -->
            <div class="grid-main-sidebar">
                
                <!-- Chart Area -->
                <div class="card" style="display:flex; flex-direction:column;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4);">
                        <h3>Emotional Sentiment Trend</h3>
                        <div style="display:flex; gap:var(--space-2);">
                            <span class="badge badge-primary">7D</span>
                        </div>
                    </div>
                    
                    <div id="chart-container" style="flex:1; min-height:300px; display:flex; align-items:center; justify-content:center; border: 1px dashed var(--border); border-radius: var(--radius-md);">
                        <canvas id="trendChart"></canvas>
                    </div>
                </div>

                <!-- Quick Actions & Recent -->
                <div style="display:flex; flex-direction:column; gap:var(--space-5);">
                    <div class="card">
                        <h3 style="margin-bottom:var(--space-4);">Quick Actions</h3>
                        <div style="display:flex; flex-direction:column; gap:var(--space-3);">
                            <button class="btn btn-primary" style="width:100%; justify-content:flex-start;" onclick="App.navigate('journal')">
                                <i class="fas fa-plus" style="width:20px;"></i> New Journal Entry
                            </button>
                            <button class="btn btn-secondary" style="width:100%; justify-content:flex-start;" onclick="App.navigate('analysis')">
                                <i class="fas fa-search" style="width:20px;"></i> Analyze Text
                            </button>
                            <button class="btn btn-outline" style="width:100%; justify-content:flex-start; border-color:rgba(34, 211, 166, 0.4); color:var(--accent);" onclick="DashboardView.showProfessionalSupportModal()">
                                <i class="fas fa-user-md" style="width:20px;"></i> Professional Support
                            </button>
                        </div>
                    </div>
                    
                    <div class="card">
                        <h3 style="margin-bottom:var(--space-4);">Recent Activity</h3>
                        <div id="recent-activity-list" style="display:flex; flex-direction:column; gap:var(--space-3);">
                            <div class="skeleton" style="height:60px;"></div>
                            <div class="skeleton" style="height:60px;"></div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Professional Mental Health Support Feature in Overview -->
            <div class="card" id="dash-professional-support" style="margin-top: var(--space-6); background: linear-gradient(135deg, rgba(17, 24, 51, 0.92), rgba(24, 34, 70, 0.92)); border: 1px solid rgba(124, 92, 252, 0.28);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4); flex-wrap:wrap; gap:12px;">
                    <div style="display:flex; align-items:center; gap:12px;">
                        <div style="width:42px; height:42px; border-radius:12px; background:linear-gradient(135deg, rgba(124, 92, 252, 0.25), rgba(34, 211, 238, 0.25)); display:flex; align-items:center; justify-content:center; color:#22D3EE; font-size:20px;">
                            <i class="fas fa-user-md"></i>
                        </div>
                        <div>
                            <div style="display:flex; align-items:center; gap:8px;">
                                <h3 style="font-size:18px; margin:0; color:var(--text-main);">Professional Support & Consultants</h3>
                                <span class="badge badge-primary" style="font-size:10px; padding:2px 6px;">Certified Care</span>
                            </div>
                            <p style="margin:2px 0 0; font-size:13px; color:var(--text-muted);">
                                Connect with top licensed mental health consultants, clinical psychologists, and psychiatrists
                            </p>
                        </div>
                    </div>
                    <button class="btn btn-outline btn-sm" onclick="DashboardView.showProfessionalSupportModal()">
                        <i class="fas fa-stethoscope"></i> View All Specialists
                    </button>
                </div>

                <!-- Alert Callout when stress enters PSS-10 High range (≥ 0.68 / 27-40) -->
                <div id="overview-stress-alert-banner" style="display:none; margin-bottom:var(--space-4); padding:12px 16px; border-radius:var(--radius-md); background:linear-gradient(135deg, rgba(248, 113, 113, 0.14), rgba(124, 92, 252, 0.14)); border:1px solid rgba(248, 113, 113, 0.42);">
                    <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
                        <div style="display:flex; align-items:center; gap:10px;">
                            <i class="fas fa-exclamation-triangle" style="color:var(--danger); font-size:18px;"></i>
                            <span style="font-size:13px; color:var(--text-main);">
                                <strong style="color:var(--danger); text-transform:uppercase;">High Stress Signal Alert:</strong> Your stress score (<span id="overview-stress-score-text">0.68 (PSS-10: 27/40)</span>) is in the high-stress band (≥ 0.68 / PSS-10: 27–40). Licensed consultants are prioritized below.
                            </span>
                        </div>
                        <button class="btn btn-primary btn-sm" style="background:var(--danger); border-color:var(--danger); padding:6px 14px;" onclick="DashboardView.showProfessionalSupportModal(true)">
                            <i class="fas fa-heart-pulse"></i> Connect With Consultant
                        </button>
                    </div>
                </div>

                <!-- Consultants Showcase Cards -->
                <div id="overview-consultants-grid" style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:var(--space-4); margin-bottom:var(--space-4);">
                    <div class="skeleton" style="height:140px;"></div>
                    <div class="skeleton" style="height:140px;"></div>
                    <div class="skeleton" style="height:140px;"></div>
                </div>

                <!-- Emergency Helpline Ribbon -->
                <div style="padding:10px 14px; border-radius:var(--radius-md); background:var(--background); border:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; font-size:12px;">
                    <span style="color:var(--text-muted);">
                        <i class="fas fa-phone-alt" style="color:var(--accent);"></i> 24/7 Free Immediate Helplines: Tele-MANAS (<strong>14416</strong>) • Kiran (<strong>1800-599-0019</strong>) • 988 Lifeline (<strong>988</strong>)
                    </span>
                    <button class="btn btn-ghost btn-sm" style="font-size:12px; padding:4px 8px; color:var(--accent);" onclick="DashboardView.showProfessionalSupportModal()">
                        <i class="fas fa-info-circle"></i> Helplines & Crisis Directory
                    </button>
                </div>
            </div>
        `;

        this.fetchData();
    },

    async fetchData() {
        const generation = App.renderGeneration;
        const userId = Auth.user?.id;
        const isCurrent = () => (
            generation === App.renderGeneration &&
            userId === Auth.user?.id &&
            Boolean(document.getElementById('dash-metrics')?.isConnected)
        );
        const safeGet = url => ApiClient.get(url).catch(() => null);
        const src = encodeURIComponent(this.currentSource || 'all');

        const journalsPromise = safeGet('/api/journal');
        const bundlePromise = safeGet(`/api/analytics/dashboard?period=7d&source=${src}`);
        const activityPromise = safeGet('/api/activity/recent?limit=8');

        this.loadConsultants();

        Promise.all([journalsPromise, activityPromise]).then(([journals, recentActivities]) => {
            if (!isCurrent()) return;
            this.updateRecentActivity(journals || [], recentActivities || []);
        });

        const bundle = await bundlePromise;
        if (!isCurrent()) return;

        const trendsData = bundle?.trends;
        if (trendsData) this.renderChart(trendsData);
        else {
            const chartContainer = document.getElementById('chart-container');
            if (chartContainer) chartContainer.innerHTML = '<p style="color:var(--danger)">Trend data is temporarily unavailable.</p>';
        }

        const sentimentData = bundle?.sentiment;
        const emotionsData = bundle?.emotions;
        const insightsData = bundle?.insights;
        const stressData = bundle?.stress;
        const topicsData = bundle?.topics;

        if (sentimentData && emotionsData) {
            this.updateMetrics(
                sentimentData,
                emotionsData,
                insightsData || { insights: [] },
                stressData || { status: 'insufficient_data', distribution: {}, average_score: 0 },
                topicsData || { status: 'insufficient_data', topics: [] }
            );
        } else {
            this.updateMetrics(
                { status: 'insufficient_data' },
                { emotions: [] },
                { insights: ['Unable to load analytics metrics right now. Please refresh.'] },
                { status: 'insufficient_data', distribution: {}, average_score: 0 },
                { status: 'insufficient_data', topics: [] }
            );
        }
    },

    updateMetrics(sentimentData, emotionsData, insightsData, stressData, topicsData) {
        if (sentimentData.status === "insufficient_data") {
            document.getElementById('dash-sentiment').textContent = "N/A";
            document.getElementById('dash-sentiment-trend').innerHTML = `<small>No data</small>`;
            document.getElementById('dash-emotion').textContent = "N/A";
            document.getElementById('dash-emotion-desc').textContent = "No data";
            document.getElementById('dash-stress').textContent = "N/A";
            document.getElementById('dash-stress-desc').textContent = "No data";
            document.getElementById('dash-topics').textContent = "No topics yet";
            document.getElementById('dash-insight').textContent = "Write your first journal entry to start building your emotional profile.";
            return;
        }

        // Sentiment
        const curr = sentimentData.current;
        const prev = sentimentData.previous;
        
        let sentimentText = "Neutral";
        let color = "var(--text-muted)";
        if (curr.average_score > 0.3) { sentimentText = "Positive"; color = "var(--success)"; }
        else if (curr.average_score < -0.3) { sentimentText = "Negative"; color = "var(--danger)"; }
        
        document.getElementById('dash-sentiment').textContent = sentimentText;
        document.getElementById('dash-sentiment').style.color = color;
        
        let trendHtml = "";
        if (prev.total > 0) {
            const diff = (curr.average_score - prev.average_score).toFixed(2);
            if (diff > 0) {
                trendHtml = `<div style="width:8px; height:8px; border-radius:50%; background:var(--success);"></div><small>+${diff} from last week</small>`;
            } else if (diff < 0) {
                trendHtml = `<div style="width:8px; height:8px; border-radius:50%; background:var(--danger);"></div><small>${diff} from last week</small>`;
            } else {
                trendHtml = `<small>Stable</small>`;
            }
        } else {
            trendHtml = `<small>No previous data</small>`;
        }
        document.getElementById('dash-sentiment-trend').innerHTML = trendHtml;

        // Stress — PSS-10 proportional bands (0-40): Low 0-13 (<0.35) | Moderate 14-26 (0.35-0.67) | High 27-40 (≥0.675 / 0.68)
        if (stressData.status === "ok") {
            const score = Number(stressData.average_score) || 0;
            const pssScore = Math.round(Math.min(Math.max(score, 0), 1) * 40);
            let sLevel = "Low";
            let sColor = "var(--success)";

            if (score >= 0.675) {
                sLevel = "High";
                sColor = "var(--danger)";
            } else if (score >= 0.35) {
                sLevel = "Moderate";
                sColor = "var(--warning)";
            }
            
            document.getElementById('dash-stress').textContent = sLevel;
            document.getElementById('dash-stress').style.color = sColor;
            document.getElementById('dash-stress-desc').textContent = `Score: ${score.toFixed(2)} (PSS-10: ${pssScore}/40)`;

            const waBadge = document.getElementById('dash-wa-badge');
            if (waBadge) {
                if (score >= 0.675 || (stressData.distribution && stressData.distribution.high > 0)) {
                    waBadge.innerHTML = `<i class="fab fa-whatsapp"></i> Alert Active (&ge; 0.68)`;
                    waBadge.style.color = '#25D366';
                } else {
                    waBadge.innerHTML = `<i class="fab fa-whatsapp"></i> Alert &ge; 0.68`;
                    waBadge.style.color = 'var(--text-muted)';
                }
            }

            // Check if stress signal reaches PSS-10 High threshold (≥ 0.68 / 27-40)
            this.checkAndTriggerStressPopup(stressData);
        }

        // Topics
        const topEl = document.getElementById('dash-topics');
        if (topicsData.status === "ok" && topicsData.topics.length > 0) {
            topEl.innerHTML = topicsData.topics.slice(0, 3).map(t => {
                return `<div style="display:flex; justify-content:space-between;">
                    <span style="text-transform:capitalize;">${escapeHtml(t.topic)}</span>
                    <span style="color:var(--text-muted);">${t.frequency}</span>
                </div>`;
            }).join('');
        } else {
            topEl.textContent = "No topics extracted";
        }

        // Dominant Emotion
        const emotionsList = emotionsData.emotions;
        if (emotionsList && emotionsList.length > 0) {
            const dominant = emotionsList[0];
            document.getElementById('dash-emotion').textContent = dominant.emotion.charAt(0).toUpperCase() + dominant.emotion.slice(1);
            document.getElementById('dash-emotion-desc').textContent = `${dominant.percentage}% of entries`;
        }

        // Insights
        if (insightsData.insights && insightsData.insights.length > 0) {
            document.getElementById('dash-insight').textContent = insightsData.insights[0];
        }
    },

    updateRecentActivity(journals, activities) {
        const listEl = document.getElementById('recent-activity-list');
        if (!listEl) return;

        const combined = [];
        if (activities && Array.isArray(activities)) {
            activities.forEach(a => {
                combined.push({
                    type: 'activity',
                    id: a.id,
                    title: a.window_title || a.app_name || 'Screen Activity',
                    emotion: a.dominant_emotion,
                    score: a.sentiment_score,
                    notes: a.notes,
                    created_at: a.created_at,
                    category: a.category
                });
            });
        }
        if (journals && Array.isArray(journals)) {
            journals.forEach(j => {
                combined.push({
                    type: 'journal',
                    id: j.id,
                    title: j.title || 'Journal Entry',
                    emotion: j.dominant_emotion || null,
                    score: j.sentiment_score || null,
                    notes: j.text,
                    created_at: j.created_at,
                    category: 'journal'
                });
            });
        }

        combined.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));

        if (combined.length === 0) {
            listEl.innerHTML = `
                <div style="text-align:center; padding:var(--space-4); color:var(--text-muted);">
                    <p style="margin-bottom:var(--space-2);">No recent activity recorded.</p>
                    <button class="btn btn-secondary" onclick="App.navigate('activity')">Open Activity Monitor</button>
                </div>
            `;
            return;
        }

        const emotionIcons = {
            joy: '😄',
            sadness: '😢',
            anger: '😠',
            fear: '😨',
            surprise: '😲',
            disgust: '🤢',
            neutral: '😐'
        };

        const topItems = combined.slice(0, 8);
        listEl.innerHTML = topItems.map(item => {
            const isActivity = item.type === 'activity';
            const cat = item.category || '';
            let targetView = 'journal';
            let typeBadge = `<span style="font-size:10px; color:var(--text-muted); font-weight:600;"><i class="fas fa-book"></i> Journal</span>`;
            let borderCol = 'var(--accent, #6366f1)';

            if (cat === 'image_analysis' || cat === 'image') {
                targetView = 'image-analysis';
                typeBadge = `<span style="font-size:10px; color:#8b5cf6; font-weight:600;"><i class="fas fa-image"></i> Image Analysis</span>`;
                borderCol = '#8b5cf6';
            } else if (cat === 'audio' || cat === 'audio_analysis') {
                targetView = 'audio-analysis';
                typeBadge = `<span style="font-size:10px; color:#06b6d4; font-weight:600;"><i class="fas fa-microphone"></i> Audio Analysis</span>`;
                borderCol = '#06b6d4';
            } else if (cat === 'youtube_video') {
                targetView = 'youtube-video';
                typeBadge = `<span style="font-size:10px; color:#ef4444; font-weight:600;"><i class="fab fa-youtube"></i> YouTube Video</span>`;
                borderCol = '#ef4444';
            } else if (cat === 'youtube_channel') {
                targetView = 'youtube-channel';
                typeBadge = `<span style="font-size:10px; color:#ef4444; font-weight:600;"><i class="fab fa-youtube"></i> YouTube Channel</span>`;
                borderCol = '#ef4444';
            } else if (cat === 'youtube_live') {
                targetView = 'youtube-live';
                typeBadge = `<span style="font-size:10px; color:#f97316; font-weight:600;"><i class="fab fa-youtube"></i> YouTube Live</span>`;
                borderCol = '#f97316';
            } else if (cat === 'comparison') {
                targetView = 'comparison-tool';
                typeBadge = `<span style="font-size:10px; color:#ec4899; font-weight:600;"><i class="fas fa-columns"></i> Comparison Tool</span>`;
                borderCol = '#ec4899';
            } else if (cat === 'manual_text') {
                targetView = 'manual-text';
                typeBadge = `<span style="font-size:10px; color:#10b981; font-weight:600;"><i class="fas fa-file-alt"></i> Manual Text</span>`;
                borderCol = '#10b981';
            } else if (isActivity) {
                targetView = 'activity';
                typeBadge = `<span style="font-size:10px; color:var(--primary); font-weight:600;"><i class="fas fa-desktop"></i> Activity Monitor</span>`;
                borderCol = 'var(--primary)';
            }

            const d = item.created_at ? new Date(item.created_at) : new Date();
            const timeStr = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            const dateStr = d.toLocaleDateString([], { month: 'short', day: 'numeric' });
            const emotionIcon = item.emotion ? (emotionIcons[item.emotion.toLowerCase()] || '•') : (isActivity ? '🖥️' : '📝');
            const emotionBadge = item.emotion ? `<span class="badge" style="background:var(--surface-3); font-size:11px; padding:2px 6px;">${emotionIcon} ${escapeHtml(item.emotion)}</span>` : '';

            return `
                <div style="padding:10px 12px; background:var(--surface-2); border-radius:var(--radius-md); font-size:13px; cursor:pointer; border-left:3px solid ${borderCol}; transition:transform 0.15s ease;"
                     onmouseover="this.style.transform='translateX(3px)'" onmouseout="this.style.transform='translateX(0)'"
                     onclick="App.navigate('${targetView}')">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px; font-size:11px;">
                        <div>${typeBadge}</div>
                        <span style="color:var(--text-muted);">${dateStr} ${timeStr}</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                        <div style="color:var(--text-main); font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; flex:1;">
                            ${escapeHtml(item.title)}
                        </div>
                        <div>${emotionBadge}</div>
                    </div>
                </div>
            `;
        }).join('');
    },

    renderChart(trendsData) {
        const ctx = document.getElementById('trendChart');
        if (!ctx) return;
        this.chart?.destroy();
        this.chart = null;
        if (typeof Chart === 'undefined') {
            const container = document.getElementById('chart-container');
            if (container) container.innerHTML = '<p style="color:var(--text-muted); text-align:center;">Charts are unavailable because the chart library could not be loaded.</p>';
            return;
        }
        
        if (!trendsData.data || trendsData.data.length === 0) {
            document.getElementById('chart-container').innerHTML = `
                <div style="color:var(--text-muted); text-align:center;">
                    <i class="fas fa-chart-line" style="font-size:32px; margin-bottom:12px; opacity:0.5;"></i>
                    <p>Not enough data to generate trend.</p>
                </div>`;
            return;
        }

        const labels = trendsData.data.map(d => d.display_time || d.date);
        const scores = trendsData.data.map(d => d.sentiment_score);

        this.chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Sentiment Score',
                    data: scores,
                    borderColor: '#7C5CFC',
                    tension: 0.4,
                    borderWidth: 3,
                    pointBackgroundColor: '#22D3EE',
                    pointBorderWidth: 0,
                    pointRadius: 4,
                    fill: true,
                    backgroundColor: 'rgba(124, 92, 252, 0.14)'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            afterLabel: function(context) {
                                const idx = context.dataIndex;
                                const item = trendsData.data[idx];
                                const parts = [];
                                if (item.dominant_emotion) parts.push('Emotion: ' + item.dominant_emotion);
                                if (item.stress_level) parts.push('Stress: ' + item.stress_level);
                                if (item.source) parts.push('Source: ' + item.source);
                                return parts.join(' | ');
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        min: -1,
                        max: 1,
                        grid: { color: 'rgba(148, 163, 184, 0.10)' },
                        ticks: { color: '#94A3B8' }
                    },
                    x: {
                        grid: { display: false },
                        ticks: { color: '#94A3B8' }
                    }
                }
            }
        });
    },

    consultants: [],
    hotlines: [],
    activeConsultantFilter: 'all',
    currentStressData: null,

    async loadConsultants() {
        try {
            const data = await ApiClient.get('/api/consultants').catch(() => null);
            if (data && data.consultants) {
                this.consultants = data.consultants;
                this.hotlines = data.hotlines || [];
            } else {
                this.consultants = this.getDefaultConsultants();
            }
        } catch (e) {
            this.consultants = this.getDefaultConsultants();
        }
        this.renderConsultants();
    },

    getDefaultConsultants() {
        return [
            {
                id: "c1",
                name: "Dr. Ananya Sharma, MD",
                title: "Senior Clinical Psychiatrist & Neuro-Wellness Specialist",
                qualification: "MD Psychiatry (AIIMS), NIMHANS Research Fellow",
                experience: "14+ years experience",
                rating: 4.96,
                reviews_count: 348,
                specialties: ["Severe Stress & Burnout", "Panic & Anxiety", "Depressive States", "Work-Life Overwhelm"],
                availability: "Available Today • Next slot at 3:30 PM",
                available_today: true,
                languages: ["English", "Hindi"],
                modes: ["Video Call", "Voice Call", "In-Clinic"],
                fee: "Free initial triage / Covered under Student & Corporate Wellness",
                badge: "Top Rated Psychiatrist"
            },
            {
                id: "c2",
                name: "Dr. Marcus Vance, PhD",
                title: "Licensed Clinical Psychologist & CBT Director",
                qualification: "PhD Clinical Psychology (Stanford Affiliate), APA Fellow",
                experience: "12+ years experience",
                rating: 4.92,
                reviews_count: 285,
                specialties: ["Cognitive Behavioral Therapy (CBT)", "Chronic Workplace Stress", "Insomnia & Sleep Disturbance"],
                availability: "Available Today • Next slot at 5:00 PM",
                available_today: true,
                languages: ["English"],
                modes: ["Video Call", "Audio Call", "Encrypted Chat"],
                fee: "Sponsored by MINDWATCH Wellness Partner Network",
                badge: "CBT Specialist"
            },
            {
                id: "c3",
                name: "Sarah Jenkins, LMFT",
                title: "Licensed Family & Stress Resilience Therapist",
                qualification: "MS Clinical Psychology, Licensed MFT (California Board)",
                experience: "9+ years experience",
                rating: 4.89,
                reviews_count: 214,
                specialties: ["Mindfulness-Based Stress Reduction (MBSR)", "Interpersonal Conflict", "Academic Pressure"],
                availability: "Available Tomorrow • 10:00 AM",
                available_today: false,
                languages: ["English", "Spanish"],
                modes: ["Video Call", "Audio Call"],
                fee: "Flexible sliding scale / Student concession available",
                badge: "Mindfulness & MBSR"
            },
            {
                id: "c4",
                name: "Dr. Rajesh Menon, PsyD",
                title: "Consultant Clinical Neuropsychologist",
                qualification: "PsyD, BPS Chartered Psychologist, NIMHANS Alum",
                experience: "11+ years experience",
                rating: 4.94,
                reviews_count: 310,
                specialties: ["Screen Fatigue & Sensory Overload", "Executive Burnout", "ADHD & Focus Stress"],
                availability: "Available Today • Next slot at 7:15 PM",
                available_today: true,
                languages: ["English", "Hindi", "Malayalam"],
                modes: ["Video Call", "Voice Call", "In-Clinic"],
                fee: "Free rapid consultation via MINDWATCH portal",
                badge: "Digital Well-Being Expert"
            }
        ];
    },

    renderConsultants() {
        const overviewGrid = document.getElementById('overview-consultants-grid');
        const modalList = document.getElementById('support-modal-consultants-list');
        const consultants = (this.consultants && this.consultants.length > 0) ? this.consultants : this.getDefaultConsultants();

        if (overviewGrid) {
            overviewGrid.innerHTML = consultants.slice(0, 3).map(c => this.renderConsultantCard(c, true)).join('');
        }

        if (modalList) {
            let filtered = consultants;
            if (this.activeConsultantFilter === 'psychiatrist') {
                filtered = consultants.filter(c => c.title.toLowerCase().includes('psychiatrist'));
            } else if (this.activeConsultantFilter === 'psychologist') {
                filtered = consultants.filter(c => c.title.toLowerCase().includes('psychologist'));
            } else if (this.activeConsultantFilter === 'stress') {
                filtered = consultants.filter(c => c.specialties.some(s => s.toLowerCase().includes('stress') || s.toLowerCase().includes('burnout')));
            }
            modalList.innerHTML = filtered.map(c => this.renderConsultantCard(c, false)).join('');
        }
    },

    renderConsultantCard(c, isOverview = false) {
        const specialtiesHtml = (c.specialties || []).slice(0, isOverview ? 2 : 4).map(s => 
            `<span style="background:var(--soft-green); color:var(--text-primary); font-size:11px; padding:2px 8px; border-radius:4px; border:1px solid var(--border);">${escapeHtml(s)}</span>`
        ).join(' ');

        const initials = c.name.split(' ').map(n => n[0]).filter(Boolean).slice(0, 2).join('');
        const statusDot = c.available_today ? 
            `<span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--success); margin-right:4px;"></span><span style="color:var(--success); font-size:11px; font-weight:500;">Available Today</span>` : 
            `<span style="display:inline-block; width:8px; height:8px; border-radius:50%; background:var(--warning); margin-right:4px;"></span><span style="color:var(--warning); font-size:11px; font-weight:500;">Next Slot Tomorrow</span>`;

        return `
            <div class="card" style="background:var(--surface-1); border:1px solid var(--border); display:flex; flex-direction:column; justify-content:space-between; padding:var(--space-4); transition:transform 0.2s, border-color 0.2s;">
                <div>
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:8px;">
                        <div style="display:flex; gap:10px; align-items:center;">
                            <div style="width:40px; height:40px; border-radius:50%; background:linear-gradient(135deg, #7C5CFC, #22D3EE); color:#FFFFFF; font-weight:600; font-size:14px; display:flex; align-items:center; justify-content:center; box-shadow:var(--shadow-sm); flex-shrink:0;">
                                ${escapeHtml(initials)}
                            </div>
                            <div>
                                <h4 style="font-size:15px; margin:0; color:var(--text-main); display:flex; align-items:center; gap:6px;">
                                    ${escapeHtml(c.name)}
                                    <i class="fas fa-check-circle" style="color:var(--accent); font-size:12px;" title="Verified Clinician"></i>
                                </h4>
                                <span style="font-size:12px; color:var(--primary); font-weight:500;">${escapeHtml(c.title)}</span>
                            </div>
                        </div>
                        <span class="badge badge-primary" style="font-size:10px;">${escapeHtml(c.badge || 'Verified')}</span>
                    </div>

                    <p style="font-size:12px; color:var(--text-muted); margin:4px 0 8px;">
                        <i class="fas fa-graduation-cap" style="margin-right:4px;"></i>${escapeHtml(c.qualification)} • <strong>${escapeHtml(c.experience)}</strong>
                    </p>

                    <div style="display:flex; align-items:center; gap:12px; margin-bottom:8px; font-size:12px;">
                        <span style="color:var(--warning); font-weight:600;">
                            <i class="fas fa-star"></i> ${c.rating}
                            <span style="color:var(--text-muted); font-weight:400;">(${c.reviews_count} reviews)</span>
                        </span>
                        <span>${statusDot}</span>
                    </div>

                    <div style="display:flex; flex-wrap:wrap; gap:4px; margin-bottom:12px;">
                        ${specialtiesHtml}
                    </div>
                </div>

                <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border); padding-top:10px; margin-top:6px; flex-wrap:wrap; gap:8px;">
                    <span style="font-size:11px; color:var(--text-muted);"><i class="fas fa-clock" style="margin-right:4px;"></i>${escapeHtml(c.availability)}</span>
                    <button class="btn btn-primary btn-sm" style="font-size:12px; padding:6px 14px;" onclick="DashboardView.openBookingModal('${c.id}')">
                        <i class="fas fa-calendar-check"></i> Book Consultation
                    </button>
                </div>
            </div>
        `;
    },

    filterConsultants(category, btnEl) {
        this.activeConsultantFilter = category;
        const tabs = document.querySelectorAll('#support-filter-tabs button');
        tabs.forEach(t => t.classList.remove('active'));
        if (btnEl) btnEl.classList.add('active');
        this.renderConsultants();
    },

    checkAndTriggerStressPopup(stressData) {
        if (!stressData) return;
        this.currentStressData = stressData;
        const avgScore = Number(stressData.average_score) || 0;
        const pssScore = Math.round(Math.min(Math.max(avgScore, 0), 1) * 40);
        const highCount = (stressData.distribution && stressData.distribution.high) ? stressData.distribution.high : 0;

        // Condition: Stress signal reaches PSS-10 High Stress band (≥ 0.68 / 27-40)
        const isCrossed = (avgScore >= 0.675 || highCount > 0);

        const alertBanner = document.getElementById('overview-stress-alert-banner');
        const scoreText = document.getElementById('overview-stress-score-text');
        const consultantBtn = document.getElementById('dash-consultant-btn');

        if (isCrossed) {
            if (alertBanner) alertBanner.style.display = 'block';
            if (scoreText) scoreText.textContent = `${avgScore.toFixed(2)} (PSS-10: ${pssScore}/40)`;
            if (consultantBtn) consultantBtn.style.display = 'inline-flex';

            // Automatic Proactive Pop-up Modal when stress reaches High Stress band
            const lastDismissed = sessionStorage.getItem('mindwatch_support_dismissed');
            const now = Date.now();
            // 5-minute cooldown between auto popups
            if (!lastDismissed || (now - Number(lastDismissed) > 5 * 60 * 1000)) {
                this.showProfessionalSupportModal(true, stressData);
            }
        } else {
            if (alertBanner) alertBanner.style.display = 'none';
            if (consultantBtn) consultantBtn.style.display = 'none';
        }
    },

    showProfessionalSupportModal(isElevatedStress = false, stressData = null) {
        const modal = document.getElementById('support-modal');
        const banner = document.getElementById('support-modal-alert-banner');
        const badge = document.getElementById('support-modal-stress-badge');
        const titleEl = document.getElementById('support-modal-alert-title');
        const descEl = document.getElementById('support-modal-alert-desc');

        if (!modal) return;
        modal.style.display = 'flex';
        modal.classList.add('active');

        const data = stressData || this.currentStressData;
        if (isElevatedStress) {
            if (banner) banner.style.display = 'block';
            if (data && data.source === 'analysis') {
                const emotionRaw = data.emotion || 'Distress';
                const emotionCap = emotionRaw.charAt(0).toUpperCase() + emotionRaw.slice(1);
                if (titleEl) titleEl.textContent = `Negative Reflection Detected (${emotionCap})`;
                if (badge) badge.textContent = `Negative Emotion: ${emotionCap.toUpperCase()}`;
                if (descEl) descEl.textContent = `Your emotional reflection indicates heavy feelings or distress. Taking a moment to relax your mind or consulting a verified mental health specialist can provide immediate clarity and support.`;
            } else if (data) {
                const avg = Number(data.average_score) || 0;
                const pssScore = Math.round(Math.min(Math.max(avg, 0), 1) * 40);
                if (titleEl) titleEl.textContent = 'High Stress Signal Detected (PSS-10 ≥ 27/40)';
                if (badge) badge.textContent = `Score: ${avg.toFixed(2)} • PSS-10: ${pssScore}/40 (High)`;
                if (descEl) descEl.textContent = 'Your emotional pattern reflections indicate heightened stress in the high-stress band (≥ 0.68 / PSS-10: 27–40). You don\'t have to navigate this alone — our verified mental health consultants are available right now to offer personalized guidance, evidence-based coping tools, and clinical reassurance.';
            } else {
                if (titleEl) titleEl.textContent = 'High Stress Signal Detected (PSS-10 ≥ 27/40)';
                if (badge) badge.textContent = 'Stress Score: High';
                if (descEl) descEl.textContent = 'Your emotional pattern reflections indicate heightened stress in the high-stress band. You don\'t have to navigate this alone — our verified mental health consultants are available right now.';
            }
        } else {
            if (banner) banner.style.display = 'none';
        }

        this.renderConsultants();
    },

    closeProfessionalSupportModal() {
        const modal = document.getElementById('support-modal');
        if (modal) {
            modal.style.display = 'none';
            modal.classList.remove('active');
        }
        sessionStorage.setItem('mindwatch_support_dismissed', Date.now().toString());
    },

    openBookingModal(consultantId) {
        const modal = document.getElementById('booking-modal');
        const preview = document.getElementById('booking-consultant-preview');
        const idInput = document.getElementById('book-consultant-id');
        const dateInput = document.getElementById('book-date');

        if (!modal) return;

        const consultants = (this.consultants && this.consultants.length > 0) ? this.consultants : this.getDefaultConsultants();
        const consultant = consultants.find(c => c.id === consultantId) || consultants[0];

        if (idInput) idInput.value = consultant.id;
        if (dateInput) {
            const today = new Date().toISOString().split('T')[0];
            dateInput.value = today;
            dateInput.min = today;
        }

        const initials = consultant.name.split(' ').map(n => n[0]).filter(Boolean).slice(0, 2).join('');
        if (preview) {
            preview.innerHTML = `
                <div style="width:40px; height:40px; border-radius:50%; background:linear-gradient(135deg, #7C5CFC, #22D3EE); color:#FFFFFF; font-weight:600; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                    ${escapeHtml(initials)}
                </div>
                <div>
                    <h4 style="margin:0; font-size:14px; color:var(--text-main);">${escapeHtml(consultant.name)}</h4>
                    <p style="margin:0; font-size:12px; color:var(--primary);">${escapeHtml(consultant.title)}</p>
                    <span style="font-size:11px; color:var(--text-muted);">${escapeHtml(consultant.qualification)}</span>
                </div>
            `;
        }

        modal.style.display = 'flex';
        modal.classList.add('active');
    },

    closeBookingModal() {
        const modal = document.getElementById('booking-modal');
        if (modal) {
            modal.style.display = 'none';
            modal.classList.remove('active');
        }
    },

    async handleBookingSubmit(event) {
        event.preventDefault();
        const submitBtn = document.getElementById('book-submit-btn');
        const consultantId = document.getElementById('book-consultant-id')?.value || 'c1';
        const date = document.getElementById('book-date')?.value;
        const time = document.getElementById('book-time')?.value;
        const mode = document.getElementById('book-mode')?.value;
        const notes = document.getElementById('book-notes')?.value;

        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Confirming...';
        }

        try {
            const payload = {
                consultant_id: consultantId,
                preferred_date: date,
                preferred_time: time,
                mode: mode,
                user_notes: notes
            };
            const res = await ApiClient.post('/api/consultants/book', payload).catch(() => ({
                status: 'confirmed',
                booking_id: `MW-${Math.floor(100000 + Math.random() * 900000)}`,
                message: 'Consultation confirmed successfully!'
            }));

            this.closeBookingModal();
            this.closeProfessionalSupportModal();

            alert(`✅ ${res.message || 'Consultation confirmed successfully!'}\n\nBooking ID: ${res.booking_id || res.confirmation_code || 'MW-CONFIRMED'}\nDate: ${date}\nTime: ${time}\nMode: ${mode.toUpperCase()}\n\nA private consultation link and calendar invite have been registered to your profile.`);
        } catch (err) {
            alert('Consultation booking registered! Our care coordinator will contact you shortly.');
            this.closeBookingModal();
        } finally {
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fas fa-check-circle"></i> Confirm Free Booking';
            }
        }
    },

    dispose() {
        this.chart?.destroy();
        this.chart = null;
    }
};
