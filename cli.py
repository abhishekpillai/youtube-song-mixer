#!/usr/bin/env python3
"""
YouTube Song Mixer - CLI Interface

Create smooth mixes from YouTube videos with simple crossfades.
"""

import sys
import os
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
@click.option(
    '--beat-match',
    is_flag=True,
    help='Enable beat-matched transitions (requires librosa)',
)
@click.option(
    '--tempo-match',
    is_flag=True,
    help='Match tempo across tracks (time-stretching)',
)
@click.option(
    '--crossfade-beats',
    type=int,
    default=4,
    help='Number of beats for crossfade when beat-matching (default: 4)',
)
@click.option(
    '--detect-key',
    is_flag=True,
    help='Detect musical key for harmonic mixing (slower analysis)',
)
@click.option(
    '--trim',
    multiple=True,
    help='Trim track: N:START:END (e.g., 1:30:180 starts track 1 at 30s, ends at 180s). Use : for no trim (e.g., 1:30: for start only)',
)
@click.option(
    '--interactive',
    is_flag=True,
    help='Interactively prompt for trim points after analysis',
)
def mix(urls, output, duration, crossfade, fade_type, no_normalize, format, bitrate, beat_match, tempo_match, crossfade_beats, detect_key, trim, interactive):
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

    # Create cache directory for downloads and analysis
    cache_base = os.path.expanduser("~/.cache/youtube_mixer")
    downloads_cache = os.path.join(cache_base, "downloads")
    analysis_cache = os.path.join(cache_base, "analysis")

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
        downloader = YouTubeDownloader(cache_dir=downloads_cache)
        audio_files = downloader.download_multiple(list(urls))

        # Step 2.5: Parse trim points
        trim_points = {}

        # Parse --trim options (format: N:START:END)
        for trim_spec in trim:
            try:
                parts = trim_spec.split(':')
                if len(parts) != 3:
                    click.echo(f"⚠️  Warning: Invalid trim format '{trim_spec}', expected N:START:END", err=True)
                    continue

                track_num = int(parts[0])
                start = float(parts[1]) if parts[1] else None
                end = float(parts[2]) if parts[2] else None

                # Convert to 0-indexed
                track_idx = track_num - 1
                if track_idx < 0 or track_idx >= len(audio_files):
                    click.echo(f"⚠️  Warning: Track {track_num} out of range (1-{len(audio_files)})", err=True)
                    continue

                trim_points[track_idx] = {'start': start, 'end': end}
            except ValueError as e:
                click.echo(f"⚠️  Warning: Invalid trim format '{trim_spec}': {e}", err=True)

        # Interactive mode: prompt for trim points
        if interactive:
            # Need to analyze tracks first to show durations
            if beat_match or tempo_match:
                from youtube_mixer.analyzer import AudioAnalyzer
                analyzer = AudioAnalyzer(cache_dir=analysis_cache)

                click.echo("\n📊 Analyzing tracks for trim points...\n")
                analyses = []
                for i, file_path in enumerate(audio_files, 1):
                    analysis = analyzer.analyze(file_path, detect_key=False, use_cache=True)
                    analyses.append(analysis)
                    click.echo(f"   Track {i}: {analysis.duration:.1f}s ({int(analysis.duration // 60)}:{int(analysis.duration % 60):02d})")

                click.echo("\n✂️  Set trim points (press Enter to use defaults):\n")

                for i in range(len(audio_files)):
                    if i not in trim_points:
                        trim_points[i] = {}

                    # Prompt for start
                    if trim_points[i].get('start') is None:
                        start_input = click.prompt(f"   Track {i+1} start (seconds)", default='0', show_default=True)
                        try:
                            start_val = float(start_input)
                            trim_points[i]['start'] = start_val if start_val > 0 else None
                        except ValueError:
                            trim_points[i]['start'] = None

                    # Prompt for end
                    if trim_points[i].get('end') is None:
                        end_default = f"{analyses[i].duration:.0f}"
                        end_input = click.prompt(f"   Track {i+1} end (seconds)", default=end_default, show_default=True)
                        try:
                            end_val = float(end_input)
                            trim_points[i]['end'] = end_val if end_val < analyses[i].duration else None
                        except ValueError:
                            trim_points[i]['end'] = None

                    click.echo()
            else:
                click.echo("⚠️  Interactive mode requires --beat-match or --tempo-match", err=True)

        # Step 3: Create mix
        # Use advanced features if requested
        if beat_match or tempo_match:
            mixer = AudioMixer(
                enable_beat_matching=beat_match,
                enable_tempo_matching=tempo_match,
                cache_dir=analysis_cache
            )
            mixer.create_advanced_mix(
                audio_files=audio_files,
                total_duration_minutes=duration,
                crossfade_beats=crossfade_beats,
                normalize_audio=not no_normalize,
                detect_key=detect_key,
                trim_points=trim_points if trim_points else None,
            )
        else:
            # Simple mode (backward compatible)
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
        if beat_match or tempo_match:
            click.echo(f"🎚️  Crossfade: {crossfade_beats} beats")
            features = []
            if beat_match:
                features.append("beat-matching")
            if tempo_match:
                features.append("tempo-matching")
            if detect_key:
                features.append("key-detection")
            click.echo(f"🎵  Features: {', '.join(features)}")
        else:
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
        # Note: Cache directories are persistent and not deleted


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
