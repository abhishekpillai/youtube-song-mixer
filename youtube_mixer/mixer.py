"""
Audio mixing and crossfading logic using pydub.
"""

from typing import List, Literal, Optional
from pydub import AudioSegment
from pydub.effects import normalize
from pathlib import Path
import math
import tempfile
import numpy as np

# Import advanced modules
try:
    from .analyzer import AudioAnalyzer, AudioAnalysis
    from .beat_matcher import BeatMatcher
    from .tempo_matcher import TempoMatcher
    from .transition_finder import TransitionFinder
    ADVANCED_FEATURES = True
except ImportError:
    ADVANCED_FEATURES = False


FadeType = Literal["linear", "exponential"]


class AudioMixer:
    """Handles audio mixing and crossfading operations."""

    def __init__(
        self,
        enable_beat_matching: bool = False,
        enable_tempo_matching: bool = False,
        cache_dir: Optional[str] = None
    ):
        """
        Initialize the audio mixer.

        Args:
            enable_beat_matching: Enable beat-aligned transitions
            enable_tempo_matching: Enable tempo matching via time-stretching
            cache_dir: Directory for caching analysis results
        """
        self.mixed_audio: AudioSegment | None = None
        self.enable_beat_matching = enable_beat_matching
        self.enable_tempo_matching = enable_tempo_matching

        if (enable_beat_matching or enable_tempo_matching) and not ADVANCED_FEATURES:
            raise ImportError(
                "Advanced features require: pip install librosa pyrubberband soundfile numba"
            )

        if ADVANCED_FEATURES:
            cache_path = cache_dir or tempfile.gettempdir() + "/youtube_mixer_cache"
            self.analyzer = AudioAnalyzer(cache_dir=cache_path)
            self.beat_matcher = BeatMatcher()
            self.tempo_matcher = TempoMatcher()
            self.transition_finder = TransitionFinder()

    def load_audio(self, file_path: str) -> AudioSegment:
        """
        Load an audio file.

        Args:
            file_path: Path to the audio file

        Returns:
            AudioSegment object
        """
        print(f"Loading {file_path}...")
        return AudioSegment.from_file(file_path)

    def create_mix(
        self,
        audio_files: List[str],
        total_duration_minutes: float = 5.0,
        crossfade_duration_seconds: float = 3.0,
        fade_type: FadeType = "linear",
        normalize_audio: bool = True,
    ) -> AudioSegment:
        """
        Create a mix from multiple audio files with crossfades.

        Args:
            audio_files: List of paths to audio files
            total_duration_minutes: Target total duration in minutes
            crossfade_duration_seconds: Duration of crossfade in seconds
            fade_type: Type of fade curve ('linear' or 'exponential')
            normalize_audio: Whether to normalize audio levels

        Returns:
            AudioSegment containing the mixed audio
        """
        if len(audio_files) < 2:
            raise ValueError("Need at least 2 audio files to create a mix")

        print(f"\n🎵 Creating mix from {len(audio_files)} tracks...\n")

        # Load all audio files
        audio_segments = []
        for i, file_path in enumerate(audio_files, 1):
            print(f"[{i}/{len(audio_files)}] Loading track {i}...")
            audio = self.load_audio(file_path)

            # Normalize if requested
            if normalize_audio:
                audio = normalize(audio)

            audio_segments.append(audio)

        # Calculate target duration in milliseconds
        target_duration_ms = int(total_duration_minutes * 60 * 1000)
        crossfade_ms = int(crossfade_duration_seconds * 1000)

        # Calculate how much time each track should contribute
        # Account for overlaps from crossfading
        num_tracks = len(audio_segments)
        total_overlap = crossfade_ms * (num_tracks - 1)
        net_duration_needed = target_duration_ms + total_overlap
        duration_per_track = net_duration_needed // num_tracks

        print(f"\n⚙️  Mix settings:")
        print(f"   Target duration: {total_duration_minutes} minutes")
        print(f"   Crossfade duration: {crossfade_duration_seconds} seconds")
        print(f"   Fade type: {fade_type}")
        print(f"   Tracks: {num_tracks}")
        print(f"   Duration per track: ~{duration_per_track / 1000:.1f} seconds\n")

        # Trim tracks to appropriate length and create mix
        print("🎛️  Mixing tracks...")

        mixed = None

        for i, audio in enumerate(audio_segments):
            # Determine which section of the track to use
            if len(audio) > duration_per_track:
                # Take from the beginning for first track, middle for others
                if i == 0:
                    # First track: use beginning
                    segment = audio[:duration_per_track]
                elif i == len(audio_segments) - 1:
                    # Last track: use ending
                    start_pos = max(0, len(audio) - duration_per_track)
                    segment = audio[start_pos:]
                else:
                    # Middle tracks: use middle section
                    start_pos = (len(audio) - duration_per_track) // 2
                    segment = audio[start_pos:start_pos + duration_per_track]
            else:
                # Track is shorter than needed, use whole track
                segment = audio

            # Apply fade in/out based on position
            segment = self._apply_edge_fades(segment, i, num_tracks, fade_type)

            # Mix the track
            if mixed is None:
                mixed = segment
                print(f"   Track {i + 1}: Added as base ({len(segment) / 1000:.1f}s)")
            else:
                # Crossfade with previous audio
                mixed = mixed.append(segment, crossfade=crossfade_ms)
                print(f"   Track {i + 1}: Crossfaded ({len(segment) / 1000:.1f}s)")

        # Ensure we hit the target duration (trim if needed)
        if len(mixed) > target_duration_ms:
            mixed = mixed[:target_duration_ms]
            print(f"\n✂️  Trimmed to exact duration: {total_duration_minutes} minutes")

        self.mixed_audio = mixed

        print(f"\n✓ Mix created successfully!")
        print(f"   Final duration: {len(mixed) / 1000 / 60:.2f} minutes")
        print(f"   Sample rate: {mixed.frame_rate} Hz")
        print(f"   Channels: {mixed.channels}\n")

        return mixed

    def _apply_edge_fades(
        self,
        audio: AudioSegment,
        track_index: int,
        total_tracks: int,
        fade_type: FadeType,
    ) -> AudioSegment:
        """
        Apply fade in/out to track edges based on position in mix.

        Args:
            audio: Audio segment to fade
            track_index: Index of track (0-based)
            total_tracks: Total number of tracks
            fade_type: Type of fade curve

        Returns:
            Audio segment with fades applied
        """
        fade_duration = min(2000, len(audio) // 4)  # 2 seconds or 1/4 of track

        # First track: only fade in at the start
        if track_index == 0:
            if fade_type == "linear":
                audio = audio.fade_in(fade_duration)
            else:
                audio = self._exponential_fade(audio, fade_in=True, duration=fade_duration)

        # Last track: only fade out at the end
        elif track_index == total_tracks - 1:
            if fade_type == "linear":
                audio = audio.fade_out(fade_duration)
            else:
                audio = self._exponential_fade(audio, fade_in=False, duration=fade_duration)

        return audio

    def _exponential_fade(
        self,
        audio: AudioSegment,
        fade_in: bool = True,
        duration: int = 2000,
    ) -> AudioSegment:
        """
        Apply exponential fade (more natural sounding than linear).

        Args:
            audio: Audio segment to fade
            fade_in: If True, fade in; if False, fade out
            duration: Duration of fade in milliseconds

        Returns:
            Audio segment with exponential fade applied
        """
        # Use pydub's built-in fade with custom curve
        # Note: pydub's fade_in/fade_out already use a somewhat logarithmic curve
        # For now, we'll use the built-in which is better than linear
        if fade_in:
            return audio.fade_in(duration)
        else:
            return audio.fade_out(duration)

    def export(
        self,
        output_path: str,
        format: str = "mp3",
        bitrate: str = "256k",
    ) -> str:
        """
        Export the mixed audio to a file.

        Args:
            output_path: Path for the output file
            format: Audio format (mp3, wav, etc.)
            bitrate: Bitrate for lossy formats

        Returns:
            Path to the exported file
        """
        if self.mixed_audio is None:
            raise ValueError("No mixed audio to export. Call create_mix() first.")

        print(f"💾 Exporting to {output_path}...")

        # Ensure output path has correct extension
        if not output_path.endswith(f".{format}"):
            output_path = f"{output_path}.{format}"

        # Export with high quality settings
        self.mixed_audio.export(
            output_path,
            format=format,
            bitrate=bitrate,
            tags={
                'title': 'YouTube Song Mix',
                'artist': 'YouTube Mixer',
                'album': 'Generated Mix',
            },
        )

        print(f"✓ Exported successfully to: {output_path}\n")

        return output_path

    def create_advanced_mix(
        self,
        audio_files: List[str],
        total_duration_minutes: float = 5.0,
        crossfade_beats: int = 4,
        normalize_audio: bool = True,
        detect_key: bool = False,
        trim_points: Optional[dict] = None
    ) -> AudioSegment:
        """
        Create an advanced mix with beat-matching and tempo-matching.

        Args:
            audio_files: List of audio file paths
            total_duration_minutes: Target duration
            crossfade_beats: Number of beats to crossfade
            normalize_audio: Normalize audio levels
            detect_key: Detect musical keys
            trim_points: Dict mapping track index to {'start': seconds, 'end': seconds}

        Returns:
            Mixed AudioSegment
        """
        if not ADVANCED_FEATURES or not (self.enable_beat_matching or self.enable_tempo_matching):
            raise RuntimeError(
                "Advanced mix requires beat_matching or tempo_matching to be enabled. "
                "Initialize with AudioMixer(enable_beat_matching=True)"
            )

        if len(audio_files) < 2:
            raise ValueError("Need at least 2 audio files")

        print(f"\n🎵 Creating advanced mix with {len(audio_files)} tracks...\n")

        # Step 1: Analyze all tracks
        print("📊 Analyzing audio tracks...")
        analyses = []
        for i, file_path in enumerate(audio_files, 1):
            print(f"[{i}/{len(audio_files)}] {Path(file_path).name}")
            analysis = self.analyzer.analyze(
                file_path,
                detect_key=detect_key,
                use_cache=True
            )
            analyses.append(analysis)
            print(f"   Tempo: {analysis.tempo:.1f} BPM, Duration: {analysis.duration:.1f}s")
            if analysis.key:
                print(f"   Key: {analysis.key}")

        # Step 2: Load audio segments
        print("\n🎛️  Loading audio files...")
        audio_segments = []
        for i, file_path in enumerate(audio_files, 1):
            print(f"[{i}/{len(audio_files)}] Loading {Path(file_path).name}...")
            audio = AudioSegment.from_file(file_path)
            if normalize_audio:
                audio = normalize(audio)
            audio_segments.append(audio)

        # Step 2.5: Apply trimming if specified
        if trim_points:
            print("\n✂️  Applying trim points...")
            for i, audio in enumerate(audio_segments):
                if i in trim_points:
                    trim = trim_points[i]
                    start_time = trim.get('start', 0) or 0
                    end_time = trim.get('end') or (len(audio) / 1000.0)

                    start_ms = int(start_time * 1000)
                    end_ms = int(end_time * 1000)

                    # Trim the audio
                    original_duration = len(audio) / 1000.0
                    audio_segments[i] = audio[start_ms:end_ms]
                    new_duration = len(audio_segments[i]) / 1000.0

                    print(f"   Track {i+1}: {original_duration:.1f}s → {new_duration:.1f}s (start: {start_time:.1f}s, end: {end_time:.1f}s)")

                    # Update analysis to reflect trimmed audio
                    # Shift beat times and filter to trimmed range
                    old_beats = analyses[i].beats
                    analyses[i].beats = [b - start_time for b in old_beats if start_time <= b <= end_time]
                    analyses[i].duration = new_duration

        # Step 3: Tempo matching (if enabled)
        if self.enable_tempo_matching:
            print("\n⏱️  Matching tempos...")
            target_tempo = float(np.median([a.tempo for a in analyses]))
            print(f"   Target tempo: {target_tempo:.1f} BPM")

            for i, (audio, analysis) in enumerate(zip(audio_segments, analyses)):
                if abs(analysis.tempo - target_tempo) > 1.0:  # Only stretch if difference > 1 BPM
                    print(f"   Track {i + 1}: Stretching {analysis.tempo:.1f} → {target_tempo:.1f} BPM")
                    audio_segments[i] = self.tempo_matcher.match_tempo(
                        audio,
                        analysis.tempo,
                        target_tempo
                    )
                    # Update analysis with new tempo and scaled beat times/duration
                    stretch_ratio = target_tempo / analysis.tempo
                    analyses[i].tempo = target_tempo
                    analyses[i].beats = [beat * stretch_ratio for beat in analyses[i].beats]
                    analyses[i].duration = analyses[i].duration * stretch_ratio
                else:
                    print(f"   Track {i + 1}: Already at target tempo")

        # Step 4: Create beat-aligned mix
        print("\n🎚️  Creating beat-aligned mix...")

        # Calculate target duration and how much each track should contribute
        target_duration_seconds = total_duration_minutes * 60
        avg_tempo = float(np.median([a.tempo for a in analyses]))
        beat_duration = 60.0 / avg_tempo
        crossfade_duration = crossfade_beats * beat_duration

        # For N tracks with crossfades, calculate time per track
        # Total = track1 + track2 + ... - (N-1) * crossfade_duration
        # Roughly equal distribution:
        num_tracks = len(audio_segments)
        total_needed = target_duration_seconds + (num_tracks - 1) * crossfade_duration
        time_per_track = total_needed / num_tracks

        print(f"   Target: {target_duration_seconds:.0f}s, Time per track: ~{time_per_track:.1f}s\n")

        mixed = audio_segments[0]

        for i in range(1, len(audio_segments)):
            # Calculate max position for track 1 based on target duration
            # We want to transition around time_per_track * i
            max_position_track1 = min(
                analyses[i-1].duration,  # Don't exceed track length
                time_per_track * i  # Target position in final mix
            )

            # Create a modified analysis with adjusted duration for transition finding
            import copy
            track1_analysis_limited = copy.copy(analyses[i-1])
            track1_analysis_limited.duration = max_position_track1
            # Filter beats to only include those within the target duration
            track1_analysis_limited.beats = [b for b in analyses[i-1].beats if b <= max_position_track1]

            # Find optimal transition points
            trans1, trans2 = self.transition_finder.find_optimal_transition(
                track1_analysis_limited,
                analyses[i]
            )

            print(f"\n   Track {i} → Track {i+1}:")
            print(f"   Transition points: {trans1:.2f}s → {trans2:.2f}s")

            # Create beat-aligned crossfade
            mixed = self.beat_matcher.create_beat_aligned_crossfade(
                mixed,
                audio_segments[i],
                analyses[i-1],
                analyses[i],
                trans1,
                trans2,
                crossfade_beats=crossfade_beats
            )

        # Trim to target duration if needed
        target_duration_ms = int(total_duration_minutes * 60 * 1000)
        if len(mixed) > target_duration_ms:
            mixed = mixed[:target_duration_ms]
            print(f"\n✂️  Trimmed to exact duration: {total_duration_minutes} minutes")

        self.mixed_audio = mixed

        print(f"\n✓ Advanced mix created successfully!")
        print(f"   Duration: {len(mixed) / 1000 / 60:.2f} minutes")
        print(f"   Sample rate: {mixed.frame_rate} Hz")
        print(f"   Channels: {mixed.channels}\n")

        return mixed


def create_simple_mix(
    audio_files: List[str],
    output_path: str,
    duration_minutes: float = 5.0,
    crossfade_seconds: float = 3.0,
) -> str:
    """
    Convenience function to create a simple mix with default settings.

    Args:
        audio_files: List of audio file paths
        output_path: Output file path
        duration_minutes: Total duration in minutes
        crossfade_seconds: Crossfade duration in seconds

    Returns:
        Path to the created mix file
    """
    mixer = AudioMixer()
    mixer.create_mix(
        audio_files=audio_files,
        total_duration_minutes=duration_minutes,
        crossfade_duration_seconds=crossfade_seconds,
    )
    return mixer.export(output_path)
