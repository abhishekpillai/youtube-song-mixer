#!/usr/bin/env python3
"""
YouTube Song Mixer - CLI Interface

Create smooth mixes from YouTube videos with simple crossfades.
"""

import sys
import tempfile
import shutil
from pathlib import Path
import click
from youtube_mixer.downloader import YouTubeDownloader, get_video_info
from youtube_mixer.mixer import AudioMixer


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    YouTube Song Mixer - Create smooth transitions between songs from YouTube.

    Examples:
        # Create a 5-minute mix from 2 songs
        python cli.py mix https://youtube.com/watch?v=... https://youtube.com/watch?v=...

        # Create a 10-minute mix with 5-second crossfades
        python cli.py mix URL1 URL2 URL3 --duration 10 --crossfade 5

        # Get info about a video without downloading
        python cli.py info https://youtube.com/watch?v=...
    """
    pass


@cli.command()
@click.argument('urls', nargs=-1, required=True)
@click.option(
    '--output', '-o',
    default='mix.mp3',
    help='Output file path (default: mix.mp3)',
    type=click.Path(),
)
@click.option(
    '--duration', '-d',
    default=5.0,
    help='Total mix duration in minutes (default: 5)',
    type=float,
)
@click.option(
    '--crossfade', '-c',
    default=3.0,
    help='Crossfade duration in seconds (default: 3)',
    type=float,
)
@click.option(
    '--fade-type',
    default='linear',
    type=click.Choice(['linear', 'exponential']),
    help='Type of fade curve (default: linear)',
)
@click.option(
    '--no-normalize',
    is_flag=True,
    help='Skip audio normalization',
)
@click.option(
    '--format',
    default='mp3',
    type=click.Choice(['mp3', 'wav', 'flac', 'ogg']),
    help='Output audio format (default: mp3)',
)
@click.option(
    '--bitrate',
    default='256k',
    help='Output bitrate for lossy formats (default: 256k)',
)
def mix(urls, output, duration, crossfade, fade_type, no_normalize, format, bitrate):
    """
    Create a mixed audio file from YouTube URLs.

    Provide 2 or more YouTube URLs as arguments. The tool will download the audio,
    create smooth crossfades between them, and export to a single file.

    Examples:
        python cli.py mix URL1 URL2
        python cli.py mix URL1 URL2 URL3 --output my_mix.mp3 --crossfade 5
    """
    if len(urls) < 2:
        click.echo("❌ Error: Need at least 2 URLs to create a mix", err=True)
        sys.exit(1)

    if len(urls) > 10:
        click.echo("❌ Error: Maximum 10 URLs supported", err=True)
        sys.exit(1)

    # Print header
    click.echo("\n" + "=" * 60)
    click.echo("🎵  YouTube Song Mixer")
    click.echo("=" * 60)

    # Create temporary directory for downloads
    temp_dir = tempfile.mkdtemp(prefix="youtube_mixer_")
    downloader = None
    audio_files = []

    try:
        # Step 1: Show video info
        click.echo(f"\n📋 Video Information:\n")
        for i, url in enumerate(urls, 1):
            try:
                info = get_video_info(url)
                click.echo(f"   {i}. {info['title']}")
                click.echo(f"      Duration: {info['duration'] // 60}:{info['duration'] % 60:02d}")
                click.echo(f"      Uploader: {info['uploader']}\n")
            except Exception as e:
                click.echo(f"   {i}. {url}")
                click.echo(f"      Warning: Could not fetch info ({str(e)})\n")

        # Step 2: Download audio
        downloader = YouTubeDownloader(temp_dir=temp_dir)
        audio_files = downloader.download_multiple(list(urls))

        # Step 3: Create mix
        mixer = AudioMixer()
        mixer.create_mix(
            audio_files=audio_files,
            total_duration_minutes=duration,
            crossfade_duration_seconds=crossfade,
            fade_type=fade_type,
            normalize_audio=not no_normalize,
        )

        # Step 4: Export
        output_path = mixer.export(
            output_path=output,
            format=format,
            bitrate=bitrate,
        )

        # Success!
        click.echo("=" * 60)
        click.echo("✨ Mix created successfully!")
        click.echo("=" * 60)
        click.echo(f"\n📁 Output: {Path(output_path).absolute()}")
        click.echo(f"⏱️  Duration: {duration} minutes")
        click.echo(f"🔀 Crossfade: {crossfade} seconds")
        click.echo(f"🎚️  Format: {format.upper()} @ {bitrate}\n")

    except KeyboardInterrupt:
        click.echo("\n\n❌ Cancelled by user", err=True)
        sys.exit(1)

    except Exception as e:
        click.echo(f"\n❌ Error: {str(e)}", err=True)
        sys.exit(1)

    finally:
        # Cleanup
        if downloader:
            downloader.cleanup()

        # Remove temp directory
        try:
            shutil.rmtree(temp_dir)
        except Exception:
            pass


@cli.command()
@click.argument('url')
def info(url):
    """
    Get information about a YouTube video without downloading.

    Example:
        python cli.py info https://youtube.com/watch?v=...
    """
    try:
        click.echo(f"\n📋 Fetching video information...\n")

        video_info = get_video_info(url)

        click.echo(f"Title:    {video_info['title']}")
        click.echo(f"Duration: {video_info['duration'] // 60}:{video_info['duration'] % 60:02d}")
        click.echo(f"Uploader: {video_info['uploader']}\n")

    except Exception as e:
        click.echo(f"\n❌ Error: {str(e)}", err=True)
        sys.exit(1)


@cli.command()
def check():
    """
    Check if all required dependencies are installed.
    """
    click.echo("\n🔍 Checking dependencies...\n")

    all_good = True

    # Check Python packages
    packages = {
        'yt_dlp': 'yt-dlp',
        'pydub': 'pydub',
        'click': 'click',
        'tqdm': 'tqdm',
    }

    for module, package in packages.items():
        try:
            __import__(module)
            click.echo(f"   ✓ {package}")
        except ImportError:
            click.echo(f"   ❌ {package} - Not installed")
            all_good = False

    # Check ffmpeg
    click.echo("\n🔍 Checking system dependencies...\n")

    import subprocess
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        click.echo("   ✓ ffmpeg")
    except (subprocess.CalledProcessError, FileNotFoundError):
        click.echo("   ❌ ffmpeg - Not installed or not in PATH")
        click.echo("\n      Install ffmpeg:")
        click.echo("      - macOS: brew install ffmpeg")
        click.echo("      - Ubuntu/Debian: sudo apt-get install ffmpeg")
        click.echo("      - Windows: Download from https://ffmpeg.org/")
        all_good = False

    if all_good:
        click.echo("\n✨ All dependencies are installed!\n")
    else:
        click.echo("\n❌ Some dependencies are missing. Please install them first.\n")
        click.echo("   Install Python packages with:")
        click.echo("   pip install -r requirements.txt\n")
        sys.exit(1)


if __name__ == '__main__':
    cli()
