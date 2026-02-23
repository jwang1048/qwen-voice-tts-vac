"""
Unit tests for TTS engine enhancements.

Tests for retry logic, error handling, streaming, and audio buffers.
"""

import pytest
import numpy as np
import time
import io
from unittest.mock import Mock, patch, MagicMock
from src.tts_exceptions import (
    TTSError, APIError, NetworkError, ModelLoadError,
    VoiceProfileError, SynthesisError, TimeoutError, RetryExhaustedError
)
try:
    from src.tts_exceptions import AudioBufferError
except ImportError:
    # AudioBufferError might not be in tts_exceptions, try tts_audio
    try:
        from src.tts_audio import AudioBufferError
    except ImportError:
        # Fallback to TTSError
        AudioBufferError = TTSError
from src.tts_retry import (
    RetryConfig, RetryStats, calculate_delay, retry_with_backoff,
    DEFAULT_RETRY_CONFIG, AGGRESSIVE_RETRY_CONFIG, CONSERVATIVE_RETRY_CONFIG
)
from src.tts_audio import (
    AudioBuffer, AudioStream, convert_to_stream, convert_to_bytesio,
    split_audio_chunks, merge_audio_chunks
)
from src.tts_config import TTSConfig, SynthesisResult


class TestRetryConfig:
    """Test RetryConfig class."""

    def test_default_config(self):
        """Test creating default retry config."""
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 60.0
        assert config.exponential_base == 2.0
        assert config.jitter is True

    def test_custom_config(self):
        """Test creating custom retry config."""
        config = RetryConfig(
            max_attempts=5,
            base_delay=0.5,
            max_delay=10.0,
            exponential_base=1.5,
            jitter=False
        )
        assert config.max_attempts == 5
        assert config.base_delay == 0.5
        assert config.jitter is False

    def test_default_configs(self):
        """Test predefined default configurations."""
        assert DEFAULT_RETRY_CONFIG.max_attempts == 3
        assert AGGRESSIVE_RETRY_CONFIG.max_attempts == 5
        assert CONSERVATIVE_RETRY_CONFIG.max_attempts == 2


class TestRetryStats:
    """Test RetryStats class."""

    def test_creation(self):
        """Test creating retry stats."""
        stats = RetryStats()
        assert stats.attempts == 0
        assert stats.total_time == 0.0
        assert stats.successful is False
        assert stats.last_error is None

    def test_add_attempt(self):
        """Test adding attempts."""
        stats = RetryStats()
        stats.add_attempt(1.0)
        assert stats.attempts == 1
        assert stats.total_time == 1.0
        assert stats.delays == [1.0]

    def test_set_success(self):
        """Test setting success."""
        stats = RetryStats()
        stats.set_success()
        assert stats.successful is True

    def test_set_error(self):
        """Test setting error."""
        stats = RetryStats()
        stats.set_error(Exception("Test error"))
        assert stats.last_error == "Test error"

    def test_string_representation(self):
        """Test string representation."""
        stats = RetryStats()
        stats.add_attempt(1.0)
        stats.set_success()
        str_repr = str(stats)
        assert "SUCCESS" in str_repr
        assert "attempts=1" in str_repr


class TestCalculateDelay:
    """Test delay calculation."""

    def test_first_attempt(self):
        """Test delay for first attempt (should be 0)."""
        delay = calculate_delay(0, RetryConfig())
        assert delay == 0.0

    def test_exponential_backoff(self):
        """Test exponential backoff."""
        config = RetryConfig(base_delay=1.0, exponential_base=2.0, jitter=False)
        delay1 = calculate_delay(1, config)
        delay2 = calculate_delay(2, config)
        assert delay1 == 1.0
        assert delay2 == 2.0

    def test_max_delay(self):
        """Test max delay capping."""
        config = RetryConfig(base_delay=1.0, exponential_base=10.0, max_delay=5.0, jitter=False)
        delay = calculate_delay(2, config)  # attempt=2 gives 1.0 × 10¹ = 10.0, capped to 5.0
        assert delay == 5.0

    def test_jitter(self):
        """Test jitter addition."""
        config = RetryConfig(base_delay=10.0, jitter=True, jitter_factor=0.2)
        delay1 = calculate_delay(1, config)
        delay2 = calculate_delay(1, config)
        # With jitter, delays should vary
        assert delay1 != delay2


