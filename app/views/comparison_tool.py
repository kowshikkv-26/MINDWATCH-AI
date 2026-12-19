"""
Comparison Tool Page
Allows comparing emotion analysis results across different sources and formats.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

def render():
    """Render the comparison tool page"""
    
    st.title("⚖️ Comparison Tool")
    st.markdown("Compare emotion analysis results across different sessions.")
    
    if 'history' not in st.session_state or len(st.session_state.history) < 2:
        st.info("ℹ️ You need to analyze at least two items (text, audio, image, etc.) before you can compare them.")
        return
        
    history = st.session_state.history
    
    # Create selection labels
    options = []
    for i, item in enumerate(history):
        label = f"{i+1}. [{item['type'].upper()}] "
        if 'filename' in item:
            label += item['filename']
        elif 'source' in item:
            label += item['source']
        else:
            label += "Analysis"
        options.append(label)
        
    col1, col2 = st.columns(2)
    with col1:
        item1_idx = st.selectbox("Select First Item", range(len(options)), format_func=lambda i: options[i], index=0)
    with col2:
        item2_idx = st.selectbox("Select Second Item", range(len(options)), format_func=lambda i: options[i], index=min(1, len(options)-1))
        
    if item1_idx == item2_idx:
        st.warning("⚠️ Please select two different items to compare.")
        return
        
    item1 = history[item1_idx]
    item2 = history[item2_idx]
    
    # Compare
    st.markdown("---")
    st.subheader("📊 Comparison Results")
    
    # Radar Chart Comparison
    emotions = ['anger', 'disgust', 'fear', 'joy', 'neutral', 'sadness', 'surprise']
    
    scores1 = [item1['scores'].get(e, 0) for e in emotions]
    scores2 = [item2['scores'].get(e, 0) for e in emotions]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=scores1,
        theta=emotions,
        fill='toself',
        name=options[item1_idx],
        line_color='blue'
    ))
    
    fig.add_trace(go.Scatterpolar(
        r=scores2,
        theta=emotions,
        fill='toself',
        name=options[item2_idx],
        line_color='red'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, max(max(scores1), max(scores2), 0.01)]
            )),
        showlegend=True,
        title="Emotion Radar Comparison"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Table Comparison
    df = pd.DataFrame({
        'Emotion': [e.capitalize() for e in emotions],
        f"Item 1: {options[item1_idx]}": scores1,
        f"Item 2: {options[item2_idx]}": scores2
    })
    
    df['Difference'] = df.iloc[:, 1] - df.iloc[:, 2]
    
    st.dataframe(
        df.style.format({
            df.columns[1]: '{:.2%}',
            df.columns[2]: '{:.2%}',
            'Difference': '{:+.2%}'
        }).background_gradient(subset=['Difference'], cmap='coolwarm'),
        use_container_width=True,
        hide_index=True
    )
