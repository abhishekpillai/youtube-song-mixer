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

    def __init__(self, temp_dir: Optional[str] = None):
        """
        Initialize the downloader.

        Args:
            temp_dir: Directory for temporary files. If None, uses system temp.
        """
        self.temp_dir = temp_dir or tempfile.gettempdir()
        self.downloaded_files: List[str] = []

    def download_audio(self, url: str, output_filename: Optional[str] = None) -> str:
        """
        Download audio from a YouTube URL.

        Args:
            url: YouTube video URL
            output_filename: Optional output filename (without extension)

        Returns:
            Path to the downloaded audio file (WAV format)

        Raises:
            Exception: If download fails
        """
        if output_filename is None:
            output_filename = f"audio_{len(self.downloaded_files)}"

        output_path = os.path.join(self.temp_dir, output_filename)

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
        """Remove all downloaded temporary files."""
        for file_path in self.downloaded_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"Warning: Failed to remove {file_path}: {e}")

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