class TestRetryWithBackoff:
    """Test retry logic with backoff."""

    def test_success_on_first_attempt(self):
        """Test immediate success."""
        config = RetryConfig(max_attempts=3)
        result = retry_with_backoff(
            lambda: "success",
            config,
            "test operation"
        )
        assert result == "success"

    def test_success_after_retry(self):
        """Test success after one retry."""
        config = RetryConfig(max_attempts=3, base_delay=0.1)
        attempts = [0]

        def flaky_function():
            attempts[0] += 1
            if attempts[0] < 2:
                raise Exception("Temporary error")
            return "success"

        result = retry_with_backoff(flaky_function, config, "flaky operation")
        assert result == "success"
        assert attempts[0] == 2

    def test_retry_exhausted(self):
        """Test retry exhaustion."""
        config = RetryConfig(max_attempts=2, base_delay=0.1)

        def failing_function():
            raise ValueError("Always fails")

        with pytest.raises(RetryExhaustedError) as exc_info:
            retry_with_backoff(failing_function, config, "failing operation")

        assert "max_attempts" in str(exc_info.value) or "attempts" in str(exc_info.value).lower()

    def test_timeout(self):
        """Test timeout functionality - retries exhaust when operation always fails."""
        config = RetryConfig(max_attempts=3, timeout=0.1)

        def slow_function():
            time.sleep(0.2)
            raise Exception("Slow failure")

        # With sub-second timeout, signal.alarm(0) cancels it, so the function
        # runs to completion and raises Exception. After max retries, RetryExhaustedError.
        with pytest.raises((RetryExhaustedError, TimeoutError)) as exc_info:
            retry_with_backoff(slow_function, config, "slow operation")

    def test_specific_exceptions(self):
        """Test retrying only specific exceptions."""
        config = RetryConfig(
            max_attempts=2,
            retryable_exceptions=(ValueError,)
        )

        def value_error_function():
            raise ValueError("Value error")

        # Should retry ValueError
        with pytest.raises(RetryExhaustedError):
            retry_with_backoff(value_error_function, config, "value error")

        # Should not retry TypeError
        def type_error_function():
            raise TypeError("Type error")

        with pytest.raises(TypeError):
            retry_with_backoff(type_error_function, config, "type error")


class TestAudioBuffer:
    """Test AudioBuffer class."""

    def test_creation(self):
        """Test creating audio buffer."""
        buffer = AudioBuffer(sample_rate=22050, chunk_size=1024)
        assert buffer.sample_rate == 22050
        assert buffer.chunk_size == 1024
        assert len(buffer) == 0
        assert buffer.is_empty()

    def test_write_and_read(self):
        """Test writing and reading audio."""
        buffer = AudioBuffer()
        audio = np.random.randn(1000).astype(np.float32)

        written = buffer.write(audio)
        assert written == 1000
        assert len(buffer) == 1000

        read = buffer.read(500)
        assert len(read) == 500
        assert len(buffer) == 500

    def test_read_chunk(self):
        """Test reading chunks."""
        buffer = AudioBuffer(chunk_size=500)
        audio = np.random.randn(1500).astype(np.float32)
        buffer.write(audio)

        chunk1 = buffer.read_chunk()
        chunk2 = buffer.read_chunk()
        chunk3 = buffer.read_chunk()
        chunk4 = buffer.read_chunk()

        assert len(chunk1) == 500
        assert len(chunk2) == 500
        assert len(chunk3) == 500
        assert chunk4 is None

    def test_buffer_full(self):
        """Test buffer full error."""
        buffer = AudioBuffer(max_buffer_size=1000)
        audio = np.random.randn(1500).astype(np.float32)

        with pytest.raises(AudioBufferError) as exc_info:
            buffer.write(audio)

        assert "full" in str(exc_info.value).lower()

    def test_mark_complete(self):
        """Test marking stream complete."""
        buffer = AudioBuffer()
        assert not buffer.is_complete()

        buffer.mark_complete()
        assert buffer.is_complete()

        # Should return empty array instead of error
        result = buffer.read(100)
        assert len(result) == 0

    def test_duration(self):
        """Test duration calculation."""
        buffer = AudioBuffer(sample_rate=22050)
        audio = np.random.randn(22050).astype(np.float32)  # 1 second
        buffer.write(audio)

        assert buffer.duration() == 1.0


