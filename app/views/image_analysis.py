"""
Image Emotion Analysis Page
Handles image upload, webcam capture, and facial emotion detection.
"""

import streamlit as st
import pandas as pd
from app.services.image_processor import ImageProcessor
from app.utils.chart_builder import ChartBuilder
from app.session_state import SessionStateManager
from PIL import Image
import os

def render():
    """Render the image analysis page"""
    
    st.title("📸 Image & Facial Emotion Analysis")
    st.markdown("Upload a photo or take a picture to detect facial emotions.")
    
    # Input options
    tab1, tab2 = st.tabs(["📁 Upload Image", "📷 Take Picture"])
    
    image_file = None
    
    with tab1:
        uploaded_file = st.file_uploader("Choose an image", type=['jpg', 'jpeg', 'png'])
        if uploaded_file:
            image_file = uploaded_file
            
    with tab2:
        camera_file = st.camera_input("Take a picture")
        if camera_file:
            image_file = camera_file
            
    if image_file:
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.image(image_file, caption="Input Image", use_container_width=True)
            
        with col2:
            if st.button("🔍 Analyze Face", type="primary", use_container_width=True):
                with st.spinner("Detecting face and analyzing emotion..."):
                    
                    # Save temporarily for DeepFace
                    temp_path = f"temp_{image_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(image_file.getbuffer())
                        
                    try:
                        processor = ImageProcessor()
                        result = processor.detect_emotion(temp_path)
                        
                        if not result.get('success', False):
                            st.error(result.get('error', 'Failed to detect emotion.'))
                        else:
                            # Display Results
                            st.subheader("📊 Results")
                            
                            st.metric(
                                "Dominant Emotion", 
                                result['dominant_emotion'].upper(),
                                f"Confidence: {result['confidence']:.1%}"
                            )
                            
                            # Standardize emotion dict
                            emotions = result['emotions']
                            # Convert to format ChartBuilder expects
                            scores = {k: v/100.0 for k, v in emotions.items()}
                            
                            fig = ChartBuilder.create_emotion_bar_chart(
                                scores,
                                title="Facial Emotion Distribution"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                            
                            # Save to shared history and final-report data.
                            image_df = pd.DataFrame([{
                                'text': image_file.name,
                                'emotion': result['dominant_emotion'],
                                'confidence': result.get('confidence', 0.0)
                            }])
                            SessionStateManager.add_history_item({
                                'type': 'image',
                                'filename': image_file.name,
                                'dominant_emotion': result['dominant_emotion'],
                                'scores': scores,
                                'data': image_df
                            })
                            
                    finally:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
