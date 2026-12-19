const AnalysisView = {
    title: 'Emotional Analysis',

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `<div style="padding:var(--space-5);">Please <a href="#" onclick="Auth.showModal(); return false;" style="color:var(--primary);">Sign In</a> to analyze text securely.</div>`;
            return;
        }
        container.innerHTML = `
            <div style="margin-bottom: var(--space-6);">
                <h1 style="font-size: 28px; margin-bottom: 4px;">Emotional Analysis</h1>
                <p>Understand how your words reflect your emotional state.</p>
            </div>

            <div class="grid-main-sidebar">
                
                <div style="display:flex; flex-direction:column; gap:var(--space-5);">
                    <div class="card">
                        <textarea id="analysis-input" class="input-field" placeholder="How are you feeling today?" style="width:100%; min-height:160px; font-size:16px; margin-bottom:var(--space-4); background:var(--bg-base);"></textarea>
                        
                        <div id="analysis-error" class="hidden" style="color:var(--danger); margin-bottom:var(--space-3); font-size:14px;"></div>
                        
                        <div style="display:flex; justify-content:flex-end;">
                            <button class="btn btn-primary" id="analyze-btn">
                                <i class="fas fa-sparkles"></i> Analyze Emotion
                            </button>
                        </div>
                    </div>

                    <div id="analysis-loading" class="hidden card">
                        <div class="skeleton" style="height:24px; width:40%; margin-bottom:16px;"></div>
                        <div class="skeleton" style="height:120px;"></div>
                    </div>

                    <div id="analysis-result" class="hidden" style="display:flex; flex-direction:column; gap:var(--space-5);">
                        
                        <div class="card" style="border-top:4px solid var(--primary);">
                            <h3 style="margin-bottom:var(--space-4);">Emotional Landscape</h3>
                            <div style="display:flex; justify-content:space-between; align-items:flex-end;">
                                <div>
                                    <p style="color:var(--text-muted); font-size:13px; margin-bottom:4px; text-transform:uppercase; letter-spacing:0.05em;">Dominant Emotion</p>
                                    <h2 id="res-emotion" style="font-size:32px; color:var(--text-main); text-transform:capitalize;">-</h2>
                                    <p id="res-confidence" style="color:var(--primary); font-weight:500; margin-top:4px;">-</p>
                                </div>
                                <div style="text-align:right;">
                                    <p style="color:var(--text-muted); font-size:13px; margin-bottom:4px; text-transform:uppercase; letter-spacing:0.05em;">Overall Sentiment &amp; Stress</p>
                                    <h3 id="res-sentiment" style="font-size:24px; color:var(--text-main);">-</h3>
                                    <p id="res-stress" style="color:var(--text-muted); font-size:13px; margin-top:4px;"></p>
                                </div>
                            </div>
                            <div id="res-alert-banner" class="hidden" style="margin-top:var(--space-4); padding:10px 14px; border-radius:var(--radius-md); font-size:13px; font-weight:500;"></div>
                            <div id="res-chart-container" class="hidden" style="margin-top:var(--space-5); height:240px; position:relative; width:100%;">
                                <canvas id="res-emotion-chart"></canvas>
                            </div>
                        </div>

                        <div class="card">
                            <h3 style="margin-bottom:var(--space-4);">Explanation & Reflection</h3>
                            <p id="res-text" style="font-size:15px; line-height:1.6; color:var(--text-main); margin-bottom:var(--space-4); font-style:italic; padding-left:16px; border-left:3px solid var(--border);"></p>
                            
                            <div style="background:var(--bg-base); padding:16px; border-radius:var(--radius-md);">
                                <h4 style="margin-bottom:8px; color:var(--text-main); font-size:14px;"><i class="fas fa-lightbulb" style="color:var(--warning);"></i> Suggested Reflection</h4>
                                <p id="res-reflection" style="font-size:14px; color:var(--text-muted);">
                                    Consider what events or thoughts might be triggering this emotion. Writing them down can help process these feelings.
                                </p>
                            </div>
                        </div>
                        
                        <div id="res-games" class="card hidden" style="border: 2px solid var(--primary); background: rgba(123, 97, 255, 0.05);">
                            <h3 style="margin-bottom:var(--space-3);"><i class="fas fa-gamepad" style="color:var(--primary);"></i> Relax Your Mind</h3>
                            <p style="color:var(--text-muted); font-size:14px; margin-bottom:var(--space-4);">Your analysis shows some heavy emotions. Taking a brief break to play a relaxing game can help reset your state of mind and lower stress levels.</p>
                            <div style="display:flex; gap:12px; flex-wrap:wrap;">
                                <a href="https://tetris.com/play-tetris" target="_blank" class="btn btn-secondary" style="flex:1; justify-content:center;"><i class="fas fa-cubes"></i> Tetris</a>
                                <a href="https://sudoku.com" target="_blank" class="btn btn-secondary" style="flex:1; justify-content:center;"><i class="fas fa-border-all"></i> Sudoku</a>
                                <a href="https://play2048.co" target="_blank" class="btn btn-secondary" style="flex:1; justify-content:center;"><i class="fas fa-th-large"></i> 2048</a>
                                <a href="#games" onclick="App.navigate('games'); return false;" class="btn btn-primary" style="flex:1; justify-content:center;">See All Games</a>
                            </div>
                        </div>

                        <div id="res-support" class="card hidden" style="border: 1px solid rgba(239, 68, 68, 0.4); background: linear-gradient(135deg, rgba(239, 68, 68, 0.08), rgba(124, 92, 252, 0.08));">
                            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-3); flex-wrap:wrap; gap:8px;">
                                <h3 style="margin:0; font-size:16px; color:var(--text-main); display:flex; align-items:center; gap:8px;">
                                    <i class="fas fa-user-md" style="color:var(--accent);"></i> Professional Mental Health Support
                                </h3>
                                <span class="badge badge-danger">Care Recommendation</span>
                            </div>
                            <p style="color:var(--text-muted); font-size:14px; margin-bottom:var(--space-4); line-height:1.5;">
                                Because your emotional reflection indicates distress or heavy emotional load, certified clinical psychologists and psychiatrists are available right now to offer personalized guidance and care.
                            </p>
                            <div style="display:flex; gap:10px; flex-wrap:wrap;">
                                <button type="button" class="btn btn-primary" style="flex:1; justify-content:center; min-width:180px;" onclick="DashboardView.showProfessionalSupportModal(true, { source: 'analysis', emotion: document.getElementById('res-emotion')?.textContent, reflection: document.getElementById('res-reflection')?.textContent })">
                                    <i class="fas fa-user-md"></i> View Mental Health Specialists
                                </button>
                                <a href="tel:14416" class="btn btn-secondary" style="color:var(--accent); justify-content:center; padding:0 16px;">
                                    <i class="fas fa-phone-alt"></i> 24/7 Helpline (14416)
                                </a>
                                <button type="button" class="btn btn-secondary" style="justify-content:center; padding:0 14px;" onclick="App.navigate('support')">
                                    <i class="fas fa-external-link-alt"></i> Support Center
                                </button>
                            </div>
                        </div>

                    </div>
                </div>

                <div class="card" style="align-self:flex-start;">
                    <h3 style="margin-bottom:var(--space-4);">How it works</h3>
                    <p style="font-size:14px; margin-bottom:12px;">
                        MINDWATCH AI uses advanced Natural Language Processing to detect subtle emotional cues in your text.
                    </p>
                    <ul style="font-size:14px; color:var(--text-muted); display:flex; flex-direction:column; gap:8px; list-style-type:disc; padding-left:20px;">
                        <li>Identifies dominant emotions</li>
                        <li>Measures overall sentiment</li>
                        <li>Detects potential stress signals</li>
                        <li>Provides tailored reflection prompts</li>
                    </ul>
                </div>
            </div>
        `;

        this.bindEvents();
    },

    bindEvents() {
        const btn = document.getElementById('analyze-btn');
        const input = document.getElementById('analysis-input');
        const errorEl = document.getElementById('analysis-error');
        const loadingEl = document.getElementById('analysis-loading');
        const resultEl = document.getElementById('analysis-result');

        if(btn) btn.addEventListener('click', async () => {
            const generation = App.renderGeneration;
            const userId = Auth.user?.id;
            const text = input.value.trim();
            if(!text) {
                errorEl.textContent = "Please enter some text to analyze.";
                errorEl.classList.remove('hidden');
                return;
            }

            errorEl.classList.add('hidden');
            resultEl.classList.add('hidden');
            loadingEl.classList.remove('hidden');
            btn.disabled = true;

            // Destroy previous chart if it exists
            if (window._currentAnalysisChart) {
                window._currentAnalysisChart.destroy();
                window._currentAnalysisChart = null;
            }

            // Check for breakup topics to trigger special video
            const lowerText = text.toLowerCase();
            const breakupKeywords = ['breakup', 'broke up', 'dumped', 'ex-girlfriend', 'ex-boyfriend', 'ex girlfriend', 'ex boyfriend', 'heartbreak', 'broken heart', 'we separated', 'relationship ended'];
            
            if (lowerText.includes('nayana')) {
                window.open('https://youtu.be/Dajcwrykmf8?si=n-nVbKZkisZtc60A', '_blank');
            } else if (breakupKeywords.some(keyword => lowerText.includes(keyword))) {
                window.open('https://youtu.be/N4GFIkcp5Wo?si=LQaClvZ5NadlDgOP', '_blank');
            }

            try {
                const data = await ApiClient.post('/analyze/text', { text });
                if (generation !== App.renderGeneration || userId !== Auth.user?.id || !resultEl.isConnected) return;
                
                document.getElementById('res-emotion').textContent = data.emotion || 'Unknown';
                document.getElementById('res-confidence').textContent = `${((data.confidence || 0) * 100).toFixed(1)}% confidence`;
                
                document.getElementById('res-sentiment').textContent = data.sentiment_label ? data.sentiment_label.charAt(0).toUpperCase() + data.sentiment_label.slice(1) : 'Neutral';

                const resStressEl = document.getElementById('res-stress');
                if (resStressEl && typeof data.stress_score === 'number') {
                    const levelCap = (data.stress_level || 'low').charAt(0).toUpperCase() + (data.stress_level || 'low').slice(1);
                    resStressEl.textContent = `Stress: ${data.stress_score.toFixed(2)} (PSS-10: ${data.pss10_score ?? Math.round(data.stress_score * 40)}/40 • ${levelCap})`;
                    resStressEl.style.color = data.stress_level === 'high' ? 'var(--danger)' : (data.stress_level === 'moderate' ? 'var(--warning)' : 'var(--success)');
                }

                const alertBannerEl = document.getElementById('res-alert-banner');
                if (alertBannerEl) {
                    if (data.alert_triggered && data.alert_status === 'sent') {
                        alertBannerEl.classList.remove('hidden');
                        alertBannerEl.style.background = 'rgba(52, 211, 153, 0.14)';
                        alertBannerEl.style.border = '1px solid rgba(52, 211, 153, 0.40)';
                        alertBannerEl.style.color = '#34D399';
                        alertBannerEl.innerHTML = `<i class="fab fa-telegram"></i> High stress alert (${data.stress_score.toFixed(2)}) automatically sent via ${(data.alert_provider || 'telegram').toUpperCase()}.`;
                    } else if (data.alert_triggered && data.alert_status === 'failed') {
                        alertBannerEl.classList.remove('hidden');
                        alertBannerEl.style.background = 'rgba(248, 113, 113, 0.16)';
                        alertBannerEl.style.border = '1px solid rgba(248, 113, 113, 0.45)';
                        alertBannerEl.style.color = '#F87171';
                        alertBannerEl.innerHTML = `<i class="fas fa-exclamation-circle"></i> Stress threshold reached (${data.stress_score.toFixed(2)}), but automatic alert delivery failed. Check Settings.`;
                    } else {
                        alertBannerEl.classList.add('hidden');
                    }
                }
                
                document.getElementById('res-text').textContent = `"${text}"`;
                
                // Render Chart
                if (data.all_scores) {
                    document.getElementById('res-chart-container').classList.remove('hidden');
                    window._currentAnalysisChart = App.renderEmotionChart('res-emotion-chart', data.all_scores);
                } else {
                    document.getElementById('res-chart-container').classList.add('hidden');
                }
                
                loadingEl.classList.add('hidden');
                resultEl.classList.remove('hidden');

                // Safety Check Simulation based on text
                const reflectionEl = document.getElementById('res-reflection');
                const gamesEl = document.getElementById('res-games');
                const supportEl = document.getElementById('res-support');
                if (gamesEl) gamesEl.classList.add('hidden');
                if (supportEl) supportEl.classList.add('hidden');
                
                const negativeEmotions = ['anger', 'sadness', 'fear', 'disgust', 'grief', 'stress', 'anxiety', 'nervousness', 'remorse', 'disappointment'];
                const emotionLower = (data.emotion || '').toLowerCase();
                const sentimentLower = (data.sentiment_label || data.sentiment || '').toLowerCase();
                const isNegative = negativeEmotions.includes(emotionLower) || sentimentLower === 'negative' || (data.sentiment_score !== undefined && data.sentiment_score < 0);

                if (isNegative) {
                    reflectionEl.textContent = "Your message suggests you may be going through a difficult moment. Taking a break to clear your mind can be incredibly helpful right now.";
                    reflectionEl.parentElement.style.borderLeft = `3px solid var(--warning)`;
                    if (gamesEl) gamesEl.classList.remove('hidden');
                    if (supportEl) supportEl.classList.remove('hidden');

                    // ONLY pop up Professional Support if the result is negative!
                    setTimeout(() => {
                        if (typeof DashboardView !== 'undefined' && typeof DashboardView.showProfessionalSupportModal === 'function') {
                            DashboardView.showProfessionalSupportModal(true, {
                                source: 'analysis',
                                emotion: data.emotion || 'Distress',
                                confidence: data.confidence,
                                average_score: data.confidence ? Math.max(0.35, data.confidence) : 0.45,
                                reflection: reflectionEl.textContent
                            });
                        }
                    }, 400);
                } else {
                    reflectionEl.textContent = "Take a moment to acknowledge this feeling. Building awareness is the first step to emotional intelligence.";
                    reflectionEl.parentElement.style.borderLeft = `none`;
                    // Modal does NOT pop up when the result is positive or neutral
                }

            } catch(e) {
                loadingEl.classList.add('hidden');
                errorEl.textContent = e.message || "Failed to analyze text.";
                errorEl.classList.remove('hidden');
            } finally {
                btn.disabled = false;
            }
        });
    }
};
