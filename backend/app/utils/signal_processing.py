"""
Core Signal Processing Functions for Audio Analysis

This module implements research-grade acoustic feature extraction:
- Jitter: Pitch period perturbation using Praat algorithm
- Shimmer: Amplitude variation using Praat algorithm  
- Pitch Contour: Time-series pitch tracking using YIN algorithm
- Intensity: RMS energy in decibels

WHY THESE FUNCTIONS:
- Jitter/shimmer are gold-standard voice quality metrics (30+ years of research)
- Parselmouth provides validated Praat implementations
- Librosa's YIN algorithm is optimal for speech pitch tracking
- RMS intensity is computationally efficient and robust

USAGE:
These functions are called by FeatureExtractor to analyze 500ms audio windows
for real-time confidence anomaly detection.
"""

import numpy as np
import librosa
import parselmouth
from parselmouth.praat import call
from typing import Optional, Tuple
import warnings

from backend.app.core.config import config


def _validate_audio_input(
    audio: np.ndarray, 
    sample_rate: int,
    min_duration_ms: int = 100
) -> bool:
    """
    Validate audio input for signal processing.
    
    Args:
        audio: Input audio array
        sample_rate: Sampling rate in Hz
        min_duration_ms: Minimum required duration in milliseconds
        
    Returns:
        True if audio is valid, False otherwise
        
    Raises:
        ValueError: If audio format is invalid
    """
    # Check array format
    if not isinstance(audio, np.ndarray):
        raise ValueError(f"Audio must be numpy array, got {type(audio)}")
    
    if audio.ndim != 1:
        raise ValueError(f"Audio must be 1D array, got shape {audio.shape}")
    
    if len(audio) == 0:
        raise ValueError("Audio array is empty")
    
    # Check minimum duration
    duration_ms = (len(audio) / sample_rate) * 1000
    if duration_ms < min_duration_ms:
        return False
    
    # Check for silence (RMS below threshold)
    rms = np.sqrt(np.mean(audio**2))
    if rms < 1e-6:  # Essentially silent
        return False
    
    # Check for clipping (values at extremes)
    if np.any(np.abs(audio) > 0.99):
        warnings.warn("Audio may be clipped (values near ±1.0)", UserWarning)
    
    return True


def _create_praat_sound(audio: np.ndarray, sample_rate: int) -> parselmouth.Sound:
    """
    Create Parselmouth Sound object from NumPy array.
    
    Args:
        audio: Audio samples (normalized to [-1, 1])
        sample_rate: Sampling rate in Hz
        
    Returns:
        Parselmouth Sound object for Praat analysis
    """
    return parselmouth.Sound(audio, sampling_frequency=sample_rate)


def _extract_pitch_object(
    sound: parselmouth.Sound,
    pitch_floor: float,
    pitch_ceiling: float,
    time_step: Optional[float] = None
) -> Optional[parselmouth.Pitch]:
    """
    Extract Praat Pitch object for jitter/shimmer computation.
    
    Args:
        sound: Parselmouth Sound object
        pitch_floor: Minimum pitch in Hz
        pitch_ceiling: Maximum pitch in Hz
        time_step: Time step for pitch analysis (None = auto)
        
    Returns:
        Pitch object if successful, None if pitch cannot be extracted
    """
    try:
        pitch = sound.to_pitch(
            time_step=time_step,
            pitch_floor=pitch_floor,
            pitch_ceiling=pitch_ceiling
        )
        
        # Check if we got valid pitch frames
        if pitch.get_number_of_frames() == 0:
            return None
            
        return pitch
    except Exception:
        return None


