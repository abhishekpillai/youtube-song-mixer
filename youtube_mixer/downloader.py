"""
YouTube audio downloader using yt-dlp.
"""

import os
import tempfile
from pathlib import Path
from typing import List, Optional
import yt_dlp
from tqdm import tqdm


class DownloadProgress:
    """Progress hook for yt-dlp downloads."""

    def __init__(self, url: str):
        self.url = url
        self.pbar: Optional[tqdm] = None

    def __call__(self, d):
        if d['status'] == 'downloading':
            if self.pbar is None:
                total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
                self.pbar = tqdm(
                    total=total,
                    unit='B',
                    unit_scale=True,
                    desc=f"Downloading {self._get_short_url()}",
                    leave=False
                )

            downloaded = d.get('downloaded_bytes', 0)
            if self.pbar.total != downloaded:
                self.pbar.update(downloaded - self.pbar.n)

        elif d['status'] == 'finished':
            if self.pbar:
                self.pbar.close()
                self.pbar = None
            print(f"✓ Downloaded {self._get_short_url()}")

    def _get_short_url(self) -> str:
        """Get a shortened version of the URL for display."""
        if len(self.url) > 50:
            return self.url[:47] + "..."
        return self.url


class YouTubeDownloader:
    """Downloads audio from YouTube videos."""

    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize the downloader.

        Args:
            cache_dir: Directory for cached downloads. If None, uses ~/.cache/youtube_mixer/downloads/
        """
        if cache_dir is None:
            cache_dir = os.path.expanduser("~/.cache/youtube_mixer/downloads")

        self.cache_dir = cache_dir
        self.downloaded_files: List[str] = []

        # Create cache directory if it doesn't exist
        os.makedirs(self.cache_dir, exist_ok=True)

    def _get_video_id(self, url: str) -> str:
        """
        Extract video ID from YouTube URL.

        Args:
            url: YouTube video URL

        Returns:
            Video ID string
        """
        ydl_opts = {'quiet': True, 'no_warnings': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return info['id']

    def _get_cache_path(self, url: str) -> str:
        """
        Get the cache file path for a YouTube URL.

        Args:
            url: YouTube video URL

        Returns:
            Full path to cached audio file
        """
        video_id = self._get_video_id(url)
        return os.path.join(self.cache_dir, f"{video_id}.wav")

    def download_audio(self, url: str, output_filename: Optional[str] = None) -> str:
        """
        Download audio from a YouTube URL. Uses cache if available.

        Args:
            url: YouTube video URL
            output_filename: Optional output filename (not used with caching, kept for compatibility)

        Returns:
            Path to the downloaded audio file (WAV format)

        Raises:
            Exception: If download fails
        """
        # Check cache first
        cache_path = self._get_cache_path(url)

        if os.path.exists(cache_path):
            print(f"✓ Using cached: {Path(cache_path).name}")
            self.downloaded_files.append(cache_path)
            return cache_path

        # Not in cache, download it
        # Remove extension from cache_path for yt-dlp template
        output_path = cache_path.replace('.wav', '')

        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'wav',  # Use WAV for processing (lossless)
                'preferredquality': '192',
            }],
            'outtmpl': output_path,
            'quiet': True,
            'no_warnings': True,
            'progress_hooks': [DownloadProgress(url)],
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            # yt-dlp adds the extension automatically
            output_file = f"{output_path}.wav"

            if not os.path.exists(output_file):
                raise FileNotFoundError(f"Expected output file not found: {output_file}")

            self.downloaded_files.append(output_file)
            return output_file

        except Exception as e:
            raise Exception(f"Failed to download {url}: {str(e)}")

    def download_multiple(self, urls: List[str]) -> List[str]:
        """
        Download audio from multiple YouTube URLs.

        Args:
            urls: List of YouTube video URLs

        Returns:
            List of paths to downloaded audio files
        """
        audio_files = []

        print(f"\n📥 Downloading {len(urls)} audio tracks...\n")

        for i, url in enumerate(urls, 1):
            print(f"[{i}/{len(urls)}] Processing: {url}")
            audio_file = self.download_audio(url, f"track_{i}")
            audio_files.append(audio_file)

        print(f"\n✓ All {len(urls)} tracks downloaded successfully!\n")
        return audio_files

    def cleanup(self):
        """Clear the list of downloaded files. Files remain cached for future use."""
        # Don't delete cached files - they're persistent
        self.downloaded_files.clear()


def get_video_info(url: str) -> dict:
    """
    Get metadata about a YouTube video without downloading.

    Args:
        url: YouTube video URL

    Returns:
        Dictionary with video metadata (title, duration, etc.)
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

        return {
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'uploader': info.get('uploader', 'Unknown'),
        }
