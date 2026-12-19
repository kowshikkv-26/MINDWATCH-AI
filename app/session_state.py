"""
Session State Manager
Handles Streamlit session state for persistent data across pages
"""

import streamlit as st
from typing import Dict, List, Any, Optional
import pandas as pd
from datetime import datetime


class SessionStateManager:
    """Centralized session state management"""
    
    @staticmethod
    def initialize():
        """Initialize all session state variables"""
        
        # Current page
        if 'current_page' not in st.session_state:
            st.session_state.current_page = "Manual Text"
        
        # Theme
        if 'theme' not in st.session_state:
            st.session_state.theme = "light"
        
        # Analysis results storage
        if 'analysis_results' not in st.session_state:
            st.session_state.analysis_results = {
                'manual': [],
                'youtube_video': [],
                'youtube_channel': []
            }
        # Lightweight comparison history is shared by text, media, and social tools.
        if 'history' not in st.session_state:
            st.session_state.history = []
        
        # Current analysis metadata
        if 'current_analysis' not in st.session_state:
            st.session_state.current_analysis = None
        
        # Model loading state
        if 'model_loaded' not in st.session_state:
            st.session_state.model_loaded = False
        
        # API validation status
        if 'api_status' not in st.session_state:
            st.session_state.api_status = {
                'youtube': False
            }
        
        # Processing state
        if 'is_processing' not in st.session_state:
            st.session_state.is_processing = False
        
        # Progress tracking
        if 'progress' not in st.session_state:
            st.session_state.progress = {
                'current': 0,
                'total': 0,
                'status': ''
            }
    
    @staticmethod
    def set_page(page_name: str):
        """Change current page"""
        st.session_state.current_page = page_name
    
    @staticmethod
    def get_page() -> str:
        """Get current page"""
        return st.session_state.current_page
    
    @staticmethod
    def set_theme(theme: str):
        if theme not in {"light", "dark"}:
            raise ValueError("Theme must be 'light' or 'dark'")
        st.session_state.theme = theme

    @staticmethod
    def toggle_theme():
        """Toggle between light and dark theme"""
        st.session_state.theme = "dark" if st.session_state.theme == "light" else "light"
    
    @staticmethod
    def get_theme() -> str:
        """Get current theme"""
        return st.session_state.theme
    
    @staticmethod
    def add_analysis_result(platform: str, result: Dict[str, Any]):
        """
        Add analysis result to session state
        
        Args:
            platform: One of 'manual', 'youtube_video', 'youtube_channel'
            result: Dictionary containing analysis data
        """
        if platform in st.session_state.analysis_results:
            result['timestamp'] = datetime.now().isoformat()
            st.session_state.analysis_results[platform].append(result)
    
    @staticmethod
    def get_analysis_results(platform: Optional[str] = None) -> Dict[str, List]:
        """
        Get analysis results
        
        Args:
            platform: Specific platform or None for all results
        
        Returns:
            Dictionary of results or list of results for specific platform
        """
        if platform:
            return st.session_state.analysis_results.get(platform, [])
        return st.session_state.analysis_results
    
    @staticmethod
    def add_history_item(item: Dict[str, Any]):
        """Store one analysis summary for the comparison tool and reports."""
        if 'type' not in item:
            item['type'] = 'analysis'
        item.setdefault('timestamp', datetime.now().isoformat())
        st.session_state.history.append(item)

    @staticmethod
    def add_dataframe_history(platform: str, analysis_id: str, data: pd.DataFrame, source: Optional[str] = None):
        """Add a tabular analysis to comparison/report history."""
        score_columns = [column for column in data.columns if column.startswith('score_')]
        scores = {
            column.removeprefix('score_'): float(data[column].mean())
            for column in score_columns
        }
        SessionStateManager.add_history_item({
            'id': analysis_id,
            'type': platform,
            'source': source or platform.replace('_', ' ').title(),
            'dominant_emotion': data['emotion'].mode().iloc[0] if 'emotion' in data.columns and not data.empty else 'unknown',
            'scores': scores,
            'data': data
        })

    @staticmethod
    def clear_analysis_results(platform: Optional[str] = None):
        """
        Clear analysis results
        
        Args:
            platform: Specific platform or None to clear all
        """
        if platform:
            st.session_state.analysis_results[platform] = []
        else:
            for key in st.session_state.analysis_results:
                st.session_state.analysis_results[key] = []
            st.session_state.history = []
            st.session_state.current_analysis = None
    
    @staticmethod
    def set_current_analysis(data: Dict[str, Any]):
        """Set current analysis metadata"""
        st.session_state.current_analysis = data
    
    @staticmethod
    def get_current_analysis() -> Optional[Dict[str, Any]]:
        """Get current analysis metadata"""
        return st.session_state.current_analysis
    
    @staticmethod
    def set_model_loaded(status: bool):
        """Set model loading status"""
        st.session_state.model_loaded = status
    
    @staticmethod
    def is_model_loaded() -> bool:
        """Check if model is loaded"""
        return st.session_state.model_loaded
    
    @staticmethod
    def set_api_status(api_name: str, status: bool):
        """Update API validation status"""
        if api_name in st.session_state.api_status:
            st.session_state.api_status[api_name] = status
    
    @staticmethod
    def get_api_status(api_name: Optional[str] = None) -> Any:
        """Get API status"""
        if api_name:
            return st.session_state.api_status.get(api_name, False)
        return st.session_state.api_status
    
    @staticmethod
    def set_processing(status: bool):
        """Set processing status"""
        st.session_state.is_processing = status
    
    @staticmethod
    def is_processing() -> bool:
        """Check if currently processing"""
        return st.session_state.is_processing
    
    @staticmethod
    def update_progress(current: int, total: int, status: str = ''):
        """Update progress tracking"""
        st.session_state.progress = {
            'current': current,
            'total': total,
            'status': status
        }
    
    @staticmethod
    def get_progress() -> Dict[str, Any]:
        """Get current progress"""
        return st.session_state.progress
    
    @staticmethod
    def get_all_results_as_dataframe() -> pd.DataFrame:
        """
        Convert all analysis results to a single DataFrame
        
        Returns:
            Combined DataFrame of all results
        """
        all_data = []
        
        for platform, results in st.session_state.analysis_results.items():
            for result in results:
                if 'data' in result and isinstance(result['data'], pd.DataFrame):
                    df = result['data'].copy()
                    df['platform'] = platform
                    df['analysis_id'] = result.get('id', '')
                    df['timestamp'] = result.get('timestamp', '')
                    all_data.append(df)

        # Media and single-text analyses use the shared comparison history.
        stored_ids = {
            result.get('id')
            for results in st.session_state.analysis_results.values()
            for result in results
            if result.get('id')
        }
        for result in st.session_state.get('history', []):
            data = result.get('data')
            if result.get('id') not in stored_ids and isinstance(data, pd.DataFrame) and not data.empty:
                df = data.copy()
                df['platform'] = result.get('type', 'analysis')
                df['analysis_id'] = result.get('id', '')
                df['timestamp'] = result.get('timestamp', '')
                all_data.append(df)
        
        if all_data:
            return pd.concat(all_data, ignore_index=True)
        else:
            return pd.DataFrame()
    
    @staticmethod
    def get_summary_statistics() -> Dict[str, Any]:
        """
        Calculate summary statistics across all platforms
        
        Returns:
            Dictionary with summary stats
        """
        df = SessionStateManager.get_all_results_as_dataframe()
        
        if df.empty:
            return {
                'total_analyses': 0,
                'total_items': 0,
                'platforms_used': [],
                'dominant_emotion': None
            }
        
        return {
            'total_analyses': len([r for results in st.session_state.analysis_results.values() for r in results]) + len(st.session_state.get('history', [])),
            'total_items': len(df),
            'platforms_used': df['platform'].unique().tolist(),
            'dominant_emotion': df['emotion'].mode()[0] if 'emotion' in df.columns and len(df) > 0 else None,
            'emotion_distribution': df['emotion'].value_counts().to_dict() if 'emotion' in df.columns else {}
        }