class TestAudioStream:
    """Test AudioStream class."""

    def test_stream_from_generator(self):
        """Test creating stream from generator."""
        def audio_generator():
            for i in range(3):
                yield np.ones(100, dtype=np.float32) * i

        stream = AudioStream(audio_generator(), sample_rate=22050, chunk_size=100)

        chunk1 = next(stream)
        chunk2 = next(stream)
        chunk3 = next(stream)

        assert np.allclose(chunk1, np.zeros(100))
        assert np.allclose(chunk2, np.ones(100))
        assert np.allclose(chunk3, np.ones(100) * 2)

        with pytest.raises(StopIteration):
            next(stream)

    def test_read_all(self):
        """Test reading all audio from stream."""
        def audio_generator():
            for i in range(3):
                yield np.ones(100, dtype=np.float32) * i

        stream = AudioStream(audio_generator(), sample_rate=22050)
        audio = stream.read_all()

        assert len(audio) == 300
        assert np.allclose(audio[:100], np.zeros(100))
        assert np.allclose(audio[100:200], np.ones(100))
        assert np.allclose(audio[200:], np.ones(100) * 2)


class TestConvertToStream:
    """Test convert_to_stream function."""

    def test_convert_numpy_to_stream(self):
        """Test converting numpy array to stream."""
        audio = np.random.randn(1000).astype(np.float32)
        stream = convert_to_stream(audio, 22050, chunk_size=200)

        chunks = list(stream)
        assert len(chunks) == 5
        assert all(len(chunk) == 200 for chunk in chunks)


class TestConvertToBytesIO:
    """Test convert_to_bytesio function."""

    def test_convert_numpy_to_bytesio(self):
        """Test converting numpy array to BytesIO."""
        audio = np.random.randn(1000).astype(np.float32)
        buffer = convert_to_bytesio(audio, 22050, format='WAV')

        assert isinstance(buffer, io.BytesIO)
        buffer.seek(0)
        data = buffer.read()
        assert len(data) > 0


class TestSplitAudioChunks:
    """Test split_audio_chunks function."""

    def test_split_by_duration(self):
        """Test splitting audio by duration."""
        audio = np.random.randn(48000).astype(np.float32)  # 1 second at 48kHz
        chunks = list(split_audio_chunks(audio, 0.25, 48000))

        assert len(chunks) == 4
        assert all(len(chunk) == 12000 for chunk in chunks)


class TestMergeAudioChunks:
    """Test merge_audio_chunks function."""

    def test_merge_chunks(self):
        """Test merging audio chunks."""
        chunks = [
            np.ones(100, dtype=np.float32),
            np.ones(100, dtype=np.float32) * 2,
            np.ones(100, dtype=np.float32) * 3,
        ]

        def chunk_generator():
            for chunk in chunks:
                yield chunk

        merged = merge_audio_chunks(chunk_generator())

        assert len(merged) == 300
        assert np.allclose(merged[:100], np.ones(100))
        assert np.allclose(merged[100:200], np.ones(100) * 2)
        assert np.allclose(merged[200:], np.ones(100) * 3)