def compute_jitter(
    audio: np.ndarray,
    sample_rate: int,
    pitch_floor: Optional[float] = None,
    pitch_ceiling: Optional[float] = None
) -> Optional[float]:
    """
    Calculate pitch period perturbation (jitter) using Praat algorithm.
    
    Jitter measures the cycle-to-cycle variation in fundamental frequency.
    High jitter indicates voice instability, often associated with stress,
    deception, or vocal pathology.
    
    Implementation uses Praat's "Jitter (local)" metric:
    - Average absolute difference between consecutive periods
    - Divided by average period
    - Expressed as percentage
    
    Args:
        audio: Audio samples as 1D NumPy array, normalized to [-1, 1]
        sample_rate: Sampling rate in Hz (typically 16000)
        pitch_floor: Minimum pitch in Hz (default from config: 75 Hz)
        pitch_ceiling: Maximum pitch in Hz (default from config: 500 Hz)
        
    Returns:
        Jitter value as decimal (e.g., 0.012 = 1.2%), or None if:
        - Audio is too short
        - Audio is unvoiced/silent
        - Pitch cannot be reliably extracted
        
    Example:
        >>> audio = load_audio("sample.wav")
        >>> jitter = compute_jitter(audio, 16000)
        >>> if jitter and jitter > 0.02:
        ...     print("High jitter detected!")
    """
    # Use config defaults if not provided
    if pitch_floor is None:
        pitch_floor = config.features.PITCH_FLOOR
    if pitch_ceiling is None:
        pitch_ceiling = config.features.PITCH_CEILING
    
    # Validate input
    try:
        if not _validate_audio_input(audio, sample_rate, min_duration_ms=100):
            return None
    except ValueError:
        return None
    
    # Create Praat Sound object
    sound = _create_praat_sound(audio, sample_rate)
    
    # Extract pitch
    pitch = _extract_pitch_object(sound, pitch_floor, pitch_ceiling)
    if pitch is None:
        return None
    
    # Compute jitter using Praat algorithm
    try:
        jitter = call(pitch, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)
        
        # Validate result
        if np.isnan(jitter) or np.isinf(jitter):
            return None
        
        # Clip to reasonable range
        jitter = np.clip(
            jitter,
            config.features.JITTER_FLOOR,
            config.features.JITTER_CEILING
        )
        
        return float(jitter)
        
    except Exception:
        return None


def compute_shimmer(
    audio: np.ndarray,
    sample_rate: int,
    pitch_floor: Optional[float] = None,
    pitch_ceiling: Optional[float] = None
) -> Optional[float]:
    """
    Calculate amplitude variation (shimmer) using Praat algorithm.
    
    Shimmer measures the cycle-to-cycle variation in amplitude.
    High shimmer indicates voice instability and is correlated with
    stress, deception attempts, and vocal strain.
    
    Implementation uses Praat's "Shimmer (local)" metric:
    - Average absolute difference between consecutive peak amplitudes
    - Divided by average amplitude
    - Expressed as percentage
    
    Args:
        audio: Audio samples as 1D NumPy array, normalized to [-1, 1]
        sample_rate: Sampling rate in Hz (typically 16000)
        pitch_floor: Minimum pitch in Hz (default from config: 75 Hz)
        pitch_ceiling: Maximum pitch in Hz (default from config: 500 Hz)
        
    Returns:
        Shimmer value as decimal (e.g., 0.045 = 4.5%), or None if:
        - Audio is too short
        - Audio is unvoiced/silent
        - Amplitude cannot be reliably measured
        
    Example:
        >>> audio = load_audio("sample.wav")
        >>> shimmer = compute_shimmer(audio, 16000)
        >>> if shimmer and shimmer > 0.10:
        ...     print("High shimmer detected!")
    """
    # Use config defaults if not provided
    if pitch_floor is None:
        pitch_floor = config.features.PITCH_FLOOR
    if pitch_ceiling is None:
        pitch_ceiling = config.features.PITCH_CEILING
    
    # Validate input
    try:
        if not _validate_audio_input(audio, sample_rate, min_duration_ms=100):
            return None
    except ValueError:
        return None
    
    # Create Praat Sound object
    sound = _create_praat_sound(audio, sample_rate)
    
    # Extract pitch (needed for shimmer calculation)
    pitch = _extract_pitch_object(sound, pitch_floor, pitch_ceiling)
    if pitch is None:
        return None
    
    # Compute shimmer using Praat algorithm
    try:
        shimmer = call(
            [sound, pitch], 
            "Get shimmer (local)", 
            0, 0, 0.0001, 0.02, 1.3, 1.6
        )
        
        # Validate result
        if np.isnan(shimmer) or np.isinf(shimmer):
            return None
        
        # Clip to reasonable range
        shimmer = np.clip(
            shimmer,
            config.features.SHIMMER_FLOOR,
            config.features.SHIMMER_CEILING
        )
        
        return float(shimmer)
        
    except Exception:
        return None


