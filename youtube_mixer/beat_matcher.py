"""
Beat-aligned mixing and crossfading.
"""

import numpy as np
from pydub import AudioSegment
from typing import Tuple
from .analyzer import AudioAnalysis


class BeatMatcher:
    """Creates beat-aligned transitions between tracks."""

    def create_beat_aligned_crossfade(
        self,
        track1: AudioSegment,
        track2: AudioSegment,
        track1_analysis: AudioAnalysis,
        track2_analysis: AudioAnalysis,
        transition_point1: float,
        transition_point2: float,
        crossfade_beats: int = 4
    ) -> AudioSegment:
        """
        Create a beat-aligned crossfade between two tracks.

        Args:
            track1: First audio track
            track2: Second audio track
            track1_analysis: Analysis of first track
            track2_analysis: Analysis of second track
            transition_point1: Transition time in track1 (seconds)
            transition_point2: Transition time in track2 (seconds)
            crossfade_beats: Number of beats to crossfade over

        Returns:
            Combined audio with beat-aligned crossfade
        """
        # Calculate crossfade duration from beats
        avg_tempo = (track1_analysis.tempo + track2_analysis.tempo) / 2
        beat_duration = 60.0 / avg_tempo  # seconds per beat
        crossfade_duration = crossfade_beats * beat_duration
        crossfade_ms = int(crossfade_duration * 1000)

        # Find the nearest beats to transition points
        beat1_time = self._find_nearest_beat(transition_point1, track1_analysis.beats)
        beat2_time = self._find_nearest_beat(transition_point2, track2_analysis.beats)

        print(f"   Beat-aligned crossfade:")
        print(f"     Track 1 transition at: {beat1_time:.2f}s (beat)")
        print(f"     Track 2 transition at: {beat2_time:.2f}s (beat)")
        print(f"     Crossfade: {crossfade_beats} beats (~{crossfade_duration:.1f}s)")

        # Extract segments
        beat1_ms = int(beat1_time * 1000)
        beat2_ms = int(beat2_time * 1000)

        track1_segment = track1[:beat1_ms]
        track2_segment = track2[beat2_ms:]

        # Perform crossfade
        mixed = track1_segment.append(track2_segment, crossfade=crossfade_ms)

        return mixed

    def _find_nearest_beat(self, time: float, beats: list) -> float:
        """Find the beat nearest to the given time."""
        if not beats:
            return time

        beats_array = np.array(beats)
        idx = np.argmin(np.abs(beats_array - time))
        return float(beats_array[idx])
