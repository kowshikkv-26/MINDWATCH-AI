function toolAuthRequired(container, title = 'Sign in to use this tool') {
    container.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:260px; text-align:center;"><i class="fas fa-lock" style="font-size:42px; color:var(--surface-2); margin-bottom:var(--space-4);"></i><h2>${escapeHtml(title)}</h2><button class="btn btn-primary" style="margin-top:var(--space-4);" onclick="Auth.showModal()">Sign In</button></div>`;
}

function setToolError(element, message) {
    if (!element) return;
    element.textContent = message;
    element.classList.remove('hidden');
}

const ComparisonToolView = {
    title: 'Comparison Tool',
    render(container) {
        if (!Auth.user) { toolAuthRequired(container, 'Sign in to compare texts'); return; }
        container.innerHTML = `<div style="margin-bottom:var(--space-6);"><h1 style="font-size:28px; margin-bottom:4px;">Comparison Tool</h1><p>Compare the emotional sentiment of two different texts.</p></div><div class="responsive-two-col"><div class="card"><h3 style="margin-bottom:var(--space-3);">Text A</h3><textarea id="comp-text-a" class="input-field" style="width:100%; min-height:120px;"></textarea></div><div class="card"><h3 style="margin-bottom:var(--space-3);">Text B</h3><textarea id="comp-text-b" class="input-field" style="width:100%; min-height:120px;"></textarea></div></div><div id="comp-error" class="hidden" style="color:var(--danger); margin-top:var(--space-3);"></div><div style="margin-top:var(--space-4); display:flex; justify-content:center;"><button class="btn btn-primary" id="comp-btn" style="width:200px;">Compare</button></div><div id="comp-result" class="responsive-two-col hidden" style="margin-top:var(--space-5);"><div class="card"><h3 style="margin-bottom:var(--space-3);">Result A <span id="res-a-emotion" style="float:right; color:var(--primary);"></span></h3><div style="height:200px; position:relative; width:100%;"><canvas id="comp-chart-a"></canvas></div><pre id="res-a" class="hidden"></pre></div><div class="card"><h3 style="margin-bottom:var(--space-3);">Result B <span id="res-b-emotion" style="float:right; color:var(--primary);"></span></h3><div style="height:200px; position:relative; width:100%;"><canvas id="comp-chart-b"></canvas></div><pre id="res-b" class="hidden"></pre></div></div>`;
        document.getElementById('comp-btn')?.addEventListener('click', async () => {
            const textA = document.getElementById('comp-text-a').value.trim();
            const textB = document.getElementById('comp-text-b').value.trim();
            const error = document.getElementById('comp-error');
            if (!textA || !textB) { setToolError(error, 'Enter text in both fields.'); return; }
            error.classList.add('hidden');
            const button = document.getElementById('comp-btn');
            const result = document.getElementById('comp-result');
            result.classList.remove('hidden');
            document.getElementById('res-a').textContent = 'Analyzing...';
            document.getElementById('res-b').textContent = 'Analyzing...';
            button.disabled = true;
            try {
                const data = await ApiClient.post('/analyze/texts', { texts: [textA, textB] });
                const results = Array.isArray(data) ? data : data.results;
                if (!Array.isArray(results) || results.length < 2) throw new Error('The analysis service returned an invalid response.');
                
                document.getElementById('res-a-emotion').textContent = results[0].emotion;
                document.getElementById('res-b-emotion').textContent = results[1].emotion;
                
                if (window._compChartA) window._compChartA.destroy();
                if (window._compChartB) window._compChartB.destroy();
                if (results[0].all_scores) window._compChartA = App.renderEmotionChart('comp-chart-a', results[0].all_scores);
                if (results[1].all_scores) window._compChartB = App.renderEmotionChart('comp-chart-b', results[1].all_scores);
            } catch (requestError) {
                setToolError(error, requestError.message || 'Comparison failed.');
            } finally { button.disabled = false; }
        });
    }
};

