const TrendsView = {
    title: 'Emotional Trends',
    currentPeriod: '7d',
    currentTab: 'sentiment',
    currentSource: 'all',
    charts: [],
    _requestToken: 0,

    setSource(source) {
        this.currentSource = source;
        App.renderView();
    },

    reset() {
        this._requestToken += 1;
    },

    dispose() {
        this._requestToken += 1;
        this.charts.forEach(chart => chart?.destroy?.());
        this.charts = [];
    },

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center;">
                    <i class="fas fa-lock" style="font-size:48px; color:var(--surface-2); margin-bottom:var(--space-4);"></i>
                    <h2>Sign in to view trends</h2>
                    <p style="margin-top:var(--space-2); max-width:400px; color:var(--text-muted);">
                        Access long-term emotional analytics.
                    </p>
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <div style="margin-bottom: var(--space-6); display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <h1 style="font-size: 28px; margin-bottom: 4px;">Emotional Trends</h1>
                    <p>Track your emotional landscape over time.</p>
                </div>
                <div style="display:flex; gap:var(--space-2);">
                    <select class="input-field" style="width: auto; padding: 8px 12px; font-size: 14px;" onchange="TrendsView.setSource(this.value)">
                        <option value="all" ${this.currentSource === 'all' ? 'selected' : ''}>All Sources</option>
                        <option value="journal" ${this.currentSource === 'journal' ? 'selected' : ''}>Journal Only</option>
                        <option value="assistant_chat" ${this.currentSource === 'assistant_chat' ? 'selected' : ''}>Assistant Chat</option>
                        <option value="live_chat" ${this.currentSource === 'live_chat' ? 'selected' : ''}>Live Chat</option>
                        <option value="manual_text" ${this.currentSource === 'manual_text' ? 'selected' : ''}>Manual Text</option>
                        <option value="audio" ${this.currentSource === 'audio' ? 'selected' : ''}>Audio</option>
                        <option value="comparison" ${this.currentSource === 'comparison' ? 'selected' : ''}>Comparison Tool</option>
                        <option value="youtube_video" ${this.currentSource === 'youtube_video' ? 'selected' : ''}>YouTube Video</option>
                        <option value="youtube_channel" ${this.currentSource === 'youtube_channel' ? 'selected' : ''}>YouTube Channel</option>
                    </select>
                    <button class="btn btn-secondary ${this.currentPeriod === '7d' ? 'active' : ''}" onclick="TrendsView.setPeriod('7d')">7 Days</button>
                    <button class="btn btn-secondary ${this.currentPeriod === '30d' ? 'active' : ''}" onclick="TrendsView.setPeriod('30d')">30 Days</button>
                    <button class="btn btn-secondary ${this.currentPeriod === '90d' ? 'active' : ''}" onclick="TrendsView.setPeriod('90d')">90 Days</button>
                </div>
            </div>

            <div style="margin-bottom: var(--space-4); display:flex; gap:var(--space-4); border-bottom: 1px solid var(--border); padding-bottom: 8px;">
                <span style="cursor:pointer; font-weight:500; ${this.currentTab === 'sentiment' ? 'color:var(--primary); border-bottom:2px solid var(--primary); padding-bottom:6px;' : 'color:var(--text-muted);'}" onclick="TrendsView.setTab('sentiment')">Sentiment & Emotion</span>
                <span style="cursor:pointer; font-weight:500; ${this.currentTab === 'stress' ? 'color:var(--primary); border-bottom:2px solid var(--primary); padding-bottom:6px;' : 'color:var(--text-muted);'}" onclick="TrendsView.setTab('stress')">Stress Signals</span>
                <span style="cursor:pointer; font-weight:500; ${this.currentTab === 'topics' ? 'color:var(--primary); border-bottom:2px solid var(--primary); padding-bottom:6px;' : 'color:var(--text-muted);'}" onclick="TrendsView.setTab('topics')">Topics</span>
            </div>

            <div id="trends-content" style="display:flex; flex-direction:column; gap:var(--space-6);">
                Loading...
            </div>
        `;

        this.fetchAndRenderCharts();
    },

    setPeriod(period) {
        this.currentPeriod = period;
        App.renderView();
    },

    setTab(tab) {
        this.currentTab = tab;
        App.renderView();
    },

    async fetchAndRenderCharts() {
        const token = ++this._requestToken;
        this.charts.forEach(chart => chart?.destroy?.());
        this.charts = [];
        let bundle = null;
        try {
            bundle = await ApiClient.get(`/api/analytics/dashboard?period=${encodeURIComponent(this.currentPeriod)}&source=${encodeURIComponent(this.currentSource)}`);
        } catch (_) {
            bundle = null;
        }
        const content = document.getElementById('trends-content');
        if (token !== this._requestToken || !content?.isConnected) return;
        const trendsData = bundle?.trends;
        const emotionsData = bundle?.emotions || { emotions: [] };
        const topicsData = bundle?.topics || { status: 'insufficient_data', topics: [] };
        const stressData = bundle?.stress || { status: 'insufficient_data', common_signals: [], distribution: {} };
        if (!trendsData) {
            content.innerHTML = '<p style="color:var(--danger)">Trend data is temporarily unavailable.</p>';
            return;
        }
        if (this.currentTab === 'sentiment') this.renderSentimentTab(content, trendsData, emotionsData);
        else if (this.currentTab === 'stress') this.renderStressTab(content, trendsData, stressData);
        else this.renderTopicsTab(content, topicsData);
    },

    createChart(context, config) {
        if (typeof Chart === 'undefined') return null;
        const chart = new Chart(context, config);
        this.charts.push(chart);
        return chart;
    },

    renderSentimentTab(content, trendsData, emotionsData) {
        content.innerHTML = `
            <div class="card">
                <h3 style="margin-bottom:var(--space-4);">Sentiment Fluctuation</h3>
                <div id="sentiment-chart-container" style="height:300px; display:flex; align-items:center; justify-content:center; border: 1px dashed var(--border); border-radius: var(--radius-md);">
                    <canvas id="sentimentChart"></canvas>
                </div>
            </div>
            <div class="grid-main-sidebar" style="grid-template-columns: 1fr 1fr;">
                <div class="card">
                    <h3 style="margin-bottom:var(--space-4);">Emotion Distribution</h3>
                    <div id="emotion-chart-container" style="height:250px; display:flex; align-items:center; justify-content:center; border: 1px dashed var(--border); border-radius: var(--radius-md);">
                        <canvas id="emotionChart"></canvas>
                    </div>
                </div>
                <div class="card">
                    <h3 style="margin-bottom:var(--space-4);">Activity Frequency</h3>
                    <div id="activity-chart-container" style="height:250px; display:flex; align-items:center; justify-content:center; border: 1px dashed var(--border); border-radius: var(--radius-md);">
                        <canvas id="activityChart"></canvas>
                    </div>
                </div>
            </div>
        `;

        if (!trendsData.data || trendsData.data.length === 0) {
            const noDataHtml = `<div style="color:var(--text-muted); text-align:center;">No data available for this period.</div>`;
            document.getElementById('sentiment-chart-container').innerHTML = noDataHtml;
            document.getElementById('emotion-chart-container').innerHTML = noDataHtml;
            document.getElementById('activity-chart-container').innerHTML = noDataHtml;
            return;
        }

        const sCtx = document.getElementById('sentimentChart');
        if(sCtx) {
            this.createChart(sCtx, {
                type: 'line',
                data: {
                    labels: trendsData.data.map(d => d.date),
                    datasets: [{
                        label: 'Sentiment Score',
                        data: trendsData.data.map(d => d.sentiment_score),
                        borderColor: '#22D3EE',
                        tension: 0.4,
                        fill: true,
                        backgroundColor: 'rgba(34, 211, 238, 0.14)'
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
            });
        }

        const eCtx = document.getElementById('emotionChart');
        if(eCtx && emotionsData.emotions) {
            const labels = emotionsData.emotions.map(e => e.emotion);
            const data = emotionsData.emotions.map(e => e.count);
            const colorMap = { 'joy': '#22D3EE', 'sadness': '#60A5FA', 'anger': '#F87171', 'fear': '#C084FC', 'surprise': '#FBBF24', 'disgust': '#7C5CFC', 'neutral': '#94A3B8' };
            this.createChart(eCtx, {
                type: 'doughnut',
                data: { labels: labels, datasets: [{ data: data, backgroundColor: labels.map(l => colorMap[l.toLowerCase()] || '#94a3b8'), borderWidth: 0 }] },
                options: { responsive: true, maintainAspectRatio: false }
            });
        }

        const aCtx = document.getElementById('activityChart');
        if(aCtx) {
            const dateCounts = {};
            trendsData.data.forEach(d => { dateCounts[d.date] = (dateCounts[d.date] || 0) + 1; });
            this.createChart(aCtx, {
                type: 'bar',
                data: { labels: Object.keys(dateCounts), datasets: [{ label: 'Entries', data: Object.values(dateCounts), backgroundColor: '#7C5CFC', borderRadius: 4 }] },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } } }
            });
        }
    },

    renderStressTab(content, trendsData, stressData) {
        content.innerHTML = `
            <div class="card">
                <h3 style="margin-bottom:var(--space-4);">Stress-Related Language Trend</h3>
                <div id="stress-chart-container" style="height:300px; display:flex; align-items:center; justify-content:center; border: 1px dashed var(--border); border-radius: var(--radius-md);">
                    <canvas id="stressChart"></canvas>
                </div>
            </div>
            
            <div class="grid-main-sidebar" style="grid-template-columns: 1fr 1fr;">
                <div class="card">
                    <h3 style="margin-bottom:var(--space-4);">Common Stress Signals</h3>
                    <div id="stress-signals-container">
                        ${stressData.status === 'ok' && stressData.common_signals.length > 0 ? 
                            stressData.common_signals.map(s => `
                                <div style="display:flex; justify-content:space-between; margin-bottom:12px; padding:8px; background:var(--bg-base); border-radius:4px;">
                                    <span style="text-transform:capitalize;">${escapeHtml(String(s.type || '').replace('_', ' '))}</span>
                                    <span style="color:var(--text-muted);">${s.count} occurrences</span>
                                </div>
                            `).join('')
                            : '<p style="color:var(--text-muted);">No common signals detected.</p>'
                        }
                    </div>
                </div>
                <div class="card">
                    <h3 style="margin-bottom:var(--space-4);">Stress Level Distribution</h3>
                    <div style="height:250px; display:flex; align-items:center; justify-content:center;">
                        <canvas id="stressDistChart"></canvas>
                    </div>
                </div>
            </div>
        `;

        if (!trendsData.data || trendsData.data.length === 0) {
            document.getElementById('stress-chart-container').innerHTML = `<div style="color:var(--text-muted); text-align:center;">No data available.</div>`;
            return;
        }

        const sCtx = document.getElementById('stressChart');
        if(sCtx) {
            this.createChart(sCtx, {
                type: 'line',
                data: {
                    labels: trendsData.data.map(d => d.date),
                    datasets: [{
                        label: 'Stress Score',
                        data: trendsData.data.map(d => d.stress_score),
                        borderColor: '#F87171',
                        tension: 0.4,
                        fill: true,
                        backgroundColor: 'rgba(248, 113, 113, 0.14)'
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { min: 0, max: 1 } } }
            });
        }

        const dCtx = document.getElementById('stressDistChart');
        if (dCtx && stressData.status === "ok") {
            this.createChart(dCtx, {
                type: 'pie',
                data: {
                    labels: ['High', 'Moderate', 'Low'],
                    datasets: [{
                        data: [stressData.distribution.high, stressData.distribution.moderate, stressData.distribution.low],
                        backgroundColor: ['#F87171', '#FBBF24', '#34D399'],
                        borderWidth: 0
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false }
            });
        }
    },

    renderTopicsTab(content, topicsData) {
        if (topicsData.status !== 'ok' || !topicsData.topics || topicsData.topics.length === 0) {
            content.innerHTML = `<div class="card"><p style="color:var(--text-muted); text-align:center;">No topics extracted for this period.</p></div>`;
            return;
        }

        content.innerHTML = `
            <div class="card">
                <h3 style="margin-bottom:var(--space-4);">Topic Frequency</h3>
                <div style="height:300px; display:flex; align-items:center; justify-content:center;">
                    <canvas id="topicBarChart"></canvas>
                </div>
            </div>

            <div class="card">
                <h3 style="margin-bottom:var(--space-4);">Topic × Stress Association</h3>
                <div style="display:flex; flex-direction:column; gap:var(--space-3);">
                    ${topicsData.topics.map(t => `
                        <div style="display:flex; justify-content:space-between; align-items:center; padding:12px; background:var(--bg-base); border-radius:var(--radius-md); border-left: 4px solid ${t.average_stress > 0.5 ? 'var(--danger)' : (t.average_stress > 0.3 ? 'var(--warning)' : 'var(--success)')};">
                            <div>
                                <h4 style="text-transform:capitalize; margin-bottom:4px;">${escapeHtml(t.topic)}</h4>
                                <div style="font-size:12px; color:var(--text-muted);">
                                    Associated Emotions: ${t.associated_emotions.map(e => `${escapeHtml(e.emotion)} (${escapeHtml(e.count)})`).join(', ')}
                                </div>
                            </div>
                            <div style="text-align:right;">
                                <div style="font-size:16px; font-weight:600;">Avg Stress: ${t.average_stress}</div>
                                <div style="font-size:12px; color:var(--text-muted);">Frequency: ${t.frequency}</div>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;

        const ctx = document.getElementById('topicBarChart');
        if (ctx) {
            this.createChart(ctx, {
                type: 'bar',
                data: {
                    labels: topicsData.topics.map(t => t.topic.toUpperCase()),
                    datasets: [{
                        label: 'Frequency',
                        data: topicsData.topics.map(t => t.frequency),
                        backgroundColor: '#7C5CFC',
                        borderRadius: 4
                    }]
                },
                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
            });
        }
    }
};
