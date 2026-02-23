"""Test audio utilities module."""

import pytest
import numpy as np
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from src.audio_utils import (
    VirtualMicConfig,
    resample_audio,
    send_numpy_to_mic,
    route_file_to_mic,
    send_to_virtual_mic,
    play_tts_output,
)


class TestVirtualMicConfig:
    """Test VirtualMicConfig class."""

    def test_virtual_mic_config_creation(self):
        """Test creating a VirtualMicConfig object."""
        config = VirtualMicConfig()
        assert config.sink_name == "voiceclone_mic"
        assert config.sample_rate == 48000
        assert config.format == "s16le"
        assert config.channels == 2

    def test_virtual_mic_config_custom(self):
        """Test creating a VirtualMicConfig with custom parameters."""
        config = VirtualMicConfig(
            sink_name="custom_sink",
            sample_rate=44100,
            format="f32le",
            channels=1
        )
        assert config.sink_name == "custom_sink"
        assert config.sample_rate == 44100
        assert config.format == "f32le"
        assert config.channels == 1

    def test_virtual_mic_config_from_file(self, tmp_path):
        """Test loading configuration from JSON file."""
        config_file = tmp_path / "audio_config.json"
        config_content = {
            "sink_name": "test_sink",
            "sample_rate": 22050,
            "format": "s16le",
            "channels": 1,
            "audio_server": "pulseaudio",
            "status": "active"
        }

        import json
        with open(config_file, 'w') as f:
            json.dump(config_content, f)

        config = VirtualMicConfig(config_path=str(config_file))
        assert config.sink_name == "test_sink"
        assert config.sample_rate == 22050
        assert config.format == "s16le"
        assert config.channels == 1
        assert config.audio_server == "pulseaudio"
        assert config.status == "active"

    def test_virtual_mic_config_missing_file(self):
        """Test configuration with missing config file."""
        config = VirtualMicConfig(config_path="/nonexistent/config.json")
        # Should use defaults
        assert config.sink_name == "voiceclone_mic"
        assert config.sample_rate == 48000

    def test_is_configured(self, tmp_path):
        """Test is_configured method."""
        # Create a config file with active status
        config_file = tmp_path / "audio_config.json"
        import json
        with open(config_file, 'w') as f:
            json.dump({"status": "active"}, f)

        config = VirtualMicConfig(config_path=str(config_file))
        assert config.is_configured() is True

        # Test with not configured status
        config_file2 = tmp_path / "audio_config2.json"
        with open(config_file2, 'w') as f:
            json.dump({"status": "not_configured"}, f)

        config2 = VirtualMicConfig(config_path=str(config_file2))
        assert config2.is_configured() is False

    def test_virtual_mic_config_repr(self):
        """Test string representation of config."""
        config = VirtualMicConfig(sink_name="test_sink", sample_rate=22050)
        repr_str = repr(config)
        assert "test_sink" in repr_str
        assert "22050" in repr_str


