const LegacyView = {
    title: 'Social Integrations',

    render(container) {
        container.innerHTML = `
            <div style="margin-bottom: var(--space-6);">
                <h1 style="font-size: 28px; margin-bottom: 4px;">Data Sources</h1>
                <p>Analyze public sentiment from external platforms.</p>
            </div>

            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(300px, 1fr)); gap:var(--space-5);">
                
                <div class="card">
                    <div style="display:flex; align-items:center; gap:12px; margin-bottom:var(--space-4);">
                        <i class="fab fa-youtube" style="font-size:24px; color:#ef4444;"></i>
                        <h3 style="margin:0;">YouTube Video Analysis</h3>
                    </div>
                    <p style="margin-bottom:var(--space-4); font-size:14px;">Analyze the emotional sentiment of YouTube comments.</p>
                    <div class="input-group">
                        <input type="text" id="yt-url" class="input-field" placeholder="Paste YouTube Video URL...">
                    </div>
                    <button class="btn btn-secondary" style="width:100%;" id="yt-btn">Fetch & Analyze</button>
                    <div id="yt-result" class="hidden" style="margin-top:var(--space-4); padding-top:var(--space-4); border-top:1px solid var(--border);"></div>
                </div>

            </div>
        `;

        this.bindEvents();
    },

    bindEvents() {
        const ytBtn = document.getElementById('yt-btn');
        if(ytBtn) ytBtn.addEventListener('click', async () => {
            const url = document.getElementById('yt-url').value;
            const resEl = document.getElementById('yt-result');
            if(!url) return;
            
            resEl.classList.remove('hidden');
            resEl.innerHTML = `<div class="skeleton" style="height:20px; width:60%; margin-bottom:8px;"></div><div class="skeleton" style="height:20px; width:40%;"></div>`;
            
            try {
                const data = await ApiClient.post('/analyze/youtube', { url: url, max_comments: 10 });
                resEl.innerHTML = `
                    <p style="font-size:13px; color:var(--text-main); margin-bottom:4px;">Analyzed ${data.comments.length} comments.</p>
                    <p style="font-size:13px; color:var(--text-muted);">See console for raw data.</p>
                `;
                console.log(data);
            } catch(e) {
                resEl.innerHTML = `<span style="color:var(--danger); font-size:13px;">${e.message}</span>`;
            }
        });
    }
};
