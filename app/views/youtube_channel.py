"""
YouTube Channel Analysis Page
Analyzes emotions across multiple videos from a YouTube channel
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
    """Render YouTube channel analysis page"""
    
    st.title("📺 YouTube Channel Analysis")
    st.markdown("Analyze emotions across multiple videos from a YouTube channel")
    
    # Check API key
    if not APIConfig.YOUTUBE_API_KEY:
        st.error("❌ YouTube API key not configured. Please add it to your .env file.")
        return
    
    # Initialize service
    youtube_service = YouTubeService()
    
    if not youtube_service.validate_connection():
        st.error("❌ Failed to connect to YouTube API. Check your API key.")
        return
    else:
        SessionStateManager.set_api_status('youtube', True)
    
    # Input section
    st.markdown("---")
    col1, col2 = st.columns([3, 1])
    
    with col1:
        channel_input = st.text_input(
            "YouTube Channel URL or ID:",
            placeholder="https://www.youtube.com/@channelname or UC...",
            key="youtube_channel_input"
        )
    
    with col2:
        max_videos = st.number_input(
            "Max videos:",
            min_value=1,
            max_value=LimitsConfig.MAX_VIDEOS_PER_CHANNEL,
            value=min(10, LimitsConfig.MAX_VIDEOS_PER_CHANNEL),
            step=1
        )
    
    col1, col2, col3 = st.columns(3)
    with col1:
        comments_per_video = st.number_input(
            "Comments per video:",
            min_value=10,
            max_value=LimitsConfig.MAX_COMMENTS_PER_VIDEO,
            value=50,
            step=10
        )
    with col2:
        clean_text = st.checkbox("Clean comments", value=True, key="ytc_clean")
    with col3:
        remove_duplicates = st.checkbox("Remove duplicates", value=True, key="ytc_dedup")
    
    analyze_button = st.button("🔍 Analyze Channel", type="primary", use_container_width=True)
    
    if analyze_button and channel_input.strip():
        # Extract channel ID
        channel_id = YouTubeService.extract_channel_id(channel_input)
        
        if not channel_id:
            # Try as direct input
            channel_id = channel_input.strip()
        
        with st.spinner("Fetching channel details..."):
            try:
                # Get channel details
                channel_details = youtube_service.get_channel_details(channel_id)
                
                if not channel_details:
                    st.error("❌ Channel not found. Try using the channel ID (starts with UC...)")
                    return
                
                st.success("✅ Channel found!")
                
                with st.expander("📺 Channel Information", expanded=True):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"**Channel:** {channel_details['title']}")
                        st.markdown(f"**Subscribers:** {channel_details['subscriber_count']:,}")
                    
                    with col2:
                        st.markdown(f"**Total Videos:** {channel_details['video_count']:,}")
                        st.markdown(f"**Total Views:** {channel_details['view_count']:,}")
                
                # Fetch videos
                st.markdown("---")
                with st.spinner(f"Fetching up to {max_videos} videos..."):
                    videos = youtube_service.get_channel_videos(channel_id, max_results=max_videos)
                
                if not videos:
                    st.warning("⚠️ No videos found for this channel")
                    return
                
                st.success(f"✅ Found {len(videos)} videos")
                
                # Process each video
                all_comments = []
                video_emotions = {}
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for idx, video in enumerate(videos):
                    video_id = video['id']
                    video_title = video['title']
                    
                    status_text.text(f"Processing video {idx + 1}/{len(videos)}: {video_title[:50]}...")
                    
                    try:
                        # Get comments for this video
                        comments, _ = youtube_service.get_video_comments(
                            video_id,
                            max_results=comments_per_video,
                            progress_callback=None
                        )
                        
                        if comments:
                            # Add video metadata to each comment
                            for comment in comments:
                                comment['video_id'] = video_id
                                comment['video_title'] = video_title
                            
                            all_comments.extend(comments)
                        
                    except Exception as e:
                        st.warning(f"⚠️ Skipped video: {video_title[:50]} - {str(e)}")
                    
                    progress_bar.progress((idx + 1) / len(videos))
                
                progress_bar.empty()
                status_text.empty()
                
                if not all_comments:
                    st.warning("⚠️ No comments fetched from any videos")
                    return
                
                st.info(f"📊 Fetched {len(all_comments)} total comments from {len(videos)} videos")
                
                # Extract and process texts
                comment_texts = [c['text'] for c in all_comments]
                
                with st.spinner("Processing comments..."):
                    processed_texts = TextProcessor.process_batch(
                        comment_texts,
                        clean=clean_text,
                        remove_duplicates=remove_duplicates,
                        filter_short=True
                    )
                
                if not processed_texts:
                    st.error("❌ No valid comments after processing")
                    return
                
                # Get analyzer
                analyzer = get_emotion_analyzer()
                
                if not SessionStateManager.is_model_loaded():
                    with st.spinner("Loading emotion model..."):
                        analyzer.load_model()
                        SessionStateManager.set_model_loaded(True)
                
                # Analyze emotions
                st.info(f"🔍 Analyzing {len(processed_texts)} comments...")
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                def analyze_progress(current, total):
                    progress_bar.progress(current / total)
                    status_text.text(f"Analyzing: {current}/{total}")
                
                results = analyzer.analyze_batch(
                    processed_texts,
                    progress_callback=analyze_progress
                )
                
                progress_bar.empty()
                status_text.empty()
                
                # Create main DataFrame
                df = BatchProcessor.create_dataframe_from_results(
                    processed_texts,
                    results,
                    metadata={
                        'channel_id': channel_id,
                        'channel_name': channel_details['title']
                    }
                )
                
                # Add video information
                video_map = {c['text']: c['video_title'] for c in all_comments}
                df['video_title'] = df['text'].map(lambda x: video_map.get(x, 'Unknown'))
                
                # Store results
                analysis_id = f"channel_{channel_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                SessionStateManager.add_analysis_result('youtube_channel', {
                    'id': analysis_id,
                    'data': df,
                    'metadata': {
                        'channel_id': channel_id,
                        'channel_name': channel_details['title'],
                        'total_videos': len(videos),
                        'total_comments': len(df)
                    }
                })
                SessionStateManager.add_dataframe_history('youtube_channel', analysis_id, df, channel_details['title'])
                
                # Display results
                st.markdown("---")
                st.success("✅ Channel analysis complete!")
                
                # Overall summary
                col1, col2, col3, col4 = st.columns(4)
                
                emotion_counts = df['emotion'].value_counts()
                dominant_emotion = emotion_counts.index[0] if len(emotion_counts) > 0 else 'unknown'
                
                with col1:
                    st.metric("Videos Analyzed", len(videos))
                with col2:
                    st.metric("Total Comments", len(df))
                with col3:
                    st.metric("Dominant Emotion", dominant_emotion.upper())
                with col4:
                    st.metric("Avg Confidence", f"{df['confidence'].mean():.1%}")
                
                # Visualizations
                st.markdown("---")
                st.subheader("📊 Channel-Wide Analysis")
                
                tab1, tab2, tab3 = st.tabs(["Overall Emotions", "Per-Video Analysis", "Detailed Data"])
                
                with tab1:
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        fig_bar = ChartBuilder.create_emotion_bar_chart(
                            emotion_counts.to_dict(),
                            title="Channel Emotion Distribution"
                        )
                        st.plotly_chart(fig_bar, use_container_width=True)
                    
                    with col2:
                        fig_pie = ChartBuilder.create_emotion_pie_chart(
                            emotion_counts.to_dict(),
                            title="Emotion Proportions"
                        )
                        st.plotly_chart(fig_pie, use_container_width=True)
                    
                    # Confidence distribution
                    fig_conf = ChartBuilder.create_confidence_histogram(
                        df,
                        title="Confidence Distribution Across Channel"
                    )
                    st.plotly_chart(fig_conf, use_container_width=True)
                
                with tab2:
                    # Per-video emotion breakdown
                    st.subheader("Emotion Analysis by Video")
                    
                    video_stats = []
                    for video_title in df['video_title'].unique():
                        video_df = df[df['video_title'] == video_title]
                        video_emotions = video_df['emotion'].value_counts()
                        dominant = video_emotions.index[0] if len(video_emotions) > 0 else 'unknown'
                        
                        video_stats.append({
                            'Video Title': video_title[:60] + '...' if len(video_title) > 60 else video_title,
                            'Comments': len(video_df),
                            'Dominant Emotion': dominant.upper(),
                            'Avg Confidence': f"{video_df['confidence'].mean():.1%}"
                        })
                    
                    video_stats_df = pd.DataFrame(video_stats)
                    st.dataframe(video_stats_df, use_container_width=True, hide_index=True)
                    
                    # Comparison chart
                    if len(df['video_title'].unique()) <= 10:
                        video_emotion_data = {}
                        for video_title in df['video_title'].unique()[:10]:
                            video_df = df[df['video_title'] == video_title]
                            video_emotion_data[video_title[:30]] = video_df['emotion'].value_counts().to_dict()
                        
                        fig_comp = ChartBuilder.create_comparison_chart(
                            video_emotion_data,
                            title="Emotion Comparison Across Videos"
                        )
                        st.plotly_chart(fig_comp, use_container_width=True)
                
                with tab3:
                    st.subheader("All Comments Data")
                    
                    display_df = df[['video_title', 'text', 'emotion', 'confidence']].copy()
                    st.dataframe(
                        display_df.style.format({'confidence': '{:.2%}'}),
                        use_container_width=True,
                        height=400
                    )
                
                # Export
                st.markdown("---")
                st.subheader("💾 Export Channel Analysis")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    csv_data = ExportUtils.to_csv(df)
                    st.download_button(
                        "📄 Download CSV",
                        csv_data,
                        file_name=ExportUtils.generate_filename(f"channel_{channel_details['title']}", "csv"),
                        mime="text/csv",
                        use_container_width=True
                    )
                
                with col2:
                    json_data = ExportUtils.to_json(df)
                    st.download_button(
                        "📋 Download JSON",
                        json_data,
                        file_name=ExportUtils.generate_filename(f"channel_{channel_details['title']}", "json"),
                        mime="application/json",
                        use_container_width=True
                    )
                
                with col3:
                    excel_data = ExportUtils.to_excel(df)
                    st.download_button(
                        "📊 Download Excel",
                        excel_data,
                        file_name=ExportUtils.generate_filename(f"channel_{channel_details['title']}", "xlsx"),
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                import traceback
                st.code(traceback.format_exc())