class TestResampleAudio:
    """Test resample_audio function."""

    def test_resample_audio_upsampling(self):
        """Test resampling audio from lower to higher sample rate."""
        # Create 1 second of audio at 22050 Hz
        original_rate = 22050
        target_rate = 48000
        audio_data = np.random.randn(original_rate).astype(np.float32)

        # Resample
        resampled = resample_audio(audio_data, original_rate, target_rate)

        # Check output
        assert len(resampled) == target_rate
        assert resampled.dtype == np.float32

    def test_resample_audio_downsampling(self):
        """Test resampling audio from higher to lower sample rate."""
        # Create 1 second of audio at 48000 Hz
        original_rate = 48000
        target_rate = 22050
        audio_data = np.random.randn(original_rate).astype(np.float32)

        # Resample
        resampled = resample_audio(audio_data, original_rate, target_rate)

        # Check output
        assert len(resampled) == target_rate
        assert resampled.dtype == np.float32

    def test_resample_audio_same_rate(self):
        """Test resampling when source and target rates are the same."""
        rate = 22050
        audio_data = np.random.randn(rate).astype(np.float32)

        # Resample
        resampled = resample_audio(audio_data, rate, rate)

        # Check output (should be the same length)
        assert len(resampled) == len(audio_data)
        assert np.allclose(resampled, audio_data)

    def test_resample_audio_stereo(self):
        """Test resampling stereo audio."""
        original_rate = 22050
        target_rate = 48000
        audio_data = np.random.randn(original_rate, 2).astype(np.float32)

        # Resample
        resampled = resample_audio(audio_data, original_rate, target_rate, channels=2)

        # Check output
        assert resampled.shape == (target_rate, 2)
        assert resampled.dtype == np.float32

    def test_resample_audio_multi_channel(self):
        """Test resampling multi-channel audio."""
        original_rate = 16000
        target_rate = 48000
        num_channels = 5
        audio_data = np.random.randn(original_rate, num_channels).astype(np.float32)

        # Resample
        resampled = resample_audio(audio_data, original_rate, target_rate, channels=num_channels)

        # Check output
        assert resampled.shape == (target_rate, num_channels)
        assert resampled.dtype == np.float32


