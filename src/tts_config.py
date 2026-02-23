#!/usr/bin/env python3
"""
tts_config.py - Configuration classes for TTS operations

Provides TTSConfig for synthesis parameters and SynthesisResult for
structured return values from TTS operations.
"""

import json
import dataclasses
from typing import Optional, Dict, Any, TYPE_CHECKING, Generator
from enum import Enum
from io import BytesIO

if TYPE_CHECKING:
    import numpy as np


class TTSMode(Enum):
    """TTS implementation mode."""
    AUTO = "auto"
    LOCAL = "local"
    CLOUD = "cloud"
    MOCK = "mock"


@dataclasses.dataclass
class RetryConfig:
    """Configuration for retry logic with exponential backoff."""
    max_retries: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 30.0  # seconds
    exponential_base: float = 2.0
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.base_delay * (self.exponential_base ** attempt)
        return min(delay, self.max_delay)


@dataclasses.dataclass
class TTSConfig:
    """
    Configuration for TTS synthesis operations.

    Supports both local (qwen-tts) and cloud (DashScope) implementations
    with enhanced features like retry logic, streaming, and custom parameters.
    """
    # Mode selection
    mode: TTSMode = TTSMode.AUTO

    # Model configuration
    model_name: str = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
    device: str = "cpu"
    dtype: str = "float32"

    # Cloud API configuration
    api_key: Optional[str] = None
    cloud_model: str = "qwen3-tts-vc-realtime-2026-01-15"

    # Synthesis parameters
    temperature: float = 0.9
    max_tokens: int = 2048
    sample_rate: int = 22050
    language: str = "English"

    # Voice cloning parameters
    x_vector_only: bool = False

    # Streaming configuration
    enable_streaming: bool = False
    chunk_size: int = 1024  # samples per chunk

    # Retry configuration
    retry_config: RetryConfig = dataclasses.field(default_factory=RetryConfig)

    # Timeout settings
    request_timeout: float = 30.0  # seconds

    def __post_init__(self):
        """Validate configuration after initialization."""
        # Validate temperature
        if not 0.0 <= self.temperature <= 2.0:
            raise ValueError(f"temperature must be between 0.0 and 2.0, got {self.temperature}")

        # Validate chunk_size
        if self.chunk_size <= 0:
            raise ValueError(f"chunk_size must be positive, got {self.chunk_size}")

    @classmethod
    def default(cls, **kwargs) -> 'TTSConfig':
        """Create default TTS config."""
        return cls(**kwargs)

    @classmethod
    def streaming(cls, chunk_size: int = 1024, **kwargs) -> 'TTSConfig':
        """Create streaming config."""
        return cls(enable_streaming=True, chunk_size=chunk_size, **kwargs)

    @classmethod
    def high_quality(cls, **kwargs) -> 'TTSConfig':
        """Create high quality config."""
        return cls(temperature=0.7, max_tokens=4096, **kwargs)

    @classmethod
    def fast(cls, **kwargs) -> 'TTSConfig':
        """Create fast config."""
        return cls(temperature=0.9, max_tokens=1024, chunk_size=2048, **kwargs)

    @classmethod
    def robust(cls, **kwargs) -> 'TTSConfig':
        """Create robust config with aggressive retries."""
        from .tts_retry import AGGRESSIVE_RETRY_CONFIG
        return cls(retry_config=AGGRESSIVE_RETRY_CONFIG, **kwargs)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TTSConfig':
        """Create TTSConfig from dictionary."""
        # Convert mode string to enum
        if 'mode' in data and isinstance(data['mode'], str):
            data['mode'] = TTSMode(data['mode'])
        
        # Convert retry_config dict to RetryConfig
        if 'retry_config' in data and isinstance(data['retry_config'], dict):
            data['retry_config'] = RetryConfig(**data['retry_config'])
        
        return cls(**data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert TTSConfig to dictionary."""
        data = dataclasses.asdict(self)
        
        # Convert enum to string
        if 'mode' in data and isinstance(data['mode'], TTSMode):
            data['mode'] = data['mode'].value
        
        return data
    
    def save(self, filepath: str):
        """Save configuration to JSON file."""
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
    
    @classmethod
    def load(cls, filepath: str) -> 'TTSConfig':
        """Load configuration from JSON file."""
        with open(filepath, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)


@dataclasses.dataclass
class SynthesisResult:
    """
    Result object for TTS synthesis operations.

    Provides structured return value with metadata about the synthesis.
    """
    audio: Optional['np.ndarray'] = None  # Audio samples (numpy array)
    sample_rate: int = 22050  # Sample rate in Hz
    text: str = ""  # Original text that was synthesized
    language: str = "English"  # Language used for synthesis
    duration_sec: float = 0.0  # Duration in seconds (field)

    # Success/error tracking
    success: bool = True
    error: Optional[str] = None

    # Optional metadata
    model: Optional[str] = None  # Model name used
    voice_id: Optional[str] = None  # Voice profile ID used
    tokens: Optional[int] = None  # Number of tokens generated
    generation_time: Optional[float] = None  # Time taken to generate

    def __len__(self) -> int:
        """Return number of audio samples."""
        if self.audio is None:
            return 0
        return len(self.audio)

    def get_audio(self) -> 'np.ndarray':
        """
        Get audio data.

        Returns:
            Audio samples as numpy array

        Raises:
            RuntimeError: If synthesis was not successful
        """
        if not self.success:
            raise RuntimeError(f"Synthesis failed: {self.error}")
        if self.audio is None:
            raise RuntimeError("No audio data available")
        return self.audio

    def duration(self) -> float:
        """Get audio duration in seconds."""
        if self.audio is None:
            return 0.0
        return len(self.audio) / self.sample_rate

    def get_num_samples(self) -> int:
        """Get total number of samples."""
        return len(self)

    def get_sample_rate(self) -> int:
        """Get sample rate."""
        return self.sample_rate

    def to_stream(self, chunk_size: int = 1024):
        """
        Convert audio data to AudioStream for streaming playback.

        Args:
            chunk_size: Size of audio chunks in samples

        Returns:
            AudioStream object if audio data exists

        Raises:
            RuntimeError: If no audio data available
            ImportError: If tts_audio module not available
        """
        try:
            from .tts_audio import AudioStream, convert_to_stream
        except ImportError as e:
            raise RuntimeError(f"AudioStream not available: {e}")

        if self.audio is None:
            raise RuntimeError("No audio data available for streaming")

        return convert_to_stream(self.audio, self.sample_rate, chunk_size)

    def save(self, filepath: str):
        """
        Save audio data to WAV file.

        Args:
            filepath: Output file path

        Raises:
            RuntimeError: If no audio data available or save fails
        """
        if self.audio is None:
            raise RuntimeError("No audio data available to save")

        try:
            import soundfile as sf
            sf.write(filepath, self.audio, self.sample_rate)
        except ImportError:
            # Fallback to wave module
            import wave
            import struct
            import numpy as np

            # Convert to int16
            audio_int16 = (self.audio * 32767).astype(np.int16)

            # Determine number of channels
            if self.audio.ndim == 1:
                n_channels = 1
            else:
                n_channels = self.audio.shape[1]

            with wave.open(filepath, 'wb') as wav_file:
                wav_file.setnchannels(n_channels)
                wav_file.setsampwidth(2)
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(audio_int16.tobytes())

    def to_bytesio(self, format: str = 'WAV') -> BytesIO:
        """
        Convert audio data to BytesIO buffer.

        Args:
            format: Audio format (WAV, FLAC, etc.)

        Returns:
            BytesIO object containing audio data

        Raises:
            RuntimeError: If no audio data available
        """
        if self.audio is None:
            raise RuntimeError("No audio data available")

        try:
            import soundfile as sf
            buffer = BytesIO()
            sf.write(buffer, self.audio, self.sample_rate, format=format)
            buffer.seek(0)
            return buffer
        except ImportError:
            # Fallback to wave module for WAV
            if format.upper() != 'WAV':
                raise RuntimeError(f"Format '{format}' requires soundfile library")

            import wave
            import struct
            import numpy as np

            # Convert to int16
            audio_int16 = (self.audio * 32767).astype(np.int16)

            buffer = BytesIO()
            with wave.open(buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(self.sample_rate)
                wav_file.writeframes(audio_int16.tobytes())

            buffer.seek(0)
            return buffer

    def __str__(self) -> str:
        """String representation."""
        status = "SUCCESS" if self.success else "FAILED"
        return (
            f"SynthesisResult(status={status}, duration={self.duration():.2f}s, "
            f"sample_rate={self.sample_rate}, text_length={len(self.text)})"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (excluding audio array)."""
        return {
            'sample_rate': self.sample_rate,
            'text': self.text,
            'language': self.language,
            'duration': self.duration(),
            'success': self.success,
            'error': self.error,
            'model': self.model,
            'voice_id': self.voice_id,
            'tokens': self.tokens,
            'generation_time': self.generation_time,
            'num_samples': len(self.audio) if self.audio is not None else 0
        }
