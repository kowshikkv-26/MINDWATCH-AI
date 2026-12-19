"""
Batch Processor Utility
Handles batch processing with progress tracking
"""

from typing import List, Callable, Any, Dict
import pandas as pd
from tqdm import tqdm
import logging

logger = logging.getLogger(__name__)


class BatchProcessor:
    """Utility for processing large batches with progress tracking"""
    
    @staticmethod
    def process_in_batches(
        items: List[Any],
        process_func: Callable,
        batch_size: int = 32,
        show_progress: bool = True,
        progress_desc: str = "Processing"
    ) -> List[Any]:
        """
        Process items in batches with progress bar
        
        Args:
            items: List of items to process
            process_func: Function to apply to each batch
            batch_size: Size of each batch
            show_progress: Whether to show progress bar
            progress_desc: Description for progress bar
            
        Returns:
            List of processed results
        """
        if not items:
            return []
        
        results = []
        total_batches = (len(items) + batch_size - 1) // batch_size
        
        iterator = range(0, len(items), batch_size)
        if show_progress:
            iterator = tqdm(iterator, total=total_batches, desc=progress_desc)
        
        for i in iterator:
            batch = items[i:i + batch_size]
            try:
                batch_results = process_func(batch)
                results.extend(batch_results)
            except Exception as e:
                logger.error(f"Error processing batch at index {i}: {str(e)}")
                # Add None for failed items
                results.extend([None] * len(batch))
        
        return results
    
    @staticmethod
    def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
        """
        Split list into chunks
        
        Args:
            items: List to split
            chunk_size: Size of each chunk
            
        Returns:
            List of chunks
        """
        return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]
    
    @staticmethod
    def parallel_process(
        items: List[Any],
        process_func: Callable,
        n_workers: int = 4
    ) -> List[Any]:
        """
        Process items in parallel (placeholder for future implementation)
        
        Args:
            items: List of items to process
            process_func: Function to apply to each item
            n_workers: Number of parallel workers
            
        Returns:
            List of processed results
        """
        # For now, process sequentially
        # Can be extended with multiprocessing/threading if needed
        return [process_func(item) for item in items]
    
    @staticmethod
    def create_dataframe_from_results(
        texts: List[str],
        emotions: List[Dict],
        metadata: Dict = None
    ) -> pd.DataFrame:
        """
        Create pandas DataFrame from analysis results
        
        Args:
            texts: Original text strings
            emotions: Emotion analysis results
            metadata: Optional metadata to include
            
        Returns:
            DataFrame with combined data
        """
        if len(texts) != len(emotions):
            logger.warning(f"Mismatch in lengths: {len(texts)} texts vs {len(emotions)} emotions")
            min_len = min(len(texts), len(emotions))
            texts = texts[:min_len]
            emotions = emotions[:min_len]
        
        df = pd.DataFrame({
            'text': texts,
            'emotion': [e.get('emotion', 'unknown') for e in emotions],
            'confidence': [e.get('confidence', 0.0) for e in emotions]
        })
        
        # Add individual emotion scores as columns
        if emotions and 'all_scores' in emotions[0]:
            for emotion_type in emotions[0]['all_scores'].keys():
                df[f'score_{emotion_type}'] = [
                    e.get('all_scores', {}).get(emotion_type, 0.0) 
                    for e in emotions
                ]
        
        # Add metadata columns if provided
        if metadata:
            for key, value in metadata.items():
                df[key] = value
        
        return df
    
    @staticmethod
    def aggregate_emotions(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate aggregate statistics from emotion DataFrame
        
        Args:
            df: DataFrame with emotion analysis results
            
        Returns:
            Dictionary with aggregated statistics
        """
        if df.empty:
            return {}
        
        stats = {
            'total_items': len(df),
            'emotion_counts': df['emotion'].value_counts().to_dict(),
            'emotion_percentages': (df['emotion'].value_counts(normalize=True) * 100).to_dict(),
            'average_confidence': df['confidence'].mean(),
            'dominant_emotion': df['emotion'].mode()[0] if len(df) > 0 else 'unknown'
        }
        
        return stats
    
    @staticmethod
    def filter_by_confidence(
        df: pd.DataFrame,
        min_confidence: float = 0.5
    ) -> pd.DataFrame:
        """
        Filter DataFrame by minimum confidence threshold
        
        Args:
            df: Input DataFrame
            min_confidence: Minimum confidence score (0-1)
            
        Returns:
            Filtered DataFrame
        """
        return df[df['confidence'] >= min_confidence].copy()
    
    @staticmethod
    def filter_by_emotion(
        df: pd.DataFrame,
        emotions: List[str]
    ) -> pd.DataFrame:
        """
        Filter DataFrame to include only specific emotions
        
        Args:
            df: Input DataFrame
            emotions: List of emotion labels to include
            
        Returns:
            Filtered DataFrame
        """
        return df[df['emotion'].isin(emotions)].copy()
    
    @staticmethod
    def get_top_items(
        df: pd.DataFrame,
        n: int = 10,
        by: str = 'confidence'
    ) -> pd.DataFrame:
        """
        Get top N items sorted by a column
        
        Args:
            df: Input DataFrame
            n: Number of top items
            by: Column name to sort by
            
        Returns:
            DataFrame with top N items
        """
        return df.nlargest(n, by)