class TestSendNumpyToMic:
    """Test send_numpy_to_mic function."""

    @patch('src.audio_utils.sd')
    @patch('src.audio_utils.SOUNDDEVICE_AVAILABLE', True)
    def test_send_numpy_to_mic_sounddevice(self, mock_sd, sample_audio_mono):
        """Test sending audio using sounddevice."""
        config = VirtualMicConfig()
        config.status = "active"  # Make it appear configured

        # Mock sounddevice play and wait
        mock_sd.play.return_value = None
        mock_sd.wait.return_value = None

        # Create a temporary config file
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "audio_config.json")
            config.config_path = config_path
            import json
            with open(config_path, 'w') as f:
                json.dump({"status": "active"}, f)

            result = send_numpy_to_mic(sample_audio_mono, 22050, config, verbose=True)

            assert result is True
            mock_sd.play.assert_called_once()
            mock_sd.wait.assert_called_once()

    @patch('src.audio_utils.sd')
    @patch('src.audio_utils.subprocess.run')
    @patch('src.audio_utils.SOUNDDEVICE_AVAILABLE', True)
    def test_send_numpy_to_mic_sounddevice_fallback(self, mock_subprocess, mock_sd, sample_audio_mono):
        """Test fallback to pacat when sounddevice fails."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock sounddevice to fail
        mock_sd.play.side_effect = Exception("Device not found")

        # Mock subprocess.run for pacat
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b""
        mock_result.stderr = b""
        mock_subprocess.return_value = mock_result

        # Create a temporary config file
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "audio_config.json")
            config.config_path = config_path
            import json
            with open(config_path, 'w') as f:
                json.dump({"status": "active"}, f)

            result = send_numpy_to_mic(sample_audio_mono, 22050, config)

            assert result is True
            mock_subprocess.assert_called_once()

    @patch('src.audio_utils.subprocess.run')
    @patch('src.audio_utils.SOUNDDEVICE_AVAILABLE', False)
    def test_send_numpy_to_mic_pacat_only(self, mock_subprocess, sample_audio_mono):
        """Test sending audio using only pacat (no sounddevice)."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock subprocess.run for pacat
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b""
        mock_result.stderr = b""
        mock_subprocess.return_value = mock_result

        # Create a temporary config file
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "audio_config.json")
            config.config_path = config_path
            import json
            with open(config_path, 'w') as f:
                json.dump({"status": "active"}, f)

            result = send_numpy_to_mic(sample_audio_mono, 22050, config)

            assert result is True
            mock_subprocess.assert_called_once()

    @patch('src.audio_utils.subprocess.run')
    @patch('src.audio_utils.SOUNDDEVICE_AVAILABLE', False)
    def test_send_numpy_to_mic_pacat_failure(self, mock_subprocess, sample_audio_mono):
        """Test pacat failure handling."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock subprocess.run to fail
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = b""
        mock_result.stderr = b"pacat: failed to connect"
        mock_subprocess.return_value = mock_result

        # Create a temporary config file
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "audio_config.json")
            config.config_path = config_path
            import json
            with open(config_path, 'w') as f:
                json.dump({"status": "active"}, f)

            result = send_numpy_to_mic(sample_audio_mono, 22050, config)

            assert result is False

    def test_send_numpy_to_mic_normalization(self):
        """Test audio normalization."""
        config = VirtualMicConfig()
        config.status = "active"

        # Create audio with values > 1.0
        audio = np.random.randn(1000) * 5.0
        audio = audio.astype(np.float32)

        # This should not raise an error and should normalize
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "audio_config.json")
            config.config_path = config_path
            import json
            with open(config_path, 'w') as f:
                json.dump({"status": "active"}, f)

            # Mock subprocess to avoid actual execution
            with patch('src.audio_utils.subprocess.run') as mock_subprocess:
                mock_result = MagicMock()
                mock_result.returncode = 0
                mock_subprocess.return_value = mock_result

                result = send_numpy_to_mic(audio, 22050, config)
                assert result is True


class TestRouteFileToMic:
    """Test route_file_to_mic function."""

    @patch('src.audio_utils.subprocess.run')
    def test_route_file_to_mic_success(self, mock_subprocess, temp_wav_file):
        """Test successful file routing."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock subprocess.run
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b""
        mock_result.stderr = b""
        mock_subprocess.return_value = mock_result

        result = route_file_to_mic(str(temp_wav_file), config, verbose=True)

        assert result is True
        mock_subprocess.assert_called_once()

    @patch('src.audio_utils.subprocess.run')
    def test_route_file_to_mic_failure(self, mock_subprocess, temp_wav_file):
        """Test file routing failure."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock subprocess.run to fail
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = b""
        mock_result.stderr = b"pacat: connection failed"
        mock_subprocess.return_value = mock_result

        result = route_file_to_mic(str(temp_wav_file), config)

        assert result is False

    @patch('src.audio_utils.subprocess.run')
    def test_route_file_to_mic_pacat_not_found(self, mock_subprocess, temp_wav_file):
        """Test pacat not found error."""
        config = VirtualMicConfig()
        config.status = "active"

        # Mock subprocess.run to raise FileNotFoundError
        mock_subprocess.side_effect = FileNotFoundError("pacat not found")

        result = route_file_to_mic(str(temp_wav_file), config)

        assert result is False

    @patch('src.audio_utils.subprocess.run')
    def test_route_file_to_mic_command_generation(self, mock_subprocess, temp_wav_file):
        """Test correct command is generated."""
        config = VirtualMicConfig(
            sink_name="test_sink",
            sample_rate=44100,
            format="s16le",
            channels=2
        )
        config.status = "active"

        # Mock subprocess.run
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = b""
        mock_result.stderr = b""
        mock_subprocess.return_value = mock_result

        result = route_file_to_mic(str(temp_wav_file), config, verbose=True)

        assert result is True
        # Check command was called with correct arguments
        call_args = mock_subprocess.call_args[0][0]
        assert '--device=test_sink' in call_args
        assert '--rate=44100' in call_args
        assert '--channels=2' in call_args


class TestSendToVirtualMic:
    """Test send_to_virtual_mic function."""

    @patch('src.audio_utils.send_numpy_to_mic')
    @patch('src.audio_utils.VirtualMicConfig')
    def test_send_to_virtual_mic_numpy_array(self, mock_config_class, mock_send_numpy, sample_audio_mono):
        """Test sending numpy array to virtual mic."""
        mock_config = MagicMock()
        mock_config.is_configured.return_value = True
        mock_config_class.return_value = mock_config

        mock_send_numpy.return_value = True

        result = send_to_virtual_mic(sample_audio_mono, 22050, verbose=True)

        assert result is True
        mock_send_numpy.assert_called_once()

    @patch('src.audio_utils.route_file_to_mic')
    @patch('src.audio_utils.VirtualMicConfig')
    def test_send_to_virtual_mic_file_path(self, mock_config_class, mock_route_file, temp_wav_file):
        """Test sending file path to virtual mic."""
        mock_config = MagicMock()
        mock_config.is_configured.return_value = True
        mock_config_class.return_value = mock_config

        mock_route_file.return_value = True

        result = send_to_virtual_mic(str(temp_wav_file))

        assert result is True
        mock_route_file.assert_called_once()

    @patch('src.audio_utils.VirtualMicConfig')
    def test_send_to_virtual_mic_not_configured(self, mock_config_class):
        """Test when virtual mic is not configured."""
        mock_config = MagicMock()
        mock_config.is_configured.return_value = False
        mock_config_class.return_value = mock_config

        audio = np.random.randn(1000).astype(np.float32)
        result = send_to_virtual_mic(audio, 22050)

        assert result is False

    @patch('src.audio_utils.VirtualMicConfig')
    def test_send_to_virtual_mic_invalid_input(self, mock_config_class):
        """Test with invalid audio input."""
        mock_config = MagicMock()
        mock_config.is_configured.return_value = True
        mock_config_class.return_value = mock_config

        result = send_to_virtual_mic("not_a_file_or_array", 22050)

        assert result is False


class TestPlayTTSOutput:
    """Test play_tts_output function."""

    @patch('src.audio_utils.send_to_virtual_mic')
    def test_play_tts_output(self, mock_send):
        """Test play_tts_output convenience function."""
        mock_send.return_value = True

        audio = np.random.randn(1000).astype(np.float32)
        result = play_tts_output(audio, 22050, verbose=True)

        assert result is True
        mock_send.assert_called_once()


class TestAudioFormatConversion:
    """Test audio format conversions."""

    def test_float32_to_int16_conversion(self):
        """Test conversion from float32 to int16."""
        # Create audio in float32 range [-1, 1]
        float_audio = np.array([0.0, 0.5, 1.0, -0.5, -1.0], dtype=np.float32)

        # Convert to int16
        int16_audio = (float_audio * 32767).astype(np.int16)

        # Check conversion
        assert int16_audio[0] == 0
        assert int16_audio[1] == 16383  # ~0.5 * 32767
        assert int16_audio[2] == 32767
        assert int16_audio[3] == -16383  # -0.5 * 32767 = -16383.5 truncated
        assert int16_audio[4] == -32767

    def test_mono_to_stereo_conversion(self):
        """Test conversion from mono to stereo."""
        # Create mono audio
        mono_audio = np.random.randn(1000).astype(np.int16)

        # Convert to stereo by duplicating channel
        stereo_audio = np.column_stack((mono_audio, mono_audio))

        # Check shape
        assert stereo_audio.shape == (1000, 2)
        assert np.array_equal(stereo_audio[:, 0], stereo_audio[:, 1])

    def test_stereo_to_mono_conversion(self):
        """Test conversion from stereo to mono by averaging."""
        # Create stereo audio
        left_channel = np.random.randn(1000)
        right_channel = np.random.randn(1000)
        stereo_audio = np.column_stack((left_channel, right_channel)).astype(np.float32)

        # Convert to mono by averaging
        mono_audio = np.mean(stereo_audio, axis=1)

        # Check shape
        assert mono_audio.shape == (1000,)
        assert np.allclose(mono_audio, (left_channel + right_channel) / 2)

    def test_normalization(self):
        """Test audio normalization."""
        # Create audio with values outside [-1, 1]
        audio = np.random.randn(1000) * 5.0
        max_val = np.max(np.abs(audio))

        # Normalize
        normalized = audio / max_val

        # Check range
        assert np.max(np.abs(normalized)) <= 1.0

    def test_dtype_preservation(self):
        """Test that dtype is preserved during processing."""
        audio = np.random.randn(1000).astype(np.float64)

        # Ensure it's converted to float32
        audio_float32 = audio.astype(np.float32)

        assert audio_float32.dtype == np.float32


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
