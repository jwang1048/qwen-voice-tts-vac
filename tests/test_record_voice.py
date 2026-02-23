"""
Unit tests for record_voice module.

Tests voice recording functionality with mocked audio devices.
"""

import pytest
import numpy as np
import wave
import io
from unittest.mock import Mock, patch, MagicMock, call
from src.record_voice import record_voice


class TestRecordVoice:
    """Test record_voice function."""

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_voice_basic(self, mock_sd, tmp_path):
        """Test basic voice recording."""
        # Mock recording data
        sample_rate = 22050
        duration = 2.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 2, 'max_output_channels': 0},
            {'name': 'Default Output', 'max_input_channels': 0, 'max_output_channels': 2},
        ]
        mock_sd.default.device = [0, 1]

        # Create output file path
        output_file = tmp_path / "test_recording.wav"

        # Record
        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True
        assert output_file.exists()

        # Verify the file was created correctly
        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getnchannels() == 1
            assert wav_file.getsampwidth() == 2
            assert wav_file.getframerate() == sample_rate

        # Verify sd.rec was called
        mock_sd.rec.assert_called_once()
        args, kwargs = mock_sd.rec.call_args
        assert args[0] == num_samples
        assert kwargs['samplerate'] == sample_rate
        assert kwargs['channels'] == 1
        assert kwargs['dtype'] == 'float32'
        assert kwargs['blocking'] is True

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_voice_stereo(self, mock_sd, tmp_path):
        """Test stereo voice recording."""
        sample_rate = 44100
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples, 2).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 2, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "stereo_recording.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=2,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True
        assert output_file.exists()

        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getnchannels() == 2

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_voice_high_sample_rate(self, mock_sd, tmp_path):
        """Test recording at high sample rate (48kHz)."""
        sample_rate = 48000
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "high_rate_recording.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True
        assert output_file.exists()

        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getframerate() == sample_rate

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_voice_low_sample_rate(self, mock_sd, tmp_path):
        """Test recording at low sample rate (8kHz)."""
        sample_rate = 8000
        duration = 2.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "low_rate_recording.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True
        assert output_file.exists()

        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getframerate() == sample_rate

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_keyboard_interrupt(self, mock_sd):
        """Test handling of keyboard interrupt."""
        # Mock sd.rec to raise KeyboardInterrupt
        mock_sd.rec.side_effect = KeyboardInterrupt()

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        result = record_voice(duration=2.0, verbose=False)

        assert result is False

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_device_error(self, mock_sd):
        """Test handling of device error."""
        # Mock sd.rec to raise an error
        mock_sd.rec.side_effect = Exception("Device not found")

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        result = record_voice(duration=2.0, verbose=False)

        assert result is False

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_record_save_error(self, mock_sd, tmp_path):
        """Test handling of save error."""
        sample_rate = 22050
        num_samples = int(2.0 * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        # Use invalid output path
        output_file = "/invalid/path/test.wav"

        result = record_voice(
            duration=2.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=output_file,
            verbose=False
        )

        assert result is False


class TestAudioStatistics:
    """Test audio statistics calculation."""

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_audio_rms_calculation(self, mock_sd, tmp_path):
        """Test RMS calculation."""
        sample_rate = 22050
        num_samples = int(1.0 * sample_rate)

        # Create audio with known RMS
        amplitude = 0.5
        mock_recording = np.ones(num_samples) * amplitude
        mock_recording = mock_recording.astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "rms_test.wav"

        result = record_voice(
            duration=1.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_audio_min_max_amplitude(self, mock_sd, tmp_path):
        """Test min/max amplitude calculation."""
        sample_rate = 22050
        num_samples = int(1.0 * sample_rate)

        # Create audio with known min/max
        mock_recording = np.sin(2 * np.pi * 440 * np.linspace(0, 1, num_samples))
        mock_recording = mock_recording.astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "minmax_test.wav"

        result = record_voice(
            duration=1.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True


class TestVoiceQualityWarnings:
    """Test voice quality warning detection."""

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_low_audio_level_warning(self, mock_sd, tmp_path, capsys):
        """Test low audio level warning."""
        sample_rate = 22050
        num_samples = int(1.0 * sample_rate)

        # Create very quiet audio (RMS < 0.01)
        mock_recording = np.random.randn(num_samples) * 0.001
        mock_recording = mock_recording.astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "low_level.wav"

        result = record_voice(
            duration=1.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=True
        )

        assert result is True
        captured = capsys.readouterr()
        assert "WARNING: Audio level is very low" in captured.out

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_clipping_warning(self, mock_sd, tmp_path, capsys):
        """Test clipping warning."""
        sample_rate = 22050
        num_samples = int(1.0 * sample_rate)

        # Create loud audio (RMS > 0.8)
        mock_recording = np.random.randn(num_samples) * 0.9
        mock_recording = mock_recording.astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "clipped.wav"

        result = record_voice(
            duration=1.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=True
        )

        assert result is True
        captured = capsys.readouterr()
        assert "WARNING: Audio may be clipped" in captured.out

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_good_audio_level(self, mock_sd, tmp_path, capsys):
        """Test good audio level (no warning)."""
        sample_rate = 22050
        num_samples = int(1.0 * sample_rate)

        # Create normal audio (0.01 < RMS < 0.8)
        mock_recording = np.random.randn(num_samples) * 0.3
        mock_recording = mock_recording.astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "good_level.wav"

        result = record_voice(
            duration=1.0,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=True
        )

        assert result is True
        captured = capsys.readouterr()
        assert "Audio level is good" in captured.out


class TestWAVFileCreation:
    """Test WAV file creation and saving."""

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_wav_file_format(self, mock_sd, tmp_path):
        """Test WAV file format is correct."""
        sample_rate = 22050
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "format_test.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True

        # Verify WAV file format
        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getnchannels() == 1
            assert wav_file.getsampwidth() == 2  # 16-bit
            assert wav_file.getframerate() == sample_rate
            assert wav_file.getcomptype() == 'NONE'
            assert wav_file.getcompname() == 'not compressed'

            # Verify data can be read
            frames = wav_file.readframes(num_samples)
            assert len(frames) == num_samples * 2  # 2 bytes per sample

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_wav_stereo_format(self, mock_sd, tmp_path):
        """Test stereo WAV file format."""
        sample_rate = 44100
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples, 2).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 2, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "stereo_format_test.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=2,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True

        with wave.open(str(output_file), 'rb') as wav_file:
            assert wav_file.getnchannels() == 2
            assert wav_file.getsampwidth() == 2

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_wav_file_data_integrity(self, mock_sd, tmp_path):
        """Test WAV file data integrity."""
        sample_rate = 22050
        duration = 1.0
        num_samples = int(duration * sample_rate)

        # Create audio with known pattern
        t = np.linspace(0, duration, num_samples)
        mock_recording = np.sin(2 * np.pi * 440 * t).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "integrity_test.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True

        # Read back and verify data
        with wave.open(str(output_file), 'rb') as wav_file:
            frames = wav_file.readframes(num_samples)
            audio_data = np.frombuffer(frames, dtype=np.int16)
            # Convert back to float32
            audio_data = audio_data.astype(np.float32) / 32767.0

            # Check that data is similar (allowing for conversion losses)
            correlation = np.corrcoef(mock_recording, audio_data)[0, 1]
            assert correlation > 0.99  # Should be highly correlated


class TestVerboseOutput:
    """Test verbose output functionality."""

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_verbose_output(self, mock_sd, tmp_path, capsys):
        """Test verbose output prints information."""
        sample_rate = 22050
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
            {'name': 'USB Microphone', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "verbose_test.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=True
        )

        assert result is True

        captured = capsys.readouterr()

        # Check that verbose information is printed
        assert "Voice Recording" in captured.out
        assert "Recording Settings" in captured.out
        assert "Duration" in captured.out
        assert "Sample Rate" in captured.out
        assert "Channels" in captured.out
        assert "Available Input Devices" in captured.out
        assert "Audio statistics" in captured.out
        assert "Samples" in captured.out
        assert "Min amplitude" in captured.out
        assert "Max amplitude" in captured.out
        assert "RMS level" in captured.out

    @patch('src.record_voice.sd')
    @patch('src.record_voice.SOUNDDEVICE_AVAILABLE', True)
    def test_quiet_mode(self, mock_sd, tmp_path, capsys):
        """Test quiet mode suppresses output."""
        sample_rate = 22050
        duration = 1.0
        num_samples = int(duration * sample_rate)
        mock_recording = np.random.randn(num_samples).astype(np.float32)
        mock_sd.rec.return_value = mock_recording

        # Mock device query
        mock_sd.query_devices.return_value = [
            {'name': 'Default Input', 'max_input_channels': 1, 'max_output_channels': 0},
        ]
        mock_sd.default.device = [0, 1]

        output_file = tmp_path / "quiet_test.wav"

        result = record_voice(
            duration=duration,
            sample_rate=sample_rate,
            channels=1,
            output_file=str(output_file),
            verbose=False
        )

        assert result is True

        captured = capsys.readouterr()
        # Should be minimal output
        assert len(captured.out) < 100 or captured.out == ""


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
