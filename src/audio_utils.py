#!/usr/bin/env python3
"""
audio_utils.py - Python utilities for routing audio to virtual microphone

This module provides functions to send TTS-generated audio to the VoiceClone
virtual microphone for use in Discord and other applications.
"""

import json
import os
import sys
import subprocess
import numpy as np
from typing import Union, Optional

# Try to import sounddevice, provide fallback if not available
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (ImportError, OSError) as e:
    SOUNDDEVICE_AVAILABLE = False
    sd = None  # Ensure sd is defined for test patching
    print(f"Warning: sounddevice not available ({e}). Will use pacat as fallback.")


class VirtualMicConfig:
    """Configuration for the virtual microphone device."""
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        sink_name: Optional[str] = None,
        sample_rate: Optional[int] = None,
        format: Optional[str] = None,
        channels: Optional[int] = None,
        audio_server: Optional[str] = None,
        status: Optional[str] = None
    ):
        """
        Load configuration from file or use defaults.

        Args:
            config_path: Path to audio_config.json file
            sink_name: Override sink name
            sample_rate: Override sample rate
            format: Override audio format
            channels: Override number of channels
            audio_server: Override audio server
            status: Override status
        """
        if config_path is None:
            # Default to config/audio_config.json relative to this file
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(script_dir)
            config_path = os.path.join(project_root, 'config', 'audio_config.json')

        self.config_path = config_path
        self.sink_name = sink_name or "voiceclone_mic"
        self.sample_rate = sample_rate or 48000
        self.format = format or "s16le"
        self.channels = channels or 2
        self.audio_server = audio_server or "unknown"
        self.status = status or "not_configured"

        # Track which parameters were explicitly set
        self._explicit_params = {
            'sink_name': sink_name is not None,
            'sample_rate': sample_rate is not None,
            'format': format is not None,
            'channels': channels is not None,
            'audio_server': audio_server is not None,
            'status': status is not None,
        }

        self._load_config()
    
    def _load_config(self):
        """Load configuration from JSON file."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    # Only load values that weren't explicitly set
                    if not self._explicit_params.get('sink_name', False):
                        self.sink_name = config.get('sink_name', self.sink_name)
                    if not self._explicit_params.get('sample_rate', False):
                        self.sample_rate = config.get('sample_rate', self.sample_rate)
                    if not self._explicit_params.get('format', False):
                        self.format = config.get('format', self.format)
                    if not self._explicit_params.get('channels', False):
                        self.channels = config.get('channels', self.channels)
                    if not self._explicit_params.get('audio_server', False):
                        self.audio_server = config.get('audio_server', self.audio_server)
                    if not self._explicit_params.get('status', False):
                        self.status = config.get('status', self.status)
        except Exception as e:
            print(f"Warning: Could not load config: {e}")
    
    def is_configured(self) -> bool:
        """Check if virtual microphone is properly configured."""
        return self.status == "active" and os.path.exists(self.config_path)
    
    def __repr__(self):
        return f"VirtualMicConfig(sink={self.sink_name}, rate={self.sample_rate}, status={self.status})"


def resample_audio(
    audio: np.ndarray,
    orig_rate: int,
    target_rate: int,
    channels: int = 1
) -> np.ndarray:
    """
    Resample audio to target sample rate using numpy.
    
    Args:
        audio: Input audio array (shape: [samples] or [samples, channels])
        orig_rate: Original sample rate in Hz
        target_rate: Target sample rate in Hz
        channels: Number of audio channels
        
    Returns:
        Resampled audio array
    """
    if orig_rate == target_rate:
        return audio
    
    # Calculate the ratio
    ratio = target_rate / orig_rate
    
    # Calculate new length
    orig_length = audio.shape[0]
    new_length = int(orig_length * ratio)
    
    # Use linear interpolation (simpler than FFT-based resampling)
    if audio.ndim == 1:
        # Mono
        indices = np.linspace(0, orig_length - 1, new_length)
        resampled = np.interp(indices, np.arange(orig_length), audio)
    else:
        # Multi-channel
        resampled = np.zeros((new_length, audio.shape[1]))
        for ch in range(audio.shape[1]):
            indices = np.linspace(0, orig_length - 1, new_length)
            resampled[:, ch] = np.interp(indices, np.arange(orig_length), audio[:, ch])
    
    return resampled.astype(audio.dtype)


def send_to_virtual_mic(
    audio: Union[np.ndarray, str],
    sample_rate: int = 48000,
    config: Optional[VirtualMicConfig] = None,
    verbose: bool = False
) -> bool:
    """
    Send audio data to the virtual microphone.

    This function accepts either a numpy array of audio samples or a file path
    and routes it to the VoiceClone virtual microphone.

    Args:
        audio: Either numpy array of audio samples or path to audio file
        sample_rate: Sample rate of the audio (if numpy array provided). Default: 48000 (Discord)
        config: VirtualMicConfig instance (loads from default if None)
        verbose: Print detailed information

    Returns:
        True if successful, False otherwise
    """
    if config is None:
        config = VirtualMicConfig()
    
    if not config.is_configured():
        print(f"Error: Virtual microphone not configured. Run setup.sh first.")
        return False
    
    if verbose:
        print(f"Sending audio to {config.sink_name}")
        print(f"Target rate: {config.sample_rate} Hz, format: {config.format}")
    
    # If audio is a file path, route it using pacat
    if isinstance(audio, str) and os.path.exists(audio):
        return route_file_to_mic(audio, config, verbose)
    
    # If audio is numpy array, process and send
    elif isinstance(audio, np.ndarray):
        return send_numpy_to_mic(audio, sample_rate, config, verbose)
    
    else:
        print(f"Error: audio must be numpy array or file path")
        return False


def _find_device_index(device_name: str) -> Optional[int]:
    """
    Find a sounddevice output device index by partial name match.

    Args:
        device_name: Partial device name to search for (case-insensitive)

    Returns:
        Device index as int, or None if not found
    """
    if not SOUNDDEVICE_AVAILABLE:
        return None
    try:
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            if device_name.upper() in dev['name'].upper():
                if dev.get('max_output_channels', 0) > 0:
                    return i
    except Exception:
        pass
    return None


def send_numpy_to_mic(
    audio: np.ndarray,
    sample_rate: int,
    config: VirtualMicConfig,
    verbose: bool = False
) -> bool:
    """
    Send numpy array audio to virtual microphone.

    Args:
        audio: Audio samples (numpy array)
        sample_rate: Sample rate in Hz
        config: VirtualMicConfig instance
        verbose: Print detailed information

    Returns:
        True if successful, False otherwise
    """
    try:
        # Ensure audio is float32 for sounddevice
        if audio.dtype != np.float32:
            audio = audio.astype(np.float32)

        # Normalize to [-1, 1] range
        max_abs = np.max(np.abs(audio))
        if max_abs > 1.0:
            audio = audio / max_abs

        # Resample if needed
        if sample_rate != config.sample_rate:
            if verbose:
                print(f"Resampling from {sample_rate} Hz to {config.sample_rate} Hz")
            audio = resample_audio(audio, sample_rate, config.sample_rate, config.channels)

        # Ensure stereo if needed (sounddevice handles channel mapping)
        if audio.ndim == 1 and config.channels == 2:
            audio = np.column_stack((audio, audio))
        elif audio.ndim == 2 and audio.shape[1] != config.channels:
            if verbose:
                print(f"Warning: Audio has {audio.shape[1]} channels, expected {config.channels}")

        # Use sounddevice (preferred path on all platforms)
        if SOUNDDEVICE_AVAILABLE:
            try:
                # Find device by index for reliability (string matching can fail)
                device_index = _find_device_index(config.sink_name)

                if device_index is not None:
                    sd.play(audio, config.sample_rate, device=device_index)
                    sd.wait()
                    if verbose:
                        print("[OK] Audio sent using sounddevice")
                    return True
                else:
                    if verbose:
                        print(f"Device '{config.sink_name}' not found, trying default output...")
                    # Try playing to default output as last resort
                    sd.play(audio, config.sample_rate)
                    sd.wait()
                    if verbose:
                        print("[OK] Audio sent to default device")
                    return True
            except Exception as e:
                if verbose:
                    print(f"sounddevice playback failed: {e}")

        # Fallback: write to WAV and route via file
        import tempfile
        tmp_path = None
        try:
            # Use delete=False and close before reading to avoid WinError 32
            fd, tmp_path = tempfile.mkstemp(suffix='.wav')
            os.close(fd)  # Close the OS-level fd immediately

            import soundfile as sf_mod
            sf_mod.write(tmp_path, audio, config.sample_rate)

            # Try windows route_audio bridge first (Windows native)
            if sys.platform == 'win32' or config.audio_server == 'WASAPI':
                route_script = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)),
                    '..', 'windows', 'route_audio.py'
                )
                if os.path.exists(route_script):
                    result = subprocess.run(
                        [sys.executable, route_script, tmp_path],
                        capture_output=True, text=True, timeout=30
                    )
                    if result.returncode == 0:
                        if verbose:
                            print("[OK] Audio routed via Windows AudioRouter")
                        return True
                    else:
                        if verbose:
                            print(f"Windows routing failed: {result.stderr}")

            # Linux pacat fallback
            cmd = [
                'pacat', '-p',
                '--device=' + config.sink_name,
                '--file-format=' + config.format,
                '--rate=' + str(config.sample_rate),
                '--channels=' + str(config.channels),
                tmp_path
            ]

            if verbose:
                print(f"Running: {' '.join(cmd)}")

            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                if verbose:
                    print("[OK] Audio sent using pacat")
                return True
            else:
                print(f"pacat failed: {result.stderr}")
                return False

        finally:
            # Clean up temp file safely
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass  # File may still be locked on Windows; will be cleaned on exit

    except Exception as e:
        print(f"Error sending audio: {e}")
        import traceback
        traceback.print_exc()
        return False

    return False


def route_file_to_mic(
    file_path: str,
    config: VirtualMicConfig,
    verbose: bool = False
) -> bool:
    """
    Route audio file to virtual microphone.

    Args:
        file_path: Path to audio file
        config: VirtualMicConfig instance
        verbose: Print detailed information

    Returns:
        True if successful, False otherwise
    """
    try:
        # Preferred: read with soundfile and play via sounddevice
        if SOUNDDEVICE_AVAILABLE:
            try:
                import soundfile as sf_mod
                audio_data, sr = sf_mod.read(file_path, always_2d=False)
                return send_numpy_to_mic(audio_data, sr, config, verbose)
            except Exception as e:
                if verbose:
                    print(f"soundfile+sounddevice routing failed: {e}")

        # Fallback: use pacat directly (Linux only)
        cmd = [
            'pacat', '-p',
            '--device=' + config.sink_name,
            '--file-format=' + config.format,
            '--rate=' + str(config.sample_rate),
            '--channels=' + str(config.channels),
            file_path
        ]

        if verbose:
            print(f"Routing file: {file_path}")
            print(f"Command: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            if verbose:
                print("[OK] File routed successfully")
            return True
        else:
            print(f"pacat failed: {result.stderr}")
            return False

    except FileNotFoundError:
        print("Error: pacat not found. Please install pulseaudio-utils.")
        return False
    except Exception as e:
        print(f"Error routing file: {e}")
        return False


# Convenience function for TTS output
def play_tts_output(
    audio_data: np.ndarray,
    sample_rate: int = 48000,
    verbose: bool = False
) -> bool:
    """
    Convenience function to play TTS-generated audio through virtual microphone.

    Args:
        audio_data: TTS audio output (numpy array). Default: 48000 Hz (Discord)
        sample_rate: Sample rate of TTS output
        verbose: Print detailed information

    Returns:
        True if successful, False otherwise
    """
    return send_to_virtual_mic(audio_data, sample_rate, verbose=verbose)


if __name__ == '__main__':
    # Test the module
    print("Testing audio_utils module...")
    
    config = VirtualMicConfig()
    print(f"Config: {config}")
    
    if not config.is_configured():
        print("\nVirtual microphone is not configured.")
        print("Run './scripts/setup.sh' to set it up.")
    else:
        print("\nVirtual microphone is configured and ready!")
        print(f"Sink name: {config.sink_name}")
        print(f"Sample rate: {config.sample_rate} Hz")
