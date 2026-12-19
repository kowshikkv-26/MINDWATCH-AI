"""
Manual Text Input Page
Allows users to input text directly for emotion analysis
Users type text in the web interface. That text is sent to our emotion 
analyzer which uses the j-hartmann model."
"""

import streamlit as st
import pandas as pd
from app.services.emotion_analyzer import get_emotion_analyzer
from app.utils.text_processor import TextProcessor
from app.utils.batch_processor import BatchProcessor
from app.utils.chart_builder import ChartBuilder
from app.utils.export_utils import ExportUtils
from app.session_state import SessionStateManager
from datetime import datetime


def render():
    """Render manual text input page"""
    
    st.title("📝 Manual Text Analysis")
    st.markdown("Enter text directly or paste multiple lines for emotion analysis")
    
    # Input tabs
    tab1, tab2 = st.tabs(["Single Text", "Batch Input"])
    
    # Tab 1: Single Text Analysis
    with tab1:
        render_single_text_analysis()
    
    # Tab 2: Batch Text Analysis
    with tab2:
        render_batch_text_analysis()


def render_single_text_analysis():
    """Render single text analysis interface"""
    
    st.subheader("Single Text Analysis")
    
    # Text input
    text_input = st.text_area(
        "Enter your text:",
        height=150,
        placeholder="Type or paste text here for emotion analysis...",
        key="single_text_input"
    )
    
    col1, col2 = st.columns([1, 4])
    
    with col1:
        analyze_button = st.button("🔍 Analyze", type="primary", use_container_width=True)
    
    with col2:
        clean_text = st.checkbox("Clean text (remove URLs, mentions)", value=True)
    
    if analyze_button and text_input.strip():
        with st.spinner("Analyzing emotion..."):
            try:
                # Clean text if requested
                processed_text = TextProcessor.clean_text(text_input) if clean_text else text_input
                
                if len(processed_text.strip()) < 3:
                    st.error("❌ Text too short for analysis (minimum 3 characters)")
                    return
                
                # Single model analysis
                analyzer = get_emotion_analyzer()
                
                if not SessionStateManager.is_model_loaded():
                    with st.spinner("Loading emotion model... (first time may take a minute)"):
                        analyzer.load_model()
                        SessionStateManager.set_model_loaded(True)
                
                result = analyzer.analyze_single(processed_text)
                single_df = BatchProcessor.create_dataframe_from_results(
                    [processed_text], [result], metadata={'source': 'manual_single'}
                )
                SessionStateManager.add_analysis_result('manual', {
                    'id': f"manual_single_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    'data': single_df,
                    'metadata': {'source': 'manual_single', 'model': 'distilroberta'}
                })
                SessionStateManager.add_history_item({
                    'id': f"manual_single_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    'type': 'manual',
                    'source': 'Manual text',
                    'dominant_emotion': result.get('emotion', 'unknown'),
                    'scores': result.get('all_scores', {}),
                    'data': single_df
                })
                display_single_result(result, analyzer)
                    
            except Exception as e:
                st.error(f"❌ Error during analysis: {str(e)}")