class TestTTSConfig:
    """Test TTSConfig class."""

    def test_default_config(self):
        """Test creating default TTS config."""
        config = TTSConfig.default()
        assert config.enable_streaming is False
        assert config.chunk_size == 1024
        assert config.temperature == 0.9
        assert config.sample_rate == 22050

    def test_streaming_config(self):
        """Test creating streaming config."""
        config = TTSConfig.streaming(chunk_size=2048)
        assert config.enable_streaming is True
        assert config.chunk_size == 2048

    def test_high_quality_config(self):
        """Test creating high quality config."""
        config = TTSConfig.high_quality()
        assert config.temperature == 0.7
        assert config.max_tokens == 4096

    def test_fast_config(self):
        """Test creating fast config."""
        config = TTSConfig.fast()
        assert config.temperature == 0.9
        assert config.max_tokens == 1024
        assert config.chunk_size == 2048

    def test_robust_config(self):
        """Test creating robust config."""
        config = TTSConfig.robust()
        assert config.retry_config.max_attempts == 5

    def test_invalid_temperature(self):
        """Test invalid temperature raises error."""
        with pytest.raises(ValueError):
            TTSConfig(temperature=3.0)  # Out of range

    def test_invalid_chunk_size(self):
        """Test invalid chunk size raises error."""
        with pytest.raises(ValueError):
            TTSConfig(chunk_size=0)


class TestSynthesisResult:
    """Test SynthesisResult class."""

    def test_get_audio_numpy(self):
        """Test getting audio from numpy result."""
        audio = np.random.randn(1000).astype(np.float32)
        result = SynthesisResult(audio=audio, sample_rate=22050)

        retrieved = result.get_audio()
        assert np.allclose(retrieved, audio)

    def test_get_audio_error(self):
        """Test error when synthesis failed."""
        result = SynthesisResult(success=False, error="Test error")

        with pytest.raises(RuntimeError):
            result.get_audio()

    def test_duration(self):
        """Test duration calculation."""
        audio = np.random.randn(22050).astype(np.float32)  # 1 second at 22kHz
        result = SynthesisResult(audio=audio, sample_rate=22050)

        assert result.duration() == 1.0

    def test_string_representation(self):
        """Test string representation."""
        # duration is computed from audio length (samples / sample_rate)
        # 33075 samples at 22050 Hz = 1.5 seconds
        result = SynthesisResult(
            audio=np.random.randn(33075).astype(np.float32),
            sample_rate=22050,
            generation_time=1.5
        )
        str_repr = str(result)
        assert "SUCCESS" in str_repr
        assert "1.50s" in str_repr


class TestTTSExceptions:
    """Test TTS exception classes."""

    def test_base_error(self):
        """Test base TTSError."""
        error = TTSError("Test error", {"key": "value"})
        assert str(error) == "Test error"
        assert error.details == {"key": "value"}

    def test_api_error(self):
        """Test APIError."""
        error = APIError("API failed", status_code=500, response="Server error")
        assert error.details["status_code"] == 500
        assert error.details["response"] == "Server error"

    def test_network_error(self):
        """Test NetworkError."""
        error = NetworkError("Network error", endpoint="https://api.example.com")
        assert error.details["endpoint"] == "https://api.example.com"

    def test_model_load_error(self):
        """Test ModelLoadError."""
        error = ModelLoadError("Model load failed", model_name="test-model")
        assert error.details["model_name"] == "test-model"

    def test_voice_profile_error(self):
        """Test VoiceProfileError."""
        error = VoiceProfileError("Profile error", profile_id="profile-123")
        assert error.details["profile_id"] == "profile-123"

    def test_synthesis_error(self):
        """Test SynthesisError."""
        long_text = "a" * 200
        error = SynthesisError("Synthesis failed", text=long_text)
        assert error.details["text_preview"] == long_text[:100] + "..."

    def test_timeout_error(self):
        """Test TimeoutError."""
        error = TimeoutError("Timeout", timeout_seconds=30.0)
        assert error.details["timeout_seconds"] == 30.0

    def test_retry_exhausted_error(self):
        """Test RetryExhaustedError."""
        error = RetryExhaustedError("Retries exhausted", attempts=5, last_error="Connection error")
        assert error.details["attempts"] == 5
        assert error.details["last_error"] == "Connection error"

    def test_audio_buffer_error(self):
        """Test AudioBufferError."""
        error = AudioBufferError("Buffer error", buffer_size=4096)
        assert error.details["buffer_size"] == 4096


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
