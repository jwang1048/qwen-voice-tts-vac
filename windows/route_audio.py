#!/usr/bin/env python3
"""
route_audio.py - Route audio to VB-Cable virtual microphone

This script sends audio (files or numpy arrays) to VB-Cable's input device,
making it available as a virtual microphone for Discord and other apps.
"""

import sys
import os
import argparse
import numpy as np
from typing import Optional, Union

# Try to import required libraries
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    print("[ERROR] sounddevice not installed. Run: pip install sounddevice")
    sys.exit(1)

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    print("[WARNING] soundfile not installed. File routing disabled.")
    print("         Install with: pip install soundfile")
    SOUNDFILE_AVAILABLE = False

# Constants
DEFAULT_SAMPLE_RATE = 48000
DEFAULT_CHANNELS = 2
DEFAULT_DTYPE = np.float32

class AudioRouter:
    """Audio routing utility for Windows VB-Cable"""

    def __init__(self, device_name: Optional[str] = None):
        """
        Initialize the audio router.

        Args:
            device_name: Name of the output device to use (default: VB-Cable Input)
        """
        self.device_name = device_name or "CABLE Input"
        self.device_index = None
        self.sample_rate = DEFAULT_SAMPLE_RATE
        self.channels = DEFAULT_CHANNELS
        self._find_device()

    def _find_device(self) -> bool:
        """Find the VB-Cable input device"""
        devices = sd.query_devices()

        for i, dev in enumerate(devices):
            if self.device_name.upper() in dev['name'].upper() and 'CABLE' in dev['name'].upper():
                if dev['max_output_channels'] > 0:  # Need output capability
                    self.device_index = i
                    # Use default sample rate if not available in device info
                    self.sample_rate = int(dev.get('default_sample_rate', DEFAULT_SAMPLE_RATE))
                    print(f"[OK] Found device: {dev['name']}")
                    print(f"    Index: {self.device_index}")
                    print(f"    Sample Rate: {self.sample_rate}Hz")
                    print(f"    Max Channels: {dev['max_output_channels']}")
                    return True

        print(f"[WARNING] Could not find device matching: {self.device_name}")
        print("\nAvailable output devices:")
        for i, dev in enumerate(devices):
            if dev['max_output_channels'] > 0:
                print(f"  [{i}] {dev['name']}")
        return False

    def play_audio(self, audio_data: np.ndarray, sample_rate: int, loop: bool = False, verbose: bool = False) -> bool:
        """
        Play audio data through the virtual microphone.

        Args:
            audio_data: NumPy array of audio samples
            sample_rate: Sample rate of the audio data
            loop: Whether to loop the audio continuously
            verbose: Whether to print progress information

        Returns:
            True if successful, False otherwise
        """
        if self.device_index is None:
            print("[ERROR] No device configured")
            return False

        # Resample if necessary
        if sample_rate != self.sample_rate:
            if verbose:
                print(f"[INFO] Resampling from {sample_rate}Hz to {self.sample_rate}Hz...")
            audio_data = self._resample(audio_data, sample_rate, self.sample_rate)

        # Ensure stereo if device supports it
        if self.channels == 2 and audio_data.ndim == 1:
            if verbose:
                print("[INFO] Converting mono to stereo...")
            audio_data = np.column_stack((audio_data, audio_data))
        elif audio_data.shape[1] != self.channels:
            if verbose:
                print(f"[INFO] Adjusting channels to {self.channels}...")
            if self.channels == 2 and audio_data.shape[1] >= 2:
                audio_data = audio_data[:, :2]
            elif self.channels == 2 and audio_data.shape[1] == 1:
                audio_data = np.column_stack((audio_data, audio_data))

        # Play the audio
        try:
            if loop:
                if verbose:
                    print("[INFO] Playing in loop mode (Ctrl+C to stop)...")
                sd.play(audio_data, samplerate=self.sample_rate, device=self.device_index, loop=True)
                sd.wait()
            else:
                duration = len(audio_data) / self.sample_rate
                if verbose:
                    print(f"[INFO] Playing {duration:.2f} seconds of audio...")
                sd.play(audio_data, samplerate=self.sample_rate, device=self.device_index)
                sd.wait()

            return True
        except Exception as e:
            print(f"[ERROR] Playback failed: {e}")
            return False

    def _resample(self, audio_data: np.ndarray, orig_rate: int, target_rate: int) -> np.ndarray:
        """
        Resample audio data using linear interpolation.

        Args:
            audio_data: Input audio data
            orig_rate: Original sample rate
            target_rate: Target sample rate

        Returns:
            Resampled audio data
        """
        ratio = target_rate / orig_rate
        new_length = int(len(audio_data) * ratio)

        if audio_data.ndim == 1:
            indices = np.linspace(0, len(audio_data) - 1, new_length)
            return np.interp(indices, np.arange(len(audio_data)), audio_data).astype(audio_data.dtype)
        else:
            # Stereo or multi-channel
            resampled = np.zeros((new_length, audio_data.shape[1]), dtype=audio_data.dtype)
            indices = np.linspace(0, len(audio_data) - 1, new_length)
            for ch in range(audio_data.shape[1]):
                resampled[:, ch] = np.interp(indices, np.arange(len(audio_data)), audio_data[:, ch]).astype(audio_data.dtype)
            return resampled

    def play_file(self, file_path: str, loop: bool = False, verbose: bool = True) -> bool:
        """
        Play an audio file through the virtual microphone.

        Args:
            file_path: Path to the audio file
            loop: Whether to loop the audio continuously
            verbose: Whether to print progress information

        Returns:
            True if successful, False otherwise
        """
        if not SOUNDFILE_AVAILABLE:
            print("[ERROR] soundfile not installed. Cannot play audio files.")
            return False

        if not os.path.exists(file_path):
            print(f"[ERROR] File not found: {file_path}")
            return False

        try:
            audio_data, sample_rate = sf.read(file_path, always_2d=True)
            if verbose:
                print(f"[OK] Loaded file: {file_path}")
                print(f"    Duration: {len(audio_data) / sample_rate:.2f}s")
                print(f"    Sample Rate: {sample_rate}Hz")
                print(f"    Channels: {audio_data.shape[1]}")

            return self.play_audio(audio_data, sample_rate, loop=loop, verbose=verbose)
        except Exception as e:
            print(f"[ERROR] Failed to load file: {e}")
            return False

    def generate_test_tone(self, frequency: float = 440.0, duration: float = 2.0) -> np.ndarray:
        """
        Generate a test tone (sine wave).

        Args:
            frequency: Frequency in Hz
            duration: Duration in seconds

        Returns:
            NumPy array of audio samples
        """
        t = np.linspace(0, duration, int(self.sample_rate * duration), endpoint=False)
        tone = np.sin(2 * np.pi * frequency * t) * 0.3  # 30% volume
        return tone.astype(DEFAULT_DTYPE)

    def test_device(self, verbose: bool = True) -> bool:
        """
        Test the audio routing with a simple tone.

        Args:
            verbose: Whether to print progress information

        Returns:
            True if successful, False otherwise
        """
        if verbose:
            print("\n[INFO] Testing audio routing with 440Hz tone (2 seconds)...")

        tone = self.generate_test_tone(440.0, 2.0)
        return self.play_audio(tone, self.sample_rate, loop=False, verbose=verbose)