def display_single_result(result, analyzer):
    """Display single model result"""
    st.success("✅ Analysis complete!")
    
    st.markdown("---")
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        st.metric(
            "Detected Emotion",
            result['emotion'].upper(),
            delta=None
        )
    
    with col2:
        st.metric(
            "Confidence",
            f"{result['confidence']:.1%}"
        )
    
    with col3:
        color = analyzer.get_emotion_color(result['emotion'])
        st.markdown(f"""
        <div style='background-color: {color}; padding: 20px; border-radius: 5px; text-align: center;'>
            <h3 style='color: white; margin: 0;'>●</h3>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    st.subheader("All Emotion Scores (DistilRoBERTa)")
    
    scores_df = pd.DataFrame(
        list(result['all_scores'].items()),
        columns=['Emotion', 'Score']
    ).sort_values('Score', ascending=False)
    
    fig = ChartBuilder.create_emotion_bar_chart(
        result['all_scores'],
        title="Emotion Score Distribution",
        show_percentages=False
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.dataframe(
        scores_df.style.format({'Score': '{:.2%}'}),
        use_container_width=True,
        hide_index=True
    )


def display_dual_results(results, text):
    """Display dual model comparison results"""
    st.success("✅ Dual model analysis complete!")
    
    dist_result = results['distilroberta']
    custom_result = results['custom']
    agreement = results['agreement']
    
    st.markdown("---")
    
    # Model comparison layout
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🤖 DistilRoBERTa (Transformer)")
        st.metric(
            "Emotion",
            dist_result['emotion'].upper()
        )
        st.metric(
            "Confidence",
            f"{dist_result['confidence']:.1%}"
        )
        
        # Emotion scores
        if dist_result['all_scores']:
            scores_df = pd.DataFrame(
                list(dist_result['all_scores'].items()),
                columns=['Emotion', 'Score']
            ).sort_values('Score', ascending=False)
            st.dataframe(
                scores_df.style.format({'Score': '{:.2%}'}),
                use_container_width=True,
                hide_index=True
            )
    
    with col2:
        st.subheader("📊 Custom Model (ML)")
        if custom_result.get('available', False):
            st.metric(
                "Emotion",
                custom_result['emotion'].upper()
            )
            st.metric(
                "Confidence",
                f"{custom_result['confidence']:.1%}"
            )
            
            # Emotion scores
            if custom_result['all_scores']:
                scores_df = pd.DataFrame(
                    list(custom_result['all_scores'].items()),
                    columns=['Emotion', 'Score']
                ).sort_values('Score', ascending=False)
                st.dataframe(
                    scores_df.style.format({'Score': '{:.2%}'}),
                    use_container_width=True,
                    hide_index=True
                )
        else:
            st.warning("Custom model not available. Train the model first using the notebook.")
    
    # Agreement indicator
    st.markdown("---")
    if agreement is not None:
        if agreement:
            st.success(f"✅ Models agree: Both predict **{dist_result['emotion'].upper()}**")
        else:
            st.warning(f"⚠️ Models disagree: DistilRoBERTa → {dist_result['emotion'].upper()} | Custom → {custom_result['emotion'].upper()}")
    else:
        st.info("ℹ️ Custom model unavailable for comparison")
    
    # Detailed comparison charts
    st.markdown("---")
    st.subheader("Detailed Score Comparison")
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig = ChartBuilder.create_emotion_bar_chart(
            dist_result['all_scores'],
            title="DistilRoBERTa Scores",
            show_percentages=False
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        if custom_result.get('available', False) and custom_result['all_scores']:
            fig = ChartBuilder.create_emotion_bar_chart(
                custom_result['all_scores'],
                title="Custom Model Scores",
                show_percentages=False
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Custom model scores unavailable")



def render_batch_text_analysis():
    """Render batch text analysis interface"""
    
    st.subheader("Batch Text Analysis")
    st.markdown("Enter multiple texts (one per line) for bulk analysis")
    
    # Batch text input
    batch_input = st.text_area(
        "Enter multiple texts (one per line):",
        height=200,
        placeholder="Line 1: First text\nLine 2: Second text\nLine 3: Third text...",
        key="batch_text_input"
    )
    
    col1, col2, col3 = st.columns([1, 1, 3])
    
    with col1:
        analyze_button = st.button("🔍 Analyze All", type="primary", use_container_width=True)
    
    with col2:
        clean_text = st.checkbox("Clean texts", value=True, key="batch_clean")
    
    with col3:
        remove_duplicates = st.checkbox("Remove duplicates", value=True, key="batch_dedup")
    
    if analyze_button and batch_input.strip():
        # Split into lines
        texts = [line.strip() for line in batch_input.split('\n') if line.strip()]
        
        if not texts:
            st.error("❌ No valid texts found")
            return
        
        st.info(f"📊 Found {len(texts)} texts to analyze")
        
        with st.spinner("Processing texts..."):
            try:
                # Process texts
                processed_texts = TextProcessor.process_batch(
                    texts,
                    clean=clean_text,
                    remove_duplicates=remove_duplicates,
                    filter_short=True,
                    min_length=3
                )
                
                if not processed_texts:
                    st.error("❌ No valid texts after processing")
                    return
                
                st.info(f"✅ Processing {len(processed_texts)} texts after cleaning")
                
                # Single model batch analysis
                analyze_batch_single(processed_texts)
                    
            except Exception as e:
                st.error(f"❌ Error during analysis: {str(e)}")
                import traceback
                st.code(traceback.format_exc())


def analyze_batch_single(processed_texts):
    """Analyze batch with single model"""
    analyzer = get_emotion_analyzer()
    
    if not SessionStateManager.is_model_loaded():
        with st.spinner("Loading emotion model..."):
            analyzer.load_model()
            SessionStateManager.set_model_loaded(True)
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    def update_progress(current, total):
        progress = current / total
        progress_bar.progress(progress)
        status_text.text(f"Analyzing: {current}/{total}")
    
    results = analyzer.analyze_batch(
        processed_texts,
        progress_callback=update_progress
    )
    
    progress_bar.empty()
    status_text.empty()
    
    df = BatchProcessor.create_dataframe_from_results(
        processed_texts,
        results,
        metadata={'source': 'manual_batch'}
    )
    
    analysis_id = f"manual_batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    SessionStateManager.add_analysis_result('manual', {
        'id': analysis_id,
        'data': df,
        'metadata': {
            'total_items': len(df),
            'source': 'manual_batch',
            'model': 'distilroberta'
        }
    })
    score_columns = [column for column in df.columns if column.startswith('score_')]
    aggregate_scores = {
        column.removeprefix('score_'): float(df[column].mean())
        for column in score_columns
    }
    SessionStateManager.add_history_item({
        'id': analysis_id,
        'type': 'manual',
        'source': 'Manual batch',
        'dominant_emotion': df['emotion'].mode().iloc[0] if not df.empty else 'unknown',
        'scores': aggregate_scores,
        'data': df
    })
    
    display_batch_results(df, "DistilRoBERTa")


def display_batch_results(df, model_name):
    """Display batch analysis results for single model"""
    st.success(f"✅ Analysis complete! Processed {len(df)} texts")
    
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)
    
    emotion_counts = df['emotion'].value_counts()
    dominant_emotion = emotion_counts.index[0] if len(emotion_counts) > 0 else 'unknown'
    
    with col1:
        st.metric("Total Texts", len(df))
    with col2:
        st.metric("Dominant Emotion", dominant_emotion.upper())
    with col3:
        st.metric("Avg Confidence", f"{df['confidence'].mean():.1%}")
    with col4:
        st.metric("Unique Emotions", len(emotion_counts))
    
    st.markdown("---")
    col1, col2 = st.columns(2)
    
    with col1:
        fig_bar = ChartBuilder.create_emotion_bar_chart(
            emotion_counts.to_dict(),
            title="Emotion Distribution"
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    
    with col2:
        fig_pie = ChartBuilder.create_emotion_pie_chart(
            emotion_counts.to_dict(),
            title="Emotion Proportions"
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    fig_conf = ChartBuilder.create_confidence_histogram(
        df,
        title="Confidence Score Distribution"
    )
    st.plotly_chart(fig_conf, use_container_width=True)
    
    st.markdown("---")
    st.subheader("📋 Analysis Results")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        show_all_scores = st.checkbox("Show all emotion scores", value=False)
    with col2:
        min_items = min(10, len(df))
        n_items = st.number_input("Items to display", min_value=min_items, max_value=len(df), value=min(50, len(df)))
    
    display_df = df.head(n_items).copy()
    
    if not show_all_scores:
        display_df = display_df[['text', 'emotion', 'confidence']]
    
    st.dataframe(
        display_df.style.format({'confidence': '{:.2%}'}),
        use_container_width=True,
        height=400
    )
    
    st.markdown("---")
    st.subheader("💾 Export Results")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        csv_data = ExportUtils.to_csv(df)
        st.download_button(
            "📄 Download CSV",
            csv_data,
            file_name=ExportUtils.generate_filename("manual_analysis", "csv"),
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        json_data = ExportUtils.to_json(df)
        st.download_button(
            "📋 Download JSON",
            json_data,
            file_name=ExportUtils.generate_filename("manual_analysis", "json"),
            mime="application/json",
            use_container_width=True
        )
    
    with col3:
        excel_data = ExportUtils.to_excel(df)
        st.download_button(
            "📊 Download Excel",
            excel_data,
            file_name=ExportUtils.generate_filename("manual_analysis", "xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )