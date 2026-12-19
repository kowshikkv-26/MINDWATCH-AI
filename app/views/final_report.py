"""
Final Report Page
Aggregated multi-platform emotion analysis report
"""

import streamlit as st
import pandas as pd
from app.session_state import SessionStateManager
from app.utils.chart_builder import ChartBuilder
from app.utils.export_utils import ExportUtils
from app.config import ModelConfig
from datetime import datetime


def render():
    """Render final aggregated report page"""
    
    st.title("📊 Final Report - Multi-Platform Analysis")
    st.markdown("Comprehensive emotion analysis across all platforms")
    
    # Get all results
    all_results = SessionStateManager.get_analysis_results()
    
    # Check if any data exists
    has_data = any(len(results) > 0 for results in all_results.values()) or bool(st.session_state.get('history'))
    
    if not has_data:
        st.info("👋 No analysis data available yet. Analyze data from any platform to see the report.")
        
        st.markdown("---")
        st.subheader("Available Platforms")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**📝 Manual Text**")
            st.caption("Enter text directly")
        with col2:
            st.markdown("**🎥 YouTube Video**")
            st.caption("Analyze video comments")
        with col3:
            st.markdown("**📺 YouTube Channel**")
            st.caption("Multi-video analysis")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**💬 Live Chat**")
            st.caption("Analyze YouTube Live chats")
        with col2:
            st.markdown("**🎤📸 Audio & Image**")
            st.caption("Voice and facial emotion analysis")
        with col3:
            st.markdown("**📊 Final Report**")
            st.caption("Cross-platform summary")
        
        return
    
    # Get combined DataFrame
    combined_df = SessionStateManager.get_all_results_as_dataframe()
    
    if combined_df.empty:
        st.warning("⚠️ No data available for reporting")
        return
    
    # Summary statistics
    summary = SessionStateManager.get_summary_statistics()
    
    # Header metrics
    st.markdown("---")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric("Total Analyses", summary['total_analyses'])
    with col2:
        st.metric("Total Items", summary['total_items'])
    with col3:
        st.metric("Platforms Used", len(summary['platforms_used']))
    with col4:
        st.metric("Dominant Emotion", 
                 summary['dominant_emotion'].upper() if summary['dominant_emotion'] else 'N/A')
    with col5:
        avg_conf = combined_df['confidence'].mean()
        st.metric("Avg Confidence", f"{avg_conf:.1%}")
    
    # Platform breakdown
    st.markdown("---")
    st.subheader("📱 Platform Breakdown")
    
    platform_stats = []
    for platform in combined_df['platform'].unique():
        platform_df = combined_df[combined_df['platform'] == platform]
        emotion_counts = platform_df['emotion'].value_counts()
        dominant = emotion_counts.index[0] if len(emotion_counts) > 0 else 'unknown'
        
        platform_stats.append({
            'Platform': platform.replace('_', ' ').title(),
            'Items': len(platform_df),
            'Dominant Emotion': dominant.upper(),
            'Avg Confidence': f"{platform_df['confidence'].mean():.1%}",
            'Analyses': len([r for r in all_results.get(platform, []) if r])
        })
    
    platform_stats_df = pd.DataFrame(platform_stats)
    st.dataframe(platform_stats_df, use_container_width=True, hide_index=True)
    
    # Overall emotion distribution
    st.markdown("---")
    st.subheader("🎭 Overall Emotion Distribution")
    
    tab1, tab2, tab3 = st.tabs(["Cross-Platform", "Per Platform", "Detailed"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            overall_emotions = combined_df['emotion'].value_counts().to_dict()
            fig_bar = ChartBuilder.create_emotion_bar_chart(
                overall_emotions,
                title="Combined Emotion Distribution"
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        
        with col2:
            fig_pie = ChartBuilder.create_emotion_pie_chart(
                overall_emotions,
                title="Overall Emotion Proportions"
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        
        # Confidence histogram
        fig_conf = ChartBuilder.create_confidence_histogram(
            combined_df,
            title="Confidence Distribution Across All Platforms"
        )
        st.plotly_chart(fig_conf, use_container_width=True)
    
    with tab2:
        # Per-platform comparison
        platform_emotion_data = {}
        for platform in combined_df['platform'].unique():
            platform_df = combined_df[combined_df['platform'] == platform]
            platform_name = platform.replace('_', ' ').title()
            platform_emotion_data[platform_name] = platform_df['emotion'].value_counts().to_dict()
        
        fig_comp = ChartBuilder.create_comparison_chart(
            platform_emotion_data,
            title="Emotion Comparison Across Platforms"
        )
        st.plotly_chart(fig_comp, use_container_width=True)
        
        # Individual platform breakdowns
        for platform in combined_df['platform'].unique():
            platform_df = combined_df[combined_df['platform'] == platform]
            platform_name = platform.replace('_', ' ').title()
            
            with st.expander(f"{platform_name} - {len(platform_df)} items"):
                emotion_dist = platform_df['emotion'].value_counts()
                
                # Metrics row
                cols = st.columns(len(emotion_dist))
                for idx, (emotion, count) in enumerate(emotion_dist.items()):
                    with cols[idx]:
                        percentage = (count / len(platform_df)) * 100
                        st.metric(emotion.upper(), f"{count} ({percentage:.1f}%)")
    
    with tab3:
        # Emotion breakdown by platform
        st.subheader("Detailed Emotion Analysis")
        
        for emotion in ModelConfig.EMOTIONS:
            emotion_df = combined_df[combined_df['emotion'] == emotion]
            
            if len(emotion_df) > 0:
                with st.expander(f"{emotion.upper()} - {len(emotion_df)} instances"):
                    platform_breakdown = emotion_df['platform'].value_counts()
                    
                    st.markdown(f"**Platform Distribution:**")
                    for platform, count in platform_breakdown.items():
                        percentage = (count / len(emotion_df)) * 100
                        st.markdown(f"- {platform.replace('_', ' ').title()}: {count} ({percentage:.1f}%)")
                    
                    st.markdown(f"**Average Confidence:** {emotion_df['confidence'].mean():.1%}")
                    
                    # Sample texts
                    st.markdown("**Sample Texts:**")
                    samples = emotion_df.nlargest(3, 'confidence')
                    for _, row in samples.iterrows():
                        st.markdown(f"- *{row['text'][:150]}...* `({row['confidence']:.1%})`")
    
    # Text analysis
    st.markdown("---")
    st.subheader("📝 Text Statistics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    text_lengths = combined_df['text'].str.len()
    word_counts = combined_df['text'].str.split().str.len()
    
    with col1:
        st.metric("Avg Text Length", f"{text_lengths.mean():.0f} chars")
    with col2:
        st.metric("Avg Word Count", f"{word_counts.mean():.0f} words")
    with col3:
        st.metric("Shortest Text", f"{text_lengths.min()} chars")
    with col4:
        st.metric("Longest Text", f"{text_lengths.max()} chars")
    
    # Export section
    st.markdown("---")
    st.subheader("💾 Export Complete Report")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # CSV export
        csv_data = ExportUtils.to_csv(combined_df)
        st.download_button(
            "📄 Download CSV",
            csv_data,
            file_name=ExportUtils.generate_filename("final_report", "csv"),
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # JSON export
        json_data = ExportUtils.to_json(combined_df)
        st.download_button(
            "📋 Download JSON",
            json_data,
            file_name=ExportUtils.generate_filename("final_report", "json"),
            mime="application/json",
            use_container_width=True
        )
    
    with col3:
        # Excel export with multiple sheets
        platform_dfs = {
            platform.replace('_', ' ').title(): combined_df[combined_df['platform'] == platform]
            for platform in combined_df['platform'].unique()
        }
        excel_data = ExportUtils.create_comparison_export(platform_dfs, format='excel')
        st.download_button(
            "📊 Download Excel",
            excel_data,
            file_name=ExportUtils.generate_filename("final_report", "xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    
    with col4:
        # Summary report
        report_metadata = {
            'platform': 'Multi-Platform',
            'source': 'Final Report',
            'timestamp': datetime.now().isoformat()
        }
        summary_text = ExportUtils.create_summary_report(
            combined_df,
            report_metadata,
            format='markdown'
        )
        st.download_button(
            "📑 Download Summary",
            summary_text,
            file_name=ExportUtils.generate_filename("summary_report", "md"),
            mime="text/markdown",
            use_container_width=True
        )
    
    # Full data table
    st.markdown("---")
    st.subheader("📋 Complete Data")
    
    display_columns = ['platform', 'text', 'emotion', 'confidence', 'timestamp']
    available_columns = [col for col in display_columns if col in combined_df.columns]
    
    display_df = combined_df[available_columns].copy()
    display_df['platform'] = display_df['platform'].str.replace('_', ' ').str.title()
    
    st.dataframe(
        display_df.style.format({'confidence': '{:.2%}'}),
        use_container_width=True,
        height=400
    )
    
    # Report generation timestamp
    st.markdown("---")
    st.caption(f"Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")