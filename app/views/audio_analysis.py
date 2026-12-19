"""
Audio Emotion Analysis Page
Handles audio upload, transcription, and emotion detection.
"""

import streamlit as st
import pandas as pd
from app.services.audio_processor import AudioProcessor
from app.services.emotion_analyzer import get_emotion_analyzer
from app.utils.chart_builder import ChartBuilder
from app.session_state import SessionStateManager

def render():
    """Render the audio analysis page"""
    
    st.title("🎤 Audio Emotion Analysis")
    st.markdown("Upload an audio file to transcribe it and detect emotions from the speech.")
    
    # File uploader
    uploaded_file = st.file_uploader(
        "Upload audio file (WAV, MP3, OGG)", 
        type=['wav', 'mp3', 'ogg']
    )
    
    if uploaded_file:
        # Display audio player
        st.audio(uploaded_file)
        
        if st.button("🔍 Analyze Audio", type="primary", use_container_width=True):
            with st.spinner("Processing audio... This may take a moment."):
                
                # Save uploaded file temporarily
                temp_path = f"temp_{uploaded_file.name}"
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                try:
                    # 1. Transcribe audio
                    audio_processor = AudioProcessor()
                    st.info("Transcribing audio to text...")
                    transcription = audio_processor.transcribe_audio(temp_path)
                    
                    if transcription.startswith("[Error"):
                        st.error(transcription)
                        return
                        
                    # Display transcription
                    st.markdown("### 📝 Transcription")
                    st.write(f"> *{transcription}*")
                    
                    # 2. Analyze emotion
                    st.info("Analyzing emotional content...")
                    analyzer = get_emotion_analyzer()
                    result = analyzer.analyze_single(transcription)
                    
                    if result.get('emotion') == 'error':
                        st.error(f"Analysis failed: {result.get('error', 'Unknown error')}")
                        return
                        
                    # Display Results
                    st.markdown("---")
                    st.subheader("📊 Emotion Analysis Results")
                    
                    col1, col2 = st.columns([1, 2])
                    
                    with col1:
                        st.metric(
                            "Dominant Emotion", 
                            result['emotion'].upper(),
                            f"Confidence: {result['confidence']:.1%}"
                        )
                        
                        # Generate simple dataframe for the table
                        emotions_df = pd.DataFrame(
                            list(result['all_scores'].items()),
                            columns=['Emotion', 'Score']
                        ).sort_values('Score', ascending=False)
                        
                        st.dataframe(
                            emotions_df.style.format({'Score': '{:.2%}'}),
                            hide_index=True,
                            use_container_width=True
                        )
                        
                    with col2:
                        fig = ChartBuilder.create_emotion_bar_chart(
                            result['all_scores'],
                            title="Emotion Distribution"
                        )
                        st.plotly_chart(fig, use_container_width=True)
                        
                    # Save to shared history and final-report data.
                    audio_df = pd.DataFrame([{
                        'text': transcription,
                        'emotion': result['emotion'],
                        'confidence': result['confidence']
                    }])
                    SessionStateManager.add_history_item({
                        'type': 'audio',
                        'filename': uploaded_file.name,
                        'transcription': transcription,
                        'dominant_emotion': result['emotion'],
                        'scores': result['all_scores'],
                        'data': audio_df
                    })
                    
                finally:
                    # Clean up temp file
                    import os
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
