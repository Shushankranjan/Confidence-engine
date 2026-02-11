# App settings (sampling rate, window size, thresholds)
"""
Core Configuration for Confidence Integrity Engine

This file centralizes all configurable parameters for the audio analysis system.

WHY THIS FILE EXISTS:
- Single source of truth for all magic numbers
- Easy to tune thresholds without hunting through code
- Environment-specific settings (dev/prod)
- Type-safe via Pydantic BaseSettings
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal


class AudioConfig(BaseSettings):
    """Audio processing parameters"""
    
    # Sampling configuration
    SAMPLE_RATE: int = Field(
        default=16000,
        description="Audio sampling rate in Hz. 16kHz is standard for speech analysis"
    )
    
    CHANNELS: int = Field(
        default=1,
        description="Mono audio (1 channel). Stereo unnecessary for voice analysis"
    )
    
    SAMPLE_WIDTH: int = Field(
        default=2,
        description="Bytes per sample (2 = 16-bit audio)"
    )
    
    # Window configuration
    WINDOW_DURATION_MS: int = Field(
        default=500,
        description="Analysis window size in milliseconds. 500ms balances real-time vs accuracy"
    )
    
    WINDOW_OVERLAP: float = Field(
        default=0.5,
        ge=0.0,
        le=0.9,
        description="Overlap between consecutive windows (0.5 = 50% overlap for smoothing)"
    )
    
    @property
    def window_size_samples(self) -> int:
        """Calculate window size in samples"""
        return int(self.SAMPLE_RATE * self.WINDOW_DURATION_MS / 1000)
    
    @property
    def hop_length(self) -> int:
        """Calculate hop size between windows"""
        return int(self.window_size_samples * (1 - self.WINDOW_OVERLAP))


class FeatureConfig(BaseSettings):
    """Feature extraction thresholds and parameters"""
    
    # Jitter parameters
    JITTER_FLOOR: float = Field(
        default=0.0001,
        description="Minimum detectable jitter (0.01%). Below this is measurement noise"
    )
    
    JITTER_CEILING: float = Field(
        default=0.02,
        description="Maximum reasonable jitter (2%). Above indicates pathology or error"
    )
    
    # Shimmer parameters
    SHIMMER_FLOOR: float = Field(
        default=0.01,
        description="Minimum detectable shimmer (1%)"
    )
    
    SHIMMER_CEILING: float = Field(
        default=0.15,
        description="Maximum reasonable shimmer (15%)"
    )
    
    # Pitch parameters
    PITCH_FLOOR: float = Field(
        default=75.0,
        description="Minimum pitch in Hz (typical male lower bound)"
    )
    
    PITCH_CEILING: float = Field(
        default=500.0,
        description="Maximum pitch in Hz (typical female upper bound)"
    )
    
    # Intensity parameters
    INTENSITY_FLOOR: float = Field(
        default=30.0,
        description="Minimum intensity in dB (below is silence)"
    )
    
    INTENSITY_CEILING: float = Field(
        default=100.0,
        description="Maximum intensity in dB (above is clipping)"
    )


class CalibrationConfig(BaseSettings):
    """Baseline calibration settings"""
    
    CALIBRATION_DURATION_SECONDS: int = Field(
        default=60,
        ge=30,
        le=300,
        description="How long user speaks to establish baseline (60s recommended)"
    )
    
    MINIMUM_VOICED_RATIO: float = Field(
        default=0.6,
        ge=0.3,
        le=1.0,
        description="Minimum percentage of calibration that must be voiced speech (not silence)"
    )
    
    OUTLIER_THRESHOLD_SIGMA: float = Field(
        default=3.0,
        description="Standard deviations for outlier removal during calibration"
    )


class AnomalyDetectionConfig(BaseSettings):
    """Real-time anomaly detection thresholds"""
    
    # Deviation thresholds (in standard deviations from baseline)
    JITTER_ALERT_THRESHOLD: float = Field(
        default=2.0,
        description="Trigger alert if jitter exceeds baseline by this many σ"
    )
    
    SHIMMER_ALERT_THRESHOLD: float = Field(
        default=2.0,
        description="Trigger alert if shimmer exceeds baseline by this many σ"
    )
    
    PITCH_VARIANCE_ALERT_THRESHOLD: float = Field(
        default=1.5,
        description="Trigger alert if pitch variance increases by this many σ"
    )
    
    # Composite scoring weights
    JITTER_WEIGHT: float = Field(default=0.35, description="Weight for jitter in authenticity score")
    SHIMMER_WEIGHT: float = Field(default=0.25, description="Weight for shimmer in authenticity score")
    PITCH_WEIGHT: float = Field(default=0.20, description="Weight for pitch patterns in authenticity score")
    INTENSITY_WEIGHT: float = Field(default=0.20, description="Weight for intensity masking in authenticity score")
    
    # Masking detection
    HIGH_INTENSITY_THRESHOLD_PERCENTILE: float = Field(
        default=75.0,
        ge=50.0,
        le=95.0,
        description="Consider intensity 'high' if above this percentile of baseline"
    )
    
    MASKING_MULTIPLIER: float = Field(
        default=1.5,
        description="Penalty multiplier when high stress coincides with high volume"
    )


class WebSocketConfig(BaseSettings):
    """WebSocket server settings"""
    
    MAX_CONNECTIONS_PER_USER: int = Field(
        default=3,
        description="Maximum simultaneous WebSocket connections per user"
    )
    
    PING_INTERVAL: int = Field(
        default=30,
        description="WebSocket ping interval in seconds"
    )
    
    PING_TIMEOUT: int = Field(
        default=10,
        description="WebSocket ping timeout in seconds"
    )
    
    MAX_MESSAGE_SIZE: int = Field(
        default=1024 * 1024,  # 1MB
        description="Maximum WebSocket message size in bytes"
    )


class StorageConfig(BaseSettings):
    """Data persistence settings"""
    
    BASELINE_DIR: str = Field(
        default="data/baselines",
        description="Directory for storing user baseline JSON files"
    )
    
    RECORDING_DIR: str = Field(
        default="data/recordings",
        description="Directory for optional audio recordings"
    )
    
    ENABLE_AUDIO_STORAGE: bool = Field(
        default=False,
        description="Whether to save audio files (privacy consideration)"
    )
    
    MAX_BASELINE_AGE_DAYS: int = Field(
        default=90,
        description="Auto-delete baselines older than this (privacy/storage)"
    )


class AppConfig(BaseSettings):
    """Main application configuration"""
    
    # Environment
    ENV: Literal["development", "production", "testing"] = Field(
        default="development",
        description="Application environment"
    )
    
    # Server
    HOST: str = Field(default="0.0.0.0", description="Server bind address")
    PORT: int = Field(default=8000, description="Server port")
    
    # CORS
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins for frontend"
    )
    
    # Logging
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO",
        description="Logging verbosity"
    )
    
    # Feature flags
    ENABLE_WEB_SEARCH: bool = Field(
        default=False,
        description="Enable web search for algorithm research (dev only)"
    )
    
    # Nested configs
    audio: AudioConfig = Field(default_factory=AudioConfig)
    features: FeatureConfig = Field(default_factory=FeatureConfig)
    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)
    anomaly: AnomalyDetectionConfig = Field(default_factory=AnomalyDetectionConfig)
    websocket: WebSocketConfig = Field(default_factory=WebSocketConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        # Allow nested config via env vars like AUDIO_SAMPLE_RATE=22050
        env_nested_delimiter = "_"


# Singleton instance
config = AppConfig()


# Utility functions
def get_config() -> AppConfig:
    """Get global config instance"""
    return config


def reload_config():
    """Reload configuration from environment"""
    global config
    config = AppConfig()
    return config


# Validation on import
if __name__ == "__main__":
    # Test configuration loading
    print("=" * 60)
    print("CONFIDENCE ENGINE CONFIGURATION")
    print("=" * 60)
    print(f"Environment: {config.ENV}")
    print(f"Server: {config.HOST}:{config.PORT}")
    print(f"\nAudio Settings:")
    print(f"  Sample Rate: {config.audio.SAMPLE_RATE} Hz")
    print(f"  Window Duration: {config.audio.WINDOW_DURATION_MS} ms")
    print(f"  Window Samples: {config.audio.window_size_samples}")
    print(f"  Hop Length: {config.audio.hop_length}")
    print(f"\nCalibration:")
    print(f"  Duration: {config.calibration.CALIBRATION_DURATION_SECONDS} seconds")
    print(f"  Min Voiced Ratio: {config.calibration.MINIMUM_VOICED_RATIO:.1%}")
    print(f"\nAnomaly Detection:")
    print(f"  Jitter Alert Threshold: {config.anomaly.JITTER_ALERT_THRESHOLD}σ")
    print(f"  Scoring Weights: J={config.anomaly.JITTER_WEIGHT} S={config.anomaly.SHIMMER_WEIGHT}")
    print(f"\nStorage:")
    print(f"  Baseline Dir: {config.storage.BASELINE_DIR}")
    print(f"  Audio Storage: {'ENABLED' if config.storage.ENABLE_AUDIO_STORAGE else 'DISABLED'}")
    print("=" * 60)