const YouTubeLiveView = {
    title: 'YouTube Live Chat',
    _pollTimer: null,
    _pageToken: null,
    
    reset() { this.stopPolling(); },
    dispose() { this.stopPolling(); },
    
    stopPolling() {
        if (this._pollTimer) { clearTimeout(this._pollTimer); this._pollTimer = null; }
    },
    
    render(container) {
        if (!Auth.user) { toolAuthRequired(container, 'Sign in to use YouTube Live Chat analysis'); return; }
        this.stopPolling();
        this._pageToken = null;
        
        container.innerHTML = `
            <div style="margin-bottom:var(--space-6);">
                <h1 style="font-size:28px; margin-bottom:4px;">YouTube Live Chat Analysis</h1>
                <p>Analyze emotions from a live YouTube stream in real-time. Messages are saved to your analytics.</p>
            </div>
            <div class="card" style="max-width:800px; margin:0 auto; display:flex; flex-direction:column; height: 600px;">
                <form id="yt-live-form" style="display:flex; gap:10px; margin-bottom:16px;">
                    <input id="yt-live-url" class="input-field" style="flex:1;" placeholder="Enter YouTube Live URL or Video ID..." required>
                    <button class="btn btn-primary" type="submit" id="yt-live-btn">Connect</button>
                    <button class="btn btn-secondary" type="button" id="yt-live-stop" style="display:none;">Stop</button>
                </form>
                
                <div id="yt-live-error" class="hidden" style="color:var(--danger); margin-bottom:12px;"></div>
                
                <div style="display:flex; gap:16px; flex:1; min-height:0;">
                    <!-- Chat Container -->
                    <div id="yt-live-messages" style="flex:1; display:flex; flex-direction:column; gap:12px; overflow-y:auto; padding-right:8px; border-right:1px solid var(--border);">
                        <div style="color:var(--text-muted); text-align:center; margin-top:20px;">Enter a live stream URL to connect.</div>
                    </div>
                    
                    <!-- Stats/Chart Container -->
                    <div style="width:250px; display:flex; flex-direction:column;">
                        <h4 style="margin-bottom:12px;">Live Emotion Aggregate</h4>
                        <div style="flex:1; position:relative; min-height:200px;">
                            <canvas id="yt-live-chart"></canvas>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        document.getElementById('yt-live-form')?.addEventListener('submit', event => {
            event.preventDefault();
            this.start(document.getElementById('yt-live-url').value.trim());
        });
        
        document.getElementById('yt-live-stop')?.addEventListener('click', () => {
            this.stopPolling();
            document.getElementById('yt-live-btn').style.display = 'block';
            document.getElementById('yt-live-stop').style.display = 'none';
        });
        
        this._totals = {};
        this._messageCount = 0;
    },
    
    async start(url) {
        if (!url) return;
        this.stopPolling();
        this._pageToken = null;
        this._totals = {};
        this._messageCount = 0;
        
        document.getElementById('yt-live-error').classList.add('hidden');
        document.getElementById('yt-live-messages').innerHTML = '<div style="color:var(--text-muted); text-align:center; margin-top:20px;">Connecting...</div>';
        
        document.getElementById('yt-live-btn').style.display = 'none';
        document.getElementById('yt-live-stop').style.display = 'block';
        
        this._currentUrl = url;
        this.poll();
    },
    
    async poll() {
        try {
            const data = await ApiClient.post('/analyze/youtube-live', { 
                url_or_id: this._currentUrl, 
                max_results: 50,
                page_token: this._pageToken
            });
            
            const messagesContainer = document.getElementById('yt-live-messages');
            if (this._pageToken === null) messagesContainer.innerHTML = ''; // clear initial connecting text
            
            this._pageToken = data.next_page_token;
            
            if (data.messages && data.messages.length > 0) {
                data.messages.forEach(msg => {
                    this._messageCount++;
                    // Update totals
                    if (msg.emotion_analysis && msg.emotion_analysis.all_scores) {
                        const scores = msg.emotion_analysis.all_scores;
                        for(const k in scores) this._totals[k] = (this._totals[k] || 0) + scores[k];
                    }
                    
                    const emotion = msg.emotion_analysis?.emotion || 'unknown';
                    const emotionColor = { joy: 'var(--success)', trust: 'var(--success)', neutral: 'var(--text-muted)', surprise: 'var(--warning)', sadness: 'var(--danger)', fear: 'var(--danger)', anger: 'var(--danger)', disgust: 'var(--danger)' }[emotion] || 'var(--text-main)';
                    
                    messagesContainer.insertAdjacentHTML('beforeend', `
                        <div style="background:var(--surface-1); padding:12px; border-radius:8px; border-left: 4px solid ${emotionColor};">
                            <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:12px;">
                                <strong style="color:var(--text-main);">${escapeHtml(msg.author)}</strong>
                                <span style="color:${emotionColor}; text-transform:capitalize; font-weight:bold;">${escapeHtml(emotion)}</span>
                            </div>
                            <div style="font-size:14px; word-break:break-word; color:var(--text-main);">${escapeHtml(msg.text)}</div>
                        </div>
                    `);
                });
                
                // Keep only last 100 messages in DOM
                while(messagesContainer.children.length > 100) {
                    messagesContainer.removeChild(messagesContainer.firstChild);
                }
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
                
                // Update chart
                if (this._messageCount > 0) {
                    const averages = {};
                    for(const k in this._totals) averages[k] = this._totals[k] / this._messageCount;
                    if (window._ytLiveChart) window._ytLiveChart.destroy();
                    window._ytLiveChart = App.renderEmotionChart('yt-live-chart', averages);
                }
            }
            
            // Poll again in 5 seconds
            this._pollTimer = setTimeout(() => this.poll(), 5000);
            
        } catch (error) {
            setToolError(document.getElementById('yt-live-error'), error.message || 'Connection failed.');
            document.getElementById('yt-live-btn').style.display = 'block';
            document.getElementById('yt-live-stop').style.display = 'none';
        }
    }
};

const AudioAnalysisView = {
    title: 'Audio Analysis',
    _mediaRecorder: null,
    _audioChunks: [],
    
    reset() { this.stopRecording(); },
    dispose() { this.stopRecording(); },
    
    stopRecording() {
        if (this._mediaRecorder && this._mediaRecorder.state !== 'inactive') {
            this._mediaRecorder.stop();
        }
        if (this._stream) {
            this._stream.getTracks().forEach(track => track.stop());
            this._stream = null;
        }
    },
    
    render(container) {
        if (!Auth.user) { toolAuthRequired(container, 'Sign in to analyze audio'); return; }
        this.stopRecording();
        
        container.innerHTML = `
            <div style="margin-bottom:var(--space-6);">
                <h1 style="font-size:28px; margin-bottom:4px;">Audio Analysis</h1>
                <p>Analyze emotion from voice and speech using either an uploaded file or live recording.</p>
            </div>
            
            <div class="responsive-two-col">
                <div class="card" style="display:flex; flex-direction:column;">
                    <h3 style="margin-bottom:var(--space-3);">Upload Audio File</h3>
                    <input type="file" id="audio-file" accept="audio/wav,audio/mpeg,audio/ogg,audio/mp4,audio/webm,.wav,.mp3,.ogg,.m4a,.webm" class="input-field" style="width:100%; margin-bottom:var(--space-4);">
                    <div style="flex:1;"></div>
                    <button class="btn btn-primary" id="audio-upload-btn" style="width:100%;">Upload & Analyze</button>
                </div>
                
                <div class="card" style="display:flex; flex-direction:column; align-items:center;">
                    <h3 style="margin-bottom:var(--space-3); align-self:flex-start;">Live Voice Recording</h3>
                    <div id="mic-status" style="margin:var(--space-4) 0; color:var(--text-muted); font-size:14px; text-align:center;">
                        <i class="fas fa-microphone" style="font-size:32px; margin-bottom:12px; display:block;"></i>
                        Ready to record
                    </div>
                    <div style="flex:1;"></div>
                    <div style="display:flex; gap:10px; width:100%;">
                        <button class="btn btn-secondary" id="record-start-btn" style="flex:1;"><i class="fas fa-circle" style="color:var(--danger); margin-right:4px;"></i> Record</button>
                        <button class="btn btn-primary" id="record-stop-btn" style="flex:1; display:none;"><i class="fas fa-stop" style="margin-right:4px;"></i> Stop & Analyze</button>
                    </div>
                </div>
            </div>
            
            <div id="audio-res" class="hidden card" style="margin-top:var(--space-4);">
                <div id="audio-text" style="font-style:italic; margin-bottom:16px;"></div>
                <div style="height:200px; position:relative; width:100%;">
                    <canvas id="audio-chart"></canvas>
                </div>
            </div>
        `;
        
        document.getElementById('audio-upload-btn')?.addEventListener('click', async (e) => {
            const file = document.getElementById('audio-file').files[0];
            if (!file) { setToolError(document.getElementById('audio-text'), 'Choose an audio file first.'); document.getElementById('audio-res').classList.remove('hidden'); return; }
            await this.analyzeAudio(file, file.name, e.currentTarget);
        });
        
        const startBtn = document.getElementById('record-start-btn');
        const stopBtn = document.getElementById('record-stop-btn');
        const micStatus = document.getElementById('mic-status');
        
        startBtn?.addEventListener('click', async () => {
            if (!navigator.mediaDevices?.getUserMedia || !window.isSecureContext) { 
                alert('Microphone access requires HTTPS or localhost and a supported browser.'); 
                return; 
            }
            try {
                this._stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                this._mediaRecorder = new MediaRecorder(this._stream);
                this._audioChunks = [];
                
                this._mediaRecorder.ondataavailable = e => { if (e.data.size > 0) this._audioChunks.push(e.data); };
                this._mediaRecorder.onstop = () => {
                    const audioBlob = new Blob(this._audioChunks, { type: 'audio/webm' });
                    this.analyzeAudio(audioBlob, 'live_recording.webm', null);
                };
                
                this._mediaRecorder.start();
                
                startBtn.style.display = 'none';
                stopBtn.style.display = 'flex';
                micStatus.innerHTML = '<i class="fas fa-microphone" style="font-size:32px; margin-bottom:12px; display:block; color:var(--danger);"></i>Recording...';
            } catch (error) { 
                alert(`Unable to access microphone: ${error.message}`); 
            }
        });
        
        stopBtn?.addEventListener('click', () => {
            if (this._mediaRecorder && this._mediaRecorder.state === 'recording') {
                this._mediaRecorder.stop();
                this._stream.getTracks().forEach(track => track.stop());
                this._stream = null;
            }
            startBtn.style.display = 'flex';
            stopBtn.style.display = 'none';
            micStatus.innerHTML = '<i class="fas fa-microphone" style="font-size:32px; margin-bottom:12px; display:block;"></i>Processing...';
        });
    },
    
    async analyzeAudio(blobOrFile, filename, button) {
        const result = document.getElementById('audio-res');
        const textElement = document.getElementById('audio-text');
        
        result.classList.remove('hidden'); 
        textElement.textContent = 'Processing audio...';
        textElement.style.color = 'var(--text-main)';
        
        if (button) button.disabled = true;
        document.getElementById('record-start-btn').disabled = true;
        
        try {
            const form = new FormData(); 
            form.append('file', blobOrFile, filename);
            const data = await ApiClient.postMultipart('/analyze/audio', form);
            
            textElement.textContent = `"${data.transcription || 'No speech detected'}"`;
            document.getElementById('mic-status').innerHTML = '<i class="fas fa-microphone" style="font-size:32px; margin-bottom:12px; display:block;"></i>Ready to record';
            
            if (window._audioChart) window._audioChart.destroy();
            if (data.analysis?.all_scores) window._audioChart = App.renderEmotionChart('audio-chart', data.analysis.all_scores);
        } catch (error) { 
            setToolError(textElement, error.message || 'Audio analysis failed.'); 
            document.getElementById('mic-status').innerHTML = '<i class="fas fa-microphone" style="font-size:32px; margin-bottom:12px; display:block; color:var(--danger);"></i>Failed';
        } finally { 
            if (button) button.disabled = false; 
            document.getElementById('record-start-btn').disabled = false;
        }
    }
};

const ImageAnalysisView = {
    title: 'Image Analysis',
    stream: null,
    reset() { this.dispose(); },
    dispose() {
        this.stream?.getTracks().forEach(track => track.stop());
        this.stream = null;
    },
    render(container) {
        if (!Auth.user) { this.dispose(); toolAuthRequired(container, 'Sign in to analyze images'); return; }
        this.dispose();
        container.innerHTML = `<div style="margin-bottom:var(--space-6);"><h1 style="font-size:28px; margin-bottom:4px;">Image Analysis</h1><p>Detect facial emotions from uploaded images or your live camera.</p></div><div class="responsive-two-col"><div class="card" style="display:flex; flex-direction:column;"><h3 style="margin-bottom:var(--space-3);">Upload Image</h3><input type="file" id="img-file" accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp" class="input-field" style="width:100%; margin-bottom:var(--space-4);"><div style="flex:1;"></div><button class="btn btn-primary" id="img-btn" style="width:100%;">Analyze Uploaded Image</button></div><div class="card" style="display:flex; flex-direction:column;"><h3 style="margin-bottom:var(--space-3);">Live Camera</h3><div id="camera-container" style="display:flex; flex-direction:column; align-items:center; gap:var(--space-3); margin-bottom:var(--space-4); flex:1;"><video id="live-video" autoplay playsinline style="width:100%; border-radius:8px; background:var(--surface-1); display:none;"></video><canvas id="live-canvas" style="display:none;"></canvas><div style="text-align:center; color:var(--text-muted); font-size:13px;" id="cam-placeholder"><i class="fas fa-camera" style="font-size:24px; margin-bottom:8px; display:block;"></i>Camera is currently off</div></div><div style="display:flex; gap:var(--space-3); width:100%;"><button class="btn btn-secondary" id="start-cam-btn" style="flex:1;">Start Camera</button><button class="btn btn-primary" id="capture-btn" style="flex:1; display:none;">Capture & Analyze</button></div></div></div>
        <div id="img-res" class="hidden card" style="margin-top:var(--space-4);">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
                <h3 id="img-emotion-title">Analysis Result</h3>
            </div>
            <div style="height:200px; position:relative; width:100%;">
                <canvas id="img-chart"></canvas>
            </div>
        </div>`;
        document.getElementById('img-btn')?.addEventListener('click', event => this.analyzeFile(event.currentTarget));
        const video = document.getElementById('live-video');
        const startButton = document.getElementById('start-cam-btn');
        const captureButton = document.getElementById('capture-btn');
        const placeholder = document.getElementById('cam-placeholder');
        startButton?.addEventListener('click', async () => {
            if (this.stream) {
                this.dispose(); video.srcObject = null; video.style.display = 'none'; placeholder.style.display = 'block'; startButton.textContent = 'Start Camera'; captureButton.style.display = 'none'; return;
            }
            if (!navigator.mediaDevices?.getUserMedia || !window.isSecureContext) { alert('Camera access requires HTTPS or localhost and a supported browser.'); return; }
            try {
                this.stream = await navigator.mediaDevices.getUserMedia({ video: true });
                video.srcObject = this.stream; video.style.display = 'block'; placeholder.style.display = 'none'; startButton.textContent = 'Stop Camera'; captureButton.style.display = 'block';
            } catch (error) { alert(`Unable to access camera: ${error.message}`); }
        });
        captureButton?.addEventListener('click', () => {
            if (!this.stream) return;
            const canvas = document.getElementById('live-canvas'); canvas.width = video.videoWidth; canvas.height = video.videoHeight; canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
            canvas.toBlob(blob => { if (blob) this.analyzeBlob(blob, 'live_capture.jpg'); }, 'image/jpeg');
        });
    },
    async analyzeFile(button) {
        const file = document.getElementById('img-file').files[0];
        if (!file) { setToolError(document.getElementById('img-emotion-title'), 'Choose an image first.'); document.getElementById('img-res').classList.remove('hidden'); return; }
        await this.analyzeBlob(file, file.name, button);
    },
    async analyzeBlob(blob, filename, button) {
        const result = document.getElementById('img-res');
        const titleElement = document.getElementById('img-emotion-title');
        
        result.classList.remove('hidden'); 
        titleElement.textContent = 'Processing image...';
        
        if (button) button.disabled = true;
        try {
            const form = new FormData(); form.append('file', blob, filename);
            const data = await ApiClient.postMultipart('/analyze/image', form);
            
            titleElement.innerHTML = `Dominant Emotion: <span style="color:var(--primary); text-transform:capitalize;">${escapeHtml(data.dominant_emotion || 'unknown')}</span>`;
            
            if (window._imgChart) window._imgChart.destroy();
            if (data.emotions) window._imgChart = App.renderEmotionChart('img-chart', data.emotions);
            
        } catch (error) { 
            setToolError(titleElement, error.message || 'Image analysis failed.'); 
        } finally { 
            if (button) button.disabled = false; 
        }
    }
};

function renderSocialTool(container, config) {
    container.innerHTML = `<div style="margin-bottom:var(--space-6);"><h1 style="font-size:28px; margin-bottom:4px;">${escapeHtml(config.title)}</h1><p style="color:var(--text-muted);">${escapeHtml(config.description)}</p></div><div class="card"><input type="text" id="${config.inputId}" class="input-field" placeholder="${escapeHtml(config.placeholder)}" style="width:100%; margin-bottom:var(--space-3);"><button class="btn btn-secondary" id="${config.buttonId}">${escapeHtml(config.buttonText)}</button><div id="${config.resultId}" class="hidden" style="margin-top:var(--space-4); border-top:1px solid var(--border); padding-top:var(--space-4);"><h3 style="margin-bottom:12px;">Aggregate Emotional Breakdown</h3><div style="height:220px; position:relative; width:100%; margin-bottom:16px;"><canvas id="${config.resultId}-chart"></canvas></div><div id="${config.resultId}-data" style="max-height:600px; overflow-y:auto; background:var(--bg-base); padding:12px; border-radius:8px;"></div></div></div>`;
    document.getElementById(config.buttonId)?.addEventListener('click', async event => {
        const value = document.getElementById(config.inputId).value.trim();
        const result = document.getElementById(config.resultId);
        if (!value) { setToolError(document.getElementById(`${config.resultId}-data`), config.inputError); return; }
        result.classList.remove('hidden'); document.getElementById(`${config.resultId}-data`).textContent = 'Fetching...'; event.currentTarget.disabled = true;
        try {
            const data = await ApiClient.post(config.endpoint, config.payload(value));
            
            // Format Data Attractively
            const fmtNum = num => num ? Number(num).toLocaleString() : '0';
            const emotionColor = (e) => ({ joy: 'var(--success)', trust: 'var(--success)', neutral: 'var(--text-muted)', surprise: 'var(--warning)', sadness: 'var(--danger)', fear: 'var(--danger)', anger: 'var(--danger)', disgust: 'var(--danger)' })[e] || 'var(--text-main)';
            const renderComment = (author, text, ea) => {
                const emotion = ea?.emotion || 'unknown';
                const color = emotionColor(emotion);
                return `<div style="background:var(--surface-1); padding:12px; border-radius:8px; margin-bottom:8px; border-left: 4px solid ${color};">
                    <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size:12px;">
                        <strong style="color:var(--text-main);">${escapeHtml(author || 'Anonymous')}</strong>
                        <span style="color:${color}; text-transform:capitalize; font-weight:bold;">${escapeHtml(emotion)}</span>
                    </div>
                    <div style="font-size:14px; word-break:break-word; color:var(--text-main);">${escapeHtml(text)}</div>
                </div>`;
            };
            
            let html = '';
            if (data.channel_details) {
                const ch = data.channel_details;
                html += `<div style="background:var(--surface-2); padding:16px; border-radius:8px; margin-bottom:16px;">
                    <h2 style="margin:0 0 8px 0; color:var(--text-main); display:flex; align-items:center; gap:8px;"><i class="fab fa-youtube" style="color:#ff0000;"></i> ${escapeHtml(ch.title)}</h2>
                    <div style="display:flex; gap:16px; font-size:13px; color:var(--text-muted); margin-bottom:12px; flex-wrap:wrap;">
                        <span><i class="fas fa-users"></i> ${fmtNum(ch.subscriber_count)} Subscribers</span>
                        <span><i class="fas fa-video"></i> ${fmtNum(ch.video_count)} Videos</span>
                        <span><i class="fas fa-eye"></i> ${fmtNum(ch.view_count)} Views</span>
                    </div>
                    <p style="font-size:14px; line-height:1.4;">${escapeHtml(ch.description || '').substring(0, 150)}${ch.description?.length > 150 ? '...' : ''}</p>
                </div>`;
            }
            if (data.video_details) {
                const vid = data.video_details;
                html += `<div style="background:var(--surface-2); padding:16px; border-radius:8px; margin-bottom:16px;">
                    <h3 style="margin:0 0 8px 0; color:var(--text-main); display:flex; align-items:center; gap:8px;"><i class="fab fa-youtube" style="color:#ff0000;"></i> ${escapeHtml(vid.title)}</h3>
                    <div style="display:flex; gap:16px; font-size:13px; color:var(--text-muted); margin-bottom:8px; flex-wrap:wrap;">
                        <span><i class="fas fa-eye"></i> ${fmtNum(vid.view_count)} Views</span>
                        <span><i class="fas fa-thumbs-up"></i> ${fmtNum(vid.like_count)} Likes</span>
                        <span><i class="fas fa-comment"></i> ${fmtNum(vid.comment_count)} Comments</span>
                    </div>
                    <div style="font-size:12px; color:var(--text-muted);">Published: ${new Date(vid.published_at).toLocaleDateString()}</div>
                </div>`;
            }
            if (data.comments && data.comments.length > 0) {
                html += `<h4 style="margin:16px 0 8px 0; color:var(--text-main);">Analyzed Comments (${data.comments.length})</h4><div>`;
                data.comments.forEach(c => html += renderComment(c.author, c.text, c.emotion_analysis));
                html += `</div>`;
            }
            if (data.videos_data && data.videos_data.length > 0) {
                html += `<h4 style="margin:16px 0 8px 0; color:var(--text-main);">Analyzed Videos & Comments</h4><div>`;
                data.videos_data.forEach(vd => {
                    const vid = vd.video;
                    html += `<div style="background:var(--surface-1); padding:12px; border-radius:8px; margin-bottom:16px; border:1px solid var(--border);">
                        <h5 style="margin:0 0 8px 0; color:var(--text-main); font-size:15px;"><i class="fas fa-play-circle" style="color:#ff0000; margin-right:6px;"></i>${escapeHtml(vid.title)}</h5>
                        <div style="font-size:12px; color:var(--text-muted); margin-bottom:12px;">Published: ${new Date(vid.published_at).toLocaleDateString()}</div>
                        <div style="margin-left: 12px; border-left: 2px solid var(--border); padding-left: 12px;">`;
                    if (vd.comments && vd.comments.length > 0) {
                        vd.comments.forEach(c => html += renderComment(c.author, c.text, c.emotion_analysis));
                    } else {
                        html += `<div style="color:var(--text-muted); font-size:13px; font-style:italic;">No comments analyzed.</div>`;
                    }
                    html += `</div></div>`;
                });
                html += `</div>`;
            }
            
            document.getElementById(`${config.resultId}-data`).innerHTML = html || '<div style="color:var(--text-muted); padding:16px;">No detailed data available.</div>';
            
            // Extract all_scores
            let allScoresList = [];
            if (data.comments) data.comments.forEach(c => { if(c.emotion_analysis?.all_scores) allScoresList.push(c.emotion_analysis.all_scores); });
            if (data.videos_data) data.videos_data.forEach(v => { v.comments?.forEach(c => { if(c.emotion_analysis?.all_scores) allScoresList.push(c.emotion_analysis.all_scores); }) });
            
            if (allScoresList.length > 0) {
                const totals = {};
                allScoresList.forEach(scores => {
                    for(const k in scores) totals[k] = (totals[k] || 0) + scores[k];
                });
                for(const k in totals) totals[k] /= allScoresList.length;
                
                if (window[`_chart_${config.resultId}`]) window[`_chart_${config.resultId}`].destroy();
                window[`_chart_${config.resultId}`] = App.renderEmotionChart(`${config.resultId}-chart`, totals);
            }
        } catch (error) { setToolError(document.getElementById(`${config.resultId}-data`), error.message || 'Request failed.'); }
        finally { event.currentTarget.disabled = false; }
    });
}

const YouTubeVideoView = { title: 'YouTube Video', render(container) { if (!Auth.user) return toolAuthRequired(container, 'Sign in to analyze YouTube'); renderSocialTool(container, { title: 'YouTube Video Analysis', description: 'Analyze public video comments with the configured API key.', placeholder: 'YouTube URL or video ID...', inputId: 'yt-url', buttonId: 'yt-btn', buttonText: 'Analyze Comments', resultId: 'yt-res', inputError: 'Enter a YouTube URL or video ID.', endpoint: '/analyze/youtube-video', payload: value => ({ url_or_id: value, max_results: 100 }) }); } };
const YouTubeChannelView = { title: 'YouTube Channel', render(container) { if (!Auth.user) return toolAuthRequired(container, 'Sign in to analyze YouTube channels'); renderSocialTool(container, { title: 'YouTube Channel Analysis', description: 'Analyze comments across a public channel with the configured API key.', placeholder: 'Channel URL or ID...', inputId: 'ytc-url', buttonId: 'ytc-btn', buttonText: 'Analyze Channel', resultId: 'ytc-res', inputError: 'Enter a channel URL or ID.', endpoint: '/analyze/youtube-channel', payload: value => ({ url_or_id: value, max_videos: 5, comments_per_video: 20 }) }); } };