def extract_pitch_contour(
    audio: np.ndarray,
    sample_rate: int,
    pitch_floor: Optional[float] = None,
    pitch_ceiling: Optional[float] = None,
    frame_length: int = 2048
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Track pitch over time using YIN algorithm via librosa.
    
    Extracts fundamental frequency (F0) contour for visualization and
    variance analysis. YIN algorithm is robust to noise and works well
    for speech.
    
    The pitch contour reveals:
    - Overall pitch stability
    - Pitch range during speech
    - Voiced vs unvoiced segments
    - Stress-related pitch variations
    
    Args:
        audio: Audio samples as 1D NumPy array, normalized to [-1, 1]
        sample_rate: Sampling rate in Hz (typically 16000)
        pitch_floor: Minimum pitch in Hz (default from config: 75 Hz)
        pitch_ceiling: Maximum pitch in Hz (default from config: 500 Hz)
        frame_length: Analysis frame length in samples (default: 2048)
        
    Returns:
        Tuple of (times, pitches):
        - times: NumPy array of time points in seconds
        - pitches: NumPy array of F0 values in Hz (np.nan for unvoiced)
        
    Example:
        >>> audio = load_audio("sample.wav")
        >>> times, pitches = extract_pitch_contour(audio, 16000)
        >>> voiced_pitches = pitches[~np.isnan(pitches)]
        >>> mean_pitch = np.mean(voiced_pitches)
    """
    # Use config defaults if not provided
    if pitch_floor is None:
        pitch_floor = config.features.PITCH_FLOOR
    if pitch_ceiling is None:
        pitch_ceiling = config.features.PITCH_CEILING
    
    # Validate input
    try:
        if not _validate_audio_input(audio, sample_rate, min_duration_ms=50):
            # Return empty arrays for invalid input
            return np.array([]), np.array([])
    except ValueError:
        return np.array([]), np.array([])
    
    # Use librosa's pyin (probabilistic YIN) for pitch tracking
    try:
        # Calculate hop length for good time resolution
        hop_length = frame_length // 4
        
        # Extract pitch using pyin
        f0, voiced_flag, voiced_probs = librosa.pyin(
            audio,
            fmin=pitch_floor,
            fmax=pitch_ceiling,
            sr=sample_rate,
            frame_length=frame_length,
            hop_length=hop_length,
            fill_na=None  # Keep NaN for unvoiced
        )
        
        # Generate time array
        times = librosa.frames_to_time(
            np.arange(len(f0)),
            sr=sample_rate,
            hop_length=hop_length
        )
        
        return times, f0
        
    except Exception:
        # Return empty arrays on error
        return np.array([]), np.array([])


def calculate_intensity(
    audio: np.ndarray,
    sample_rate: int,
    reference: float = 1.0
) -> float:
    """
    Calculate audio intensity (RMS energy) in decibels.
    
    Intensity measures the overall energy/loudness of the audio signal.
    Sudden changes in intensity can indicate:
    - Voice masking attempts (speaking quieter during deception)
    - Stress-related vocal tension
    - Microphone distance changes
    
    Implementation:
    - Computes Root Mean Square (RMS) of audio samples
    - Converts to decibels: 20 * log10(RMS / reference)
    - Clamps to reasonable range (30-100 dB)
    
    Args:
        audio: Audio samples as 1D NumPy array, normalized to [-1, 1]
        sample_rate: Sampling rate in Hz (typically 16000)
        reference: Reference level for dB calculation (1.0 for normalized audio)
        
    Returns:
        Intensity in decibels (dB), clamped to [INTENSITY_FLOOR, INTENSITY_CEILING]
        Returns INTENSITY_FLOOR for silent audio
        
    Example:
        >>> audio = load_audio("sample.wav")
        >>> intensity = calculate_intensity(audio, 16000)
        >>> if intensity < 40:
        ...     print("Very quiet speech - possible masking")
    """
    # Validate input
    try:
        if not _validate_audio_input(audio, sample_rate, min_duration_ms=10):
            return config.features.INTENSITY_FLOOR
    except ValueError:
        return config.features.INTENSITY_FLOOR
    
    # Calculate RMS
    rms = np.sqrt(np.mean(audio**2))
    
    # Handle silence
    if rms < 1e-10:
        return config.features.INTENSITY_FLOOR
    
    # Convert to decibels
    db = 20 * np.log10(rms / reference)
    
    # Clamp to reasonable range
    db = np.clip(
        db,
        config.features.INTENSITY_FLOOR,
        config.features.INTENSITY_CEILING
    )
    
    return float(db)
