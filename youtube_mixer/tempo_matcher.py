"""
Tempo matching and time-stretching without pitch change.
"""

import librosa
import numpy as np
from typing import Literal
from pydub import AudioSegment

try:
    import pyrubberband as pyrb
    PYRUBBERBAND_AVAILABLE = True
except ImportError:
    PYRUBBERBAND_AVAILABLE = False


StretchMethod = Literal["pyrubberband", "librosa"]


class TempoMatcher:
    """Matches tempo between tracks using time-stretching."""

    def __init__(self, method: StretchMethod = "pyrubberband"):
        """
        Initialize tempo matcher.

        Args:
            method: Time-stretching method ('pyrubberband' or 'librosa')
        """
        if method == "pyrubberband" and not PYRUBBERBAND_AVAILABLE:
            print("   Warning: pyrubberband not available, falling back to librosa")
            method = "librosa"

        self.method = method

    def match_tempo(
        self,
        audio_segment: AudioSegment,
        source_tempo: float,
        target_tempo: float,
        max_stretch: float = 0.15  # Max 15% tempo change
    ) -> AudioSegment:
        """
        Time-stretch audio to match target tempo.

        Args:
            audio_segment: pydub AudioSegment to stretch
            source_tempo: Original tempo in BPM
            target_tempo: Target tempo in BPM
            max_stretch: Maximum allowed tempo change (0.15 = 15%)

        Returns:
            Time-stretched AudioSegment
        """
        stretch_ratio = target_tempo / source_tempo

        # Check if stretch is within acceptable range
        if abs(stretch_ratio - 1.0) > max_stretch:
            print(f"   Warning: Stretch ratio {stretch_ratio:.2f} exceeds max {max_stretch}")
            # Clamp to max stretch
            if stretch_ratio > 1.0:
                stretch_ratio = 1.0 + max_stretch
            else:
                stretch_ratio = 1.0 - max_stretch

        print(f"   Stretching tempo: {source_tempo:.1f} → {target_tempo:.1f} BPM (ratio: {stretch_ratio:.2f})")

        # Convert pydub AudioSegment to numpy array
        # Get raw audio data
        samples = np.array(audio_segment.get_array_of_samples())

        # Handle stereo vs mono
        if audio_segment.channels == 2:
            samples = samples.reshape((-1, 2))
            samples = samples.T  # Transpose to (channels, samples)

        # Convert to float and normalize
        if audio_segment.sample_width == 2:  # 16-bit
            samples = samples.astype(np.float32) / 32768.0
        elif audio_segment.sample_width == 4:  # 32-bit
            samples = samples.astype(np.float32) / 2147483648.0
        else:
            samples = samples.astype(np.float32)

        sr = audio_segment.frame_rate
        y = samples

        # Ensure C-contiguous array for pyrubberband
        y = np.ascontiguousarray(y)

        # Time-stretch the audio
        try:
            if len(y.shape) == 1:
                # Mono audio
                if self.method == "pyrubberband":
                    y_stretched = pyrb.time_stretch(y, sr, stretch_ratio)
                else:
                    y_stretched = librosa.effects.time_stretch(y, rate=stretch_ratio)
            else:
                # Stereo audio - pyrubberband can handle it directly
                if self.method == "pyrubberband":
                    # For stereo, ensure shape is correct and use librosa's time_stretch as it's more reliable
                    # pyrubberband has issues with temp file creation
                    y_stretched = np.array([
                        librosa.effects.time_stretch(y[0], rate=stretch_ratio),
                        librosa.effects.time_stretch(y[1], rate=stretch_ratio)
                    ])
                else:
                    y_stretched = np.array([
                        librosa.effects.time_stretch(y[0], rate=stretch_ratio),
                        librosa.effects.time_stretch(y[1], rate=stretch_ratio)
                    ])
        except Exception as e:
            print(f"   Error during time-stretch: {e}")
            print(f"   Audio shape: {y.shape}, SR: {sr}, Ratio: {stretch_ratio}")
            raise

        # Convert stretched numpy array back to AudioSegment
        # Denormalize to int16
        y_int = (y_stretched * 32767).astype(np.int16)

        # Handle stereo vs mono
        if len(y_int.shape) == 1:
            # Mono
            stretched_segment = AudioSegment(
                y_int.tobytes(),
                frame_rate=sr,
                sample_width=2,
                channels=1
            )
        else:
            # Stereo - interleave channels
            y_interleaved = y_int.T.flatten()
            stretched_segment = AudioSegment(
                y_interleaved.tobytes(),
                frame_rate=sr,
                sample_width=2,
                channels=2
            )

        return stretched_segment
