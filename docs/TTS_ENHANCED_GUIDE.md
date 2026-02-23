# Enhanced TTS Engine Guide

This guide covers the enhanced Qwen TTS engine with retry logic, streaming support, and robust error handling.

## Overview

The enhanced TTS engine provides:

- **Retry Logic with Exponential Backoff**: Automatically retry failed API calls
- **Streaming Synthesis**: Get audio chunks in real-time instead of waiting
- **Audio Buffers**: Thread-safe buffering for streaming applications
- **Enhanced Error Handling**: Specific exception types with detailed messages
- **Configurable Parameters**: Fine-tune behavior for quality, speed, or reliability

## Quick Start

### Basic Usage

```python
from src.tts_voice_clone_enhanced import VoiceCloner
from src.tts_config import TTSConfig

# Initialize with default configuration
cloner = VoiceCloner(mode="auto", config=TTSConfig.default())
cloner.load_model()

# Create voice profile (local mode requires reference text)
profile_id = cloner.create_voice_profile(
    reference_audio="voice_sample.wav",
    reference_text="Hello, this is my voice sample."
)

# Synthesize speech
result = cloner.synthesize(
    text="Hello, this is a test of voice cloning.",
    language="English"
)

# Save to file
cloner.save_audio(result.audio, result.sample_rate, "output.wav")
```

### Streaming Usage

```python
# Enable streaming mode
config = TTSConfig.streaming(chunk_size=1024)
cloner = VoiceCloner(mode="auto", config=config)
cloner.load_model()

# Get audio as stream
stream = cloner.synthesize_stream(
    text="This is streaming synthesis.",
    language="English"
)

# Process chunks as they arrive
for i, chunk in enumerate(stream):
    print(f"Received chunk {i + 1}: {len(chunk)} samples")
    # Send to virtual microphone or process immediately
```

## Configuration

### Quality Presets

```python
from src.tts_config import TTSConfig

# Default - Balanced configuration
config = TTSConfig.default()

# High Quality - Optimized for audio quality
config = TTSConfig.high_quality()
# Lower temperature (0.7), more retries (3), higher max_tokens (4096)

# Fast - Optimized for speed
config = TTSConfig.fast()
# Fewer retries (1), larger chunks (2048), lower max_tokens (1024)

# Robust - Optimized for reliability
config = TTSConfig.robust()
# Max retries (5), longer timeout (120s), exponential backoff
```

### Custom Configuration

```python
from src.tts_config import TTSConfig
from src.tts_retry import RetryConfig

# Create custom retry configuration
retry_config = RetryConfig(
    max_attempts=4,
    base_delay=0.5,
    max_delay=30.0,
    exponential_base=2.0,
    jitter=True,
    jitter_factor=0.15,
    timeout=90.0
)

# Create custom TTS configuration
config = TTSConfig(
    enable_streaming=True,
    chunk_size=2048,
    chunk_duration=0.15,
    buffer_size=None,  # Unlimited buffer
    max_tokens=2048,
    temperature=0.85,
    sample_rate=22050,
    language="English",
    model_name="Qwen/Qwen3-TTS-12Hz-0.6B-Base",
    device="cpu",
    dtype="float32",
    retry_config=retry_config,
    synthesis_timeout=60.0
)

cloner = VoiceCloner(mode="local", config=config)
```

## Retry Logic

### How It Works

The retry mechanism uses exponential backoff with jitter:

1. **First attempt**: Execute immediately
2. **First retry**: Wait `base_delay` seconds
3. **Second retry**: Wait `base_delay * exponential_base` seconds
4. **Third retry**: Wait `base_delay * exponential_base^2` seconds
5. ...and so on, up to `max_delay`

**Jitter** adds randomness to delays (±10% by default) to prevent thundering herd problems.

### Configuration

