#!/usr/bin/env python3
"""
audio_switcher.py - Audio input switching mechanism for VoiceClone

Provides functionality to switch between:
- Normal microphone input
- Cloned voice output (from virtual mic)
- Mixed mode (both inputs combined)

This module manages audio routing to Discord and other applications.
"""

import sys
import os
import threading
import queue
import time
import subprocess
from enum import Enum
from typing import Optional, Dict, Any, Callable
import numpy as np

# Try to import audio dependencies
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (ImportError, OSError) as e:
    SOUNDDEVICE_AVAILABLE = False
    sd = None

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    sf = None

# Local imports
try:
    from src.virtual_mic import VirtualMicrophone, VirtualMicError
    from src.audio_utils import VirtualMicConfig
except ImportError:
    from virtual_mic import VirtualMicrophone, VirtualMicError
    from audio_utils import VirtualMicConfig


class AudioInputMode(Enum):
    """Audio input modes."""
    NORMAL = "normal"        # Use normal physical microphone
    CLONE = "clone"          # Use cloned voice from virtual mic
    MIXED = "mixed"          # Mix both inputs
    OFF = "off"              # No audio input


class AudioSwitcher:
    """
    Audio input switcher for VoiceClone.

    Manages switching between normal microphone and cloned voice output.
    """

    # Discord audio specifications
    DISCORD_SAMPLE_RATE = 48000
    DISCORD_CHANNELS = 1  # Mono (use 2 for stereo)
    DISCORD_FORMAT = "s16le"

    def __init__(
        self,
        mode: AudioInputMode = AudioInputMode.OFF,
        config_path: Optional[str] = None,
        sample_rate: int = 48000,
        channels: int = 1
    ):
        """
        Initialize audio switcher.

        Args:
            mode: Initial audio input mode
            config_path: Path to virtual microphone config
            sample_rate: Target sample rate (default: Discord's 48kHz)
            channels: Number of audio channels (1=mono, 2=stereo)
        """
        self.current_mode = mode
        self.sample_rate = sample_rate or self.DISCORD_SAMPLE_RATE
        self.channels = channels or self.DISCORD_CHANNELS
        self.config_path = config_path

        # Audio components
        self.virtual_mic: Optional[VirtualMicrophone] = None
        self.virtual_mic_config: Optional[VirtualMicConfig] = None
        self.normal_mic_stream = None
        self.clone_mic_stream = None
        self.mixed_stream = None

        # State
        self._is_running = False
        self._lock = threading.Lock()
        self._audio_queue = queue.Queue(maxsize=100)

        # Callback for mode changes
        self._mode_change_callback: Optional[Callable[[AudioInputMode], None]] = None

        # Initialize
        self._init_virtual_mic()
        print(f"AudioSwitcher initialized")
        print(f"  Mode: {self.current_mode.value}")
        print(f"  Sample Rate: {self.sample_rate} Hz")
        print(f"  Channels: {self.channels}")

    def _init_virtual_mic(self):
        """Initialize virtual microphone if available."""
        try:
            self.virtual_mic = VirtualMicrophone(config_path=self.config_path)
            if self.virtual_mic.is_configured():
                self.virtual_mic_config = self.virtual_mic.load_config()
                print("  Virtual microphone: available")
            else:
                print("  Virtual microphone: not configured")
        except Exception as e:
            print(f"  Warning: Could not initialize virtual mic: {e}")
            self.virtual_mic = None

    def set_mode(self, mode: AudioInputMode) -> bool:
        """
        Switch to a different audio input mode.

        Args:
            mode: Target mode (NORMAL, CLONE, MIXED, OFF)

        Returns:
            True if successful, False otherwise
        """
        with self._lock:
            if mode == self.current_mode:
                print(f"Already in {mode.value} mode")
                return True

            print(f"\nSwitching from {self.current_mode.value} to {mode.value}...")

            # Stop current streams
            self._stop_streams()

            # Switch mode
            old_mode = self.current_mode
            self.current_mode = mode

            # Start new streams based on mode
            try:
                if mode == AudioInputMode.NORMAL:
                    success = self._start_normal_mic()
                elif mode == AudioInputMode.CLONE:
                    success = self._start_clone_mic()
                elif mode == AudioInputMode.MIXED:
                    success = self._start_mixed_mic()
                elif mode == AudioInputMode.OFF:
                    success = True
                else:
                    print(f"Unknown mode: {mode}")
                    success = False

                if success:
                    print(f"✓ Successfully switched to {mode.value} mode")
                    # Call callback if registered
                    if self._mode_change_callback:
                        self._mode_change_callback(mode)
                    return True
                else:
                    # Revert to old mode if switch failed
                    print(f"✗ Failed to switch to {mode.value}")
                    self.current_mode = old_mode
                    return False

            except Exception as e:
                print(f"✗ Error switching modes: {e}")
                self.current_mode = old_mode
                return False

    def _stop_streams(self):
        """Stop all active audio streams."""
        if self.normal_mic_stream:
            try:
                self.normal_mic_stream.stop()
                self.normal_mic_stream.close()
                print("  Stopped normal microphone stream")
            except Exception as e:
                print(f"  Error stopping normal mic: {e}")
            self.normal_mic_stream = None

        if self.clone_mic_stream:
            try:
                self.clone_mic_stream.stop()
                self.clone_mic_stream.close()
                print("  Stopped clone microphone stream")
            except Exception as e:
                print(f"  Error stopping clone mic: {e}")
            self.clone_mic_stream = None

        if self.mixed_stream:
            try:
                self.mixed_stream.stop()
                self.mixed_stream.close()
                print("  Stopped mixed stream")
            except Exception as e:
                print(f"  Error stopping mixed stream: {e}")
            self.mixed_stream = None

        self._is_running = False

    def _start_normal_mic(self) -> bool:
        """
        Start normal physical microphone input.

        Returns:
            True if successful, False otherwise
        """
        if not SOUNDDEVICE_AVAILABLE:
            print("  ✗ sounddevice not available - cannot use normal mic")
            return False

        try:
            # List available devices
            devices = sd.query_devices()
            print("  Available input devices:")
            for i, dev in enumerate(devices):
                if dev['max_input_channels'] > 0:
                    print(f"    [{i}] {dev['name']}")

            # Find default input device
            default_input = sd.query_devices(kind='input')
            print(f"  Using: {default_input['name']}")

            # Start input stream (read from mic, output to Discord)
            def audio_callback(indata, frames, time, status):
                if status:
                    print(f"  Stream status: {status}")
                # Send audio to output (Discord)
                # In a real implementation, this would route to Discord
                pass

            self.normal_mic_stream = sd.Stream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='int16',
                callback=audio_callback
            )

            self.normal_mic_stream.start()
            self._is_running = True
            return True

        except Exception as e:
            print(f"  ✗ Failed to start normal mic: {e}")
            return False

    def _start_clone_mic(self) -> bool:
        """
        Start cloned voice output from virtual microphone.

        Returns:
            True if successful, False otherwise
        """
        if not self.virtual_mic_config:
            print("  ✗ Virtual microphone not configured")
            return False

        try:
            print(f"  Using virtual microphone: {self.virtual_mic_config.sink_name}")
            print("  Ready to receive TTS audio from cloned voice")
            # The virtual mic will receive audio from the TTS pipeline
            # This mode just enables routing to the virtual mic
            self._is_running = True
            return True

        except Exception as e:
            print(f"  ✗ Failed to start clone mic: {e}")
            return False

    def _start_mixed_mic(self) -> bool:
        """
        Start mixed mode (normal mic + cloned voice).

        Returns:
            True if successful, False otherwise
        """
        if not SOUNDDEVICE_AVAILABLE:
            print("  ✗ sounddevice not available - cannot use mixed mode")
            return False

        if not self.virtual_mic_config:
            print("  ✗ Virtual microphone not configured")
            return False

        try:
            print("  Mixing normal microphone and cloned voice")
            print("  Both inputs will be routed to Discord")

            # Start input stream from normal mic
            def audio_callback(indata, frames, time, status):
                if status:
                    print(f"  Stream status: {status}")
                # Mix with cloned voice audio
                # This requires more complex audio mixing logic
                pass

            self.mixed_stream = sd.Stream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='int16',
                callback=audio_callback
            )

            self.mixed_stream.start()
            self._is_running = True
            return True

        except Exception as e:
            print(f"  ✗ Failed to start mixed mode: {e}")
            return False

    def get_mode(self) -> AudioInputMode:
        """Get current audio input mode."""
        return self.current_mode

    def get_status(self) -> Dict[str, Any]:
        """
        Get current audio switcher status.

        Returns:
            Dictionary with status information
        """
        status = {
            "mode": self.current_mode.value,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "is_running": self._is_running,
            "virtual_mic_available": self.virtual_mic is not None,
            "sounddevice_available": SOUNDDEVICE_AVAILABLE,
            "soundfile_available": SOUNDFILE_AVAILABLE,
        }

        if self.virtual_mic_config:
            status["virtual_mic_config"] = {
                "sink_name": self.virtual_mic_config.sink_name,
                "sample_rate": self.virtual_mic_config.sample_rate,
                "status": self.virtual_mic_config.status,
            }

        return status

    def list_audio_devices(self) -> list:
        """
        List available audio devices.

        Returns:
            List of device dictionaries
        """
        if not SOUNDDEVICE_AVAILABLE:
            return []

        try:
            devices = sd.query_devices()
            result = []

            for i, dev in enumerate(devices):
                device_info = {
                    "id": i,
                    "name": dev['name'],
                    "max_input_channels": dev['max_input_channels'],
                    "max_output_channels": dev['max_output_channels'],
                    "default_sample_rate": dev['default_samplerate'],
                }
                result.append(device_info)

            return result

        except Exception as e:
            print(f"Error listing devices: {e}")
            return []

    def test_audio_input(self) -> bool:
        """
        Test current audio input.

        Returns:
            True if audio is detected, False otherwise
        """
        if self.current_mode == AudioInputMode.OFF:
            print("Audio input is OFF")
            return False

        if not SOUNDDEVICE_AVAILABLE:
            print("Cannot test audio: sounddevice not available")
            return False

        try:
            print(f"Testing audio input in {self.current_mode.value} mode...")

            # Record a short sample
            duration = 2  # seconds
            frames = int(self.sample_rate * duration)
            audio_data = sd.rec(
                frames,
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='int16'
            )
            sd.wait()

            # Check if audio is present (non-zero samples)
            audio_level = np.max(np.abs(audio_data))
            print(f"  Audio level: {audio_level}")

            if audio_level > 100:  # Threshold for detecting audio
                print("  ✓ Audio detected")
                return True
            else:
                print("  ✗ No audio detected (too quiet or no input)")
                return False

        except Exception as e:
            print(f"  ✗ Audio test failed: {e}")
            return False

    def set_mode_change_callback(self, callback: Callable[[AudioInputMode], None]):
        """
        Set callback function for mode changes.

        Args:
            callback: Function to call when mode changes
        """
        self._mode_change_callback = callback

    def cleanup(self):
        """Clean up resources."""
        print("Cleaning up AudioSwitcher...")
        self._stop_streams()
        self._is_running = False


