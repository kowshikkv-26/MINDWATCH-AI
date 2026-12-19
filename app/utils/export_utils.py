"""
Export Utilities
Handles data export to various formats (CSV, JSON, Excel)
"""

import pandas as pd
import json
from io import BytesIO, StringIO
from typing import Dict, List, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ExportUtils:
    """Data export functionality"""
    
    @staticmethod
    def to_csv(df: pd.DataFrame) -> str:
        """
        Convert DataFrame to CSV string
        
        Args:
            df: Input DataFrame
            
        Returns:
            CSV string
        """
        if df.empty:
            return ""
        
        return df.to_csv(index=False)
    
    @staticmethod
    def to_json(df: pd.DataFrame, orient: str = 'records') -> str:
        """
        Convert DataFrame to JSON string
        
        Args:
            df: Input DataFrame
            orient: JSON orientation ('records', 'columns', etc.)
            
        Returns:
            JSON string
        """
        if df.empty:
            return "[]"
        
        return df.to_json(orient=orient, indent=2)
    
    @staticmethod
    def to_excel(df: pd.DataFrame) -> bytes:
        """
        Convert DataFrame to Excel bytes
        
        Args:
            df: Input DataFrame
            
        Returns:
            Excel file as bytes
        """
        if df.empty:
            return b""
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Emotion Analysis')
        
        return output.getvalue()
    
    @staticmethod
    def create_summary_report(
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        format: str = 'text'
    ) -> str:
        """
        Create summary report with statistics
        
        Args:
            df: Analysis results DataFrame
            metadata: Analysis metadata
            format: Output format ('text', 'markdown', 'html')
            
        Returns:
            Formatted report string
        """
        if df.empty:
            return "No data available"
        
        # Calculate statistics
        emotion_counts = df['emotion'].value_counts().to_dict()
        total_items = len(df)
        avg_confidence = df['confidence'].mean()
        dominant_emotion = df['emotion'].mode()[0] if len(df) > 0 else 'unknown'
        
        if format == 'markdown':
            report = f"""# Emotion Analysis Report

## Metadata
- **Platform**: {metadata.get('platform', 'Unknown')}
- **Source**: {metadata.get('source', 'Unknown')}
- **Analysis Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Total Items**: {total_items}

## Summary Statistics
- **Dominant Emotion**: {dominant_emotion}
- **Average Confidence**: {avg_confidence:.2%}

## Emotion Distribution
"""
            for emotion, count in sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_items) * 100
                report += f"- **{emotion.capitalize()}**: {count} ({percentage:.1f}%)\n"
            
            return report
        
        elif format == 'html':
            report = f"""
            <html>
            <head><title>Emotion Analysis Report</title></head>
            <body>
                <h1>Emotion Analysis Report</h1>
                <h2>Metadata</h2>
                <ul>
                    <li><strong>Platform:</strong> {metadata.get('platform', 'Unknown')}</li>
                    <li><strong>Source:</strong> {metadata.get('source', 'Unknown')}</li>
                    <li><strong>Analysis Date:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</li>
                    <li><strong>Total Items:</strong> {total_items}</li>
                </ul>
                <h2>Summary Statistics</h2>
                <ul>
                    <li><strong>Dominant Emotion:</strong> {dominant_emotion}</li>
                    <li><strong>Average Confidence:</strong> {avg_confidence:.2%}</li>
                </ul>
                <h2>Emotion Distribution</h2>
                <ul>
            """
            for emotion, count in sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_items) * 100
                report += f"<li><strong>{emotion.capitalize()}:</strong> {count} ({percentage:.1f}%)</li>"
            
            report += """
                </ul>
            </body>
            </html>
            """
            return report
        
        else:  # text format
            report = "=" * 50 + "\n"
            report += "EMOTION ANALYSIS REPORT\n"
            report += "=" * 50 + "\n\n"
            report += f"Platform: {metadata.get('platform', 'Unknown')}\n"
            report += f"Source: {metadata.get('source', 'Unknown')}\n"
            report += f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            report += f"Total Items: {total_items}\n\n"
            report += "-" * 50 + "\n"
            report += "SUMMARY STATISTICS\n"
            report += "-" * 50 + "\n"
            report += f"Dominant Emotion: {dominant_emotion}\n"
            report += f"Average Confidence: {avg_confidence:.2%}\n\n"
            report += "-" * 50 + "\n"
            report += "EMOTION DISTRIBUTION\n"
            report += "-" * 50 + "\n"
            
            for emotion, count in sorted(emotion_counts.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / total_items) * 100
                report += f"{emotion.capitalize():<15} {count:>5} ({percentage:>5.1f}%)\n"
            
            report += "\n" + "=" * 50 + "\n"
            
            return report
    
    @staticmethod
    def create_detailed_export(
        df: pd.DataFrame,
        metadata: Dict[str, Any],
        include_scores: bool = True
    ) -> pd.DataFrame:
        """
        Create detailed export DataFrame with all information
        
        Args:
            df: Analysis results DataFrame
            metadata: Analysis metadata
            include_scores: Whether to include individual emotion scores
            
        Returns:
            Enhanced DataFrame
        """
        export_df = df.copy()
        
        # Add metadata columns
        for key, value in metadata.items():
            export_df[f'meta_{key}'] = value
        
        # Add timestamp
        export_df['export_timestamp'] = datetime.now().isoformat()
        
        # Remove score columns if not needed
        if not include_scores:
            score_cols = [col for col in export_df.columns if col.startswith('score_')]
            export_df = export_df.drop(columns=score_cols)
        
        return export_df
    
    @staticmethod
    def create_comparison_export(
        platform_data: Dict[str, pd.DataFrame],
        format: str = 'csv'
    ) -> Any:
        """
        Create export combining multiple platform analyses
        
        Args:
            platform_data: Dictionary mapping platform names to DataFrames
            format: Export format ('csv', 'json', 'excel')
            
        Returns:
            Export data in specified format
        """
        if not platform_data:
            return "" if format != 'excel' else b""
        
        # Combine all DataFrames
        combined_data = []
        for platform, df in platform_data.items():
            df_copy = df.copy()
            df_copy['platform'] = platform
            combined_data.append(df_copy)
        
        combined_df = pd.concat(combined_data, ignore_index=True)
        
        if format == 'csv':
            return ExportUtils.to_csv(combined_df)
        elif format == 'json':
            return ExportUtils.to_json(combined_df)
        elif format == 'excel':
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Write combined data
                combined_df.to_excel(writer, index=False, sheet_name='All Platforms')
                
                # Write individual platform sheets
                for platform, df in platform_data.items():
                    df.to_excel(writer, index=False, sheet_name=platform[:31])  # Excel sheet name limit
                
                # Write summary sheet
                summary_data = []
                for platform, df in platform_data.items():
                    emotion_counts = df['emotion'].value_counts().to_dict()
                    summary_data.append({
                        'Platform': platform,
                        'Total Items': len(df),
                        'Dominant Emotion': df['emotion'].mode()[0] if len(df) > 0 else 'unknown',
                        'Avg Confidence': df['confidence'].mean(),
                        **emotion_counts
                    })
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, index=False, sheet_name='Summary')
            
            return output.getvalue()
        
        return ""
    
    @staticmethod
    def generate_filename(
        prefix: str,
        extension: str,
        include_timestamp: bool = True
    ) -> str:
        """
        Generate standardized filename
        
        Args:
            prefix: Filename prefix
            extension: File extension (without dot)
            include_timestamp: Whether to include timestamp
            
        Returns:
            Generated filename
        """
        filename = prefix.lower().replace(' ', '_')
        
        if include_timestamp:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{filename}_{timestamp}"
        
        return f"{filename}.{extension}"