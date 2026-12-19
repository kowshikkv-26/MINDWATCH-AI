const InsightsView = {
    title: 'Insights',
    _requestToken: 0,
    currentSource: 'all',

    setSource(source) {
        this.currentSource = source;
        this.loadInsights();
    },

    reset() { this._requestToken += 1; },
    dispose() { this._requestToken += 1; },
    
    render(container) {
        if (!Auth.user) {
            container.innerHTML = `
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center;">
                    <i class="fas fa-lock" style="font-size:48px; color:var(--surface-2); margin-bottom:var(--space-4);"></i>
                    <h2>Sign in to view Insights</h2>
                    <button class="btn btn-primary" style="margin-top:var(--space-5);" onclick="Auth.showModal()">Sign In</button>
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:var(--space-6);">
                
                <div>
                    <h2 style="margin-bottom:8px;">Emotional Insights</h2>
                    <p style="color:var(--text-muted);">AI-generated insights based on your recent emotional patterns.</p>
                </div>

                <div class="card" style="display:flex; flex-direction:column; gap:var(--space-4);">
                    <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid var(--border); padding-bottom:12px;">
                        <h3 style="margin:0;"><i class="fas fa-lightbulb" style="color:var(--warning); margin-right:8px;"></i> Key Insights</h3>
                        <div style="display:flex; gap:var(--space-2);">
                            <select id="insights-source-select" class="input-field" style="width:auto; padding:4px;" onchange="InsightsView.setSource(this.value)">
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
                            <select id="insights-period-select" class="input-field" style="width:120px; padding:4px;" onchange="InsightsView.loadInsights()">
                                <option value="7d">Last 7 Days</option>
                                <option value="30d">Last 30 Days</option>
                                <option value="90d">Last 90 Days</option>
                            </select>
                        </div>
                    </div>
                    
                    <div id="insights-content" style="display:flex; flex-direction:column; gap:var(--space-3); min-height:100px; justify-content:center;">
                        <div style="text-align:center; color:var(--text-muted);"><i class="fas fa-spinner fa-spin"></i> Loading insights...</div>
                    </div>
                </div>
            </div>
        `;

        this.loadInsights();
    },

    async loadInsights() {
        const contentEl = document.getElementById('insights-content');
        const period = document.getElementById('insights-period-select')?.value;
        const source = document.getElementById('insights-source-select')?.value || 'all';
        if (!contentEl || !period) return;
        const token = ++this._requestToken;
        try {
            const data = await ApiClient.get(`/api/analytics/insights?period=${encodeURIComponent(period)}&source=${source}`);
            if (token !== this._requestToken || !contentEl.isConnected) return;
            const insights = data.insights || [];
            if (insights.length === 0) {
                contentEl.innerHTML = '<div style="text-align:center; color:var(--text-muted);">No insights available for this period. Keep journaling!</div>';
                return;
            }
            contentEl.innerHTML = insights.map(insight => `<div style="background:var(--surface-1); padding:16px; border-radius:8px; border-left:4px solid var(--primary); display:flex; align-items:flex-start; gap:12px;"><i class="fas fa-info-circle" style="color:var(--primary); margin-top:2px;"></i><span style="line-height:1.5;">${escapeHtml(insight)}</span></div>`).join('');
        } catch (error) {
            if (token === this._requestToken && contentEl.isConnected) contentEl.innerHTML = `<div style="text-align:center; color:var(--danger);">${escapeHtml(error.message || 'Failed to load insights.')}</div>`;
        }
    }
};