def main():
    """Main entry point for command-line usage"""
    parser = argparse.ArgumentParser(
        description="Route audio to VB-Cable virtual microphone on Windows"
    )
    parser.add_argument(
        'file',
        nargs='?',
        help='Audio file to route (WAV, MP3, FLAC, OGG, etc.)'
    )
    parser.add_argument(
        '--device',
        help='Output device name (default: CABLE Input)'
    )
    parser.add_argument(
        '--loop',
        action='store_true',
        help='Loop the audio continuously'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Test with a generated 440Hz tone'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all available output devices'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # List devices if requested
    if args.list:
        print("\nAvailable output devices:")
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            if dev['max_output_channels'] > 0:
                print(f"  [{i}] {dev['name']}")
        return 0

    # Initialize router
    router = AudioRouter(device_name=args.device)

    if router.device_index is None:
        print("\n[ERROR] Could not find VB-Cable device")
        print("Please install VB-Cable: https://vb-audio.com/Cable/")
        print("See windows/VB_CABLE_SETUP.md for instructions")
        return 1

    # Test mode
    if args.test:
        success = router.test_device(verbose=args.verbose)
        if success:
            print("\n[OK] Test completed successfully")
            print("If you heard a tone, audio routing is working!")
            print("Configure Discord to use 'CABLE Output (VB-Audio Virtual Cable)' as microphone")
        else:
            print("\n[ERROR] Test failed")
        return 0 if success else 1

    # File playback
    if args.file:
        success = router.play_file(args.file, loop=args.loop, verbose=args.verbose)
        if success:
            print("\n[OK] Playback completed")
        else:
            print("\n[ERROR] Playback failed")
        return 0 if success else 1

    # No arguments - show usage
    parser.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
