const AssistantView = {
    title: 'MindWatch Assistant',
    currentConversationId: null,
    _requestToken: 0,

    reset() {
        this._requestToken += 1;
        this.currentConversationId = null;
    },

    dispose() {
        this._requestToken += 1;
    },

    render(container) {
        if (!Auth.user) {
            container.innerHTML = `<div style="display:flex; flex-direction:column; align-items:center; justify-content:center; height:100%; text-align:center;"><i class="fas fa-lock" style="font-size:48px; color:var(--surface-2); margin-bottom:var(--space-4);"></i><h2>Sign in to use the Assistant</h2><p style="margin-top:var(--space-2); max-width:400px; color:var(--text-muted);">The MindWatch Assistant provides a private space to reflect on your emotional patterns securely.</p><button class="btn btn-primary" style="margin-top:var(--space-5);" onclick="Auth.showModal()">Sign In</button></div>`;
            return;
        }

        container.innerHTML = `
            <div class="chat-layout" style="height:calc(100vh - 120px); gap:var(--space-4);">
                <div class="card chat-history" style="display:flex; flex-direction:column; padding:var(--space-4); overflow-y:auto;" id="chat-history-sidebar">
                    <button class="btn btn-primary" style="margin-bottom:var(--space-4); width:100%;" onclick="AssistantView.startNewConversation()"><i class="fas fa-plus"></i> New Chat</button>
                    <div id="convo-list" style="display:flex; flex-direction:column; gap:8px;"><small style="color:var(--text-muted);">Loading history...</small></div>
                </div>
                <div class="card" style="flex:1; display:flex; flex-direction:column; padding:0; position:relative; min-width:0;">
                    <div style="padding:var(--space-4); border-bottom:1px solid var(--border); display:flex; justify-content:space-between; align-items:center; background:var(--surface-1);"><div><h3 style="margin-bottom:2px;">MindWatch Assistant</h3><p style="font-size:12px; color:var(--text-muted);">A private space to reflect on your patterns.</p></div><button class="btn btn-ghost" id="delete-convo-btn" style="color:var(--danger); display:none;" onclick="AssistantView.deleteCurrentConversation()" aria-label="Delete conversation"><i class="fas fa-trash"></i></button></div>
                    <div id="chat-messages" style="flex:1; overflow-y:auto; padding:var(--space-4); display:flex; flex-direction:column; gap:var(--space-4); scroll-behavior:smooth;"><div style="text-align:center; margin:auto; color:var(--text-muted); max-width:400px;"><i class="fas fa-robot" style="font-size:48px; color:var(--surface-2); margin-bottom:16px;"></i><h4>How can I help you reflect today?</h4><div style="display:flex; flex-wrap:wrap; gap:8px; justify-content:center; margin-top:24px;"><button class="badge badge-primary" style="cursor:pointer; border:none; padding:8px 12px;" onclick="AssistantView.sendPrompt('How has my mood changed this week?')">How has my mood changed this week?</button><button class="badge badge-primary" style="cursor:pointer; border:none; padding:8px 12px;" onclick="AssistantView.sendPrompt('What topics appear most often in my journal?')">What topics appear most often?</button><button class="badge badge-primary" style="cursor:pointer; border:none; padding:8px 12px;" onclick="AssistantView.sendPrompt('What patterns do you notice around stress?')">Patterns around stress?</button></div></div></div>
                    <div id="typing-indicator" style="display:none; padding:12px 24px; color:var(--text-muted); font-size:12px; font-style:italic;">Assistant is typing...</div>
                    <div style="padding:var(--space-4); border-top:1px solid var(--border); background:var(--surface-1);"><form id="chat-form" style="display:flex; gap:12px;"><input type="text" id="chat-input" class="input-field" placeholder="Ask anything about your recent patterns..." style="flex:1; padding:12px; border-radius:var(--radius-full);" autocomplete="off" required maxlength="1000"><button type="submit" class="btn btn-primary" style="border-radius:var(--radius-full); width:48px; height:48px; padding:0;" id="chat-send-btn"><i class="fas fa-paper-plane"></i></button></form></div>
                </div>
            </div>
        `;
        document.getElementById('chat-form')?.addEventListener('submit', event => this.handleSendMessage(event));
        this.loadConversations();
    },

    startNewConversation() {
        this.currentConversationId = null;
        this.renderMessages([]);
        const button = document.getElementById('delete-convo-btn');
        if (button) button.style.display = 'none';
        this.highlightActiveConvo();
    },

    async loadConversations(loadSelected = true) {
        const token = ++this._requestToken;
        const listElement = document.getElementById('convo-list');
        if (!listElement) return;
        try {
            const list = await ApiClient.get('/api/assistant/conversations');
            if (token !== this._requestToken || !listElement.isConnected) return;
            if (!list.length) {
                this.currentConversationId = null;
                listElement.innerHTML = '<small style="color:var(--text-muted);">No past conversations</small>';
                return;
            }
            if (this.currentConversationId && !list.some(item => item.id === this.currentConversationId)) this.currentConversationId = null;
            listElement.innerHTML = list.map(conversation => `<div class="convo-item ${this.currentConversationId === conversation.id ? 'active' : ''}" data-id="${conversation.id}" onclick="AssistantView.loadConversation(${conversation.id})" style="padding:10px; border-radius:6px; cursor:pointer; font-size:13px; color:var(--text-main); display:flex; flex-direction:column; gap:4px;"><div style="font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(conversation.title || 'New Conversation')}</div><div style="font-size:11px; color:var(--text-muted);">${escapeHtml(new Date(conversation.updated_at).toLocaleDateString())}</div></div>`).join('');
            this.highlightActiveConvo();
            if (loadSelected && this.currentConversationId) await this.loadConversation(this.currentConversationId);
        } catch (error) {
            if (listElement.isConnected) listElement.innerHTML = `<small style="color:var(--danger);">${escapeHtml(error.message || 'Unable to load history.')}</small>`;
        }
    },

    highlightActiveConvo() {
        document.querySelectorAll('.convo-item').forEach(element => {
            const active = Number(element.dataset.id) === this.currentConversationId;
            element.classList.toggle('active', active);
            element.style.background = active ? 'rgba(124, 92, 252, 0.16)' : 'transparent';
            element.style.borderLeft = active ? '3px solid var(--primary)' : 'none';
        });
    },

    async loadConversation(id) {
        const token = ++this._requestToken;
        this.currentConversationId = id;
        this.highlightActiveConvo();
        const button = document.getElementById('delete-convo-btn');
        if (button) button.style.display = 'block';
        const messagesElement = document.getElementById('chat-messages');
        if (!messagesElement) return;
        messagesElement.innerHTML = '<div style="text-align:center; padding:20px; color:var(--text-muted);">Loading messages...</div>';
        try {
            const conversation = await ApiClient.get(`/api/assistant/conversations/${id}`);
            if (token !== this._requestToken || this.currentConversationId !== id || !messagesElement.isConnected) return;
            this.renderMessages(conversation.messages || []);
        } catch (error) {
            if (messagesElement.isConnected) messagesElement.innerHTML = `<div style="text-align:center; padding:20px; color:var(--danger);">${escapeHtml(error.message || 'Failed to load conversation.')}</div>`;
        }
    },

    async deleteCurrentConversation() {
        if (!this.currentConversationId || !confirm('Are you sure you want to delete this conversation?')) return;
        try {
            await ApiClient.delete(`/api/assistant/conversations/${this.currentConversationId}`);
            this.startNewConversation();
            await this.loadConversations();
        } catch (error) {
            alert(error.message || 'Failed to delete conversation.');
        }
    },

    renderMessages(messages) {
        const element = document.getElementById('chat-messages');
        if (!element) return;
        if (!messages?.length) {
            element.innerHTML = '<div style="text-align:center; margin:auto; color:var(--text-muted); max-width:400px;"><i class="fas fa-robot" style="font-size:48px; color:var(--surface-2); margin-bottom:16px;"></i><h4>How can I help you reflect today?</h4></div>';
            return;
        }
        element.innerHTML = messages.map(message => this.createMessageHtml(message.role, message.content, message.context)).join('');
        this.scrollToBottom();
    },

    createMessageHtml(role, content, context = null) {
        const safeContent = escapeHtml(content).replace(/\n/g, '<br>');
        if (role === 'user') return `<div style="align-self:flex-end; background:linear-gradient(135deg, #7C5CFC, #5B6CF9); color:#FFFFFF; padding:12px 16px; border-radius:18px 18px 0 18px; max-width:80%; font-size:15px; line-height:1.5;">${safeContent}</div>`;
        let contextHtml = '';
        if (context?.period) {
            const topics = Array.isArray(context.top_topics) ? context.top_topics : [];
            contextHtml = `<div style="margin-top:12px; border-top:1px solid rgba(196, 181, 253, 0.18); padding-top:8px;"><details style="font-size:11px; color:var(--text-secondary); cursor:pointer;"><summary style="outline:none;">Data Used (Based on last ${escapeHtml(context.period)})</summary><div style="margin-top:6px; padding-left:12px;">- ${escapeHtml(context.journal_count ?? 0)} journal entries<br>- Average Sentiment: ${escapeHtml(context.average_sentiment ?? 0)}<br>- Dominant Emotion: ${escapeHtml(context.dominant_emotion || 'unknown')}<br>- Stress Level: ${escapeHtml(context.stress_level || 'unknown')}<br>- Top Topics: ${escapeHtml(topics.join(', ') || 'None')}</div></details></div>`;
        }
        return `<div style="align-self:flex-start; background:var(--surface-2); color:var(--text-main); padding:12px 16px; border-radius:18px 18px 18px 0; max-width:80%; font-size:15px; line-height:1.5; border:1px solid var(--border);">${safeContent}${contextHtml}</div>`;
    },

    appendMessage(role, content, context = null) {
        const element = document.getElementById('chat-messages');
        if (!element) return;
        if (element.querySelector('.fa-robot')) element.innerHTML = '';
        element.insertAdjacentHTML('beforeend', this.createMessageHtml(role, content, context));
        this.scrollToBottom();
    },

    scrollToBottom() {
        const element = document.getElementById('chat-messages');
        if (element) element.scrollTop = element.scrollHeight;
    },

    sendPrompt(text) {
        const input = document.getElementById('chat-input');
        if (input) { input.value = text; this.handleSendMessage({ preventDefault() {} }); }
    },

    async handleSendMessage(event) {
        event?.preventDefault();
        const input = document.getElementById('chat-input');
        const button = document.getElementById('chat-send-btn');
        const indicator = document.getElementById('typing-indicator');
        if (!input || !button || !indicator) return;
        const message = input.value.trim();
        if (!message) return;
        const requestToken = this._requestToken;
        const conversationAtStart = this.currentConversationId;
        input.value = '';
        input.disabled = true;
        button.disabled = true;
        this.appendMessage('user', message);
        indicator.style.display = 'block';
        try {
            const payload = { message };
            if (conversationAtStart) payload.conversation_id = conversationAtStart;
            const response = await ApiClient.post('/api/assistant/chat', payload);
            if (requestToken !== this._requestToken || this.currentConversationId !== conversationAtStart && conversationAtStart !== null) return;
            if (!conversationAtStart) {
                this.currentConversationId = response.conversation_id;
                await this.loadConversations(false);
            }
            indicator.style.display = 'none';
            this.appendMessage('assistant', response.message, response.context_used);
        } catch (error) {
            if (requestToken === this._requestToken && indicator.isConnected) {
                indicator.style.display = 'none';
                this.appendMessage('assistant', `Error: ${error.message || 'Unable to reach assistant.'}`);
            }
        } finally {
            if (input.isConnected) input.disabled = false;
            if (button.isConnected) button.disabled = false;
            if (input.isConnected) input.focus();
        }
    }
};
