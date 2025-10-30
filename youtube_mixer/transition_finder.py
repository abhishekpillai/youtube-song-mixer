"""
Find optimal transition points between songs based on beat alignment and energy.
"""

import numpy as np
from typing import Tuple
from .analyzer import AudioAnalysis


class TransitionFinder:
    """Finds optimal transition points between songs."""

    def __init__(self, transition_window: float = 30.0):
        """
        Initialize transition finder.

        Args:
            transition_window: Time window (seconds) to search for transitions
        """
        self.transition_window = transition_window

    def find_optimal_transition(
        self,
        track1_analysis: AudioAnalysis,
        track2_analysis: AudioAnalysis,
        prefer_low_energy: bool = True
    ) -> Tuple[float, float]:
        """
        Find optimal transition points for two tracks.

        Args:
            track1_analysis: Analysis of first track (find outro point)
            track2_analysis: Analysis of second track (find intro point)
            prefer_low_energy: Prefer low-energy beats for smoother transitions

        Returns:
            Tuple of (track1_transition_time, track2_transition_time) in seconds
        """
        # Find beats in transition windows
        outro_beats = self._find_outro_beats(track1_analysis)
        intro_beats = self._find_intro_beats(track2_analysis)

        if len(outro_beats) == 0:
            outro_time = max(0, track1_analysis.duration - 10)
        elif prefer_low_energy:
            # Select beat with lowest energy in window
            outro_time = self._select_low_energy_beat(
                outro_beats,
                track1_analysis.energy_profile,
                track1_analysis.sample_rate
            )
        else:
            # Use last beat in window
            outro_time = outro_beats[-1]

        if len(intro_beats) == 0:
            intro_time = 10.0
        elif prefer_low_energy:
            # Select beat with lowest energy in window
            intro_time = self._select_low_energy_beat(
                intro_beats,
                track2_analysis.energy_profile,
                track2_analysis.sample_rate
            )
        else:
            # Use first beat in window
            intro_time = intro_beats[0]

        return (float(outro_time), float(intro_time))

    def _find_outro_beats(self, analysis: AudioAnalysis) -> np.ndarray:
        """Find beats in the outro section (last N seconds)."""
        outro_start = max(0, analysis.duration - self.transition_window)
        beats = np.array(analysis.beats)
        return beats[beats >= outro_start]

    def _find_intro_beats(self, analysis: AudioAnalysis) -> np.ndarray:
        """Find beats in the intro section (first N seconds)."""
        intro_end = min(analysis.duration, self.transition_window)
        beats = np.array(analysis.beats)
        return beats[beats <= intro_end]

    def _select_low_energy_beat(
        self,
        beats: np.ndarray,
        energy_profile: list,
        sample_rate: int
    ) -> float:
        """Select the beat with lowest energy."""
        if len(beats) == 0:
            return 0.0

        # Convert beat times to energy indices
        hop_length = 512
        energy_indices = (beats * sample_rate / hop_length).astype(int)

        # Clip to valid range
        energy_indices = np.clip(energy_indices, 0, len(energy_profile) - 1)

        # Get energy values at beat positions
        beat_energies = [energy_profile[i] for i in energy_indices]

        # Return beat with lowest energy
        min_energy_idx = np.argmin(beat_energies)
        return float(beats[min_energy_idx])
