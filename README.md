# YouTube Song Mixer

Create smooth 5-minute mixes from YouTube videos with automated crossfades. Perfect for creating workout playlists, study mixes, or DJ practice sessions.

## Features

- **Simple CLI interface** - Just provide YouTube URLs and get a mixed audio file
- **Smart crossfading** - Smooth transitions between songs
- **Audio normalization** - Consistent volume levels across tracks
- **Flexible duration** - Create mixes of any length (default: 5 minutes)
- **Multiple formats** - Export to MP3, WAV, FLAC, or OGG
- **Progress tracking** - Visual progress bars for downloads and processing
- **Clean architecture** - Modular design for easy extension (beat-matching coming soon!)

## Quick Start

### Prerequisites

1. **Python 3.8-3.12** - Check with `python3 --version` (Note: Python 3.13+ not yet supported due to pydub compatibility)
2. **ffmpeg** - Required for audio processing

#### Install ffmpeg:

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt-get install ffmpeg
```

**Windows:**
Download from [https://ffmpeg.org/](https://ffmpeg.org/) and add to PATH

### Installation

1. Navigate to the project directory:
```bash
cd youtube-song-mixer
```

2. Create a virtual environment (recommended):
```bash
# Use Python 3.12 or earlier
python3.12 -m venv venv
# Or if python3 is already 3.12 or earlier:
# python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate  # On macOS/Linux
# On Windows: venv\Scripts\activate
```

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. Verify installation:
```bash
python cli.py check
```

You should see all green checkmarks ✓

**Note:** Remember to activate the virtual environment (`source venv/bin/activate`) before using the tool.

## Usage

### Basic Mix (2 songs, 5 minutes)

```bash
python cli.py mix \
  "https://youtube.com/watch?v=VIDEO_ID_1" \
  "https://youtube.com/watch?v=VIDEO_ID_2"
```

This will create `mix.mp3` in the current directory.

### Custom Mix (3 songs, 10 minutes, 5-second crossfades)

```bash
python cli.py mix \
  URL1 URL2 URL3 \
  --output my_awesome_mix.mp3 \
  --duration 10 \
  --crossfade 5
```

### All Options

```bash
python cli.py mix [OPTIONS] URL1 URL2 [URL3 ...]

Options:
  -o, --output PATH          Output file path (default: mix.mp3)
  -d, --duration FLOAT       Total mix duration in minutes (default: 5)
  -c, --crossfade FLOAT      Crossfade duration in seconds (default: 3)
  --fade-type [linear|exponential]
                             Type of fade curve (default: linear)
  --no-normalize             Skip audio normalization
  --format [mp3|wav|flac|ogg]
                             Output audio format (default: mp3)
  --bitrate TEXT             Output bitrate for lossy formats (default: 256k)
```

### Get Video Info (without downloading)

```bash
python cli.py info "https://youtube.com/watch?v=VIDEO_ID"
```

### Check Dependencies

```bash
python cli.py check
```

## Examples

### Workout Mix
Create a 30-minute high-energy mix with quick transitions:
```bash
python cli.py mix \
  URL1 URL2 URL3 URL4 URL5 \
  --duration 30 \
  --crossfade 2 \
  --output workout_mix.mp3
```

### Study Session
Create a 60-minute ambient mix with long, smooth transitions:
```bash
python cli.py mix \
  URL1 URL2 URL3 \
  --duration 60 \
  --crossfade 8 \
  --fade-type exponential \
  --output study_mix.mp3
```

### High Quality Archive
Export to lossless FLAC:
```bash
python cli.py mix \
  URL1 URL2 \
  --format flac \
  --output archive_mix.flac
```

## How It Works

1. **Download** - Uses `yt-dlp` to extract high-quality audio from YouTube
2. **Process** - Loads audio with `pydub` and applies normalization
3. **Mix** - Creates smooth crossfades between tracks
4. **Export** - Outputs to your chosen format (MP3, WAV, FLAC, OGG)
5. **Cleanup** - Automatically removes temporary files

## Project Structure

```
youtube_mixer/
├── youtube_mixer/
│   ├── __init__.py       # Package initialization
│   ├── downloader.py     # YouTube download logic (yt-dlp)
│   └── mixer.py          # Audio mixing and crossfading (pydub)
├── cli.py                # Command-line interface (Click)
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Troubleshooting

### "ffmpeg not found"
Make sure ffmpeg is installed and in your PATH. Run `ffmpeg -version` to verify.

### "Failed to download"
- Check your internet connection
- Verify the YouTube URL is valid and accessible
- Some videos may be geo-restricted or age-restricted
- Try a different video

### "ImportError: No module named..."
Install dependencies: `pip install -r requirements.txt`

### Low audio quality
Increase the bitrate: `--bitrate 320k`

### Transitions sound abrupt
Increase crossfade duration: `--crossfade 5` or `--crossfade 8`

## Future Enhancements

The codebase is structured to support advanced features:

- **Beat detection** - Find optimal transition points
- **Tempo matching** - Match song speeds for seamless transitions
- **Key detection** - Harmonic mixing for musical compatibility
- **EQ transitions** - Frequency-based crossfading
- **Waveform preview** - Visualize the mix before exporting
- **Web interface** - Browser-based UI for easier use

These can be added by extending the `mixer.py` module with `librosa` and other audio analysis libraries.

## Legal Notice

This tool is for personal use only. Respect copyright laws and YouTube's Terms of Service. Do not distribute copyrighted content without permission.

## Contributing

Built with:
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) - YouTube download
- [pydub](https://github.com/jiaaro/pydub) - Audio processing
- [Click](https://click.palletsprojects.com/) - CLI framework
- [tqdm](https://github.com/tqdm/tqdm) - Progress bars

## License

MIT License - Feel free to use and modify for personal projects.

## Support

For issues or questions, create an issue on the repository or consult the documentation for the underlying libraries.

---

**Happy mixing! 🎵**