```python
from src.tts_retry import RetryConfig

# Conservative retry config (few attempts, longer delays)
config = RetryConfig(
    max_attempts=2,
    base_delay=2.0,
    max_delay=10.0,
    exponential_base=2.0,
    jitter=False
)

# Aggressive retry config (many attempts, short delays)
config = RetryConfig(
    max_attempts=5,
    base_delay=0.5,
    max_delay=10.0,
    exponential_base=1.5,
    jitter=True,
    jitter_factor=0.2,
    timeout=120.0
)

# Default retry config
from src.tts_retry import DEFAULT_RETRY_CONFIG
```

### Handling Retries

The engine automatically retries on:

- Network errors
- API errors (500, 502, 503, 504)
- Timeouts
- Transient failures

After all retries are exhausted, a `RetryExhaustedError` is raised:

```python
from src.tts_exceptions import RetryExhaustedError

try:
    result = cloner.synthesize("Test text")
except RetryExhaustedError as e:
    print(f"Failed after {e.details['attempts']} attempts")
    print(f"Last error: {e.details['last_error']}")
```

## Streaming

### AudioStream API

```python
from src.tts_audio import AudioStream, convert_to_stream

# Get streaming output
stream = cloner.synthesize_stream("Streaming test")

# Iterate over chunks
for chunk in stream:
    # chunk is a numpy array of audio samples
    process_chunk(chunk)

# Or read all at once
audio = stream.read_all()
```

### AudioBuffer API

```python
from src.tts_audio import AudioBuffer

# Create buffer for streaming
buffer = AudioBuffer(sample_rate=22050, chunk_size=1024)

# Write audio data (from any source)
audio_chunk = generate_audio()
buffer.write(audio_chunk)

# Read chunks
while not buffer.is_complete():
    chunk = buffer.read_chunk()
    if chunk is not None:
        send_to_speaker(chunk)

# Read all remaining
remaining = buffer.read()
```

### Converting Between Formats

```python
from src.tts_audio import convert_to_stream, convert_to_bytesio

# Convert numpy array to stream
stream = convert_to_stream(audio_array, 22050, chunk_size=1024)

# Convert numpy array to BytesIO (WAV format)
buffer = convert_to_bytesio(audio_array, 22050, format='WAV')

# Save to file
with open('output.wav', 'wb') as f:
    f.write(buffer.getvalue())
```

## Error Handling

### Exception Hierarchy

```python
from src.tts_exceptions import (
    TTSError,           # Base exception
    APIError,           # API call errors
    NetworkError,       # Network-related errors
    ModelLoadError,     # Model loading errors
    VoiceProfileError,  # Voice profile errors
    SynthesisError,     # Synthesis errors
    TimeoutError,       # Timeout errors
    RetryExhaustedError,# Retry exhaustion
    AudioBufferError    # Buffer errors
)
```

### Error Handling Patterns

```python
from src.tts_exceptions import (
    APIError, NetworkError, ModelLoadError,
    SynthesisError, TimeoutError, RetryExhaustedError
)

try:
    result = cloner.synthesize("Test text")
except ModelLoadError as e:
    print(f"Model failed to load: {e}")
    print(f"Model name: {e.details.get('model_name')}")
except NetworkError as e:
    print(f"Network error: {e}")
    print(f"Endpoint: {e.details.get('endpoint')}")
except APIError as e:
    print(f"API error: {e}")
    print(f"Status code: {e.details.get('status_code')}")
except TimeoutError as e:
    print(f"Operation timed out: {e}")
    print(f"Timeout: {e.details.get('timeout_seconds')}s")
except RetryExhaustedError as e:
    print(f"Retries exhausted: {e}")
    print(f"Attempts: {e.details.get('attempts')}")
    print(f"Last error: {e.details.get('last_error')}")
except SynthesisError as e:
    print(f"Synthesis failed: {e}")
    print(f"Text: {e.details.get('text_preview')}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

### Getting Detailed Error Information

All TTS exceptions include a `details` dictionary:

```python
try:
    result = cloner.synthesize("Test")
