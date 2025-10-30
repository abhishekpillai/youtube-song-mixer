"""
Audio analysis module using librosa for beat detection, tempo analysis, and feature extraction.
"""

import librosa
import numpy as np
import json
import hashlib
from pathlib import Path
from typing import Optional, List
from dataclasses import dataclass, asdict


@dataclass
class AudioAnalysis:
    """Analysis results for an audio file."""
    file_path: str
    duration: float
    tempo: float
    beats: List[float]  # Beat times in seconds
    beat_frames: List[int]
    sample_rate: int
    energy_profile: List[float]
    key: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        """Create from dictionary (JSON deserialization)."""
        return cls(**data)


class AudioAnalyzer:
    """Analyzes audio files for beat detection, tempo, and other features."""

    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize analyzer with optional caching.

        Args:
            cache_dir: Directory to cache analysis results
        """
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def analyze(
        self,
        audio_path: str,
        detect_key: bool = False,
        use_cache: bool = True
    ) -> AudioAnalysis:
        """
        Perform comprehensive audio analysis.

        Args:
            audio_path: Path to audio file
            detect_key: Whether to detect musical key (slower)
            use_cache: Use cached results if available

        Returns:
            AudioAnalysis object with all results
        """
        # Check cache
        if use_cache and self.cache_dir:
            cached = self._load_from_cache(audio_path)
            if cached:
                print(f"   ✓ Loaded cached analysis for {Path(audio_path).name}")
                return cached

        print(f"   Analyzing {Path(audio_path).name}...", end=" ", flush=True)

        # Load audio
        y, sr = librosa.load(audio_path, sr=None, mono=True)
        duration = len(y) / sr

        # Beat detection and tempo
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        beat_times = librosa.frames_to_time(beat_frames, sr=sr).tolist()

        # Energy profile (RMS over time)
        rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
        energy_profile = rms.tolist()

        # Key detection (optional)
        key = None
        if detect_key:
            key = self._detect_key(y, sr)

        analysis = AudioAnalysis(
            file_path=audio_path,
            duration=float(duration),
            tempo=float(tempo),
            beats=beat_times,
            beat_frames=beat_frames.tolist(),
            sample_rate=int(sr),
            energy_profile=energy_profile,
            key=key
        )

        # Cache results
        if use_cache and self.cache_dir:
            self._save_to_cache(audio_path, analysis)

        print(f"{float(tempo):.1f} BPM, {len(beat_times)} beats")

        return analysis

    def _detect_key(self, y: np.ndarray, sr: int) -> str:
        """Detect musical key using chromagram."""
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        chroma_avg = np.mean(chroma, axis=1)
        key_index = np.argmax(chroma_avg)
        keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        return keys[key_index]

    def _get_cache_key(self, audio_path: str) -> str:
        """Generate cache key from file path and modification time."""
        path = Path(audio_path)
        mtime = path.stat().st_mtime
        key_str = f"{path.name}_{mtime}_{path.stat().st_size}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def _load_from_cache(self, audio_path: str) -> Optional[AudioAnalysis]:
        """Load analysis from cache if available."""
        cache_key = self._get_cache_key(audio_path)
        cache_file = self.cache_dir / f"{cache_key}.json"

        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    data = json.load(f)
                return AudioAnalysis.from_dict(data)
            except Exception as e:
                print(f"Warning: Failed to load cache: {e}")
                return None
        return None

    def _save_to_cache(self, audio_path: str, analysis: AudioAnalysis):
        """Save analysis to cache."""
        cache_key = self._get_cache_key(audio_path)
        cache_file = self.cache_dir / f"{cache_key}.json"

        try:
            with open(cache_file, 'w') as f:
                json.dump(analysis.to_dict(), f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save cache: {e}")