def main():
    """Main entry point for testing audio switcher."""
    print("="*60)
    print("Audio Switcher Test")
    print("="*60)

    # Create audio switcher
    switcher = AudioSwitcher(
        mode=AudioInputMode.OFF,
        sample_rate=48000,
        channels=1
    )

    print("\n" + "="*60)
    print("Available Audio Devices:")
    print("="*60)
    devices = switcher.list_audio_devices()
    for dev in devices:
        if dev['max_input_channels'] > 0:
            print(f"  [{dev['id']}] {dev['name']}")

    print("\n" + "="*60)
    print("Status:")
    print("="*60)
    status = switcher.get_status()
    for key, value in status.items():
        print(f"  {key}: {value}")

    # Test mode switching
    print("\n" + "="*60)
    print("Testing Mode Switching:")
    print("="*60)

    # Try to switch to normal mic
    print("\n1. Switching to NORMAL mode...")
    if switcher.set_mode(AudioInputMode.NORMAL):
        print("   SUCCESS")
        time.sleep(1)
        switcher.test_audio_input()
    else:
        print("   FAILED")

    # Try to switch to clone mic
    print("\n2. Switching to CLONE mode...")
    if switcher.set_mode(AudioInputMode.CLONE):
        print("   SUCCESS")
    else:
        print("   FAILED")

    # Try to switch to mixed mode
    print("\n3. Switching to MIXED mode...")
    if switcher.set_mode(AudioInputMode.MIXED):
        print("   SUCCESS")
    else:
        print("   FAILED")

    # Switch back to off
    print("\n4. Switching to OFF mode...")
    if switcher.set_mode(AudioInputMode.OFF):
        print("   SUCCESS")
    else:
        print("   FAILED")

    # Cleanup
    switcher.cleanup()
    print("\n" + "="*60)
    print("Test Complete")
    print("="*60)


if __name__ == "__main__":
    main()
