"""
YouTube Service
Handles YouTube Data API v3 interactions
Fetches video comments and channel information
"""

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from typing import List, Dict, Optional, Tuple
import logging
import re
from app.config import APIConfig, LimitsConfig

logger = logging.getLogger(__name__)


class YouTubeService:
    """YouTube Data API v3 wrapper for fetching comments"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize YouTube service
        
        Args:
            api_key: YouTube Data API v3 key (defaults to config)
        """
        self.api_key = api_key or APIConfig.YOUTUBE_API_KEY
        self.youtube = None
        
        if self.api_key:
            try:
                self.youtube = build('youtube', 'v3', developerKey=self.api_key)
                logger.info("YouTube service initialized")
            except Exception as e:
                logger.error(f"Failed to initialize YouTube service: {str(e)}")
    
    def validate_connection(self) -> bool:
        """
        Validate API key by making a test request
        
        Returns:
            True if API key is valid
        """
        if not self.youtube:
            return False
        
        try:
            # Test with a simple request
            self.youtube.videos().list(
                part='snippet',
                id='dQw4w9WgXcQ',  # Valid video ID for testing
                maxResults=1
            ).execute()
            return True
        except HttpError:
            return False
    
    @staticmethod
    def extract_video_id(url_or_id: str) -> Optional[str]:
        """
        Extract video ID from YouTube URL or return ID if already extracted
        
        Args:
            url_or_id: YouTube URL or video ID
            
        Returns:
            Video ID or None if invalid
        """
        # Already a video ID
        if len(url_or_id) == 11 and url_or_id.isalnum():
            return url_or_id
        
        # Extract from various URL formats
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)
        
        return None
    
    @staticmethod
    def extract_channel_id(url_or_id: str) -> Optional[str]:
        """
        Extract channel ID from YouTube URL or return ID if already extracted
        
        Args:
            url_or_id: YouTube channel URL or ID
            
        Returns:
            Channel ID or None if invalid
        """
        # Already a channel ID (starts with UC)
        if url_or_id.startswith('UC') and len(url_or_id) == 24:
            return url_or_id
        
        # Extract from URL
        patterns = [
            r'youtube\.com\/channel\/([a-zA-Z0-9_-]{24})',
            r'youtube\.com\/c\/([a-zA-Z0-9_-]+)',
            r'youtube\.com\/user\/([a-zA-Z0-9_-]+)',
            r'youtube\.com\/@([a-zA-Z0-9_-]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url_or_id)
            if match:
                return match.group(1)
        
        return None
    
    def get_video_details(self, video_id: str) -> Optional[Dict]:
        """
        Get video metadata
        
        Args:
            video_id: YouTube video ID
            
        Returns:
            Dictionary with video details or None
        """
        if not self.youtube:
            raise RuntimeError("YouTube service not initialized. Check API key.")
        
        try:
            response = self.youtube.videos().list(
                part='snippet,statistics',
                id=video_id
            ).execute()
            
            items = response.get('items', [])
            if not items:
                return None

            video = items[0]
            snippet = video['snippet']
            stats = video['statistics']
            
            return {
                'id': video_id,
                'title': snippet['title'],
                'channel': snippet['channelTitle'],
                'channel_id': snippet['channelId'],
                'description': snippet.get('description', ''),
                'published_at': snippet['publishedAt'],
                'view_count': int(stats.get('viewCount', 0)),
                'like_count': int(stats.get('likeCount', 0)),
                'comment_count': int(stats.get('commentCount', 0))
            }
            
        except HttpError as e:
            logger.error(f"Error fetching video details: {str(e)}")
            return None
    
    def get_video_comments(
        self, 
        video_id: str, 
        max_results: int = None,
        progress_callback=None
    ) -> Tuple[List[Dict], Dict]:
        """
        Fetch comments from a YouTube video
        
        Args:
            video_id: YouTube video ID
            max_results: Maximum number of comments (default from config)
            progress_callback: Optional callback for progress updates
            
        Returns:
            Tuple of (comments list, metadata dict)
        """
        if not self.youtube:
            raise RuntimeError("YouTube service not initialized. Check API key.")
        
        max_results = max_results or LimitsConfig.MAX_COMMENTS_PER_VIDEO
        comments = []
        next_page_token = None
        
        try:
            video_details = self.get_video_details(video_id)
            if not video_details:
                raise ValueError("Video not found or inaccessible")
            
            while len(comments) < max_results:
                response = self.youtube.commentThreads().list(
                    part='snippet',
                    videoId=video_id,
                    maxResults=min(100, max_results - len(comments)),
                    pageToken=next_page_token,
                    textFormat='plainText',
                    order='relevance'
                ).execute()
                
                items = response.get('items', [])
                for item in items:
                    comment = item['snippet']['topLevelComment']['snippet']
                    comments.append({
                        'id': item['id'],
                        'text': comment['textDisplay'],
                        'author': comment['authorDisplayName'],
                        'likes': comment['likeCount'],
                        'published_at': comment['publishedAt']
                    })
                
                if progress_callback:
                    progress_callback(len(comments), max_results)
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
            
            metadata = {
                'video_id': video_id,
                'video_title': video_details['title'],
                'channel': video_details['channel'],
                'total_comments_fetched': len(comments),
                'total_comments_available': video_details['comment_count']
            }
            
            return comments, metadata
            
        except HttpError as e:
            error_msg = str(e)
            if 'commentsDisabled' in error_msg:
                raise ValueError("Comments are disabled for this video")
            else:
                raise RuntimeError(f"Error fetching comments: {error_msg}")
    
    def get_channel_videos(
        self, 
        channel_id: str, 
        max_results: int = None
    ) -> List[Dict]:
        """
        Get list of videos from a channel
        
        Args:
            channel_id: YouTube channel ID
            max_results: Maximum number of videos
            
        Returns:
            List of video metadata dictionaries
        """
        if not self.youtube:
            raise RuntimeError("YouTube service not initialized. Check API key.")
        
        max_results = max_results or LimitsConfig.MAX_VIDEOS_PER_CHANNEL
        videos = []
        next_page_token = None
        
        try:
            # First, resolve channel ID if it's a username/handle
            if not channel_id.startswith('UC'):
                # Try to get channel by username
                response = self.youtube.channels().list(
                    part='id',
                    forUsername=channel_id,
                    maxResults=1
                ).execute()
                
                items = response.get('items', [])
                if items:
                    channel_id = items[0]['id']
                else:
                    # Try custom URL
                    response = self.youtube.search().list(
                        part='snippet',
                        q=channel_id,
                        type='channel',
                        maxResults=1
                    ).execute()
                    items = response.get('items', [])
                    if items:
                        channel_id = items[0]['snippet']['channelId']
            
            # Get uploads playlist ID
            channel_response = self.youtube.channels().list(
                part='contentDetails',
                id=channel_id
            ).execute()
            
            channel_items = channel_response.get('items', [])
            if not channel_items:
                raise ValueError("Channel not found")

            uploads_playlist_id = channel_items[0]['contentDetails']['relatedPlaylists']['uploads']
            
            # Fetch videos from uploads playlist
            while len(videos) < max_results:
                playlist_response = self.youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=uploads_playlist_id,
                    maxResults=min(50, max_results - len(videos)),
                    pageToken=next_page_token
                ).execute()
                
                playlist_items = playlist_response.get('items', [])
                for item in playlist_items:
                    snippet = item['snippet']
                    video_id = item['contentDetails']['videoId']
                    
                    videos.append({
                        'id': video_id,
                        'title': snippet['title'],
                        'published_at': snippet['publishedAt'],
                        'description': snippet.get('description', '')
                    })
                
                next_page_token = playlist_response.get('nextPageToken')
                if not next_page_token:
                    break
            
            return videos
            
        except HttpError as e:
            logger.error(f"Error fetching channel videos: {str(e)}")
            raise RuntimeError(f"Error fetching channel videos: {str(e)}")
    
    def get_channel_details(self, channel_id: str) -> Optional[Dict]:
        """
        Get channel metadata
        
        Args:
            channel_id: YouTube channel ID
            
        Returns:
            Dictionary with channel details
        """
        if not self.youtube:
            raise RuntimeError("YouTube service not initialized. Check API key.")
        
        try:
            # If a full channel ID (starts with UC) is not provided, try to resolve
            # by username or by searching for the channel name/handle.
            resolved_channel_id = channel_id

            if not channel_id.startswith('UC'):
                # Try legacy username lookup
                resp = self.youtube.channels().list(
                    part='id',
                    forUsername=channel_id,
                    maxResults=1
                ).execute()
                items = resp.get('items', [])
                if items:
                    resolved_channel_id = items[0]['id']
                else:
                    # Try searching by query (handles, custom names, display names)
                    search_resp = self.youtube.search().list(
                        part='snippet',
                        q=channel_id,
                        type='channel',
                        maxResults=1
                    ).execute()
                    s_items = search_resp.get('items', [])
                    if s_items:
                        resolved_channel_id = s_items[0]['snippet'].get('channelId') or resolved_channel_id

            # Now fetch channel details by resolved ID
            response = self.youtube.channels().list(
                part='snippet,statistics',
                id=resolved_channel_id
            ).execute()

            items = response.get('items', [])
            if not items:
                return None

            channel = items[0]
            snippet = channel['snippet']
            stats = channel['statistics']

            return {
                'id': resolved_channel_id,
                'title': snippet['title'],
                'description': snippet.get('description', ''),
                'subscriber_count': int(stats.get('subscriberCount', 0)),
                'video_count': int(stats.get('videoCount', 0)),
                'view_count': int(stats.get('viewCount', 0))
            }

        except HttpError as e:
            logger.error(f"Error fetching channel details: {str(e)}")
            return None
            
    def get_live_chat_messages(self, video_id: str, max_results: int = 50, page_token: str = None) -> Tuple[List[Dict], Optional[str]]:
        """
        Get live chat messages for a live stream
        
        Args:
            video_id: YouTube video ID
            max_results: Max messages to return
            page_token: Pagination token for next batch
            
        Returns:
            Tuple of (messages list, next_page_token)
        """
        if not self.youtube:
            raise RuntimeError("YouTube service not initialized. Check API key.")
            
        try:
            # 1. Get the activeLiveChatId from the video
            video_response = self.youtube.videos().list(
                part='liveStreamingDetails',
                id=video_id
            ).execute()
            
            items = video_response.get('items', [])
            if not items:
                raise ValueError("Video not found.")
                
            live_details = items[0].get('liveStreamingDetails')
            if not live_details or not live_details.get('activeLiveChatId'):
                raise ValueError("Video is not a live stream or live chat is disabled.")
                
            live_chat_id = live_details['activeLiveChatId']
            
            # 2. Get the chat messages
            kwargs = {
                'liveChatId': live_chat_id,
                'part': 'snippet,authorDetails',
                'maxResults': min(2000, max_results)
            }
            if page_token:
                kwargs['pageToken'] = page_token
                
            chat_response = self.youtube.liveChatMessages().list(**kwargs).execute()
            
            messages = []
            for item in chat_response.get('items', []):
                snippet = item.get('snippet', {})
                author = item.get('authorDetails', {})
                
                # Only care about text messages
                if snippet.get('type') == 'textMessageEvent':
                    messages.append({
                        'id': item['id'],
                        'text': snippet.get('displayMessage', ''),
                        'author': author.get('displayName', 'Anonymous'),
                        'published_at': snippet.get('publishedAt')
                    })
                    
            return messages, chat_response.get('nextPageToken')
            
        except HttpError as e:
            logger.error(f"Error fetching live chat messages: {str(e)}")
            raise RuntimeError(f"Error fetching live chat messages: {str(e)}")