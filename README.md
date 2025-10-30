# YouTube Song Mixer

Create smooth 5-minute mixes from YouTube videos with automated crossfades. Perfect for creating workout playlists, study mixes, or DJ practice sessions.

## Features

### Basic Features
- **Simple CLI interface** - Just provide YouTube URLs and get a mixed audio file
- **Smart crossfading** - Smooth transitions between songs
- **Audio normalization** - Consistent volume levels across tracks
- **Flexible duration** - Create mixes of any length (default: 5 minutes)
- **Multiple formats** - Export to MP3, WAV, FLAC, or OGG
- **Progress tracking** - Visual progress bars for downloads and processing

### Advanced Features (NEW!)
- **Beat-matched transitions** - Align beats at transition points for seamless DJ-quality mixes
- **Tempo matching** - Automatically stretch songs to match BPM without changing pitch
- **Intelligent transition detection** - Find optimal transition points using energy analysis
- **Analysis caching** - Fast re-runs by caching beat detection results
- **Key detection** - Detect musical keys for harmonic mixing (optional)

## Quick Start

### Prerequisites

1. **Python 3.8-3.12** - Check with `python3 --version` (Note: Python 3.13+ not yet supported due to pydub compatibility)
2. **ffmpeg** - Required for audio processing
3. **rubberband** - Required for advanced tempo-matching features (optional)

#### Install System Dependencies:

**macOS:**
```bash
brew install ffmpeg
brew install rubberband  # For advanced tempo-matching
```

**Ubuntu/Debian:**
```bash
sudo apt-get install ffmpeg
sudo apt-get install rubberband-cli  # For advanced tempo-matching
```

**Windows:**
- Download ffmpeg from [https://ffmpeg.org/](https://ffmpeg.org/) and add to PATH
- Download rubberband from [https://breakfastquay.com/rubberband/](https://breakfastquay.com/rubberband/) (for advanced features)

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

Basic Options:
  -o, --output PATH          Output file path (default: mix.mp3)
  -d, --duration FLOAT       Total mix duration in minutes (default: 5)
  -c, --crossfade FLOAT      Crossfade duration in seconds (default: 3)
  --fade-type [linear|exponential]
                             Type of fade curve (default: linear)
  --no-normalize             Skip audio normalization
  --format [mp3|wav|flac|ogg]
                             Output audio format (default: mp3)
  --bitrate TEXT             Output bitrate for lossy formats (default: 256k)

Advanced Options:
  --beat-match               Enable beat-matched transitions (requires librosa)
  --tempo-match              Match tempo across tracks (time-stretching)
  --crossfade-beats INT      Number of beats for crossfade (default: 4)
  --detect-key               Detect musical key for harmonic mixing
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

## Advanced Examples

### Professional DJ Mix (Beat-Matched)
Create a seamless mix with beat-aligned transitions:
```bash
python3 cli.py mix \
  URL1 URL2 URL3 \
  --beat-match \
  --output dj_mix.mp3
```

This will:
- Detect beats and tempo in each track
- Find optimal transition points (low-energy beats)
- Align beats for seamless transitions
- Crossfade over 4 beats (configurable)

### Tempo-Matched Mix
Match all tracks to the same BPM for consistent energy:
```bash
python3 cli.py mix \
  URL1 URL2 URL3 \
  --beat-match \
  --tempo-match \
  --crossfade-beats 8 \
  --output tempo_matched.mp3
```

This will:
- Analyze tempo of all tracks
- Stretch songs to match median BPM (without pitch change)
- Create beat-aligned transitions with 8-beat crossfades

### Harmonic Mixing
Detect keys for harmonically compatible transitions:
```bash
python3 cli.py mix \
  URL1 URL2 URL3 \
  --beat-match \
  --tempo-match \
  --detect-key \
  --output harmonic_mix.mp3
```

### Quick Advanced Mix
For the best results with minimal effort:
```bash
python3 cli.py mix URL1 URL2 URL3 --beat-match --tempo-match
```

## How It Works

### Basic Mode
1. **Download** - Uses `yt-dlp` to extract high-quality audio from YouTube
2. **Process** - Loads audio with `pydub` and applies normalization
3. **Mix** - Creates smooth crossfades between tracks
4. **Export** - Outputs to your chosen format (MP3, WAV, FLAC, OGG)
5. **Cleanup** - Automatically removes temporary files

### Advanced Mode (with --beat-match or --tempo-match)
1. **Download** - Uses `yt-dlp` to extract high-quality audio
2. **Analyze** - Uses `librosa` to detect beats, tempo, and energy levels
3. **Process** - Loads and normalizes audio
4. **Tempo Match** (if enabled) - Stretches tracks to match BPM using `pyrubberband`
5. **Find Transitions** - Identifies optimal transition points using energy analysis
6. **Mix** - Creates beat-aligned crossfades at transition points
7. **Export** - Outputs to your chosen format
8. **Cleanup** - Removes temporary files and caches analysis

## Project Structure

```
youtube_mixer/
├── youtube_mixer/
│   ├── __init__.py           # Package initialization
│   ├── downloader.py         # YouTube download (yt-dlp)
│   ├── mixer.py              # Audio mixing (pydub + advanced)
│   ├── analyzer.py           # Beat/tempo detection (librosa)
│   ├── beat_matcher.py       # Beat-aligned crossfading
│   ├── tempo_matcher.py      # Tempo matching (pyrubberband)
│   └── transition_finder.py  # Optimal transition detection
├── cli.py                    # CLI interface (Click)
├── requirements.txt          # Python dependencies
└── README.md                # This file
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

Or use beat-matching for professional transitions: `--beat-match`

### "ImportError" with advanced features
Make sure advanced dependencies are installed:
```bash
pip install librosa pyrubberband soundfile numba
brew install rubberband  # macOS
```

### Beat detection seems inaccurate
- Beat detection works best with electronic music and clear rhythms
- Accuracy varies: ~95% for electronic, ~75% for complex music
- Analysis results are cached - delete cache if re-analysis needed

### Tempo matching sounds distorted
- Large tempo changes (>15%) can create artifacts
- The tool limits stretching to ±15% by default
- Use pyrubberband (better quality) instead of librosa fallback

## Performance Notes

### Analysis Time
- First run: ~8-15 seconds per 3-minute song
- Subsequent runs: <1 second (uses cached analysis)
- Tempo matching adds ~5-10 seconds per song

### Memory Usage
- Basic mode: ~50-100 MB
- Advanced mode: ~200-300 MB peak during analysis

## Future Enhancements

Potential features for future versions:

- **EQ transitions** - Frequency-based crossfading (high-pass out, low-pass in)
- **Waveform preview** - Visualize the mix before exporting
- **Web interface** - Browser-based UI for easier use
- **Playlist generation** - Auto-generate mixes from playlists
- **Advanced key detection** - Camelot wheel integration for harmonic mixing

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
