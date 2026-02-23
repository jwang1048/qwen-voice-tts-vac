#!/usr/bin/env python3
"""
Unit tests for VoiceCloner module.

Tests cover:
- Voice profile creation
- Synthesis operations
- Error handling
- Streaming functionality
- Audio output formatting
"""

import pytest
import sys
import os
import numpy as np
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from src.tts_voice_clone_enhanced import VoiceCloner
from src.tts_config import TTSConfig, TTSMode, SynthesisResult
from src.tts_exceptions import (
    TTSError, APIError, ModelLoadError,
    VoiceProfileError, SynthesisError
)
from src.tts_audio import AudioStream


class TestVoiceClonerInitialization:
    """Test VoiceCloner initialization and mode detection."""

    def test_init_mock_mode(self):
        """Test initialization in mock mode."""
        cloner = VoiceCloner(mode="mock")
        assert cloner.mode == "mock"
        assert cloner.model is None
        assert cloner.voice_prompt is None

    def test_init_auto_mode(self):
        """Test initialization in auto mode (falls back to mock)."""
        cloner = VoiceCloner(mode="auto")
        # Should fall back to mock when no backend available
        assert cloner.mode == "mock"

    def test_init_with_config(self):
        """Test initialization with custom config."""
        config = TTSConfig(
            sample_rate=16000,
            device="cpu"
        )
        cloner = VoiceCloner(mode="mock", config=config)
        assert cloner.config.sample_rate == 16000
        assert cloner.config.device == "cpu"

    def test_init_invalid_mode(self):
        """Test initialization with invalid mode."""
        # Should handle invalid mode gracefully - currently keeps the mode as-is
        cloner = VoiceCloner(mode="invalid")
        # The mode is not validated, it's accepted as provided
        assert cloner.mode == "invalid"


class TestVoiceClonerMockMode:
    """Test VoiceCloner functionality in mock mode."""

    def setup_method(self):
        """Setup test fixtures."""
        self.cloner = VoiceCloner(mode="mock")
        self.cloner.load_model()

    def test_load_mock_model(self):
        """Test loading mock model."""
        assert self.cloner.model is None  # Mock doesn't set a real model
        assert self.cloner.mode == "mock"

    def test_create_voice_profile_mock(self):
        """Test creating voice profile in mock mode."""
        profile_id = self.cloner.create_voice_profile(
            reference_audio="reference.wav",
            reference_text="This is my reference voice sample."
        )
        assert profile_id is not None
        assert isinstance(profile_id, str)

    def test_synthesize_mock(self):
        """Test synthesis in mock mode."""
        result = self.cloner.synthesize(
            text="Hello, this is a test.",
            language="English"
        )
        assert result is not None
        assert isinstance(result, SynthesisResult)
        assert result.success is True
        assert result.audio is not None
        assert len(result) > 0
        assert result.sample_rate == 22050

    def test_synthesize_empty_text(self):
        """Test synthesis with empty text."""
        # Currently doesn't raise an error, just produces empty audio
        result = self.cloner.synthesize(text="", language="English")
        # Should return empty result
        assert result.success is True
        assert len(result) == 0  # No audio generated

    def test_synthesize_long_text(self):
        """Test synthesis with long text."""
        long_text = "This is a test. " * 100  # Long text
        result = self.cloner.synthesize(text=long_text, language="English")
        assert result.success is True
        assert len(result) > 0


class TestSynthesisResult:
    """Test SynthesisResult utility methods."""

    def setup_method(self):
        """Setup test fixtures."""
        self.audio = np.sin(2 * np.pi * 440 * np.linspace(0, 1, 22050)).astype(np.float32)
        self.result = SynthesisResult(
            audio=self.audio,
            sample_rate=22050,
            text="Test text",
            success=True
        )

    def test_len(self):
        """Test __len__ method."""
        assert len(self.result) == len(self.audio)

    def test_duration(self):
        """Test duration calculation."""
        duration = self.result.duration()
        assert duration == pytest.approx(1.0, rel=0.01)

    def test_get_audio(self):
        """Test get_audio method."""
        audio = self.result.get_audio()
        assert np.array_equal(audio, self.audio)

    def test_get_num_samples(self):
        """Test get_num_samples method."""
        assert self.result.get_num_samples() == len(self.audio)

    def test_get_sample_rate(self):
        """Test get_sample_rate method."""
        assert self.result.get_sample_rate() == 22050

    def test_to_stream(self):
        """Test to_stream method."""
        stream = self.result.to_stream(chunk_size=512)
        assert isinstance(stream, AudioStream)

    def test_to_bytesio(self):
        """Test to_bytesio method."""
        bio = self.result.to_bytesio(format='WAV')
        assert isinstance(bio, BytesIO)
        assert bio.getbuffer().nbytes > 0

    def test_save(self, tmp_path):
        """Test save method."""
        output_file = tmp_path / "test_output.wav"
        self.result.save(str(output_file))
        assert output_file.exists()
        assert output_file.stat().st_size > 0

    def test_to_dict(self):
        """Test to_dict method."""
        data = self.result.to_dict()
        assert isinstance(data, dict)
        assert 'sample_rate' in data
        assert 'success' in data
        # audio should not be in dict
        assert 'audio' not in data

    def test_str(self):
        """Test __str__ method."""
        s = str(self.result)
        assert "SUCCESS" in s
        assert "sample_rate" in s


