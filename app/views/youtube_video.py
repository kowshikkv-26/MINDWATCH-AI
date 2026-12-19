"""
YouTube Video Analysis Page
Analyzes emotions in comments from a single YouTube video
"""

import streamlit as st
import pandas as pd
from app.services.youtube_service import YouTubeService
from app.services.emotion_analyzer import get_emotion_analyzer
from app.utils.text_processor import TextProcessor
from app.utils.batch_processor import BatchProcessor
from app.utils.chart_builder import ChartBuilder
from app.utils.export_utils import ExportUtils
from app.session_state import SessionStateManager
from app.config import APIConfig, LimitsConfig
from datetime import datetime


def render():
    """Render YouTube video analysis page"""
    
    st.title("🎥 YouTube Video Analysis")
    st.markdown("Analyze emotions in comments from a YouTube video")
    
    # Check API key
    if not APIConfig.YOUTUBE_API_KEY:
        st.error("❌ YouTube API key not configured. Please add it to your .env file.")
        st.info("Get your API key from [Google Cloud Console](https://console.cloud.google.com/)")
        return
    
    # Initialize service
    youtube_service = YouTubeService()
    
    # Validate connection
    if not youtube_service.validate_connection():
        st.error("❌ Failed to connect to YouTube API. Check your API key.")
        return
    else:
        SessionStateManager.set_api_status('youtube', True)
    
    # Input section
    st.markdown("---")
    col1, col2 = st.columns([3, 1])
    
    with col1:
        video_input = st.text_input(
            "YouTube Video URL or ID:",
            placeholder="https://www.youtube.com/watch?v=VIDEO_ID or VIDEO_ID",
            key="youtube_video_input"
        )
    
    with col2:
        max_comments = st.number_input(
            "Max comments:",
            min_value=10,
            max_value=LimitsConfig.MAX_COMMENTS_PER_VIDEO,
            value=min(100, LimitsConfig.MAX_COMMENTS_PER_VIDEO),
            step=10
        )
    
    # Options
    col1, col2 = st.columns(2)
    with col1:
        clean_text = st.checkbox("Clean comments", value=True, key="yt_clean")
    with col2:
        remove_duplicates = st.checkbox("Remove duplicates", value=True, key="yt_dedup")
    
    analyze_button = st.button("🔍 Analyze Video Comments", type="primary", use_container_width=True)
    
    if analyze_button and video_input.strip():
        # Extract video ID
        video_id = YouTubeService.extract_video_id(video_input)
        
        if not video_id:
            st.error("❌ Invalid YouTube video URL or ID")
            return
        
        with st.spinner("Fetching video details..."):
            try:
                # Get video details
                video_details = youtube_service.get_video_details(video_id)
                
                if not video_details:
                    st.error("❌ Video not found or inaccessible")
                    return
                
                # Display video info
                st.success("✅ Video found!")
                
                with st.expander("📹 Video Information", expanded=True):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"**Title:** {video_details['title']}")
                        st.markdown(f"**Channel:** {video_details['channel']}")
                        st.markdown(f"**Views:** {video_details['view_count']:,}")
                    
                    with col2:
                        st.markdown(f"**Likes:** {video_details['like_count']:,}")
                        st.markdown(f"**Comments:** {video_details['comment_count']:,}")
                        st.markdown(f"**Published:** {video_details['published_at'][:10]}")
                
                # Fetch comments
                st.markdown("---")
                with st.spinner(f"Fetching up to {max_comments} comments..."):
                    
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    def fetch_progress(current, total):
                        progress = min(current / total, 1.0)
                        progress_bar.progress(progress)
                        status_text.text(f"Fetching comments: {current}/{total}")
                    
                    comments, metadata = youtube_service.get_video_comments(
                        video_id,
                        max_results=max_comments,
                        progress_callback=fetch_progress
                    )
                    
                    progress_bar.empty()
                    status_text.empty()
                
                if not comments:
                    st.warning("⚠️ No comments found for this video")
                    return
                
                st.success(f"✅ Fetched {len(comments)} comments")
                
                # Extract comment texts
                comment_texts = [c['text'] for c in comments]
                
                # Process texts
                with st.spinner("Processing comments..."):
                    processed_texts = TextProcessor.process_batch(
                        comment_texts,
                        clean=clean_text,
                        remove_duplicates=remove_duplicates,
                        filter_short=True,
                        min_length=3
                    )
                
                if not processed_texts:
                    st.error("❌ No valid comments after processing")
                    return
                
                st.info(f"📊 Analyzing {len(processed_texts)} comments...")
                
                # Get analyzer
                analyzer = get_emotion_analyzer()
                
                # Load model if not loaded
                if not SessionStateManager.is_model_loaded():
                    with st.spinner("Loading emotion model..."):
                        analyzer.load_model()
                        SessionStateManager.set_model_loaded(True)
                
                # Analyze emotions
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                def analyze_progress(current, total):
                    progress = current / total
                    progress_bar.progress(progress)
                    status_text.text(f"Analyzing emotions: {current}/{total}")
                
                results = analyzer.analyze_batch(
                    processed_texts,
                    progress_callback=analyze_progress
                )
                
                progress_bar.empty()
                status_text.empty()
                
                # Create DataFrame
                df = BatchProcessor.create_dataframe_from_results(
                    processed_texts,
                    results,
                    metadata={
                        'video_id': video_id,
                        'video_title': video_details['title'],
                        'channel': video_details['channel']
                    }
                )
                
                # Store results
                analysis_id = f"youtube_{video_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                SessionStateManager.add_analysis_result('youtube_video', {
                    'id': analysis_id,
                    'data': df,
                    'metadata': {
                        'video_id': video_id,
                        'video_title': video_details['title'],
                        'channel': video_details['channel'],
                        'total_comments': len(df)
                    }
                })
                SessionStateManager.add_dataframe_history('youtube_video', analysis_id, df, video_details['title'])
                
                # Display results
                st.markdown("---")
                st.success("✅ Analysis complete!")
                
                # Summary metrics
                col1, col2, col3, col4 = st.columns(4)
                
                emotion_counts = df['emotion'].value_counts()
                dominant_emotion = emotion_counts.index[0] if len(emotion_counts) > 0 else 'unknown'
                
                with col1:
                    st.metric("Comments Analyzed", len(df))
                with col2:
                    st.metric("Dominant Emotion", dominant_emotion.upper())
                with col3:
                    st.metric("Avg Confidence", f"{df['confidence'].mean():.1%}")
                with col4:
                    st.metric("Unique Emotions", len(emotion_counts))
                
                # Visualizations
                st.markdown("---")
                st.subheader("📊 Emotion Analysis")
                
                tab1, tab2, tab3 = st.tabs(["Distribution", "Trends", "Details"])
                
                with tab1:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        fig_bar = ChartBuilder.create_emotion_bar_chart(
                            emotion_counts.to_dict(),
                            title="Comment Emotion Distribution"
                        )
                        st.plotly_chart(fig_bar, use_container_width=True)
                    
                    with col2:
                        fig_pie = ChartBuilder.create_emotion_pie_chart(
                            emotion_counts.to_dict(),
                            title="Emotion Proportions"
                        )
                        st.plotly_chart(fig_pie, use_container_width=True)
                
                with tab2:
                    fig_conf = ChartBuilder.create_confidence_histogram(
                        df,
                        title="Confidence Score Distribution"
                    )
                    st.plotly_chart(fig_conf, use_container_width=True)
                    
                    # Top emotions by confidence
                    st.subheader("High Confidence Comments")
                    top_confident = df.nlargest(10, 'confidence')[['text', 'emotion', 'confidence']]
                    st.dataframe(
                        top_confident.style.format({'confidence': '{:.2%}'}),
                        use_container_width=True,
                        hide_index=True
                    )
                
                with tab3:
                    # Emotion breakdown
                    for emotion in emotion_counts.index[:5]:  # Top 5 emotions
                        with st.expander(f"{emotion.upper()} - {emotion_counts[emotion]} comments"):
                            emotion_df = df[df['emotion'] == emotion].head(5)
                            for _, row in emotion_df.iterrows():
                                st.markdown(f"- *{row['text'][:200]}{'...' if len(row['text']) > 200 else ''}* `({row['confidence']:.1%})`")
                
                # Full data table
                st.markdown("---")
                st.subheader("📋 All Comments")
                
                display_df = df[['text', 'emotion', 'confidence']].copy()
                st.dataframe(
                    display_df.style.format({'confidence': '{:.2%}'}),
                    use_container_width=True,
                    height=400
                )
                
                # Export options
                st.markdown("---")
                st.subheader("💾 Export Results")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    csv_data = ExportUtils.to_csv(df)
                    st.download_button(
                        "📄 Download CSV",
                        csv_data,
                        file_name=ExportUtils.generate_filename(f"youtube_{video_id}", "csv"),
                        mime="text/csv",
                        use_container_width=True
                    )
                
                with col2:
                    json_data = ExportUtils.to_json(df)
                    st.download_button(
                        "📋 Download JSON",
                        json_data,
                        file_name=ExportUtils.generate_filename(f"youtube_{video_id}", "json"),
                        mime="application/json",
                        use_container_width=True
                    )
                
                with col3:
                    excel_data = ExportUtils.to_excel(df)
                    st.download_button(
                        "📊 Download Excel",
                        excel_data,
                        file_name=ExportUtils.generate_filename(f"youtube_{video_id}", "xlsx"),
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                import traceback
                st.code(traceback.format_exc())