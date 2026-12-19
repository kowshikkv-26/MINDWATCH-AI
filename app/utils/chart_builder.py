"""
Chart Builder Utility
Creates Plotly visualizations for emotion analysis
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, List, Optional
from app.config import ModelConfig


class ChartBuilder:
    """Plotly chart generation for emotion analysis"""
    
    @staticmethod
    def create_emotion_bar_chart(
        emotion_counts: Dict[str, int],
        title: str = "Emotion Distribution",
        show_percentages: bool = True
    ) -> go.Figure:
        """
        Create bar chart for emotion distribution
        
        Args:
            emotion_counts: Dictionary mapping emotions to counts
            title: Chart title
            show_percentages: Whether to show percentages
            
        Returns:
            Plotly Figure object
        """
        if not emotion_counts:
            return go.Figure()
        
        emotions = list(emotion_counts.keys())
        counts = list(emotion_counts.values())
        total = sum(counts)
        
        # Get colors for each emotion
        colors = [ModelConfig.EMOTION_COLORS.get(e, '#808080') for e in emotions]
        
        # Calculate percentages
        percentages = [f"{(c/total)*100:.1f}%" for c in counts] if total > 0 else ["0%"] * len(counts)
        
        fig = go.Figure(data=[
            go.Bar(
                x=emotions,
                y=counts,
                marker_color=colors,
                text=percentages if show_percentages else counts,
                textposition='auto',
                hovertemplate='<b>%{x}</b><br>Count: %{y}<br>Percentage: %{text}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title=title,
            xaxis_title="Emotion",
            yaxis_title="Count",
            template="plotly_white",
            height=400,
            showlegend=False
        )
        
        return fig
    
    @staticmethod
    def create_emotion_pie_chart(
        emotion_counts: Dict[str, int],
        title: str = "Emotion Distribution"
    ) -> go.Figure:
        """
        Create pie chart for emotion distribution
        
        Args:
            emotion_counts: Dictionary mapping emotions to counts
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if not emotion_counts:
            return go.Figure()
        
        emotions = list(emotion_counts.keys())
        counts = list(emotion_counts.values())
        colors = [ModelConfig.EMOTION_COLORS.get(e, '#808080') for e in emotions]
        
        fig = go.Figure(data=[
            go.Pie(
                labels=emotions,
                values=counts,
                marker=dict(colors=colors),
                textinfo='label+percent',
                hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title=title,
            template="plotly_white",
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_confidence_histogram(
        df: pd.DataFrame,
        title: str = "Confidence Score Distribution"
    ) -> go.Figure:
        """
        Create histogram of confidence scores
        
        Args:
            df: DataFrame with confidence scores
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if df.empty or 'confidence' not in df.columns:
            return go.Figure()
        
        fig = px.histogram(
            df,
            x='confidence',
            nbins=20,
            title=title,
            labels={'confidence': 'Confidence Score'},
            color_discrete_sequence=['#1E88E5']
        )
        
        fig.update_layout(
            template="plotly_white",
            height=400,
            yaxis_title="Count"
        )
        
        return fig
    
    @staticmethod
    def create_emotion_timeline(
        df: pd.DataFrame,
        date_column: str = 'created_at',
        title: str = "Emotion Timeline"
    ) -> go.Figure:
        """
        Create timeline showing emotion distribution over time
        
        Args:
            df: DataFrame with timestamps
            date_column: Name of timestamp column
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if df.empty or date_column not in df.columns:
            return go.Figure()
        
        # Convert to datetime if needed
        df_copy = df.copy()
        df_copy[date_column] = pd.to_datetime(df_copy[date_column])
        
        # Group by date and emotion
        timeline_data = df_copy.groupby([pd.Grouper(key=date_column, freq='D'), 'emotion']).size().reset_index(name='count')
        
        fig = px.line(
            timeline_data,
            x=date_column,
            y='count',
            color='emotion',
            title=title,
            color_discrete_map=ModelConfig.EMOTION_COLORS
        )
        
        fig.update_layout(
            template="plotly_white",
            height=400,
            xaxis_title="Date",
            yaxis_title="Count"
        )
        
        return fig
    
    @staticmethod
    def create_comparison_chart(
        data_dict: Dict[str, Dict[str, int]],
        title: str = "Emotion Comparison Across Sources"
    ) -> go.Figure:
        """
        Create grouped bar chart comparing emotions across multiple sources
        
        Args:
            data_dict: Dictionary mapping source names to emotion counts
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if not data_dict:
            return go.Figure()
        
        # Get all unique emotions
        all_emotions = set()
        for counts in data_dict.values():
            all_emotions.update(counts.keys())
        all_emotions = sorted(all_emotions)
        
        fig = go.Figure()
        
        for source, emotion_counts in data_dict.items():
            values = [emotion_counts.get(e, 0) for e in all_emotions]
            fig.add_trace(go.Bar(
                name=source,
                x=all_emotions,
                y=values
            ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Emotion",
            yaxis_title="Count",
            barmode='group',
            template="plotly_white",
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_heatmap(
        df: pd.DataFrame,
        title: str = "Emotion Intensity Heatmap"
    ) -> go.Figure:
        """
        Create heatmap showing emotion scores
        
        Args:
            df: DataFrame with emotion score columns
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if df.empty:
            return go.Figure()
        
        # Get score columns
        score_cols = [col for col in df.columns if col.startswith('score_')]
        
        if not score_cols:
            return go.Figure()
        
        # Create heatmap data
        heatmap_data = df[score_cols].head(20).T
        emotion_names = [col.replace('score_', '') for col in score_cols]
        
        fig = go.Figure(data=go.Heatmap(
            z=heatmap_data.values,
            x=[f"Item {i+1}" for i in range(heatmap_data.shape[1])],
            y=emotion_names,
            colorscale='RdYlGn',
            text=heatmap_data.values,
            texttemplate='%{text:.2f}',
            textfont={"size": 10},
            hoverongaps=False
        ))
        
        fig.update_layout(
            title=title,
            xaxis_title="Sample",
            yaxis_title="Emotion",
            template="plotly_white",
            height=400
        )
        
        return fig
    
    @staticmethod
    def create_multi_platform_summary(
        platform_data: Dict[str, pd.DataFrame],
        title: str = "Multi-Platform Emotion Summary"
    ) -> go.Figure:
        """
        Create comprehensive visualization for multiple platforms
        
        Args:
            platform_data: Dictionary mapping platform names to DataFrames
            title: Chart title
            
        Returns:
            Plotly Figure object with subplots
        """
        if not platform_data:
            return go.Figure()
        
        n_platforms = len(platform_data)
        
        fig = make_subplots(
            rows=n_platforms,
            cols=1,
            subplot_titles=[f"{name.upper()}" for name in platform_data.keys()],
            vertical_spacing=0.1
        )
        
        for idx, (platform, df) in enumerate(platform_data.items(), 1):
            if df.empty:
                continue
            
            emotion_counts = df['emotion'].value_counts().to_dict()
            emotions = list(emotion_counts.keys())
            counts = list(emotion_counts.values())
            colors = [ModelConfig.EMOTION_COLORS.get(e, '#808080') for e in emotions]
            
            fig.add_trace(
                go.Bar(x=emotions, y=counts, marker_color=colors, showlegend=False),
                row=idx,
                col=1
            )
        
        fig.update_layout(
            title=title,
            template="plotly_white",
            height=300 * n_platforms,
            showlegend=False
        )
        
        return fig
    
    @staticmethod
    def create_word_cloud_data(
        texts: List[str],
        emotion: Optional[str] = None
    ) -> Dict[str, int]:
        """
        Prepare word frequency data for word cloud
        
        Args:
            texts: List of text strings
            emotion: Optional emotion filter
            
        Returns:
            Dictionary of word frequencies
        """
        from collections import Counter
        import re
        
        # Combine all texts
        all_text = ' '.join(texts).lower()
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                      'of', 'with', 'is', 'are', 'was', 'were', 'been', 'be', 'have', 'has', 'had'}
        
        # Extract words
        words = re.findall(r'\b\w+\b', all_text)
        words = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Count frequencies
        word_freq = Counter(words)
        
        return dict(word_freq.most_common(50))