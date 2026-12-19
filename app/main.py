"""
Main Application Entry Point
Emotion Analysis Dashboard - Streamlit Application
"""
import os
import sys
from pathlib import Path

# Ensure project root is on sys.path when running `python app/main.py` or via Streamlit
proj_root = Path(__file__).resolve().parent.parent
if str(proj_root) not in sys.path:
    sys.path.insert(0, str(proj_root))

import streamlit as st
from app.config import UIConfig, APP_VERSION, APP_DESCRIPTION
from app.session_state import SessionStateManager
from app import sidebar

# Import all page modules
from app.views import (
    manual_text,
    youtube_video,
    youtube_channel,
    final_report,
    comparison_tool,
    live_chat,
    audio_analysis,
    image_analysis
)


# Page configuration
st.set_page_config(
    page_title=UIConfig.PAGE_TITLE,
    page_icon=UIConfig.PAGE_ICON,
    layout=UIConfig.LAYOUT,
    initial_sidebar_state=UIConfig.INITIAL_SIDEBAR_STATE
)


def apply_custom_css():
    """Apply custom CSS styling"""
    theme = SessionStateManager.get_theme()
    
    if theme == "dark":
        bg_color = "#0E1117"
        secondary_bg = "#262730"
        text_color = "#FAFAFA"
    else:
        bg_color = "#FFFFFF"
        secondary_bg = "#F0F2F6"
        text_color = "#262730"
    
    st.markdown(f"""
    <style>
        /* Main theme colors */
        .stApp {{
            background-color: {bg_color};
        }}
        
        /* Metric styling */
        [data-testid="stMetricValue"] {{
            font-size: 24px;
            font-weight: bold;
        }}
        
        /* Button styling */
        .stButton > button {{
            width: 100%;
            border-radius: 5px;
            font-weight: 500;
        }}
        
        /* DataFrame styling */
        .dataframe {{
            font-size: 14px;
        }}
        
        /* Expander styling */
        .streamlit-expanderHeader {{
            font-weight: 600;
            font-size: 16px;
        }}
        
        /* Progress bar */
        .stProgress > div > div {{
            background-color: {UIConfig.PRIMARY_COLOR};
        }}
        
        /* Success/Error messages */
        .stSuccess {{
            background-color: rgba(0, 200, 100, 0.1);
            border-left: 4px solid #00C864;
            padding: 10px;
        }}
        
        .stError {{
            background-color: rgba(255, 75, 75, 0.1);
            border-left: 4px solid #FF4B4B;
            padding: 10px;
        }}
        
        /* Info boxes */
        .stInfo {{
            background-color: rgba(30, 136, 229, 0.1);
            border-left: 4px solid {UIConfig.PRIMARY_COLOR};
            padding: 10px;
        }}
        
        /* Hide Streamlit branding */
        #MainMenu {{visibility: hidden;}}
        footer {{visibility: hidden;}}
        
        /* Custom headers */
        h1 {{
            color: {UIConfig.PRIMARY_COLOR};
            font-weight: 700;
        }}
        
        h2 {{
            color: {text_color};
            font-weight: 600;
        }}
        
        /* Sidebar */
        [data-testid="stSidebar"] {{
            background-color: {secondary_bg};
        }}
    </style>
    """, unsafe_allow_html=True)


def render_header():
    """Render application header"""
    st.markdown(f"""
    <div style='text-align: center; padding: 20px 0; background: linear-gradient(90deg, {UIConfig.PRIMARY_COLOR} 0%, #1565C0 100%); border-radius: 10px; margin-bottom: 30px;'>
        <h1 style='color: white; margin: 0; font-size: 2.5em;'>{UIConfig.PAGE_ICON} {UIConfig.PAGE_TITLE}</h1>
        <p style='color: rgba(255,255,255,0.9); margin: 10px 0 0 0; font-size: 1.1em;'>{APP_DESCRIPTION}</p>
        <p style='color: rgba(255,255,255,0.7); margin: 5px 0 0 0;'>Version {APP_VERSION}</p>
    </div>
    """, unsafe_allow_html=True)


def main():
    """Main application function"""
    
    # Initialize session state
    SessionStateManager.initialize()

    # Set API status from environment-configured keys so sidebar shows accurate state
    from app.config import APIConfig

    SessionStateManager.set_api_status('youtube', bool(APIConfig.YOUTUBE_API_KEY))
    
    # Load emotion model on startup
    if not SessionStateManager.is_model_loaded():
        try:
            with st.spinner("🔄 Loading emotion model..."):
                from app.services.emotion_analyzer import get_emotion_analyzer
                analyzer = get_emotion_analyzer()
                analyzer.load_model()
                SessionStateManager.set_model_loaded(True)
        except Exception as e:
            st.error(f"⚠️ Failed to load emotion model: {str(e)}")
            SessionStateManager.set_model_loaded(False)
    
    # Apply custom styling
    apply_custom_css()
    
    # Render sidebar
    sidebar.render_sidebar()
    
    # Get current page
    current_page = SessionStateManager.get_page()
    
    # Route to appropriate page
    if current_page == "Manual Text":
        manual_text.render()
    
    elif current_page == "YouTube Video":
        youtube_video.render()
    
    elif current_page == "YouTube Channel":
        youtube_channel.render()

    elif current_page == "Comparison Tool":
        comparison_tool.render()

    elif current_page == "Live Chat":
        live_chat.render()

    elif current_page == "Audio Analysis":
        audio_analysis.render()

    elif current_page == "Image Analysis":
        image_analysis.render()
    
    elif current_page == "Final Report":
        final_report.render()
    
    else:
        st.error(f"Unknown page: {current_page}")
    
    # Show processing status in sidebar if active
    sidebar.show_processing_status()


if __name__ == "__main__":
    main()