except APIError as e:
    # Access error details
    status_code = e.details.get('status_code')
    response = e.details.get('response')

    print(f"API Error {status_code}: {e.message}")
    print(f"Response: {response}")
```

## API Reference

### VoiceCloner

```python
class VoiceCloner:
    def __init__(self, mode: str = "auto", config: TTSConfig = None):
        """
        Initialize voice cloner.

        Args:
            mode: 'auto', 'local', 'cloud', or 'mock'
            config: TTSConfig object (uses default if None)
        """

    def load_model(self, **kwargs):
        """Load voice cloning model."""

    def create_voice_profile(
        self,
        reference_audio: str,
        reference_text: str = None,
        **kwargs
    ) -> str:
        """
        Create voice profile from reference audio.

        Returns:
            Voice profile ID
        """

    def synthesize(
        self,
        text: str,
        language: str = None,
        **kwargs
    ) -> SynthesisResult:
        """
        Synthesize speech.

        Returns:
            SynthesisResult with audio data
        """

    def synthesize_stream(
        self,
        text: str,
        language: str = None,
        **kwargs
    ) -> AudioStream:
        """
        Synthesize speech with streaming output.

        Returns:
            AudioStream that yields chunks
        """

    def save_audio(
        self,
        audio: np.ndarray,
        sample_rate: int,
        output_file: str
    ):
        """Save audio to WAV file."""
```

### SynthesisResult

```python
class SynthesisResult:
    # Audio data
    audio: Optional[np.ndarray]  # Complete audio array
    stream: Optional[Generator]  # Audio stream generator
    buffer: Optional[AudioBuffer] # Audio buffer

    # Metadata
    text: str
    language: str
    voice_id: Optional[str]

    # Statistics
    generation_time: float
    num_samples: int
    attempts: int

    # Status
    success: bool
    error: Optional[str]

    def get_audio(self) -> np.ndarray:
        """Get audio as numpy array."""

    def to_bytesio(self) -> io.BytesIO:
        """Get audio as BytesIO buffer (WAV format)."""

    def to_stream(self, chunk_size: int = 1024) -> AudioStream:
        """Get audio as stream."""

    def duration(self) -> float:
        """Get audio duration in seconds."""
```

### TTSConfig

```python
@dataclass
class TTSConfig:
    # Retry configuration
    retry_config: RetryConfig

    # Streaming configuration
    enable_streaming: bool
    chunk_size: int
    chunk_duration: float
    buffer_size: Optional[int]

    # Synthesis parameters
    max_tokens: int
    temperature: float
    sample_rate: int
    language: str

    # Model parameters
    model_name: str
    device: str
    dtype: str

    # Cloud API parameters
    cloud_model: str
    api_key: Optional[str]

    # Voice cloning parameters
    x_vector_only: bool

    # Audio processing
    normalize_audio: bool
    trim_silence: bool
    silence_threshold: float

    # Timeout
    synthesis_timeout: Optional[float]

    @classmethod
    def default(cls) -> TTSConfig:
        """Create default configuration."""

    @classmethod
    def streaming(cls, chunk_size: int = 1024) -> TTSConfig:
        """Create streaming configuration."""

    @classmethod
    def high_quality(cls) -> TTSConfig:
        """Create high quality configuration."""

    @classmethod
    def fast(cls) -> TTSConfig:
        """Create fast configuration."""

    @classmethod
    def robust(cls) -> TTSConfig:
        """Create robust configuration."""
```

## CLI Usage

The enhanced TTS engine can be used from the command line:

```bash
# Basic usage
python src/tts_voice_clone_enhanced.py \
  --mode local \
  --create-profile voice_sample.wav \
  --ref-text "Hello, this is my voice sample." \
  --synthesize "Test of voice cloning."

# Streaming mode
python src/tts_voice_clone_enhanced.py \
  --mode local \
  --create-profile voice_sample.wav \
  --ref-text "Hello, this is my voice sample." \
  --stream \
  --synthesize "Streaming synthesis test."

