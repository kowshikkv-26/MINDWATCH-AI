"""
Live Stream Chat Analysis Page
Connects to a YouTube Live stream and analyzes chat emotions in real-time.
"""

import streamlit as st
import pandas as pd
import pytchat
import time
from app.services.emotion_analyzer import get_emotion_analyzer
from app.utils.chart_builder import ChartBuilder
from app.session_state import SessionStateManager

def render():
    """Render live chat analysis page"""
    
    st.title("🔴 Live Stream Chat Analysis")
    st.markdown("Analyze the emotions of a YouTube Live Chat in real-time.")
    
    # Input
    col1, col2 = st.columns([3, 1])
    with col1:
        video_id = st.text_input(
            "YouTube Live Video ID (e.g. 5qap5aO4i9A)",
            help="The ID is the part of the URL after 'v=' or 'live/'"
        )
    with col2:
        max_messages = st.number_input("Max Messages to Analyze", min_value=1, max_value=500, value=50, step=1)
        
    start_button = st.button("▶️ Start Live Analysis", type="primary", use_container_width=True)
    stop_button = st.button("⏹️ Stop Analysis", use_container_width=True)
    
    if stop_button:
        st.session_state.live_running = False
        st.success("Analysis stopped.")
        
    if start_button and video_id:
        st.session_state.live_running = True
        run_live_analysis(video_id, max_messages)

def run_live_analysis(video_id, max_messages):
    import re
    # Extract ID if full URL provided
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", video_id)
    clean_id = match.group(1) if match else video_id

    try:
        chat = pytchat.create(video_id=clean_id, interruptable=True)
    except Exception as e:
        st.error(f"❌ Could not connect to Live Chat: {str(e)}")
        return

    if not chat.is_alive():
        st.error("❌ Live stream not found or chat is disabled.")
        return

    st.success(f"✅ Connected to Live Chat for video: {clean_id}")
    
    analyzer = get_emotion_analyzer()
    messages = []
    
    # Layout placeholders
    metrics_placeholder = st.empty()
    chart_placeholder = st.empty()
    table_placeholder = st.empty()
    
    status_text = st.empty()
    status_text.info("Listening for messages...")
    
    while chat.is_alive() and st.session_state.get('live_running', True):
        batch = chat.get()
        for c in batch.sync_items() if batch is not None else []:
            
            # Analyze message
            result = analyzer.analyze_single(c.message)
            if result.get('emotion') == 'error':
                continue
                
            messages.append({
                'author': c.author.name,
                'message': c.message,
                'timestamp': c.datetime,
                'emotion': result['emotion'],
                'confidence': result['confidence']
            })
            
            # Keep only recent messages
            if len(messages) > max_messages:
                messages.pop(0)
                
        # Update UI every batch
        if messages:
            df = pd.DataFrame(messages)
            
            # Metrics
            emotion_counts = df['emotion'].value_counts()
            dominant_emotion = emotion_counts.index[0] if len(emotion_counts) > 0 else 'unknown'
            
            m1, m2, m3 = metrics_placeholder.columns(3)
            m1.metric("Messages Analyzed", len(df))
            m2.metric("Dominant Emotion", dominant_emotion.upper())
            m3.metric("Avg Confidence", f"{df['confidence'].mean():.1%}")
                
            # Chart
            fig = ChartBuilder.create_emotion_bar_chart(
                emotion_counts.to_dict(),
                title="Real-Time Emotion Distribution"
            )
            chart_placeholder.plotly_chart(fig, use_container_width=True, key=f"chart_{time.time()}")
                
            # Table
            table_placeholder.dataframe(
                df.sort_values(by='timestamp', ascending=False).style.format({'confidence': '{:.2%}'}),
                use_container_width=True,
                height=300
            )
                
        time.sleep(2)  # Pause to avoid locking the UI thread entirely
        
    if not st.session_state.get('live_running', True):
        status_text.warning("Analysis stopped by user.")
    else:
        status_text.warning("Live stream has ended.")
