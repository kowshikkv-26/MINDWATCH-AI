const JournalView = {
    title: 'Your Journal',
    selectedEntry: null,
    editingEntry: null,
    _requestToken: 0,

    reset() {
        this._requestToken += 1;
        this.selectedEntry = null;
        this.editingEntry = null;
        window._journalData = [];
    },

    dispose() {
        this._requestToken += 1;
    },

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `<div style="padding:var(--space-5);">Please <a href="#" onclick="Auth.showModal(); return false;" style="color:var(--primary);">Sign In</a> to access your journal.</div>`;
            return;
        }

        container.innerHTML = `
            <div style="margin-bottom:var(--space-6);">
                <h1 style="font-size:28px; margin-bottom:4px;">Your Journal</h1>
                <p>Write freely. Your entries help you understand emotional patterns over time.</p>
            </div>
            <div class="grid-main-sidebar">
                <div class="card" style="display:flex; flex-direction:column; min-height:400px;" id="journal-editor-container">${this.renderEditorOrDetail()}</div>
                <div class="card" style="max-height:600px; display:flex; flex-direction:column;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4);">
                        <h3>Past Entries</h3>
                        <button class="btn btn-ghost" style="padding:4px 8px;" onclick="JournalView.clearSelection()" aria-label="New journal entry"><i class="fas fa-plus"></i></button>
                    </div>
                    <div id="journal-list" style="overflow-y:auto; display:flex; flex-direction:column; gap:var(--space-3); padding-right:8px;">
                        <div class="skeleton" style="height:80px;"></div><div class="skeleton" style="height:80px;"></div><div class="skeleton" style="height:80px;"></div>
                    </div>
                </div>
            </div>
        `;

        if (!this.selectedEntry || this.editingEntry) this.bindEditorEvents();
        if (this.editingEntry) {
            const input = document.getElementById('journal-input');
            if (input) input.value = this.editingEntry.text || '';
        }
        this.loadJournals();
    },

    renderEditorOrDetail() {
        if (this.editingEntry) {
            const entry = this.editingEntry;
            return `
                <h3 style="margin-bottom:var(--space-4);">Edit Entry</h3>
                <textarea id="journal-input" class="input-field" style="flex:1; font-size:16px; border:none; background:transparent; padding:0; box-shadow:none; resize:none;" autofocus></textarea>
                <div id="journal-error" class="hidden" style="color:var(--danger); margin-top:var(--space-3); font-size:14px;"></div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:var(--space-4); padding-top:var(--space-4); border-top:1px solid var(--border);">
                    <button class="btn btn-ghost" onclick="JournalView.cancelEdit()">Cancel</button>
                    <button class="btn btn-primary" id="save-journal-btn">Save Changes</button>
                </div>
            `;
        }

        if (this.selectedEntry) {
            const entry = this.selectedEntry;
            let analysisHtml = `<div style="margin-top:24px; padding-top:24px; border-top:1px solid var(--border);"><p style="color:var(--text-muted); font-size:14px; margin-bottom:12px;">No NLP analysis available for this entry.</p><button class="btn btn-secondary" onclick="JournalView.analyzeExisting(${entry.id})"><i class="fas fa-sparkles"></i> Analyze Entry</button></div>`;
            const analysis = entry.analyses?.[0];
            if (analysis) {
                let scoresHtml = '';
                if (analysis.emotion_scores) {
                    try {
                        const scores = JSON.parse(analysis.emotion_scores);
                        scoresHtml = Object.entries(scores).map(([key, score]) => `<div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span style="text-transform:capitalize;">${escapeHtml(key)}</span><span>${(Number(score) * 100).toFixed(1)}%</span></div>`).join('');
                    } catch (_) { /* Ignore malformed legacy analysis data. */ }
                }

                let sentimentColor = 'var(--text-muted)';
                if (analysis.sentiment === 'positive') sentimentColor = 'var(--success)';
                if (analysis.sentiment === 'negative') sentimentColor = 'var(--danger)';

                let stressHtml = '';
                if (analysis.stress_signals) {
                    const stress = analysis.stress_signals;
                    const stressColor = stress.stress_level === 'high' ? 'var(--danger)' : stress.stress_level === 'moderate' ? 'var(--warning)' : 'var(--success)';
                    let signalsHtml = '<li>None detected</li>';
                    try {
                        const signals = JSON.parse(stress.signals_json || '[]');
                        if (signals.length) signalsHtml = signals.map(signal => `<li>${escapeHtml(String(signal.type || '').replace('_', ' '))} (${escapeHtml(signal.score)})</li>`).join('');
                    } catch (_) { /* Use the safe default. */ }
                    stressHtml = `<div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border);"><div style="font-size:10px; color:var(--text-muted); margin-bottom:4px;">STRESS-RELATED LANGUAGE</div><div style="font-size:16px; color:${stressColor}; text-transform:capitalize;">${escapeHtml(stress.stress_level || 'unknown')}</div><ul style="font-size:11px; color:var(--text-muted); margin-top:8px; padding-left:16px;">${signalsHtml}</ul></div>`;
                }

                let topicsHtml = '';
                if (entry.analyses?.[0]?.topics?.length) {
                    topicsHtml = `<div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border);"><div style="font-size:10px; color:var(--text-muted); margin-bottom:4px;">TOPICS & ASPECTS</div><ul style="font-size:12px; margin-top:4px; padding-left:16px;">${analysis.topics.map(topic => `<li style="text-transform:capitalize;">${escapeHtml(topic.topic_name)} (Relevance: ${escapeHtml(topic.score)})</li>`).join('')}</ul></div>`;
                }

                const confidence = Number(analysis.emotion_confidence || 0);
                const score = Number(analysis.sentiment_score || 0);
                analysisHtml = `<div style="margin-top:24px; padding-top:24px; border-top:1px solid var(--border);"><h4 style="margin-bottom:16px; font-size:14px; color:var(--text-muted); text-transform:uppercase; letter-spacing:1px;">NLP Analysis</h4><div style="display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:16px;"><div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border);"><div style="font-size:10px; color:var(--text-muted); margin-bottom:4px;">SENTIMENT</div><div style="font-size:16px; color:${sentimentColor}; text-transform:capitalize;">${escapeHtml(analysis.sentiment || 'Unknown')}</div><div style="font-size:12px; color:var(--text-muted); margin-top:4px;">Score: ${score.toFixed(2)}</div></div><div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border);"><div style="font-size:10px; color:var(--text-muted); margin-bottom:4px;">DOMINANT EMOTION</div><div style="font-size:16px; text-transform:capitalize;">${escapeHtml(analysis.dominant_emotion || 'Unknown')}</div><div style="font-size:12px; color:var(--text-muted); margin-top:4px;">Model confidence: ${(confidence * 100).toFixed(1)}%</div></div>${stressHtml}${topicsHtml}</div>${analysis.emotion_scores ? `<div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border);"><div style="font-size:10px; color:var(--text-muted); margin-bottom:8px;">EMOTION BREAKDOWN</div><div style="height:220px; position:relative; width:100%;"><canvas id="journal-chart-${entry.id}"></canvas></div></div>` : ''}</div>`;
                
                if (analysis.emotion_scores) {
                    setTimeout(() => {
                        try {
                            const scores = JSON.parse(analysis.emotion_scores);
                            if (window._journalChart) window._journalChart.destroy();
                            window._journalChart = App.renderEmotionChart(`journal-chart-${entry.id}`, scores);
                        } catch (e) {}
                    }, 0);
                }
            }

            return `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4);"><h3>Entry from ${escapeHtml(new Date(entry.created_at).toLocaleDateString())}</h3><div style="display:flex; gap:8px;"><button class="btn btn-ghost" onclick="JournalView.beginEdit()"><i class="fas fa-edit"></i> Edit</button><button class="btn btn-ghost" onclick="JournalView.deleteSelected()" style="color:var(--danger);"><i class="fas fa-trash"></i> Delete</button><button class="btn btn-ghost" onclick="JournalView.clearSelection()">Close</button></div></div><div style="font-size:16px; line-height:1.6; color:var(--text-main); white-space:pre-wrap; flex:1;">${escapeHtml(entry.text)}</div>${analysisHtml}`;
        }

        return `<h3 style="margin-bottom:var(--space-4);">New Entry</h3><div style="flex:1; display:flex; flex-direction:column;"><textarea id="journal-input" class="input-field" placeholder="How are you feeling today?" style="flex:1; font-size:16px; border:none; background:transparent; padding:0; box-shadow:none; resize:none;" autofocus></textarea></div><div id="inline-analysis-result" class="hidden" style="margin-top:var(--space-3); padding:var(--space-3); background:var(--surface-2); border-radius:var(--radius-sm); font-size:14px;"></div><div id="journal-error" class="hidden" style="color:var(--danger); margin-top:var(--space-3); font-size:14px;"></div><div style="display:flex; justify-content:space-between; align-items:center; margin-top:var(--space-4); padding-top:var(--space-4); border-top:1px solid var(--border);"><div style="color:var(--text-muted); font-size:13px;" id="save-status"><i class="fas fa-pencil-alt"></i> Ready to write</div><div style="display:flex; gap:8px;"><button class="btn btn-secondary" id="analyze-journal-btn"><i class="fas fa-sparkles"></i> Analyze Only</button><button class="btn btn-primary" id="save-journal-btn">Analyze & Save</button></div></div>`;
    },

    clearSelection() {
        this.selectedEntry = null;
        this.editingEntry = null;
        App.renderView();
    },

    beginEdit() {
        if (!this.selectedEntry) return;
        this.editingEntry = { ...this.selectedEntry };
        App.renderView();
    },

    cancelEdit() {
        this.editingEntry = null;
        App.renderView();
    },

    async deleteSelected() {
        if (!this.selectedEntry || !confirm('Delete this journal entry? This cannot be undone.')) return;
        try {
            await ApiClient.delete(`/api/journal/${this.selectedEntry.id}`);
            this.selectedEntry = null;
            this.editingEntry = null;
            App.renderView();
        } catch (error) {
            alert(error.message || 'Failed to delete journal entry.');
        }
    },

    async analyzeExisting(id) {
        try {
            const entry = await ApiClient.post(`/api/journal/${id}/analyze`, {});
            const idx = window._journalData.findIndex(item => item.id === id);
            if(idx !== -1) window._journalData[idx] = entry;
            if(this.selectedEntry?.id === id) this.selectedEntry = entry;
            App.renderView();
        } catch(error) {
            alert(error.message || 'Failed to analyze entry.');
        }
    },

    bindEditorEvents() {
        const button = document.getElementById('save-journal-btn');
        const analyzeBtn = document.getElementById('analyze-journal-btn');
        const input = document.getElementById('journal-input');
        const errorElement = document.getElementById('journal-error');
        const statusElement = document.getElementById('save-status');
        const inlineResult = document.getElementById('inline-analysis-result');
        button?.addEventListener('click', async () => {
            const text = input.value.trim();
            if (!text) { errorElement.textContent = 'Entry cannot be empty.'; errorElement.classList.remove('hidden'); return; }
            if (text.length > 10000) { errorElement.textContent = 'Entry is too long (max 10000 characters).'; errorElement.classList.remove('hidden'); return; }
            errorElement.classList.add('hidden');
            button.disabled = true;
            button.textContent = 'Analyzing & Saving...';
            try {
                const entry = this.editingEntry
                    ? await ApiClient.put(`/api/journal/${this.editingEntry.id}`, { text })
                    : await ApiClient.post('/api/journal', { text });
                if (this.editingEntry) this.editingEntry = null;
                this.selectedEntry = entry;
                App.renderView();
            } catch (error) {
                errorElement.textContent = error.message || 'Failed to save entry.';
                errorElement.classList.remove('hidden');
            } finally {
                if (button.isConnected) { button.disabled = false; button.textContent = this.editingEntry ? 'Save Changes' : 'Save Entry'; }
                if (statusElement && !this.editingEntry) statusElement.innerHTML = '<i class="fas fa-check-circle" style="color:var(--success)"></i> Saved just now';
            }
        });

        analyzeBtn?.addEventListener('click', async () => {
            const text = input.value.trim();
            if (!text) { errorElement.textContent = 'Entry cannot be empty.'; errorElement.classList.remove('hidden'); return; }
            errorElement.classList.add('hidden');
            if (inlineResult) inlineResult.classList.add('hidden');
            analyzeBtn.disabled = true;
            analyzeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';
            try {
                const data = await ApiClient.post('/analyze/text', { text, source_type: 'manual_text' });
                if (inlineResult) {
                    const stressInfo = typeof data.stress_score === 'number'
                        ? `<br>Stress: <span style="font-weight:600;">${data.stress_score.toFixed(2)} (PSS-10: ${data.pss10_score ?? Math.round(data.stress_score * 40)}/40 • ${escapeHtml(data.stress_level || 'low')})</span>`
                        : '';
                    const alertInfo = data.alert_triggered && data.alert_status === 'sent'
                        ? `<div style="margin-top:6px; color:#34D399; font-weight:600;"><i class="fab fa-telegram"></i> Automatic alert sent via ${escapeHtml((data.alert_provider || 'telegram').toUpperCase())}.</div>`
                        : '';
                    inlineResult.innerHTML = `<strong>Analysis Result:</strong><br>Emotion: <span style="text-transform:capitalize; color:var(--primary);">${escapeHtml(data.emotion)}</span><br>Sentiment: <span style="text-transform:capitalize;">${escapeHtml(data.sentiment_label)}</span>${stressInfo}${alertInfo}`;
                    inlineResult.classList.remove('hidden');
                }
            } catch (error) {
                errorElement.textContent = error.message || 'Failed to analyze text.';
                errorElement.classList.remove('hidden');
            } finally {
                analyzeBtn.disabled = false;
                analyzeBtn.innerHTML = '<i class="fas fa-sparkles"></i> Analyze Only';
            }
        });
    },

    async loadJournals() {
        const listElement = document.getElementById('journal-list');
        if (!listElement) return;
        const requestToken = ++this._requestToken;
        const userId = Auth.user?.id;
        try {
            const journals = await ApiClient.get('/api/journal');
            if (requestToken !== this._requestToken || userId !== Auth.user?.id || !listElement.isConnected) return;
            window._journalData = journals;
            if (!journals.length) {
                listElement.innerHTML = '<div style="text-align:center; padding:var(--space-5) 0; color:var(--text-muted);"><i class="fas fa-book-open" style="font-size:32px; margin-bottom:12px; color:var(--surface-2);"></i><p>No entries yet.</p></div>';
                return;
            }
            listElement.innerHTML = journals.map(entry => {
                const date = new Date(entry.created_at);
                const dateText = date.toDateString() === new Date().toDateString() ? `Today · ${date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : date.toLocaleDateString();
                const analysis = entry.analyses?.[0];
                const sentiment = analysis?.sentiment;
                const badgeClass = sentiment === 'positive' ? 'badge-primary' : sentiment === 'negative' ? 'badge-danger' : 'badge-neutral';
                const badge = analysis ? `<span class="badge ${badgeClass}"><i class="fas fa-circle" style="font-size:8px; margin-right:4px;"></i> ${escapeHtml(sentiment || 'analyzed')}</span>` : '<span class="badge badge-neutral">Unanalyzed</span>';
                const selected = this.selectedEntry?.id === entry.id;
                return `<div onclick="JournalView.selectEntry(${entry.id})" style="padding:16px; background:var(--bg-base); border:1px solid ${selected ? 'var(--primary)' : 'var(--border)'}; border-radius:var(--radius-md); cursor:pointer;"><div style="display:flex; justify-content:space-between; margin-bottom:8px; align-items:center;"><span style="font-size:12px; color:var(--text-muted); font-weight:500;">${escapeHtml(dateText)}</span>${badge}</div><div style="color:var(--text-main); font-size:14px; line-height:1.5; display:-webkit-box; -webkit-line-clamp:3; -webkit-box-orient:vertical; overflow:hidden;">${escapeHtml(entry.text)}</div></div>`;
            }).join('');
        } catch (error) {
            if (listElement.isConnected) listElement.innerHTML = `<div style="color:var(--danger); padding:var(--space-3);">${escapeHtml(error.message || 'Failed to load entries.')}</div>`;
        }
    },

    selectEntry(id) {
        const entry = window._journalData?.find(item => item.id === id);
        if (entry) { this.selectedEntry = entry; this.editingEntry = null; App.renderView(); }
    }
};
