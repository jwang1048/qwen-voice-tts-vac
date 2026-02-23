"""
Pytest configuration and shared fixtures for VoiceClone tests.

This module provides fixtures for:
- Sample audio files
- Mock audio devices
- Mock TTS API responses
- Common test utilities
"""

import pytest
import numpy as np
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch


# Fixtures for sample audio data
@pytest.fixture
def sample_audio_mono():
    """Generate sample mono audio data at 22050 Hz."""
    return np.random.randn(22050).astype(np.float32)


@pytest.fixture
def sample_audio_stereo():
    """Generate sample stereo audio data at 48000 Hz."""
    return np.random.randn(48000, 2).astype(np.float32)


@pytest.fixture
def sample_audio_int16():
    """Generate sample audio data as int16."""
    return (np.random.randn(22050) * 0.5).astype(np.int16)


# Fixtures for sample audio files
@pytest.fixture
def temp_wav_file(tmp_path, sample_audio_mono):
    """Create a temporary WAV file with sample audio."""
    import wave
    import struct

    file_path = tmp_path / "sample.wav"
    with wave.open(str(file_path), 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(22050)
        wav_file.writeframes(sample_audio_mono.astype(np.int16).tobytes())

    return file_path


@pytest.fixture
def temp_stereo_wav_file(tmp_path, sample_audio_stereo):
    """Create a temporary stereo WAV file with sample audio."""
    import wave

    file_path = tmp_path / "sample_stereo.wav"
    with wave.open(str(file_path), 'wb') as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(48000)
        # Convert to int16 and interleave channels
        audio_int16 = (sample_audio_stereo * 32767).astype(np.int16)
        wav_file.writeframes(audio_int16.tobytes())

    return file_path


# Fixtures for mock audio devices
@pytest.fixture
def mock_sounddevice():
    """Mock sounddevice module."""
    with patch('sounddevice') as mock_sd:
        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 2, 'max_output_channels': 0},
            {'name': 'Default Output', 'max_input_channels': 0, 'max_output_channels': 2},
            {'name': 'USB Microphone', 'max_input_channels': 1, 'max_output_channels': 0},
        ]

        # Mock default device
        mock_sd.default.device = [0, 1]  # [input, output]

        # Mock recording
        def mock_rec(num_samples, **kwargs):
            # Generate silence with slight noise
            return (np.random.randn(num_samples) * 0.001).astype(np.float32)

        mock_sd.rec.side_effect = mock_rec

        # Mock playback
        mock_sd.play.return_value = None

        yield mock_sd


@pytest.fixture
def mock_subprocess():
    """Mock subprocess module."""
    with patch('subprocess') as mock_sp:
        # Mock Popen for pacat
        mock_popen = MagicMock()
        mock_popen.stdin = MagicMock()
        mock_popen.wait.return_value = 0
        mock_popen.poll.return_value = 0
        mock_sp.Popen.return_value = mock_popen

        # Mock run for simple commands
        mock_sp.run.return_value = MagicMock(
            returncode=0,
            stdout=b'',
            stderr=b''
        )

        yield mock_sp


# Fixtures for mock TTS API responses
@pytest.fixture
def mock_tts_local_response():
    """Mock response from local TTS model."""
    # Generate synthetic audio (simple sine wave for testing)
    duration = 2.0  # seconds
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate))
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440 Hz sine wave
    return audio.astype(np.float32)


@pytest.fixture
def mock_tts_cloud_response():
    """Mock response from cloud TTS API."""
    duration = 2.0  # seconds
    sample_rate = 22050
    t = np.linspace(0, duration, int(duration * sample_rate))
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)  # 440 Hz sine wave
    return audio.astype(np.float32)


