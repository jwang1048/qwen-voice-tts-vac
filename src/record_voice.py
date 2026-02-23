#!/usr/bin/env python3
"""
record_voice.py - Record voice samples for voice cloning

This script records high-quality voice samples suitable for Qwen TTS voice cloning.
Recommended duration: 10-20 seconds for best cloning results.
"""

import argparse
import time
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (ImportError, OSError) as e:
    SOUNDDEVICE_AVAILABLE = False
    sd = None  # Ensure sd is defined for test patching
    print(f"Error: sounddevice not available: {e}")
    print("Install with: pip install sounddevice (requires PortAudio)")
    print("Or use mock mode for testing without microphone")
    # Don't exit - allow mocking for tests
    # sys.exit(1)  # Commented out for testing purposes

try:
    import numpy as np
except ImportError as e:
    print(f"Error: numpy not installed: {e}")
    print("Install with: pip install numpy")
    np = None  # Ensure np is defined for test patching


def record_voice(
    duration: float = 15.0,
    sample_rate: int = 44100,
    channels: int = 1,
    output_file: str = "voice_sample.wav",
    verbose: bool = True
) -> bool:
    """
    Record voice sample from microphone.

    Args:
        duration: Recording duration in seconds (recommended: 10-20s)
        sample_rate: Sample rate in Hz (44100 recommended for voice cloning)
        channels: Number of audio channels (1 for mono, 2 for stereo)
        output_file: Output WAV file path
        verbose: Print detailed information

    Returns:
        True if successful, False otherwise
    """
    try:
        if verbose:
            print(f"\n{'='*60}")
            print(f"Voice Recording - Qwen TTS Reference Audio")
            print(f"{'='*60}")
            print(f"\nRecording Settings:")
            print(f"  Duration: {duration} seconds")
            print(f"  Sample Rate: {sample_rate} Hz")
            print(f"  Channels: {channels} ({'mono' if channels == 1 else 'stereo'})")
            print(f"  Output: {output_file}")

        # Check available devices
        devices = sd.query_devices()
        if verbose:
            print(f"\nAvailable Input Devices:")
            for i, dev in enumerate(devices):
                if dev['max_input_channels'] > 0:
                    print(f"  [{i}] {dev['name']} ({dev['max_input_channels']} channels)")

        # Find default input device
        default_device = sd.default.device[0]
        if verbose:
            print(f"\nDefault Input Device: [{default_device}] {devices[default_device]['name']}")

        # Calculate number of samples
        num_samples = int(duration * sample_rate)

        if verbose:
            print(f"\n{'='*60}")
            print("[REC]  GET READY TO RECORD")
            print(f"{'='*60}")
            print(f"\nPlease speak clearly and naturally.")
            print(f"Recommended topics:")
            print(f"  - Introduce yourself")
            print(f"  - Read a short passage")
            print(f"  - Describe your day")
            print(f"\nRecording will start in...")
            for i in range(3, 0, -1):
                print(f"  {i}...", flush=True)
                time.sleep(1)

        # Record audio
        if verbose:
            print(f"\n🎙️  RECORDING... ({duration}s)")
            print(f"{'─'*60}")

        recording = sd.rec(
            num_samples,
            samplerate=sample_rate,
            channels=channels,
            dtype='float32',
            blocking=True
        )

        if verbose:
            print(f"{'─'*60}")
            print(f"[OK] Recording complete!")
            print(f"\nAudio statistics:")
            print(f"  Samples: {len(recording)}")
            print(f"  Duration: {len(recording) / sample_rate:.2f} seconds")
            print(f"  Min amplitude: {np.min(recording):.4f}")
            print(f"  Max amplitude: {np.max(recording):.4f}")
            print(f"  RMS level: {np.sqrt(np.mean(recording**2)):.4f}")

            # Check audio quality
            rms = np.sqrt(np.mean(recording**2))
            if rms < 0.01:
                print(f"\n⚠ WARNING: Audio level is very low (RMS: {rms:.4f})")
                print(f"  Please speak louder or check microphone")
            elif rms > 0.8:
                print(f"\n⚠ WARNING: Audio may be clipped (RMS: {rms:.4f})")
                print(f"  Please speak softer or adjust microphone gain")
            else:
                print(f"\n[OK] Audio level is good")

        # Save to WAV file
        try:
            import wave
            import struct

            # Convert float32 to int16
            recording_int16 = (recording * 32767).astype(np.int16)

            with wave.open(output_file, 'wb') as wav_file:
                wav_file.setnchannels(channels)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(recording_int16.tobytes())

            if verbose:
                print(f"\n[OK] Audio saved to: {output_file}")
                print(f"\n{'='*60}")
                print("Recording successful! Ready for voice cloning.")
                print(f"{'='*60}\n")

            return True

        except Exception as e:
            print(f"Error saving audio: {e}")
            return False

    except KeyboardInterrupt:
        print(f"\n\n[FAIL] Recording cancelled by user")
        return False
    except Exception as e:
        print(f"Error during recording: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Record voice samples for Qwen TTS voice cloning",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Record 15-second sample (recommended)
  python src/record_voice.py --duration 15

  # Record with custom output file
  python src/record_voice.py --duration 20 --output my_voice.wav

  # Record stereo at 48kHz
  python src/record_voice.py --duration 15 --channels 2 --rate 48000

Voice Cloning Best Practices:
  - Duration: 10-20 seconds for best results
  - Sample rate: 44.1kHz or 48kHz
  - Environment: Quiet, minimal background noise
  - Content: Natural speech, clear pronunciation
  - Volume: Consistent, not too loud or quiet
        """
    )

    parser.add_argument(
        '-d', '--duration',
        type=float,
        default=15.0,
        help='Recording duration in seconds (default: 15.0, recommended: 10-20)'
    )
    parser.add_argument(
        '-r', '--rate',
        type=int,
        default=44100,
        help='Sample rate in Hz (default: 44100)'
    )
    parser.add_argument(
        '-c', '--channels',
        type=int,
        choices=[1, 2],
        default=1,
        help='Number of channels (1=mono, 2=stereo, default: 1)'
    )
    parser.add_argument(
        '-o', '--output',
        type=str,
        default='voice_sample.wav',
        help='Output WAV file path (default: voice_sample.wav)'
    )
    parser.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Suppress verbose output'
    )

    args = parser.parse_args()

    # Validate duration
    if args.duration < 3:
        print("Error: Duration must be at least 3 seconds for voice cloning")
        sys.exit(1)
    elif args.duration < 10:
        print(f"Warning: Duration {args.duration}s is short. 10-20s is recommended for best results.")

    # Record voice
    success = record_voice(
        duration=args.duration,
        sample_rate=args.rate,
        channels=args.channels,
        output_file=args.output,
        verbose=not args.quiet
    )

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
