const API_BASE_URL = 'http://localhost:8000';

const emotionColors = {
    'anger': '#ef4444',
    'disgust': '#10b981',
    'fear': '#8b5cf6',
    'joy': '#f59e0b',
    'neutral': '#64748b',
    'sadness': '#3b82f6',
    'surprise': '#ec4899'
};

document.addEventListener('DOMContentLoaded', () => {
    checkAuthState();

    // Auth Event Listeners
    const loginBtn = document.getElementById('login-modal-btn');
    const logoutBtn = document.getElementById('logout-btn');
    const authModal = document.getElementById('auth-modal');
    const closeModal = document.querySelector('.close-modal');
    const toggleAuthMode = document.getElementById('toggle-auth-mode');
    const authSubmitBtn = document.getElementById('auth-submit-btn');
    const authTitle = document.getElementById('auth-title');
    const nameGroup = document.getElementById('name-group');
    const authError = document.getElementById('auth-error');

    let isLoginMode = true;

    if(loginBtn) loginBtn.addEventListener('click', () => {
        authModal.classList.remove('hidden');
        authError.classList.add('hidden');
    });
    if(closeModal) closeModal.addEventListener('click', () => authModal.classList.add('hidden'));
    
    if(toggleAuthMode) toggleAuthMode.addEventListener('click', (e) => {
        e.preventDefault();
        isLoginMode = !isLoginMode;
        if(isLoginMode) {
            authTitle.textContent = 'Login';
            authSubmitBtn.textContent = 'Login';
            toggleAuthMode.textContent = "Don't have an account? Register here";
            nameGroup.classList.add('hidden');
        } else {
            authTitle.textContent = 'Register';
            authSubmitBtn.textContent = 'Register';
            toggleAuthMode.textContent = "Already have an account? Login here";
            nameGroup.classList.remove('hidden');
        }
        authError.classList.add('hidden');
    });

    if(authSubmitBtn) authSubmitBtn.addEventListener('click', async () => {
        const email = document.getElementById('auth-email').value;
        const password = document.getElementById('auth-password').value;
        const name = document.getElementById('auth-name').value;
        
        try {
            if(isLoginMode) {
                const formData = new URLSearchParams();
                formData.append('username', email);
                formData.append('password', password);
                
                const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                    body: formData
                });
                
                if(!response.ok) throw new Error("Invalid credentials");
                const data = await response.json();
                localStorage.setItem('mindwatch_token', data.access_token);
                
            } else {
                const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password, name: name || "User" })
                });
                if(!response.ok) {
                    const data = await response.json();
                    throw new Error(data.detail || "Registration failed");
                }
                
                const formData = new URLSearchParams();
                formData.append('username', email);
                formData.append('password', password);
                const loginRes = await fetch(`${API_BASE_URL}/api/auth/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                    body: formData
                });
                const loginData = await loginRes.json();
                localStorage.setItem('mindwatch_token', loginData.access_token);
            }
            
            authModal.classList.add('hidden');
            checkAuthState();
            
        } catch(error) {
            authError.textContent = error.message;
            authError.classList.remove('hidden');
        }
    });

    if(logoutBtn) logoutBtn.addEventListener('click', () => {
        localStorage.removeItem('mindwatch_token');
        checkAuthState();
    });

    // Navigation
    const navItems = document.querySelectorAll('.nav-item');
    const sections = document.querySelectorAll('.view-section');

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');

            const target = item.getAttribute('data-target');
            sections.forEach(sec => {
                if (sec.id === target) {
                    sec.classList.remove('hidden');
                    sec.classList.add('active');
                } else {
                    sec.classList.remove('active');
                    setTimeout(() => sec.classList.add('hidden'), 50); // slight delay for smooth transition
                }
            });
        });
    });

    // Manual Text Analysis
    const textInput = document.getElementById('text-input');
    const analyzeTextBtn = document.getElementById('analyze-text-btn');
    const textResult = document.getElementById('text-result');

    analyzeTextBtn.addEventListener('click', async () => {
        const text = textInput.value.trim();
        if (!text) return alert("Please enter some text!");
        
        showLoading();
        try {
            const res = await fetch(`${API_BASE_URL}/analyze/text`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text })
            });
            const data = await res.json();
            renderEmotionResult(textResult, data);
        } catch (error) {
            alert('Error connecting to backend: ' + error.message);
        } finally {
            hideLoading();
        }
    });

    // YouTube Analysis
    const ytInput = document.getElementById('yt-url-input');
    const ytMax = document.getElementById('yt-max-comments');
    const analyzeYtBtn = document.getElementById('analyze-yt-btn');
    const ytResult = document.getElementById('yt-result');

    analyzeYtBtn.addEventListener('click', async () => {
        const url_or_id = ytInput.value.trim();
        const max_results = parseInt(ytMax.value) || 50;
        if (!url_or_id) return alert("Please enter a YouTube URL!");

        showLoading();
        try {
            const res = await fetch(`${API_BASE_URL}/analyze/youtube-video`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url_or_id, max_results })
            });
            if (!res.ok) throw new Error(await res.text());
            
            const data = await res.json();
            renderYouTubeResult(ytResult, data);
        } catch (error) {
            alert('Error analyzing YouTube video: ' + error.message);
        } finally {
            hideLoading();
        }
    });

    // YouTube Channel Analysis
    const ytChannelInput = document.getElementById('yt-channel-input');
    const ytChannelMaxVideos = document.getElementById('yt-channel-max-videos');
    const ytChannelComments = document.getElementById('yt-channel-comments');
    const analyzeYtChannelBtn = document.getElementById('analyze-yt-channel-btn');
    const ytChannelResult = document.getElementById('yt-channel-result');

    analyzeYtChannelBtn.addEventListener('click', async () => {
        const url_or_id = ytChannelInput.value.trim();
        const max_videos = parseInt(ytChannelMaxVideos.value) || 5;
        const comments_per_video = parseInt(ytChannelComments.value) || 20;
        if (!url_or_id) return alert("Please enter a YouTube Channel URL or ID!");

        showLoading();
        try {
            const res = await fetch(`${API_BASE_URL}/analyze/youtube-channel`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url_or_id, max_videos, comments_per_video })
            });
            if (!res.ok) throw new Error(await res.text());
            
            const data = await res.json();
            renderYtChannelResult(ytChannelResult, data);
        } catch (error) {
            alert('Error analyzing YouTube channel: ' + error.message);
        } finally {
            hideLoading();
        }
    });

    // Audio Analysis
    const audioInput = document.getElementById('audio-file-input');
    const analyzeAudioBtn = document.getElementById('analyze-audio-btn');
    const audioResult = document.getElementById('audio-result');

    analyzeAudioBtn.addEventListener('click', async () => {
        if (!audioInput.files.length) return alert("Please select an audio file!");
        
        const formData = new FormData();
        formData.append('file', audioInput.files[0]);

        showLoading();
        try {
            const res = await fetch(`${API_BASE_URL}/analyze/audio`, {
                method: 'POST',
                body: formData
            });
            if (!res.ok) throw new Error(await res.text());
            
            const data = await res.json();
            renderAudioResult(audioResult, data);
        } catch (error) {
            alert('Error analyzing audio: ' + error.message);
        } finally {
            hideLoading();
        }
    });

    // Image Analysis
    const imageInput = document.getElementById('image-file-input');
    const analyzeImageBtn = document.getElementById('analyze-image-btn');
    const imageResult = document.getElementById('image-result');

    analyzeImageBtn.addEventListener('click', async () => {
        if (!imageInput.files.length) return alert("Please select an image file!");
        
        const formData = new FormData();
        formData.append('file', imageInput.files[0]);

        showLoading();
        try {
            const res = await fetch(`${API_BASE_URL}/analyze/image`, {
                method: 'POST',
                body: formData
            });
            if (!res.ok) throw new Error(await res.text());
            
            const data = await res.json();
            renderImageResult(imageResult, data);
        } catch (error) {
            alert('Error analyzing image: ' + error.message);
        } finally {
            hideLoading();
        }
    });

    // Webcam Logic
    const startCameraBtn = document.getElementById('start-camera-btn');
    const captureImageBtn = document.getElementById('capture-image-btn');
    const webcamVideo = document.getElementById('webcam-video');
    const webcamCanvas = document.getElementById('webcam-canvas');
    let stream = null;

    startCameraBtn.addEventListener('click', async () => {
        try {
            stream = await navigator.mediaDevices.getUserMedia({ video: true });
            webcamVideo.srcObject = stream;
            webcamVideo.style.display = 'block';
            startCameraBtn.style.display = 'none';
            captureImageBtn.style.display = 'inline-block';
        } catch (err) {
            alert("Error accessing camera: " + err.message);
        }
    });

    captureImageBtn.addEventListener('click', async () => {
        webcamCanvas.width = webcamVideo.videoWidth;
        webcamCanvas.height = webcamVideo.videoHeight;
        webcamCanvas.getContext('2d').drawImage(webcamVideo, 0, 0);
        
        webcamCanvas.toBlob(async (blob) => {
            const formData = new FormData();
            formData.append('file', blob, 'webcam_capture.jpg');
            
            showLoading();
            try {
                const res = await fetch(`${API_BASE_URL}/analyze/image`, {
                    method: 'POST',
                    body: formData
                });
                if (!res.ok) throw new Error(await res.text());
                
                const data = await res.json();
                renderImageResult(imageResult, data);
            } catch (error) {
                alert('Error analyzing image: ' + error.message);
            } finally {
                hideLoading();
            }
        }, 'image/jpeg');
    });
});

// UI Helpers
function showLoading() {
    document.getElementById('loading-overlay').classList.remove('hidden');
}

function hideLoading() {
    document.getElementById('loading-overlay').classList.add('hidden');
}

function renderEmotionResult(container, data) {
    if(data.error) {
        container.innerHTML = `<div style="color:red">Error: ${data.error}</div>`;
        container.classList.remove('hidden');
        return;
    }

    const mainEmotion = data.emotion;
    const color = emotionColors[mainEmotion] || '#64748b';
    
    let html = `
        <div class="emotion-card" style="border-top: 4px solid ${color}">
            <div class="emotion-label" style="color: ${color}">${mainEmotion}</div>
            <div class="emotion-conf">${(data.confidence * 100).toFixed(1)}% Confidence</div>
        </div>
        <div class="bars-container">
    `;

    // Sort scores descending
    const sortedScores = Object.entries(data.all_scores).sort((a, b) => b[1] - a[1]);
    
    sortedScores.forEach(([emotion, score]) => {
        const p = (score * 100).toFixed(1);
        const c = emotionColors[emotion] || '#fff';
        html += `
            <div class="bar-row">
                <div class="bar-label">${emotion}</div>
                <div class="bar-track">
                    <div class="bar-fill" style="width: ${p}%; background-color: ${c};"></div>
                </div>
                <div class="bar-value">${p}%</div>
            </div>
        `;
    });

    html += `</div>`;
    container.innerHTML = html;
    container.classList.remove('hidden');
}

function renderYouTubeResult(container, data) {
    const meta = data.metadata;
    const comments = data.comments;

    // Aggregate overall emotion (simplistic approach: most common)
    let counts = {};
    comments.forEach(c => {
        let e = c.emotion_analysis.emotion;
        counts[e] = (counts[e] || 0) + 1;
    });
    
    let topEmotion = 'neutral';
    let max = 0;
    for (let e in counts) {
        if(counts[e] > max) { max = counts[e]; topEmotion = e; }
    }

    const color = emotionColors[topEmotion] || '#64748b';

    let html = `
        <div style="margin-bottom: 20px;">
            <h3 style="color: var(--primary-color);">${meta.video_title}</h3>
            <p style="color: var(--text-secondary); font-size:0.9rem;">Channel: ${meta.channel} | Analyzed ${comments.length} comments</p>
        </div>
        <div class="emotion-card" style="border-top: 4px solid ${color}; padding: 1rem;">
            <p style="color: var(--text-secondary);">Overall Vibe</p>
            <div class="emotion-label" style="color: ${color}">${topEmotion}</div>
        </div>
        <h4>Recent Comments</h4>
        <div class="comment-list">
    `;

    comments.forEach(c => {
        let e = c.emotion_analysis.emotion;
        let cColor = emotionColors[e] || '#fff';
        html += `
            <div class="comment-item" style="border-left-color: ${cColor}">
                <div class="comment-header">
                    <span class="comment-author">@${c.author}</span>
                    <span><i class="fas fa-thumbs-up"></i> ${c.likes}</span>
                </div>
                <div class="comment-text">${c.text}</div>
                <div class="comment-emotion" style="color: ${cColor}; border: 1px solid ${cColor}">
                    ${e} (${(c.emotion_analysis.confidence * 100).toFixed(1)}%)
                </div>
            </div>
        `;
    });

    html += `</div>`;
    container.innerHTML = html;
    container.classList.remove('hidden');
}

function renderAudioResult(container, data) {
    if(data.error) {
        container.innerHTML = `<div style="color:red">Error: ${data.error}</div>`;
        container.classList.remove('hidden');
        return;
    }

    const mainEmotion = data.analysis.emotion;
    const color = emotionColors[mainEmotion] || '#64748b';
    
    let html = `
        <div style="margin-bottom: 20px;">
            <h4 style="color: var(--text-secondary);">Transcribed Text</h4>
            <div class="comment-item" style="border-left-color: ${color}">
                <div class="comment-text">"${data.transcription}"</div>
            </div>
        </div>
        <div class="emotion-card" style="border-top: 4px solid ${color}">
            <div class="emotion-label" style="color: ${color}">${mainEmotion}</div>
            <div class="emotion-conf">${(data.analysis.confidence * 100).toFixed(1)}% Confidence</div>
        </div>
        <div class="bars-container">
    `;

    // Sort scores descending
    const sortedScores = Object.entries(data.analysis.all_scores).sort((a, b) => b[1] - a[1]);
    
    sortedScores.forEach(([emotion, score]) => {
        const p = (score * 100).toFixed(1);
        const c = emotionColors[emotion] || '#fff';
        html += `
            <div class="bar-row">
                <div class="bar-label">${emotion}</div>
                <div class="bar-track">
                    <div class="bar-fill" style="width: ${p}%; background-color: ${c};"></div>
                </div>
                <div class="bar-value">${p}%</div>
            </div>
        `;
    });

    html += `</div>`;
    container.innerHTML = html;
    container.classList.remove('hidden');
}

function renderImageResult(container, data) {
    if(!data.success) {
        container.innerHTML = `<div style="color:red">Error: ${data.error || 'Failed to detect emotion'}</div>`;
        container.classList.remove('hidden');
        return;
    }

    const mainEmotion = data.dominant_emotion;
    const color = emotionColors[mainEmotion] || '#64748b';
    
    let html = `
        <div class="emotion-card" style="border-top: 4px solid ${color}">
            <div class="emotion-label" style="color: ${color}">${mainEmotion}</div>
            <div class="emotion-conf">Dominant Emotion</div>
        </div>
        <div class="bars-container">
    `;

    const sortedScores = Object.entries(data.emotions).sort((a, b) => b[1] - a[1]);
    
    sortedScores.forEach(([emotion, score]) => {
        const p = score.toFixed(1); // DeepFace gives percentages (0-100)
        const c = emotionColors[emotion] || '#fff';
        html += `
            <div class="bar-row">
                <div class="bar-label">${emotion}</div>
                <div class="bar-track">
                    <div class="bar-fill" style="width: ${p}%; background-color: ${c};"></div>
                </div>
                <div class="bar-value">${p}%</div>
            </div>
        `;
    });

    html += `</div>`;
    container.innerHTML = html;
    container.classList.remove('hidden');
}

function renderYtChannelResult(container, data) {
    const meta = data.channel_details;
    const videos = data.videos_data;

    if (!videos || videos.length === 0) {
        container.innerHTML = `<div style="color:red">No videos found or analysis failed.</div>`;
        container.classList.remove('hidden');
        return;
    }

    let html = `
        <div style="margin-bottom: 20px;">
            <h3 style="color: var(--primary-color);">${meta.title}</h3>
            <p style="color: var(--text-secondary); font-size:0.9rem;">
                Subscribers: ${meta.subscriber_count} | Videos Analyzed: ${videos.length}
            </p>
        </div>
    `;

    videos.forEach(v => {
        const title = v.video.title;
        const comments = v.comments || [];
        
        let counts = {};
        comments.forEach(c => {
            let e = c.emotion_analysis.emotion;
            counts[e] = (counts[e] || 0) + 1;
        });
        
        let topEmotion = 'neutral';
        let max = 0;
        for (let e in counts) {
            if(counts[e] > max) { max = counts[e]; topEmotion = e; }
        }

        const color = emotionColors[topEmotion] || '#64748b';

        html += `
            <div style="margin-top: 2rem; border-top: 1px solid rgba(255,255,255,0.1); padding-top: 1rem;">
                <h4 style="color: var(--text-primary); margin-bottom: 0.5rem;">${title}</h4>
                <div class="emotion-card" style="border-top: 4px solid ${color}; padding: 1rem; margin-bottom: 1rem;">
                    <p style="color: var(--text-secondary);">Video Vibe (${comments.length} comments)</p>
                    <div class="emotion-label" style="color: ${color}">${topEmotion}</div>
                </div>
        `;
    });

    container.innerHTML = html;
    container.classList.remove('hidden');
}

function getAuthHeader() {
    const token = localStorage.getItem('mindwatch_token');
    return token ? { 'Authorization': `Bearer ${token}` } : {};
}

async function checkAuthState() {
    const token = localStorage.getItem('mindwatch_token');
    const loginBtn = document.getElementById('login-modal-btn');
    const loggedInUser = document.getElementById('logged-in-user');
    const emailDisplay = document.getElementById('user-email-display');
    
    if(!token) {
        if(loginBtn) loginBtn.classList.remove('hidden');
        if(loggedInUser) loggedInUser.classList.add('hidden');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
            headers: {
                ...getAuthHeader()
            }
        });
        if(response.ok) {
            const data = await response.json();
            if(loginBtn) loginBtn.classList.add('hidden');
            if(loggedInUser) loggedInUser.classList.remove('hidden');
            if(emailDisplay) emailDisplay.textContent = data.name || data.email;
        } else {
            localStorage.removeItem('mindwatch_token');
            if(loginBtn) loginBtn.classList.remove('hidden');
            if(loggedInUser) loggedInUser.classList.add('hidden');
        }
    } catch(e) {
        console.error("Auth check failed", e);
    }
}

function getAuthHeader() {
    const token = localStorage.getItem('mindwatch_token');
    return token ? { 'Authorization': `Bearer ${token}` } : {};
}

async function checkAuthState() {
    const token = localStorage.getItem('mindwatch_token');
    const loginBtn = document.getElementById('login-modal-btn');
    const loggedInUser = document.getElementById('logged-in-user');
    const emailDisplay = document.getElementById('user-email-display');
    
    if(!token) {
        if(loginBtn) loginBtn.classList.remove('hidden');
        if(loggedInUser) loggedInUser.classList.add('hidden');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
            headers: {
                ...getAuthHeader()
            }
        });
        if(response.ok) {
            const data = await response.json();
            if(loginBtn) loginBtn.classList.add('hidden');
            if(loggedInUser) loggedInUser.classList.remove('hidden');
            if(emailDisplay) emailDisplay.textContent = data.name || data.email;
        } else {
            localStorage.removeItem('mindwatch_token');
            if(loginBtn) loginBtn.classList.remove('hidden');
            if(loggedInUser) loggedInUser.classList.add('hidden');
        }
    } catch(e) {
        console.error("Auth check failed", e);
    }
}