@pytest.fixture
def mock_qwen_tts():
    """Mock qwen-tts local package."""
    with patch.dict('sys.modules', {'qwen_tts': MagicMock()}) as mock_modules:
        mock_tts = MagicMock()
        mock_tts.TTSModel.return_value = MagicMock()

        # Mock the generate method
        def mock_generate(text, **kwargs):
            duration = len(text) * 0.1  # Rough estimate
            sample_rate = kwargs.get('sample_rate', 22050)
            num_samples = int(duration * sample_rate)
            t = np.linspace(0, duration, num_samples)
            return (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

        mock_tts.TTSModel.return_value.generate = mock_generate

        # Mock the voice cloning methods
        mock_tts.TTSModel.return_value.create_voice_prompt.return_value = "mock_voice_prompt"
        mock_tts.TTSModel.return_value.save_voice_prompt.return_value = "/tmp/voice_prompt.pt"

        yield mock_tts


@pytest.fixture
def mock_dashscope_api():
    """Mock DashScope cloud API."""
    with patch('dashscope.audio.tts.SpeechSynthesizer') as mock_synthesizer:
        # Mock call method
        def mock_call(text, **kwargs):
            duration = len(text) * 0.1
            sample_rate = kwargs.get('sample_rate', 22050)
            num_samples = int(duration * sample_rate)
            t = np.linspace(0, duration, num_samples)
            audio = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

            # Create mock response object
            mock_response = MagicMock()
            mock_response.get_audio_data.return_value = audio.tobytes()
            mock_response.status_code = 200
            return mock_response

        mock_synthesizer.return_value.call = mock_call

        # Mock voice profile creation
        mock_synthesizer.create_voice_profile.return_value = "mock_voice_id"

        yield mock_synthesizer


# Fixtures for environment setup
@pytest.fixture
def mock_env_vars(monkeypatch):
    """Set up mock environment variables."""
    monkeypatch.setenv('DASHSCOPE_API_KEY', 'test_api_key_12345')
    monkeypatch.setenv('QWEN_TTS_MODEL_PATH', '/tmp/models')


@pytest.fixture
def clean_env_vars(monkeypatch):
    """Clear environment variables for testing."""
    monkeypatch.delenv('DASHSCOPE_API_KEY', raising=False)
    monkeypatch.delenv('QWEN_TTS_MODEL_PATH', raising=False)


# Fixtures for temporary directories
@pytest.fixture
def temp_output_dir(tmp_path):
    """Create a temporary directory for output files."""
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    return output_dir


@pytest.fixture
def temp_voice_profile_dir(tmp_path):
    """Create a temporary directory for voice profiles."""
    profile_dir = tmp_path / "voice_profiles"
    profile_dir.mkdir()
    return profile_dir


# Helper fixtures
@pytest.fixture
def sample_text():
    """Sample text for TTS synthesis."""
    return "Hello, this is a test of the voice cloning system."


@pytest.fixture
def long_text():
    """Longer text for testing synthesis."""
    return "This is a longer piece of text intended to test the TTS system with more content. " * 5


@pytest.fixture
def sample_rates():
    """Common sample rates for testing."""
    return [8000, 16000, 22050, 44100, 48000]


# Pytest hooks and configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests"
    )
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line(
        "markers", "audio: marks tests that require audio hardware (mock with fixtures)"
    )


# Test utilities
@pytest.fixture
def audio_test_helpers():
    """Helper functions for audio testing."""
    def assert_audio_properties(audio, sample_rate, expected_duration, channels=1, tolerance=0.1):
        """Assert audio has expected properties."""
        expected_samples = int(expected_duration * sample_rate)
        actual_samples = len(audio)

        # Check duration (with tolerance)
        actual_duration = actual_samples / sample_rate
        assert abs(actual_duration - expected_duration) < tolerance, \
            f"Duration mismatch: expected {expected_duration}s, got {actual_duration}s"

        # Check shape
        if channels == 1:
            assert audio.ndim == 1 or (audio.ndim == 2 and audio.shape[1] == 1)
        else:
            assert audio.ndim == 2 and audio.shape[1] == channels

    def assert_audio_range(audio, min_val=-1.0, max_val=1.0):
        """Assert audio values are within expected range."""
        assert np.min(audio) >= min_val, f"Audio minimum {np.min(audio)} below {min_val}"
        assert np.max(audio) <= max_val, f"Audio maximum {np.max(audio)} above {max_val}"

    def calculate_rms(audio):
        """Calculate RMS level of audio."""
        return np.sqrt(np.mean(audio ** 2))

    return {
        'assert_audio_properties': assert_audio_properties,
        'assert_audio_range': assert_audio_range,
        'calculate_rms': calculate_rms,
    }
