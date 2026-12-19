const ReportsView = {
    title: 'Wellness Reports',

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center;"><i class="fas fa-lock" style="font-size:48px; color:var(--surface-2); margin-bottom:var(--space-4);"></i><h2>Sign in to view Reports</h2><button class="btn btn-primary" style="margin-top:var(--space-5);" onclick="Auth.showModal()">Sign In</button></div>`;
            return;
        }

        container.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:var(--space-6);">
                <div><h2 style="margin-bottom:8px;">Wellness Reports</h2><p style="color:var(--text-muted);">Understand your emotional patterns over time and generate professional summaries.</p></div>
                <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:var(--space-4);">
                    ${this.createReportCard('Weekly Report', '7d', 'Generate a summary of the last 7 days.')}
                    ${this.createReportCard('Monthly Report', '30d', 'Deep dive into the last 30 days of wellness.')}
                    ${this.createReportCard('90-Day Report', '90d', 'Quarterly review of your emotional landscape.')}
                    <div class="card" style="display:flex; flex-direction:column;">
                        <h4 style="margin-bottom:8px;">Custom Report</h4>
                        <p style="color:var(--text-muted); font-size:13px; margin-bottom:16px; flex:1;">Select a date range and source.</p>
                        <div style="display:flex; flex-direction:column; gap:8px; margin-bottom:16px;">
                            <input type="date" id="custom-start-date" class="input-field" style="padding:6px; font-size:13px;">
                            <input type="date" id="custom-end-date" class="input-field" style="padding:6px; font-size:13px;">
                            <select id="custom-source-select" class="input-field" style="padding:6px; font-size:13px;">
                                <option value="all">All Sources</option>
                                <option value="journal">Journal Only</option>
                                <option value="assistant_chat">Assistant Chat</option>
                                <option value="live_chat">Live Chat</option>
                                <option value="manual_text">Manual Text</option>
                                <option value="audio">Audio</option>
                                <option value="comparison">Comparison Tool</option>
                                <option value="youtube_video">YouTube Video</option>
                                <option value="youtube_channel">YouTube Channel</option>
                            </select>
                        </div>
                        <label style="font-size:12px; margin-bottom:16px; display:flex; align-items:center; gap:8px;"><input type="checkbox" id="ai-reflection-custom"> Include AI Reflection</label>
                        <button class="btn btn-outline" style="width:100%;" onclick="ReportsView.generateCustomReport(this)">Generate</button>
                    </div>
                </div>
                <div style="margin-top:var(--space-6);"><h3 style="margin-bottom:var(--space-4); border-bottom:1px solid var(--border); padding-bottom:8px;">Report History</h3><div id="report-history-list" style="display:flex; flex-direction:column; gap:var(--space-3);"><div style="text-align:center; padding:20px; color:var(--text-muted);">Loading history...</div></div></div>
            </div>
        `;
        this.loadReportHistory();
    },

    createReportCard(title, period, description) {
        return `<div class="card" style="display:flex; flex-direction:column;"><h4 style="margin-bottom:8px;">${escapeHtml(title)}</h4><p style="color:var(--text-muted); font-size:13px; margin-bottom:16px; flex:1;">${escapeHtml(description)}</p><label style="font-size:12px; margin-bottom:16px; display:flex; align-items:center; gap:8px;"><input type="checkbox" id="ai-reflection-${period}"> Include AI Reflection</label><button class="btn btn-primary" style="width:100%;" onclick="ReportsView.generateReport('${period}', this)">Generate</button></div>`;
    },

    async generateReport(period, button) {
        const includeAI = document.getElementById(`ai-reflection-${period}`)?.checked || false;
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
        try {
            await ApiClient.post('/api/reports/generate', { period, include_ai_reflection: includeAI });
            await this.loadReportHistory();
            
            // Scroll to the list and show a small success indication
            const list = document.getElementById('report-history-list');
            if (list) {
                list.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
            // Optional: alert('Report generated successfully! You can download it below.');
        } catch (error) {
            console.error("Report generation error:", error);
            alert('Error: ' + (error.message || 'Failed to generate report. Make sure you have enough data.'));
        } finally {
            button.disabled = false;
            button.textContent = 'Generate';
        }
    },

    async generateCustomReport(button) {
        const start = document.getElementById('custom-start-date')?.value;
        const end = document.getElementById('custom-end-date')?.value;
        const includeAI = document.getElementById('ai-reflection-custom')?.checked || false;
        if (!start || !end) { alert('Please select start and end dates.'); return; }
        const startDate = new Date(`${start}T00:00:00`);
        const endDate = new Date(`${end}T23:59:59.999`);
        if (Number.isNaN(startDate.getTime()) || Number.isNaN(endDate.getTime()) || startDate >= endDate) {
            alert('The start date must be before the end date.');
            return;
        }
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
        try {
            const source = document.getElementById('custom-source-select')?.value || 'all';
            await ApiClient.post('/api/reports/generate', { period: 'custom', start_date: startDate.toISOString(), end_date: endDate.toISOString(), include_ai_reflection: includeAI, source: source });
            await this.loadReportHistory();
            
            const list = document.getElementById('report-history-list');
            if (list) {
                list.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        } catch (error) {
            console.error("Custom report generation error:", error);
            alert('Error: ' + (error.message || 'Failed to generate custom report.'));
        } finally {
            button.disabled = false;
            button.textContent = 'Generate';
        }
    },

    async loadReportHistory() {
        const list = document.getElementById('report-history-list');
        if (!list) return;
        const generation = App.renderGeneration;
        const userId = Auth.user?.id;
        try {
            const reports = await ApiClient.get('/api/reports');
            if (generation !== App.renderGeneration || userId !== Auth.user?.id || !list.isConnected) return;
            if (!reports.length) {
                list.innerHTML = '<div style="text-align:center; padding:20px; color:var(--text-muted); background:var(--surface-1); border-radius:8px;">No reports generated yet.</div>';
                return;
            }
            list.innerHTML = reports.map(report => `<div class="card" style="display:flex; justify-content:space-between; align-items:center; padding:16px; gap:12px;"><div><div style="font-weight:600; margin-bottom:4px;">${escapeHtml(this.formatReportName(report.report_type))}</div><div style="font-size:12px; color:var(--text-muted);">Period: ${escapeHtml(new Date(report.start_date).toLocaleDateString())} - ${escapeHtml(new Date(report.end_date).toLocaleDateString())}<br>Generated: ${escapeHtml(new Date(report.generated_at).toLocaleString())}</div></div><div style="display:flex; gap:8px; flex-shrink:0;">${report.has_pdf ? `<button class="btn btn-outline" style="padding:6px 12px; font-size:12px;" onclick="ReportsView.downloadPdf(${report.id})"><i class="fas fa-file-pdf"></i> PDF</button>` : ''}<button class="btn btn-outline" style="padding:6px 12px; font-size:12px;" onclick="ReportsView.downloadJson(${report.id})"><i class="fas fa-code"></i> JSON</button><button class="btn btn-ghost" style="color:var(--danger); padding:6px 12px; font-size:12px;" onclick="ReportsView.deleteReport(${report.id})" aria-label="Delete report"><i class="fas fa-trash"></i></button></div></div>`).join('');
        } catch (error) {
            if (list.isConnected) list.innerHTML = `<div style="text-align:center; padding:20px; color:var(--danger);">${escapeHtml(error.message || 'Failed to load reports history.')}</div>`;
        }
    },

    formatReportName(type) {
        return { '7d': 'Weekly Wellness Report', '30d': 'Monthly Wellness Report', '90d': '90-Day Wellness Report', custom: 'Custom Wellness Report' }[type] || 'Wellness Report';
    },

    downloadPdf(id) { this.secureDownload(id, 'pdf'); },
    downloadJson(id) { this.secureDownload(id, 'json'); },

    async secureDownload(id, format) {
        try {
            const extension = format === 'pdf' ? 'pdf' : 'json';
            await ApiClient.download(`/api/reports/${id}/download?format=${format}`, `MindWatch_Report_${id}.${extension}`);
        } catch (error) {
            alert(error.message || 'Download failed.');
        }
    },

    async deleteReport(id) {
        if (!confirm('Are you sure you want to delete this report?')) return;
        try {
            await ApiClient.delete(`/api/reports/${id}`);
            await this.loadReportHistory();
        } catch (error) {
            alert(error.message || 'Failed to delete report.');
        }
    }
};
