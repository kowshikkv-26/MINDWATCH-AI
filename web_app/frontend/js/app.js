const SettingsView = {
    title: 'Settings',

    async render(container) {
        if (!Auth.user) {
            container.innerHTML = `<div style="padding:var(--space-5);">Please <a href="#" onclick="Auth.showModal(); return false;" style="color:var(--primary);">Sign In</a> to view settings.</div>`;
            return;
        }

        container.innerHTML = `
            <div style="margin-bottom:var(--space-6);">
                <h1 style="font-size:28px; margin-bottom:4px;">Settings & Alerts</h1>
                <p style="color:var(--text-muted);">Manage your account, privacy, and automated WhatsApp stress notifications.</p>
            </div>

            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: var(--space-5); max-width:1100px;">
                
                <!-- WhatsApp Alert Configuration Card -->
                <div class="card" style="border-left: 4px solid #25D366;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-4);">
                        <div style="display:flex; align-items:center; gap:10px;">
                            <i class="fab fa-whatsapp" style="font-size:24px; color:#25D366;"></i>
                            <h3 style="margin:0;">WhatsApp Stress Alerts</h3>
                        </div>
                        <span id="wa-status-badge" class="badge" style="background:var(--surface-3); font-size:12px;">Checking...</span>
                    </div>

                    <p style="color:var(--text-muted); font-size:13px; line-height:1.5; margin-bottom:var(--space-4);">
                        Automatically dispatch instant alerts whenever your stress signal reaches the PSS-10 High Stress threshold (<strong>&ge; 0.68</strong>, equivalent to <strong>27–40 / 40</strong>; Low 0–13 &lt; 0.35, Moderate 14–26 0.35–0.67).
                    </p>

                    <div style="display:flex; flex-direction:column; gap:var(--space-3);">
                        <label style="display:flex; align-items:center; gap:8px; cursor:pointer; font-weight:500; font-size:14px;">
                            <input type="checkbox" id="wa-enabled" checked style="accent-color:#25D366; width:16px; height:16px;">
                            Enable Automated WhatsApp Alerts
                        </label>

                        <div>
                            <label class="input-label" style="font-size:12px; margin-bottom:4px; display:block;">Your WhatsApp Phone Number (with Country Code):</label>
                            <input type="text" id="wa-phone" class="input-field" placeholder="+91 9876543210 or +1 4155552671" style="font-size:14px;">
                            <small style="color:var(--text-muted); font-size:11px;">e.g., +91 for India, +1 for US. Must include the '+' prefix.</small>
                        </div>

                        <div>
                            <label class="input-label" style="font-size:12px; margin-bottom:4px; display:block;">Stress Trigger Threshold (0.0 to 1.0):</label>
                            <div style="display:flex; align-items:center; gap:10px;">
                                <input type="number" id="wa-threshold" class="input-field" value="0.68" step="0.01" min="0.10" max="0.95" style="width:110px;">
                                <small style="color:var(--text-muted); font-size:12px;">Default is <strong>0.68</strong> (PSS-10 High Stress: 27–40 / 40)</small>
                            </div>
                        </div>

                        <div>
                            <label class="input-label" style="font-size:12px; margin-bottom:4px; display:block;">Alert Delivery Stack:</label>
                            <select id="wa-provider" class="input-field" style="font-size:14px;" onchange="SettingsView.toggleProviderFields(this.value)">
                                <option value="telegram">Telegram Bot (Recommended: 100% Free, Instant & No Templates)</option>
                                <option value="twilio">Twilio WhatsApp API (Requires Meta Sandbox/Template)</option>
                                <option value="callmebot">CallMeBot WhatsApp (Free Key)</option>
                                <option value="simulation">Simulated Audit Mode (Local Dev / Offline)</option>
                            </select>
                        </div>

                        <!-- Telegram Bot Credentials -->
                        <div id="telegram-fields" style="background:var(--surface-2); padding:12px; border-radius:var(--radius-md); display:flex; flex-direction:column; gap:8px;">
                            <div style="font-size:12px; font-weight:600; color:var(--text-main); display:flex; align-items:center; gap:6px;">
                                <i class="fab fa-telegram" style="color:#2AABEE;"></i> Telegram Bot Setup (100% Free Forever):
                            </div>
                            <div>
                                <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:2px;">Bot Token:</label>
                                <input type="text" id="wa-telegram-token" class="input-field" placeholder="Bot Token (e.g. 123456789:ABCdefGHI...)" style="font-size:13px;" autocomplete="off">
                            </div>
                            <div>
                                <label style="font-size:11px; color:var(--text-muted); display:block; margin-bottom:2px;">Your Personal Telegram Chat ID:</label>
                                <div style="display:flex; gap:6px;">
                                    <input type="text" id="wa-telegram-chat" class="input-field" placeholder="Chat ID (e.g. 123456789)" style="font-size:13px; flex:1;" autocomplete="off">
                                    <button class="btn btn-secondary" type="button" style="padding:6px 10px; font-size:12px; white-space:nowrap;" onclick="SettingsView.autoDetectTelegramChat()">
                                        <i class="fas fa-magic"></i> Auto-Detect
                                    </button>
                                </div>
                            </div>
                            <div style="color:var(--text-muted); font-size:11px; line-height:1.4; background:var(--surface-1); padding:8px; border-radius:var(--radius-sm);">
                                <strong>How to get your Chat ID in 5 seconds:</strong><br>
                                • Open Telegram & search for your bot <strong>@Mindwatch_bot</strong>, tap <strong>Start</strong> (or send <code>/start</code>).<br>
                                • Then click the <strong><i class="fas fa-magic"></i> Auto-Detect</strong> button above, or get it from <code>@userinfobot</code>!
                            </div>
                        </div>

                        <!-- Twilio Advanced Credentials -->
                        <div id="twilio-fields" style="background:var(--surface-2); padding:12px; border-radius:var(--radius-md); display:none; flex-direction:column; gap:8px;">
                            <div style="font-size:12px; font-weight:600; color:var(--text-main); margin-bottom:2px;">Twilio Credentials (Auto-detected from .env):</div>
                            <input type="text" id="wa-twilio-sid" class="input-field" placeholder="Twilio Account SID (AC...)" style="font-size:13px;" autocomplete="off" data-lpignore="true" data-1p-ignore="true" name="twilio_sid_field">
                            <input type="password" id="wa-twilio-token" class="input-field" placeholder="Twilio Auth Token (Hidden)" style="font-size:13px;" autocomplete="new-password" data-lpignore="true" data-1p-ignore="true" name="twilio_token_field">
                            <input type="text" id="wa-twilio-from" class="input-field" placeholder="Twilio From: whatsapp:+17372508034" value="whatsapp:+17372508034" style="font-size:13px;" autocomplete="off" name="twilio_from_field">
                            <input type="text" id="wa-twilio-content-sid" class="input-field" placeholder="Twilio Content SID (Optional: HX... from Twilio API tab)" style="font-size:13px;" autocomplete="off" name="twilio_content_sid_field">
                            <small style="color:var(--text-muted); font-size:11px;">Sandbox/Trial: Join sandbox by sending the join code to your Twilio number on WhatsApp. If ContentSid is required, paste the HX... ID from Twilio's API tab.</small>
                        </div>

                        <div id="callmebot-fields" style="background:var(--surface-2); padding:12px; border-radius:var(--radius-md); display:none; flex-direction:column; gap:8px;">
                            <div style="font-size:12px; font-weight:600; color:var(--text-main);">CallMeBot API Key:</div>
                            <input type="text" id="wa-callmebot-key" class="input-field" placeholder="Your CallMeBot API Key" style="font-size:13px;">
                            <small style="color:var(--text-muted); font-size:11px;">Get free key: Send message to CallMeBot bot on WhatsApp.</small>
                        </div>

                        <div style="display:flex; gap:10px; margin-top:var(--space-2);">
                            <button class="btn btn-primary" style="flex:1;" onclick="SettingsView.saveConfig()">
                                <i class="fas fa-save"></i> Save Settings
                            </button>
                            <button class="btn btn-secondary" onclick="SettingsView.sendTestAlert()">
                                <i class="fas fa-paper-plane"></i> Test Alert
                            </button>
                        </div>

                        <div id="wa-feedback" style="display:none; font-size:13px; padding:10px; border-radius:var(--radius-md);"></div>
                    </div>
                </div>

                <!-- Account & Privacy Card -->
                <div style="display:flex; flex-direction:column; gap:var(--space-5);">
                    <div class="card">
                        <h3 style="margin-bottom:var(--space-4);">Account Profile</h3>
                        <div style="display:grid; gap:12px; font-size:14px;">
                            <div><strong>Name:</strong> <span id="settings-name">${escapeHtml(Auth.user.name || '—')}</span></div>
                            <div><strong>Email:</strong> <span id="settings-email">${escapeHtml(Auth.user.email || '—')}</span></div>
                        </div>
                        <hr style="border:0;border-top:1px solid var(--border);margin:var(--space-4) 0;">
                        <h3 style="margin-bottom:var(--space-2);">Privacy & Disclaimer</h3>
                        <p style="color:var(--text-muted); font-size:13px; line-height:1.6;">
                            Your emotions, journal entries, and activity logs are strictly scoped to your private session. MINDWATCH AI is an emotional intelligence and stress awareness tool.
                        </p>
                        <button class="btn btn-ghost" style="color:var(--danger); margin-top:var(--space-3);" onclick="Auth.logout()">
                            <i class="fas fa-sign-out-alt"></i> Sign out
                        </button>
                    </div>

                    <!-- Alert History Card -->
                    <div class="card">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:var(--space-3);">
                            <h3 style="font-size:16px; margin:0;">Recent Stress Alerts</h3>
                            <button class="btn btn-ghost" style="font-size:12px; padding:4px 8px;" onclick="SettingsView.loadHistory()">
                                <i class="fas fa-sync"></i> Refresh
                            </button>
                        </div>
                        <div id="alert-history-list" style="display:flex; flex-direction:column; gap:8px; max-height:220px; overflow-y:auto; font-size:13px;">
                            <div style="color:var(--text-muted); text-align:center; padding:12px;">Loading alert records...</div>
                        </div>
                    </div>
                </div>

            </div>
        `;

        this.loadConfig();
        this.loadHistory();
    },

    toggleProviderFields(provider) {
        const telegram = document.getElementById('telegram-fields');
        const twilio = document.getElementById('twilio-fields');
        const callmebot = document.getElementById('callmebot-fields');

        if (telegram) telegram.style.display = provider === 'telegram' ? 'flex' : 'none';
        if (twilio) twilio.style.display = provider === 'twilio' ? 'flex' : 'none';
        if (callmebot) callmebot.style.display = provider === 'callmebot' ? 'flex' : 'none';
    },

    async autoDetectTelegramChat() {
        const feedback = document.getElementById('wa-feedback');
        feedback.style.display = 'block';
        feedback.style.background = 'var(--surface-3)';
        feedback.style.color = 'var(--text-main)';
        feedback.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Checking Telegram for messages sent to your bot...';
        try {
            const res = await ApiClient.get('/api/alerts/telegram/detect-chat-id');
            if (res && res.status === 'ok') {
                const chatInput = document.getElementById('wa-telegram-chat');
                if (chatInput) chatInput.value = res.chat_id;
                feedback.style.background = 'rgba(34, 197, 94, 0.15)';
                feedback.style.color = '#22c55e';
                feedback.innerHTML = `<i class="fas fa-check-circle"></i> Successfully detected your Chat ID: <strong>${escapeHtml(res.chat_id)}</strong> (${escapeHtml(res.sender_name || '')})! Click 'Save Settings' to apply.`;
                this.loadConfig();
            } else {
                feedback.style.background = 'rgba(239, 68, 68, 0.15)';
                feedback.style.color = '#ef4444';
                feedback.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${escapeHtml(res.detail || 'Could not find Chat ID')}`;
            }
        } catch (e) {
            feedback.style.background = 'rgba(239, 68, 68, 0.15)';
            feedback.style.color = '#ef4444';
            feedback.innerHTML = `<i class="fas fa-exclamation-circle"></i> ${escapeHtml(e.message || 'Please open @Mindwatch_bot in Telegram and tap Start first!')}`;
        }
    },

    async loadConfig() {
        try {
            const res = await ApiClient.get('/api/alerts/config');
            if (res && res.status === 'ok') {
                const c = res.config;
                const enabledEl = document.getElementById('wa-enabled');
                const phoneEl = document.getElementById('wa-phone');
                const threshEl = document.getElementById('wa-threshold');
                const provEl = document.getElementById('wa-provider');
                const badgeEl = document.getElementById('wa-status-badge');
                const tgTokenEl = document.getElementById('wa-telegram-token');
                const tgChatEl = document.getElementById('wa-telegram-chat');
                const twilioSidEl = document.getElementById('wa-twilio-sid');
                const twilioFromEl = document.getElementById('wa-twilio-from');
                const twilioTokEl = document.getElementById('wa-twilio-token');
                const callmebotKeyEl = document.getElementById('wa-callmebot-key');

                if (enabledEl) enabledEl.checked = c.enabled !== false;
                if (phoneEl) phoneEl.value = c.to_number || '';
                if (threshEl) threshEl.value = c.threshold || 0.30;
                if (provEl) {
                    provEl.value = c.provider || (c.is_telegram_configured ? 'telegram' : 'twilio');
                    this.toggleProviderFields(provEl.value);
                }

                if (tgTokenEl && c.telegram_token) tgTokenEl.value = c.telegram_token;
                if (tgChatEl && c.telegram_chat) tgChatEl.value = c.telegram_chat;
                if (callmebotKeyEl && c.callmebot_key) callmebotKeyEl.value = c.callmebot_key;

                const twilioContentSidEl = document.getElementById('wa-twilio-content-sid');
                if (twilioSidEl && c.twilio_sid) twilioSidEl.value = c.twilio_sid;
                if (twilioFromEl && c.twilio_from) twilioFromEl.value = c.twilio_from;
                if (twilioContentSidEl && c.twilio_content_sid) twilioContentSidEl.value = c.twilio_content_sid;
                if (twilioTokEl && c.is_twilio_configured) {
                    twilioTokEl.placeholder = '•••••••••••••••• (Configured)';
                }

                if (badgeEl) {
                    if (!c.enabled) {
                        badgeEl.textContent = 'Disabled';
                        badgeEl.style.color = 'var(--text-muted)';
                    } else if (c.is_telegram_configured || c.is_twilio_configured || c.is_callmebot_configured) {
                        badgeEl.textContent = 'Live Ready';
                        badgeEl.style.color = '#25D366';
                    } else {
                        badgeEl.textContent = 'Simulated / Dev';
                        badgeEl.style.color = 'var(--warning)';
                    }
                }
            }
        } catch (e) {
            console.warn('Failed to load alert config:', e);
        }
    },

    async saveConfig() {
        const feedback = document.getElementById('wa-feedback');
        try {
            const enabled = document.getElementById('wa-enabled').checked;
            const phone = document.getElementById('wa-phone').value.trim();
            const threshold = parseFloat(document.getElementById('wa-threshold').value) || 0.30;
            const provider = document.getElementById('wa-provider').value;
            const telegramToken = (document.getElementById('wa-telegram-token')?.value || '').trim();
            const telegramChat = (document.getElementById('wa-telegram-chat')?.value || '').trim();
            const twilioSid = (document.getElementById('wa-twilio-sid')?.value || '').trim();
            const twilioToken = (document.getElementById('wa-twilio-token')?.value || '').trim();
            const twilioFrom = (document.getElementById('wa-twilio-from')?.value || '').trim();
            const twilioContentSid = (document.getElementById('wa-twilio-content-sid')?.value || '').trim();
            const callmebotKey = (document.getElementById('wa-callmebot-key')?.value || '').trim();

            if (twilioSid && twilioSid.includes('@')) {
                feedback.style.display = 'block';
                feedback.style.background = 'rgba(239, 68, 68, 0.15)';
                feedback.style.color = '#ef4444';
                feedback.innerHTML = '<i class="fas fa-exclamation-triangle"></i> Browser auto-filled your login email into Twilio SID. Please clear the field or enter your Twilio SID starting with "AC".';
                return;
            }

            const res = await ApiClient.post('/api/alerts/config', {
                whatsapp_enabled: enabled,
                whatsapp_number: phone,
                stress_alert_threshold: threshold,
                whatsapp_provider: provider,
                telegram_bot_token: telegramToken,
                telegram_chat_id: telegramChat,
                twilio_account_sid: twilioSid,
                twilio_auth_token: twilioToken,
                twilio_from_number: twilioFrom,
                twilio_content_sid: twilioContentSid,
                callmebot_api_key: callmebotKey
            });

            if (res && res.status === 'ok') {
                feedback.style.display = 'block';
                feedback.style.background = 'rgba(34, 197, 94, 0.15)';
                feedback.style.color = '#22c55e';
                feedback.innerHTML = `<i class="fas fa-check-circle"></i> ${escapeHtml(res.message || 'Alert settings saved successfully!')}`;
                this.loadConfig();
            }
        } catch (e) {
            feedback.style.display = 'block';
            feedback.style.background = 'rgba(239, 68, 68, 0.15)';
            feedback.style.color = '#ef4444';
            feedback.innerHTML = `<i class="fas fa-exclamation-circle"></i> Failed to save: ${escapeHtml(e.message)}`;
        }
    },

    async sendTestAlert() {
        const feedback = document.getElementById('wa-feedback');
        const provider = document.getElementById('wa-provider')?.value || 'telegram';
        const phone = document.getElementById('wa-phone')?.value.trim();

        if (provider !== 'telegram' && !phone) {
            feedback.style.display = 'block';
            feedback.style.background = 'rgba(239, 68, 68, 0.15)';
            feedback.style.color = '#ef4444';
            feedback.textContent = 'Please enter your WhatsApp phone number with country code (e.g. +91 9876543210).';
            return;
        }

        feedback.style.display = 'block';
        feedback.style.background = 'var(--surface-3)';
        feedback.style.color = 'var(--text-main)';
        feedback.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Dispatching test alert via ${provider}...`;

        try {
            const res = await ApiClient.post('/api/alerts/test', { phone_number: phone });
            if (res && res.status === 'ok') {
                feedback.style.background = 'rgba(37, 211, 102, 0.15)';
                feedback.style.color = '#25D366';
                feedback.innerHTML = `<i class="fas fa-check-circle"></i> Test alert successfully delivered to <strong>${escapeHtml(res.recipient)}</strong> via ${res.provider}!`;
            } else {
                feedback.style.background = 'rgba(239, 68, 68, 0.15)';
                feedback.style.color = '#ef4444';
                feedback.innerHTML = `<i class="fas fa-exclamation-circle"></i> <strong>Alert test notice:</strong> ${escapeHtml(res.detail || 'Error sending alert')}`;
            }
            this.loadHistory();
        } catch (e) {
            feedback.style.background = 'rgba(239, 68, 68, 0.15)';
            feedback.style.color = '#ef4444';
            feedback.innerHTML = `<i class="fas fa-times-circle"></i> Test failed: ${escapeHtml(e.message)}`;
        }
    },

    async loadHistory() {
        const listEl = document.getElementById('alert-history-list');
        if (!listEl) return;
        try {
            const logs = await ApiClient.get('/api/alerts/history?limit=8');
            if (!logs || logs.length === 0) {
                listEl.innerHTML = '<div style="color:var(--text-muted); text-align:center; padding:12px;">No alerts triggered yet.</div>';
                return;
            }
            listEl.innerHTML = logs.map(l => {
                const isSent = l.status === 'sent';
                const isSim = l.status === 'simulated';
                const color = isSent ? '#25D366' : (isSim ? 'var(--warning)' : 'var(--danger)');
                const d = l.created_at ? new Date(l.created_at) : new Date();
                const timeStr = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
                const dateStr = d.toLocaleDateString([], { month: 'short', day: 'numeric' });

                return `
                    <div style="padding:8px 10px; background:var(--surface-2); border-radius:var(--radius-sm); border-left:3px solid ${color};">
                        <div style="display:flex; justify-content:space-between; margin-bottom:2px; font-size:11px;">
                            <span style="font-weight:600; color:${color}; text-transform:uppercase;">${escapeHtml(l.status)} (${l.provider})</span>
                            <span style="color:var(--text-muted);">${dateStr} ${timeStr}</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="color:var(--text-main); font-weight:500;">Stress: ${l.stress_score.toFixed(2)} &gt; ${l.threshold.toFixed(2)}</span>
                            <span style="color:var(--text-muted); font-size:11px;">${escapeHtml(l.recipient || '')}</span>
                        </div>
                    </div>
                `;
            }).join('');
        } catch (e) {
            listEl.innerHTML = '<div style="color:var(--danger); font-size:12px;">Failed to load alerts history.</div>';
        }
    }
};

const App = {
    views: {},
    currentView: null,
    _authIdentity: undefined,
    renderGeneration: 0,
    _lastMoodSuggestionTime: 0,
    
    renderNegativeCareSections(canvasId, emotionName) {
        if (!canvasId || canvasId === 'res-emotion-chart') return;
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        const container = canvas.closest('.card') || canvas.parentElement;
        if (!container) return;

        let careEl = container.querySelector('.negative-care-section');
        if (!careEl) {
            careEl = document.createElement('div');
            careEl.className = 'negative-care-section';
            container.appendChild(careEl);
        }

        const emotionCap = emotionName ? emotionName.charAt(0).toUpperCase() + emotionName.slice(1) : 'Heavy Emotion';
        careEl.innerHTML = `
            <div style="margin-top:var(--space-4); border-top:1px solid var(--border); padding-top:var(--space-4);">
                <!-- Relax Your Mind card -->
                <div class="card" style="border: 2px solid var(--primary); background: rgba(123, 97, 255, 0.05); margin-bottom:var(--space-3); padding:16px;">
                    <h3 style="margin:0 0 8px 0; font-size:15px; color:var(--text-main); display:flex; align-items:center; gap:8px;">
                        <i class="fas fa-gamepad" style="color:var(--primary);"></i> Relax Your Mind
                    </h3>
                    <p style="color:var(--text-muted); font-size:13px; margin:0 0 12px 0; line-height:1.4;">
                        Your analysis shows heavy emotions (<strong style="color:var(--primary);">${escapeHtml(emotionCap)}</strong>). Taking a brief break to play a relaxing game can help reset your state of mind and lower stress levels.
                    </p>
                    <div style="display:flex; gap:8px; flex-wrap:wrap;">
                        <a href="https://tetris.com/play-tetris" target="_blank" class="btn btn-sm btn-secondary" style="flex:1; justify-content:center; min-width:80px;"><i class="fas fa-cubes"></i> Tetris</a>
                        <a href="https://sudoku.com" target="_blank" class="btn btn-sm btn-secondary" style="flex:1; justify-content:center; min-width:80px;"><i class="fas fa-border-all"></i> Sudoku</a>
                        <a href="https://play2048.co" target="_blank" class="btn btn-sm btn-secondary" style="flex:1; justify-content:center; min-width:80px;"><i class="fas fa-th-large"></i> 2048</a>
                        <a href="#games" onclick="App.navigate('games'); return false;" class="btn btn-sm btn-primary" style="flex:1; justify-content:center; min-width:90px;"><i class="fas fa-gamepad"></i> All Games</a>
                    </div>
                </div>

                <!-- Professional Support card -->
                <div class="card" style="border: 1px solid rgba(239, 68, 68, 0.4); background: linear-gradient(135deg, rgba(239, 68, 68, 0.08), rgba(124, 92, 252, 0.08)); padding:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; flex-wrap:wrap; gap:6px;">
                        <h3 style="margin:0; font-size:15px; color:var(--text-main); display:flex; align-items:center; gap:8px;">
                            <i class="fas fa-user-md" style="color:var(--accent);"></i> Professional Mental Health Support
                        </h3>
                        <span class="badge badge-danger" style="font-size:11px;">Care Recommendation</span>
                    </div>
                    <p style="color:var(--text-muted); font-size:13px; margin:0 0 12px 0; line-height:1.4;">
                        Because your emotional reflection indicates heightened emotional load (${escapeHtml(emotionCap)}), accredited clinical psychologists and psychiatrists are available right now to offer personalized guidance and care.
                    </p>
                    <div style="display:flex; gap:8px; flex-wrap:wrap;">
                        <button type="button" class="btn btn-sm btn-primary" style="flex:1; justify-content:center; min-width:160px;" onclick="DashboardView.showProfessionalSupportModal(true, { source: 'analysis', emotion: '${escapeHtml(emotionCap)}' })">
                            <i class="fas fa-calendar-check"></i> Consult Specialist
                        </button>
                        <a href="tel:14416" class="btn btn-sm btn-secondary" style="color:var(--accent); justify-content:center; padding:0 12px;">
                            <i class="fas fa-phone-alt"></i> Helpline (14416)
                        </a>
                        <button type="button" class="btn btn-sm btn-secondary" style="justify-content:center; padding:0 10px;" onclick="App.navigate('support')">
                            <i class="fas fa-external-link-alt"></i> Support Center
                        </button>
                    </div>
                </div>
            </div>
        `;
    },

    clearNegativeCareSections(canvasId) {
        if (!canvasId) return;
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const container = canvas.closest('.card') || canvas.parentElement;
        const careEl = container?.querySelector('.negative-care-section');
        if (careEl) careEl.remove();
    },

    suggestMoodEnhancement(scoresData, canvasId = null) {
        let highestEmotion = '';
        let highestScore = -1;
        
        for (const [emotion, score] of Object.entries(scoresData || {})) {
            const num = Number(score) || 0;
            if (num > highestScore) {
                highestScore = num;
                highestEmotion = emotion.toLowerCase();
            }
        }
        
        const negativeEmotions = ['anger', 'sadness', 'fear', 'disgust', 'grief', 'stress', 'anxiety', 'nervousness', 'remorse', 'disappointment'];
        const isNegative = negativeEmotions.includes(highestEmotion);

        if (isNegative) {
            // Render in-page care sections (Relax Your Mind & Professional Support)
            if (canvasId) {
                this.renderNegativeCareSections(canvasId, highestEmotion);
            }

            // Automatically pop up Professional Support & Relax Your Mind modal
            const now = Date.now();
            if (now - this._lastMoodSuggestionTime > 4000) {
                this._lastMoodSuggestionTime = now;
                setTimeout(() => {
                    if (typeof DashboardView !== 'undefined' && typeof DashboardView.showProfessionalSupportModal === 'function') {
                        DashboardView.showProfessionalSupportModal(true, {
                            source: 'analysis',
                            emotion: highestEmotion
                        });
                    }
                }, 400);
            }
        } else {
            // Positive or neutral result: strictly do NOT pop up, and clear any previous care sections
            if (canvasId) {
                this.clearNegativeCareSections(canvasId);
            }
        }
    },

    renderEmotionChart(canvasId, scoresData) {
        const ctx = document.getElementById(canvasId)?.getContext('2d');
        if (!ctx) return null;
        
        // Trigger care check across all sections (Relax Your Mind + Professional Support)
        if (scoresData) {
            this.suggestMoodEnhancement(scoresData, canvasId);
        }
        
        const labels = Object.keys(scoresData).map(l => l.charAt(0).toUpperCase() + l.slice(1));
        const anyOverOne = Object.values(scoresData).some(v => Number(v) > 1.0);
        const values = Object.values(scoresData).map(v => {
            const num = Number(v) || 0;
            return anyOverOne ? num.toFixed(1) : (num * 100).toFixed(1);
        });
        
        const emotionColors = {
            Joy: 'rgba(34, 211, 238, 0.85)',      // Cyan
            Anger: 'rgba(248, 113, 113, 0.85)',   // Coral Red
            Sadness: 'rgba(96, 165, 250, 0.85)',  // Soft Blue
            Fear: 'rgba(192, 132, 252, 0.85)',    // Lavender
            Surprise: 'rgba(251, 191, 36, 0.85)', // Gold
            Disgust: 'rgba(124, 92, 252, 0.85)',  // Purple
            Neutral: 'rgba(148, 163, 184, 0.72)'  // Slate
        };
        const emotionBorders = {
            Joy: '#22D3EE',
            Anger: '#F87171',
            Sadness: '#60A5FA',
            Fear: '#C084FC',
            Surprise: '#FBBF24',
            Disgust: '#7C5CFC',
            Neutral: '#94A3B8'
        };
        
        const bgColors = labels.map(l => emotionColors[l] || 'rgba(124, 92, 252, 0.85)');
        const bdColors = labels.map(l => emotionBorders[l] || '#7C5CFC');

        return new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Confidence (%)',
                    data: values,
                    backgroundColor: bgColors,
                    borderColor: bdColors,
                    borderWidth: 2,
                    borderRadius: 6,
                    borderSkipped: false
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { 
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(11, 16, 38, 0.94)',
                        titleColor: '#F8FAFC',
                        bodyColor: '#F8FAFC',
                        borderColor: 'rgba(196, 181, 253, 0.25)',
                        borderWidth: 1,
                        padding: 10,
                        displayColors: true
                    }
                },
                scales: {
                    y: { 
                        beginAtZero: true, 
                        max: 100, 
                        grid: { color: 'rgba(148, 163, 184, 0.10)' }, 
                        ticks: { color: '#94A3B8' } 
                    },
                    x: { 
                        grid: { display: false }, 
                        ticks: { color: '#94A3B8', maxRotation: 45, minRotation: 0, font: { weight: 'bold' } } 
                    }
                },
                animation: {
                    duration: 1200,
                    easing: 'easeOutQuart'
                }
            }
        });
    },

    _viewMutationObserver: null,
    _appNavAnimated: false,

    prefersReducedMotion() {
        return typeof window !== 'undefined' &&
            window.matchMedia &&
            window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    },

    startAmbientParticles(canvas, shouldPauseFn, particleCount = 48) {
        if (!canvas || this.prefersReducedMotion()) return null;
        const ctx = canvas.getContext('2d');
        if (!ctx) return null;

        let width = 0;
        let height = 0;
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        const palette = ['rgba(124, 92, 252, ', 'rgba(34, 211, 238, ', 'rgba(196, 181, 253, ', 'rgba(96, 165, 250, '];
        const particles = Array.from({ length: particleCount }, () => ({
            x: Math.random(),
            y: Math.random(),
            vx: (Math.random() - 0.5) * 0.00035,
            vy: (Math.random() - 0.5) * 0.00035,
            r: 1.1 + Math.random() * 1.9,
            alpha: 0.25 + Math.random() * 0.45,
            color: palette[Math.floor(Math.random() * palette.length)]
        }));

        const resize = () => {
            const parent = canvas.parentElement;
            width = parent?.clientWidth || window.innerWidth;
            height = parent?.clientHeight || window.innerHeight;
            canvas.width = Math.max(1, Math.floor(width * dpr));
            canvas.height = Math.max(1, Math.floor(height * dpr));
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        };
        resize();
        window.addEventListener('resize', resize);
        let resizeObserver = null;
        if (typeof ResizeObserver !== 'undefined' && canvas.parentElement) {
            resizeObserver = new ResizeObserver(() => resize());
            resizeObserver.observe(canvas.parentElement);
        }

        let rafId = null;
        const tick = () => {
            if (document.hidden || (shouldPauseFn && shouldPauseFn())) {
                rafId = requestAnimationFrame(tick);
                return;
            }
            if (width <= 1 || height <= 1) resize();
            ctx.clearRect(0, 0, width, height);
            for (let i = 0; i < particles.length; i++) {
                const p = particles[i];
                p.x = (p.x + p.vx + 1) % 1;
                p.y = (p.y + p.vy + 1) % 1;
                const px = p.x * width;
                const py = p.y * height;

                ctx.beginPath();
                ctx.arc(px, py, p.r, 0, Math.PI * 2);
                ctx.fillStyle = `${p.color}${p.alpha})`;
                ctx.fill();

                for (let j = i + 1; j < particles.length; j++) {
                    const q = particles[j];
                    const dx = px - q.x * width;
                    const dy = py - q.y * height;
                    const dist = Math.hypot(dx, dy);
                    if (dist < 115) {
                        ctx.beginPath();
                        ctx.moveTo(px, py);
                        ctx.lineTo(q.x * width, q.y * height);
                        ctx.strokeStyle = `rgba(124, 92, 252, ${(1 - dist / 115) * 0.12})`;
                        ctx.lineWidth = 0.8;
                        ctx.stroke();
                    }
                }
            }
            rafId = requestAnimationFrame(tick);
        };
        rafId = requestAnimationFrame(tick);

        return () => {
            if (rafId) cancelAnimationFrame(rafId);
            window.removeEventListener('resize', resize);
            if (resizeObserver) resizeObserver.disconnect();
        };
    },

    initGlobalAnimations() {
        // 1. Global tactile button / nav click ripple wave
        if (!this._rippleBound) {
            this._rippleBound = true;
            document.addEventListener('click', event => {
                if (this.prefersReducedMotion()) return;
                const target = event.target?.closest?.('.btn, .lp-btn, .nav-item, .user-profile-btn');
                if (!target || target.disabled) return;
                const rect = target.getBoundingClientRect();
                if (!rect.width || !rect.height) return;

                const size = Math.max(rect.width, rect.height);
                const x = (event.clientX ? event.clientX - rect.left : rect.width / 2) - size / 2;
                const y = (event.clientY ? event.clientY - rect.top : rect.height / 2) - size / 2;

                const ripple = document.createElement('span');
                ripple.className = 'mw-ripple';
                ripple.style.width = `${size}px`;
                ripple.style.height = `${size}px`;
                ripple.style.left = `${x}px`;
                ripple.style.top = `${y}px`;
                target.appendChild(ripple);
                setTimeout(() => ripple.remove(), 600);
            });
        }

        // 2. Unified Modal Popup Spring Animator across all app modals
        if (!this._modalObserver) {
            const modalIds = ['auth-modal', 'mood-modal', 'support-modal', 'booking-modal'];
            const triggerPopup = modal => {
                if (!modal) return;
                const isShown = modal.classList.contains('active') ||
                    (modal.style.display && modal.style.display !== 'none');
                if (isShown && modal.dataset.mwShown !== '1') {
                    modal.dataset.mwShown = '1';
                    modal.classList.add('mw-modal-open');
                    if (!this.prefersReducedMotion() && typeof gsap !== 'undefined') {
                        const content = modal.querySelector('.modal-content');
                        if (content) {
                            gsap.fromTo(content,
                                { y: 20, scale: 0.92, opacity: 0 },
                                { y: 0, scale: 1, opacity: 1, duration: 0.36, ease: 'back.out(1.55)', clearProps: 'transform,opacity' }
                            );
                        }
                    }
                } else if (!isShown && modal.dataset.mwShown === '1') {
                    modal.dataset.mwShown = '0';
                    modal.classList.remove('mw-modal-open');
                }
            };

            this._modalObserver = new MutationObserver(mutations => {
                mutations.forEach(m => triggerPopup(m.target));
            });
            modalIds.forEach(id => {
                const el = document.getElementById(id);
                if (el) {
                    triggerPopup(el);
                    this._modalObserver.observe(el, { attributes: true, attributeFilter: ['style', 'class'] });
                }
            });
        }

        // 3. Ambient glowing particle field behind inner dashboard content
        const appCanvas = document.getElementById('app-ambient-canvas');
        if (appCanvas && !this._appAmbientCleanup) {
            this._appAmbientCleanup = this.startAmbientParticles(
                appCanvas,
                () => document.getElementById('app-container')?.classList.contains('hidden'),
                45
            );
        }
    },

    animateAppView(appRoot) {
        if (!appRoot) return;
        if (this._viewMutationObserver) {
            this._viewMutationObserver.disconnect();
            this._viewMutationObserver = null;
        }
        if (this.prefersReducedMotion()) return;

        if (typeof gsap !== 'undefined') {
            if (!this._appNavAnimated) {
                this._appNavAnimated = true;
                gsap.fromTo('.sidebar .nav-item',
                    { x: -12, opacity: 0 },
                    { x: 0, opacity: 1, duration: 0.38, stagger: 0.025, ease: 'power2.out', clearProps: 'transform,opacity' }
                );
            }
            const topbarTitle = document.getElementById('topbar-title');
            if (topbarTitle) {
                gsap.fromTo(topbarTitle,
                    { y: -8, opacity: 0 },
                    { y: 0, opacity: 1, duration: 0.3, ease: 'power2.out', clearProps: 'transform,opacity' }
                );
            }
            const targets = appRoot.querySelectorAll(':scope > div > h1, :scope > div > h2, .grid-dashboard > *, .responsive-two-col > *, .card');
            const unique = Array.from(new Set(targets)).filter(el => !el.classList.contains('hidden')).slice(0, 20);
            if (unique.length) {
                gsap.fromTo(unique,
                    { y: 18, scale: 0.985, opacity: 0 },
                    { y: 0, scale: 1, opacity: 1, duration: 0.45, stagger: 0.045, ease: 'power3.out', clearProps: 'transform,opacity' }
                );
            }
        }

        // Pop-in newly revealed result cards & alert banners without mutating classList inside observer
        const popElement = el => {
            if (!(el instanceof HTMLElement)) return;
            if (typeof gsap !== 'undefined') {
                gsap.fromTo(el,
                    { y: 12, scale: 0.96, opacity: 0 },
                    { y: 0, scale: 1, opacity: 1, duration: 0.34, ease: 'back.out(1.4)', clearProps: 'transform,opacity', overwrite: 'auto' }
                );
            } else if (typeof el.animate === 'function') {
                el.animate(
                    [
                        { opacity: 0, transform: 'translateY(12px) scale(0.96)' },
                        { opacity: 1, transform: 'translateY(0) scale(1)' }
                    ],
                    { duration: 320, easing: 'cubic-bezier(0.34, 1.56, 0.64, 1)' }
                );
            }
        };

        this._viewMutationObserver = new MutationObserver(mutations => {
            for (const m of mutations) {
                if (m.type === 'attributes' && m.attributeName === 'class') {
                    const el = m.target;
                    const wasHidden = (m.oldValue || '').split(/\s+/).includes('hidden');
                    if (wasHidden && el instanceof HTMLElement && !el.classList.contains('hidden') && !el.classList.contains('skeleton')) {
                        popElement(el);
                    }
                } else if (m.type === 'childList' && m.addedNodes.length) {
                    m.addedNodes.forEach(node => {
                        if (node instanceof HTMLElement && !node.classList.contains('skeleton') && !node.classList.contains('mw-ripple')) {
                            if (node.classList.contains('card')) {
                                popElement(node);
                            }
                        }
                    });
                }
            }
        });
        this._viewMutationObserver.observe(appRoot, {
            childList: true,
            subtree: true,
            attributes: true,
            attributeOldValue: true,
            attributeFilter: ['class']
        });
    },

    init() {
        this.initGlobalAnimations();
        const navItems = document.querySelectorAll('.sidebar .nav-item[data-view]');
        const sidebar = document.getElementById('sidebar');
        const mobileBtn = document.getElementById('mobile-menu-btn');

        mobileBtn?.addEventListener('click', () => sidebar?.classList.toggle('open'));

        navItems.forEach(item => {
            item.addEventListener('click', event => {
                event.preventDefault();
                this.navigate(item.dataset.view);
                if (window.innerWidth <= 768) sidebar?.classList.remove('open');
            });
        });

        this.views = {
            landing: typeof LandingView !== 'undefined' ? LandingView : this.createPlaceholderView('MindWatch AI'),
            login: typeof AuthPageView !== 'undefined' ? { title: 'Sign In', render: c => AuthPageView.render(c, 'login'), dispose: () => AuthPageView.dispose() } : this.createPlaceholderView('Sign In'),
            register: typeof AuthPageView !== 'undefined' ? { title: 'Create Account', render: c => AuthPageView.render(c, 'register'), dispose: () => AuthPageView.dispose() } : this.createPlaceholderView('Register'),
            dashboard: typeof DashboardView !== 'undefined' ? DashboardView : this.createPlaceholderView('Dashboard'),
            journal: typeof JournalView !== 'undefined' ? JournalView : this.createPlaceholderView('Journal'),
            analysis: typeof AnalysisView !== 'undefined' ? AnalysisView : this.createPlaceholderView('Emotional Analysis'),
            trends: typeof TrendsView !== 'undefined' ? TrendsView : this.createPlaceholderView('Trends'),
            insights: typeof InsightsView !== 'undefined' ? InsightsView : this.createPlaceholderView('Insights'),
            reports: typeof ReportsView !== 'undefined' ? ReportsView : this.createPlaceholderView('Reports'),
            assistant: typeof AssistantView !== 'undefined' ? AssistantView : this.createPlaceholderView('AI Assistant'),
            activity: typeof ActivityView !== 'undefined' ? ActivityView : this.createPlaceholderView('Activity Monitor'),
            games: typeof GamesView !== 'undefined' ? GamesView : this.createPlaceholderView('Relaxation Games'),
            support: typeof SupportView !== 'undefined' ? SupportView : this.createPlaceholderView('Professional Support'),
            'manual-text': typeof AnalysisView !== 'undefined' ? AnalysisView : this.createPlaceholderView('Manual Text'),
            'comparison-tool': typeof ComparisonToolView !== 'undefined' ? ComparisonToolView : this.createPlaceholderView('Comparison Tool'),
            'youtube-live': typeof YouTubeLiveView !== 'undefined' ? YouTubeLiveView : this.createPlaceholderView('YouTube Live Chat'),
            'audio-analysis': typeof AudioAnalysisView !== 'undefined' ? AudioAnalysisView : this.createPlaceholderView('Audio Analysis'),
            'image-analysis': typeof ImageAnalysisView !== 'undefined' ? ImageAnalysisView : this.createPlaceholderView('Image Analysis'),
            'youtube-video': typeof YouTubeVideoView !== 'undefined' ? YouTubeVideoView : this.createPlaceholderView('YouTube Video'),
            'youtube-channel': typeof YouTubeChannelView !== 'undefined' ? YouTubeChannelView : this.createPlaceholderView('YouTube Channel'),
            settings: SettingsView
        };

        window.addEventListener('authResolved', event => {
            const nextIdentity = event.detail?.isAuthenticated ? String(event.detail.user.id) : null;
            if (nextIdentity !== this._authIdentity) {
                this.resetViewState();
                this._authIdentity = nextIdentity;
            }
            if (nextIdentity && (this.currentView === 'login' || this.currentView === 'register')) {
                this.navigate('dashboard', { replace: true });
                return;
            }
            if (this.currentView) {
                this.renderView();
            } else {
                this.navigate(this.getRouteFromLocation() || 'landing', { replace: true });
            }
        });

        window.addEventListener('popstate', () => {
            const route = this.getRouteFromLocation() || 'landing';
            if (route !== this.currentView) this.navigate(route, { replace: true, updateHistory: false });
        });

        Auth.init();
        const initialRoute = this.getRouteFromLocation() || 'landing';
        this.navigate(initialRoute, { replace: true });
    },

    getRouteFromHash() {
        const route = window.location.hash.replace(/^#\/?/, '').split('?')[0];
        return this.views[route] ? route : null;
    },

    getRouteFromLocation() {
        const hashRoute = this.getRouteFromHash();
        const path = (window.location.pathname || '/').replace(/\/+$/, '') || '/';
        if (path === '/login') return 'login';
        if (path === '/register') return 'register';
        if (path === '/dashboard') return hashRoute || 'dashboard';
        if (path !== '/' && path !== '/index.html') {
            const seg = path.replace(/^\//, '');
            if (this.views[seg]) return seg;
        }
        return hashRoute || 'landing';
    },

    navigate(viewId, options = {}) {
        if ((viewId === 'login' || viewId === 'register') && typeof Auth !== 'undefined' && Auth.user) {
            viewId = 'dashboard';
        }
        const view = this.views[viewId];
        if (!view) {
            console.error(`View ${viewId} not found`);
            return;
        }

        if (this.currentView && this.currentView !== viewId) {
            this.views[this.currentView]?.dispose?.();
        }
        this.renderGeneration += 1;
        this.currentView = viewId;

        if (options.updateHistory !== false) {
            let nextUrl = '/';
            if (viewId === 'landing') nextUrl = '/';
            else if (viewId === 'login') nextUrl = '/login';
            else if (viewId === 'register') nextUrl = '/register';
            else if (viewId === 'dashboard') nextUrl = '/dashboard';
            else nextUrl = `/dashboard#${viewId}`;

            const currentFull = (window.location.pathname || '/') + (window.location.hash || '');
            if (currentFull !== nextUrl) {
                if (options.replace) history.replaceState({}, '', nextUrl);
                else history.pushState({}, '', nextUrl);
            }
        }

        document.querySelectorAll('.sidebar .nav-item[data-view]').forEach(item => {
            item.classList.toggle('active', item.dataset.view === viewId);
        });
        const topbarTitle = document.getElementById('topbar-title');
        if (topbarTitle) topbarTitle.textContent = view.title || 'MINDWATCH AI';

        this.renderView();
    },

    renderView() {
        if (!this.currentView) return;
        const view = this.views[this.currentView];
        const landingShell = document.getElementById('landing-shell');
        const authShell = document.getElementById('auth-page-shell');
        const appContainer = document.getElementById('app-container');
        const appRoot = document.getElementById('app-root');
        if (!view) return;

        try {
            if (this.currentView === 'landing') {
                appContainer?.classList.add('hidden');
                authShell?.classList.add('hidden');
                landingShell?.classList.remove('hidden');
                if (authShell) authShell.innerHTML = '';
                view.render(landingShell);
                window.scrollTo(0, 0);
            } else if (this.currentView === 'login' || this.currentView === 'register') {
                appContainer?.classList.add('hidden');
                landingShell?.classList.add('hidden');
                authShell?.classList.remove('hidden');
                if (landingShell) landingShell.innerHTML = '';
                view.render(authShell);
                window.scrollTo(0, 0);
            } else {
                landingShell?.classList.add('hidden');
                authShell?.classList.add('hidden');
                appContainer?.classList.remove('hidden');
                if (landingShell) landingShell.innerHTML = '';
                if (authShell) authShell.innerHTML = '';
                if (appRoot) {
                    view.render(appRoot);
                    this.animateAppView(appRoot);
                }
            }
        } catch (error) {
            console.error('View render failed:', error);
            if (appRoot) appRoot.textContent = 'This view could not be loaded. Please refresh and try again.';
        }
    },

    resetViewState() {
        this.renderGeneration += 1;
        this.views && Object.values(this.views).forEach(view => {
            if (view && typeof view.reset === 'function') view.reset();
        });
        window._journalData = [];
    },

    createPlaceholderView(title) {
        return {
            title,
            render(container) {
                container.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; color:var(--text-muted); text-align:center;"><i class="fas fa-tools" style="font-size:48px; margin-bottom:16px; color:var(--primary);"></i><h2 style="color:var(--text-main); margin-bottom:8px;">${escapeHtml(title)}</h2><p>This module is currently being built for MINDWATCH AI.</p></div>`;
            }
        };
    }
};

document.addEventListener('DOMContentLoaded', () => App.init());
