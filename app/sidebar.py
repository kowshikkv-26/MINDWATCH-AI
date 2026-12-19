"""
Sidebar Navigation Component
Handles navigation, theme toggle, and API status
"""

import streamlit as st
from streamlit_option_menu import option_menu
from app.config import UIConfig, APIConfig, APP_VERSION
from app.session_state import SessionStateManager


def render_sidebar():
    """Render sidebar with navigation and controls"""
    
    with st.sidebar:
        # App header
        st.title("📊 Emotion Analysis")
        st.markdown(f"**Version** {APP_VERSION}")
        st.markdown("---")
        
        # Navigation menu
        selected_page = option_menu(
            menu_title="Navigation",
            options=list(UIConfig.PAGES.keys()),
            icons=[icon for icon in UIConfig.PAGES.values()],
            menu_icon="cast",
            default_index=list(UIConfig.PAGES.keys()).index(
                SessionStateManager.get_page()
            ),
            key="navigation_menu"
        )
        
        # Update session state if page changed
        if selected_page != SessionStateManager.get_page():
            SessionStateManager.set_page(selected_page)
            st.rerun()
        
        st.markdown("---")
        
        # API Status Section
        st.subheader("🔌 API Status")
        
        api_status = SessionStateManager.get_api_status()
        
        # YouTube status
        youtube_status = "✅ Connected" if api_status.get('youtube') else "❌ Not configured"
        st.markdown(f"**YouTube:** {youtube_status}")
        
        # Check API configuration
        missing_apis = APIConfig.validate()
        if missing_apis:
            st.warning(f"⚠️ Missing: {', '.join(missing_apis)}")
            with st.expander("How to configure APIs"):
                st.markdown("""
                1. Copy `.env.example` to `.env`
                2. Add your API keys:
                   - **YouTube**: Get from [Google Cloud Console](https://console.cloud.google.com/)
                3. Restart the application
                """)
        
        st.markdown("---")
        
        # Model Status
        st.subheader("🤖 Model Status")
        model_status = "✅ Loaded" if SessionStateManager.is_model_loaded() else "⏳ Not loaded"
        st.markdown(f"**Emotion Model:** {model_status}")
        
        st.markdown("---")
        
        # Theme Toggle
        st.subheader("🎨 Theme")
        current_theme = SessionStateManager.get_theme()
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("☀️ Light", use_container_width=True, 
                        disabled=(current_theme == "light")):
                SessionStateManager.set_theme("light")
                st.rerun()
        with col2:
            if st.button("🌙 Dark", use_container_width=True,
                        disabled=(current_theme == "dark")):
                SessionStateManager.set_theme("dark")
                st.rerun()
        
        st.markdown("---")
        
        # Statistics Summary
        st.subheader("📈 Statistics")
        summary = SessionStateManager.get_summary_statistics()
        
        st.metric("Total Analyses", summary['total_analyses'])
        st.metric("Total Items", summary['total_items'])
        
        if summary['dominant_emotion']:
            st.metric("Dominant Emotion", summary['dominant_emotion'].capitalize())
        
        st.markdown("---")
        
        # Clear Data Button
        if st.button("🗑️ Clear All Data", use_container_width=True, type="secondary"):
            if st.session_state.get('confirm_clear', False):
                SessionStateManager.clear_analysis_results()
                st.session_state.confirm_clear = False
                st.success("✅ All data cleared!")
                st.rerun()
            else:
                st.session_state.confirm_clear = True
                st.warning("⚠️ Click again to confirm")
        
        st.markdown("---")
        
        # Footer
        st.markdown("""
        <div style='text-align: center; color: gray; font-size: 0.8em;'>
        <p>Transformer-Based<br>Emotion Analysis Dashboard</p>
        <p>Powered by DistilRoBERTa</p>
        </div>
        """, unsafe_allow_html=True)


def show_processing_status():
    """Display processing status in sidebar"""
    if SessionStateManager.is_processing():
        with st.sidebar:
            st.markdown("---")
            progress = SessionStateManager.get_progress()
            
            if progress['total'] > 0:
                progress_pct = progress['current'] / progress['total']
                st.progress(progress_pct)
                st.caption(f"{progress['current']}/{progress['total']} - {progress['status']}")