"""VoiceClone Source Package."""

__version__ = "0.1.0"

try:
    from .audio_utils import (
        VirtualMicConfig,
        send_to_virtual_mic,
        play_tts_output,
        route_file_to_mic,
        resample_audio,
        ensure_sink_running,
    )
    __all__ = [
        "VirtualMicConfig",
        "send_to_virtual_mic",
        "play_tts_output",
        "route_file_to_mic",
        "resample_audio",
        "ensure_sink_running",
        "__version__",
    ]
except (ImportError, OSError) as e:
    # audio_utils requires PortAudio which may not be available in all environments
    # This allows tests and other modules to work without it
    __all__ = ["__version__"]
    import warnings
    warnings.warn(f"audio_utils module not available: {e}", ImportWarning)

# Export TTS engine classes
try:
    from .tts_config import TTSConfig, SynthesisResult
    from .tts_exceptions import (
        TTSError, APIError, NetworkError, ModelLoadError,
        VoiceProfileError, SynthesisError, TimeoutError, RetryExhaustedError,
        AudioBufferError
    )
    from .tts_retry import RetryConfig, DEFAULT_RETRY_CONFIG
    from .tts_audio import AudioBuffer, AudioStream
    from .tts_voice_clone_enhanced import VoiceCloner

    __all__.extend([
        "TTSConfig", "SynthesisResult",
        "TTSError", "APIError", "NetworkError", "ModelLoadError",
        "VoiceProfileError", "SynthesisError", "TimeoutError", "RetryExhaustedError",
        "AudioBufferError",
        "RetryConfig", "DEFAULT_RETRY_CONFIG",
        "AudioBuffer", "AudioStream",
        "VoiceCloner",
    ])
except ImportError as e:
    import warnings
    warnings.warn(f"Some TTS modules not available: {e}", ImportWarning)

# Export voice capture functions
try:
    from .voice_capture import (
        capture_voice_reference,
        list_input_devices,
        check_microphone,
        preprocess_audio,
        reduce_noise_spectral_subtraction,
        normalize_audio,
        resample_audio,
        convert_channels,
        convert_bit_depth,
    )
    __all__.extend([
        "capture_voice_reference",
        "list_input_devices",
        "check_microphone",
        "preprocess_audio",
        "reduce_noise_spectral_subtraction",
        "normalize_audio",
        "resample_audio",
        "convert_channels",
        "convert_bit_depth",
    ])
except (ImportError, OSError) as e:
    # voice_capture requires PortAudio which may not be available in all environments
    import warnings
    warnings.warn(f"voice_capture module not available: {e}", ImportWarning)

# Export virtual microphone manager
try:
    from .virtual_mic import (
        VirtualMicrophone,
        VirtualMicError,
        AudioRoutingError,
        DeviceCreationError,
        Platform,
        AudioStrategy,
        PlatformDetection,
    )
    __all__.extend([
        "VirtualMicrophone",
        "VirtualMicError",
        "AudioRoutingError",
        "DeviceCreationError",
        "Platform",
        "AudioStrategy",
        "PlatformDetection",
    ])
except (ImportError, OSError) as e:
    import warnings
    warnings.warn(f"virtual_mic module not available: {e}", ImportWarning)

# Export persistence manager
try:
    from .persist import PersistenceManager
    __all__.extend([
        "PersistenceManager",
    ])
except ImportError as e:
    import warnings
    warnings.warn(f"persist module not available: {e}", ImportWarning)