class TestErrorHandling:
    """Test error handling scenarios."""

    def setup_method(self):
        """Setup test fixtures."""
        self.cloner = VoiceCloner(mode="mock")
        self.cloner.load_model()

    def test_synthesis_with_error_flag(self):
        """Test SynthesisResult with error flag."""
        result = SynthesisResult(
            audio=None,
            sample_rate=22050,
            success=False,
            error="Test error"
        )
        assert result.success is False
        assert result.error == "Test error"

    def test_result_no_audio_error(self):
        """Test methods with no audio data."""
        result = SynthesisResult(
            audio=None,
            sample_rate=22050,
            success=False,
            error="No audio"
        )

        # These should raise errors
        with pytest.raises(RuntimeError):
            result.to_stream()

        with pytest.raises(RuntimeError):
            result.save("/tmp/test.wav")

        with pytest.raises(RuntimeError):
            result.to_bytesio()


class TestStreaming:
    """Test streaming functionality."""

    def setup_method(self):
        """Setup test fixtures."""
        self.cloner = VoiceCloner(mode="mock")
        self.cloner.load_model()
        self.cloner.create_voice_profile(
            reference_audio="reference.wav",
            reference_text="Test reference"
        )

    def test_synthesize_stream(self):
        """Test streaming synthesis."""
        stream = self.cloner.synthesize_stream(
            text="This is a streaming test.",
            language="English"
        )
        assert isinstance(stream, AudioStream)

    def test_stream_chunks(self):
        """Test that stream yields chunks."""
        stream = self.cloner.synthesize_stream(
            text="This is a streaming test.",
            language="English"
        )

        chunks = list(stream)
        assert len(chunks) > 0
        assert all(isinstance(chunk, np.ndarray) for chunk in chunks)

    def test_stream_with_custom_chunk_size(self):
        """Test streaming with custom chunk size."""
        result = self.cloner.synthesize(
            text="Test text for streaming.",
            language="English"
        )

        stream = result.to_stream(chunk_size=256)
        chunks = list(stream)

        # All chunks except possibly last should be 256 samples
        if len(chunks) > 1:
            assert all(len(chunks[i]) == 256 for i in range(len(chunks) - 1))


class TestConfiguration:
    """Test TTSConfig configuration."""

    def test_default_config(self):
        """Test default configuration."""
        config = TTSConfig.default()
        assert config.sample_rate == 22050
        assert config.device == "cpu"
        assert config.enable_streaming is False

    def test_streaming_config(self):
        """Test streaming configuration."""
        config = TTSConfig.streaming(chunk_size=1024)
        assert config.enable_streaming is True
        assert config.chunk_size == 1024

    def test_robust_config(self):
        """Test robust configuration."""
        config = TTSConfig.robust()
        from src.tts_retry import AGGRESSIVE_RETRY_CONFIG
        assert config.retry_config == AGGRESSIVE_RETRY_CONFIG

    def test_config_to_dict(self):
        """Test config to dictionary conversion."""
        config = TTSConfig.default()
        data = config.to_dict()
        assert isinstance(data, dict)
        assert 'sample_rate' in data
        assert 'device' in data


class TestIntegration:
    """Integration tests for complete workflows."""

    def test_full_workflow_mock(self):
        """Test complete workflow with mock mode."""
        # Initialize
        cloner = VoiceCloner(mode="mock")

        # Load model
        cloner.load_model()

        # Create voice profile
        profile_id = cloner.create_voice_profile(
            reference_audio="reference.wav",
            reference_text="Reference text"
        )

        # Synthesize
        result = cloner.synthesize(
            text="Test synthesis.",
            language="English"
        )

        # Verify
        assert profile_id is not None
        assert result.success is True
        assert result.audio is not None

        # Convert to stream
        stream = result.to_stream()
        chunks = list(stream)
        assert len(chunks) > 0

        # Convert to bytes
        bio = result.to_bytesio()
        assert bio.getbuffer().nbytes > 0

    def test_multiple_synthesis_same_profile(self):
        """Test multiple syntheses with same voice profile."""
        cloner = VoiceCloner(mode="mock")
        cloner.load_model()

        profile_id = cloner.create_voice_profile(
            reference_audio="reference.wav",
            reference_text="Reference text"
        )

        texts = ["Text 1", "Text 2", "Text 3"]
        results = []

        for text in texts:
            result = cloner.synthesize(text=text, language="English")
            results.append(result)
            assert result.success is True

        assert len(results) == 3
        assert all(r.success for r in results)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