# High quality mode
python src/tts_voice_clone_enhanced.py \
  --mode local \
  --create-profile voice_sample.wav \
  --ref-text "Hello, this is my voice sample." \
  --quality high \
  --synthesize "High quality voice cloning."

# Robust mode with retries
python src/tts_voice_clone_enhanced.py \
  --mode cloud \
  --create-profile voice_sample.wav \
  --robust \
  --max-retries 5 \
  --timeout 120 \
  --synthesize "Robust synthesis."

# Custom chunk size
python src/tts_voice_clone_enhanced.py \
  --mode local \
  --create-profile voice_sample.wav \
  --ref-text "Hello, this is my voice sample." \
  --stream \
  --chunk-size 2048 \
  --synthesize "Custom chunk size."
```

### CLI Options

```
--mode {auto,local,cloud,mock}
    Implementation mode (default: auto)

--create-profile AUDIO_FILE
    Create voice profile from reference audio

--ref-text TRANSCRIPT
    Reference audio transcript (required for local mode)

--synthesize TEXT
    Text to synthesize

--output FILE
    Output audio file (default: output.wav)

--language LANG
    Language (default: English)

--api-key KEY
    DashScope API key (or set DASHSCOPE_API_KEY env var)

--stream
    Enable streaming synthesis mode

--chunk-size SIZE
    Audio chunk size for streaming (default: 1024)

--quality {default,high,fast,robust}
    Quality preset (default: default)

--max-retries N
    Maximum retry attempts (default: 3)

--timeout SECONDS
    Overall timeout in seconds (default: None)

--verbose
    Enable verbose output
```

## Integration with Virtual Microphone

Example of integrating with the virtual microphone:

```python
from src.tts_voice_clone_enhanced import VoiceCloner
from src.tts_config import TTSConfig
from src.audio_utils import send_to_virtual_mic

# Configure for streaming
config = TTSConfig.streaming(chunk_size=2048)
cloner = VoiceCloner(mode="auto", config=config)
cloner.load_model()

# Create voice profile
cloner.create_voice_profile(
    reference_audio="voice_sample.wav",
    reference_text="Reference transcript."
)

# Synthesize and stream to virtual microphone
stream = cloner.synthesize_stream(
    text="This will be streamed to the virtual microphone.",
    language="English"
)

# Send chunks to virtual microphone
for chunk in stream:
    send_to_virtual_mic(chunk, sample_rate=22050)
```

## Performance Tips

1. **For low latency**: Use `TTSConfig.fast()` with smaller chunks
2. **For best quality**: Use `TTSConfig.high_quality()` with higher temperature
3. **For reliability**: Use `TTSConfig.robust()` with max retries
4. **For streaming**: Enable streaming and use appropriate chunk size based on network conditions

## Troubleshooting

### Retry Exhausted

If you consistently hit retry limits:

```python
# Increase retry attempts
config = TTSConfig.robust()
config.retry_config.max_attempts = 7
```

### Timeout Errors

If operations timeout:

```python
# Increase timeout
config.synthesis_timeout = 120.0  # 2 minutes
config.retry_config.timeout = 150.0  # 2.5 minutes total
```

### Memory Issues with Large Audio

If you encounter memory issues:

```python
# Use streaming to process in chunks
config = TTSConfig.streaming(chunk_size=1024)

# Or limit buffer size
config.buffer_size = 1048576  # 1M samples
```

## Best Practices

1. **Always handle exceptions**: Use specific exception types for better error handling
2. **Use streaming for long text**: Avoid loading entire audio into memory
3. **Configure retries appropriately**: Balance between reliability and speed
4. **Monitor retry stats**: Track `result.attempts` to identify reliability issues
5. **Test with mock mode**: Use `mode="mock"` for development and testing

## Examples

See the `tests/test_tts_enhanced.py` file for comprehensive examples of all features.
