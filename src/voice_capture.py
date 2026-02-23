#!/usr/bin/env python3
"""
voice_capture.py - Record voice reference samples for voice cloning

This module records high-quality voice samples suitable for voice cloning.
Uses 16kHz mono format by default, which is preferred for TTS voice cloning.
"""

import os
import sys
import time
import numpy as np

# Optional imports for audio recording
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (ImportError, OSError) as e:
    SOUNDDEVICE_AVAILABLE = False
    sd = None

# Import scipy for preprocessing (required)
try:
    from scipy import signal
    from scipy.fft import fft, ifft
    SCIPY_AVAILABLE = True
except ImportError as e:
    SCIPY_AVAILABLE = False
    signal = None
    raise ImportError(
        f"scipy not available: {e}\n"
        "Install with: pip install scipy"
    )


def reduce_noise_spectral_subtraction(
    audio: np.ndarray,
    sample_rate: int,
    noise_frames: int = 5,
    alpha: float = 2.0,
    beta: float = 0.01
) -> np.ndarray:
    """
    Reduce background noise using spectral subtraction method.
    
    Args:
        audio: Input audio array (float32, range [-1, 1])
        sample_rate: Sample rate in Hz
        noise_frames: Number of initial frames to use for noise profile
        alpha: Over-subtraction factor (higher = more aggressive, default: 2.0)
        beta: Spectral floor factor (default: 0.01)
    
    Returns:
        Denoised audio array with same shape as input
    """
    # Parameters for STFT
    frame_length = 1024
    frame_shift = 512
    
    # Ensure audio is 1D
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    
    # Pad audio if needed
    n_frames = 1 + (len(audio) - frame_length) // frame_shift
    if n_frames <= 0:
        return audio
    
    # Compute STFT
    frequencies, times, Zxx = signal.stft(
        audio,
        fs=sample_rate,
        nperseg=frame_length,
        noverlap=frame_length - frame_shift
    )
    
    # Estimate noise spectrum from first few frames
    noise_spectrum = np.mean(np.abs(Zxx[:, :noise_frames]), axis=1, keepdims=True)
    
    # Apply spectral subtraction
    magnitude = np.abs(Zxx)
    phase = np.angle(Zxx)
    
    # Subtract noise with over-subtraction factor
    magnitude_clean = magnitude - alpha * noise_spectrum
    magnitude_clean = np.maximum(magnitude_clean, beta * magnitude)
    
    # Reconstruct signal
    Zxx_clean = magnitude_clean * np.exp(1j * phase)
    
    # Inverse STFT
    _, audio_denoised = signal.istft(Zxx_clean, fs=sample_rate, nperseg=frame_length)
    
    # Trim to original length
    audio_denoised = audio_denoised[:len(audio)]
    
    # Normalize to prevent clipping
    max_val = np.max(np.abs(audio_denoised))
    if max_val > 0:
        audio_denoised = audio_denoised / max_val * np.max(np.abs(audio))
    
    return audio_denoised.astype(np.float32)


def normalize_audio(
    audio: np.ndarray,
    target_rms: float = 0.2,
    max_amplitude: float = 0.95
) -> np.ndarray:
    """
    Normalize audio to target RMS level while preventing clipping.
    
    Args:
        audio: Input audio array (float32, range [-1, 1])
        target_rms: Target RMS level (default: 0.2 for voice)
        max_amplitude: Maximum allowed amplitude to prevent clipping (default: 0.95)
    
    Returns:
        Normalized audio array
    """
    # Calculate current RMS
    current_rms = np.sqrt(np.mean(audio ** 2))
    
    if current_rms < 1e-10:
        # Audio is essentially silent
        return audio
    
    # Calculate gain factor
    gain = target_rms / current_rms
    
    # Apply gain
    audio_normalized = audio * gain
    
    # Check for clipping and limit if necessary
    if np.max(np.abs(audio_normalized)) > max_amplitude:
        # Scale down to prevent clipping
        clipping_factor = max_amplitude / np.max(np.abs(audio_normalized))
        audio_normalized = audio_normalized * clipping_factor
    
    return audio_normalized.astype(np.float32)


def resample_audio(
    audio: np.ndarray,
    orig_sample_rate: int,
    target_sample_rate: int
) -> np.ndarray:
    """
    Resample audio to a different sample rate.
    
    Args:
        audio: Input audio array
        orig_sample_rate: Original sample rate in Hz
        target_sample_rate: Target sample rate in Hz
    
    Returns:
        Resampled audio array
    """
    if orig_sample_rate == target_sample_rate:
        return audio
    
    # Calculate number of samples for target sample rate
    num_samples = int(len(audio) * target_sample_rate / orig_sample_rate)
    
    # Resample using scipy
    audio_resampled = signal.resample(audio, num_samples)
    
    return audio_resampled.astype(np.float32)


def convert_channels(
    audio: np.ndarray,
    current_channels: int,
    target_channels: int
) -> np.ndarray:
    """
    Convert audio between mono and stereo.
    
    Args:
        audio: Input audio array
        current_channels: Current number of channels (1 or 2)
        target_channels: Target number of channels (1 or 2)
    
    Returns:
        Audio array with target number of channels
    """
    if current_channels == target_channels:
        return audio
    
    if current_channels == 1 and target_channels == 2:
        # Mono to stereo: duplicate channel
        return np.column_stack([audio, audio]).astype(np.float32)
    
    if current_channels == 2 and target_channels == 1:
        # Stereo to mono: average channels
        if audio.ndim == 1:
            return audio
        return np.mean(audio, axis=1).astype(np.float32)
    
    raise ValueError(f"Unsupported channel conversion: {current_channels} -> {target_channels}")


def convert_bit_depth(
    audio: np.ndarray,
    current_bit_depth: int = 32,
    target_bit_depth: int = 16
) -> np.ndarray:
    """
    Convert audio between different bit depths.
    
    Args:
        audio: Input audio array (float32, range [-1, 1])
        current_bit_depth: Current bit depth (default: 32 for float32)
        target_bit_depth: Target bit depth (default: 16 for int16)
    
    Returns:
        Audio array converted to target bit depth
    """
    if current_bit_depth == target_bit_depth:
        return audio
    
    if target_bit_depth == 16:
        # Convert to int16
        max_val = 32767
        audio_converted = np.clip(audio * max_val, -max_val, max_val).astype(np.int16)
        return audio_converted
    elif target_bit_depth == 24:
        # Convert to int24 (simulated using int32)
        max_val = 8388607
        audio_converted = np.clip(audio * max_val, -max_val, max_val).astype(np.int32)
        return audio_converted
    elif target_bit_depth == 32:
        # Already float32 or convert to float32
        return audio.astype(np.float32)
    else:
        raise ValueError(f"Unsupported target bit depth: {target_bit_depth}")


def preprocess_audio(
    audio: np.ndarray,
    sample_rate: int,
    apply_noise_reduction: bool = True,
    apply_normalization: bool = True,
    target_sample_rate: int = None,
    target_channels: int = None,
    verbose: bool = False
) -> tuple:
    """
    Apply audio preprocessing pipeline.
    
    Args:
        audio: Input audio array (float32, range [-1, 1])
        sample_rate: Current sample rate in Hz
        apply_noise_reduction: Whether to apply noise reduction
        apply_normalization: Whether to apply normalization
        target_sample_rate: Target sample rate (None to keep current)
        target_channels: Target channels (None to keep current)
        verbose: Print preprocessing information
    
    Returns:
        Tuple of (processed_audio, final_sample_rate, final_channels)
    """
    processed = audio.copy()
    final_sample_rate = sample_rate
    current_channels = 1 if processed.ndim == 1 else processed.shape[1]
    final_channels = current_channels
    
    if verbose:
        print(f"\n{'='*60}")
        print("Audio Preprocessing")
        print(f"{'='*60}")
    
    # Noise reduction
    if apply_noise_reduction:
        if verbose:
            print("Applying noise reduction (spectral subtraction)...")
        processed = reduce_noise_spectral_subtraction(processed, sample_rate)
        if verbose:
            print("✓ Noise reduction complete")
    
    # Resampling
    if target_sample_rate is not None and target_sample_rate != sample_rate:
        if verbose:
            print(f"Resampling from {sample_rate} Hz to {target_sample_rate} Hz...")
        processed = resample_audio(processed, sample_rate, target_sample_rate)
        final_sample_rate = target_sample_rate
        if verbose:
            print("✓ Resampling complete")
    
    # Channel conversion
    if target_channels is not None and target_channels != current_channels:
        if verbose:
            print(f"Converting from {current_channels} to {target_channels} channel(s)...")
        processed = convert_channels(processed, current_channels, target_channels)
        final_channels = target_channels
        if verbose:
            print("✓ Channel conversion complete")
    
    # Normalization
    if apply_normalization:
        if verbose:
            print("Applying RMS normalization...")
        processed = normalize_audio(processed)
        if verbose:
            print("✓ Normalization complete")
    
    if verbose:
        print(f"\nFinal Statistics:")
        print(f"  Sample Rate: {final_sample_rate} Hz")
        print(f"  Channels: {final_channels}")
        print(f"  RMS Level: {np.sqrt(np.mean(processed**2)):.4f}")
        print(f"  Max Amplitude: {np.max(np.abs(processed)):.4f}")
        print(f"{'='*60}\n")
    
    return processed, final_sample_rate, final_channels


def capture_voice_reference(
    duration: float = 10.0,
    sample_rate: int = 16000,
    channels: int = 1,
    output_file: str = "reference_audio.wav",
    apply_preprocessing: bool = True,
    apply_noise_reduction: bool = True,
    apply_normalization: bool = True,
    target_sample_rate: int = None,
    target_channels: int = None,
    verbose: bool = True
) -> bool:
    """
    Record voice reference sample for voice cloning.

    This function records audio from the default microphone and saves it as a WAV file.
    The default settings (16kHz, mono) are optimized for voice cloning models.
    Audio preprocessing (noise reduction, normalization) can be applied.

    Args:
        duration: Recording duration in seconds (default: 10.0, recommended: 5-15s)
        sample_rate: Sample rate in Hz (default: 16000, preferred for TTS)
        channels: Number of audio channels (1 for mono, 2 for stereo)
        output_file: Output WAV file path
        apply_preprocessing: Whether to apply audio preprocessing (default: True)
        apply_noise_reduction: Whether to apply noise reduction (default: True)
        apply_normalization: Whether to apply normalization (default: True)
        target_sample_rate: Target sample rate after preprocessing (default: None)
        target_channels: Target channels after preprocessing (default: None)
        verbose: Print detailed information during recording

    Returns:
        True if successful, False otherwise

    Raises:
        RuntimeError: If sounddevice is not available
        ValueError: If duration is invalid
        IOError: If microphone access fails
    """
    if not SOUNDDEVICE_AVAILABLE:
        raise RuntimeError("sounddevice library is not available")

    if duration < 1.0:
        raise ValueError("Duration must be at least 1 second")

    try:
        if verbose:
            print(f"\n{'='*60}")
            print("Voice Reference Capture")
            print(f"{'='*60}")
            print(f"\nRecording Settings:")
            print(f"  Duration: {duration} seconds")
            print(f"  Sample Rate: {sample_rate} Hz")
            print(f"  Channels: {channels} ({'mono' if channels == 1 else 'stereo'})")
            print(f"  Output: {output_file}")

        # Check available input devices
        devices = sd.query_devices()
        input_devices = [dev for dev in devices if dev['max_input_channels'] > 0]
        
        if not input_devices:
            raise IOError("No input devices found")
        
        if verbose:
            print(f"\nAvailable Input Devices:")
            for i, dev in enumerate(devices):
                if dev['max_input_channels'] > 0:
                    print(f"  [{i}] {dev['name']}")

        # Get default input device
        default_device_info = sd.default.device
        if verbose:
            print(f"\nDefault Input Device: {default_device_info[0]}")

        # Calculate number of samples
        num_samples = int(duration * sample_rate)

        # Countdown before recording
        if verbose:
            print(f"\n{'='*60}")
            print("GET READY TO RECORD")
            print(f"{'='*60}")
            print("\nPlease speak clearly and naturally.")
            print("Speak about yourself or read a short passage.")
            print("\nRecording will start in...")
            for i in range(3, 0, -1):
                print(f"  {i}...", flush=True)
                time.sleep(1)

        # Record audio
        if verbose:
            print(f"\nRECORDING... ({duration}s)")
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
            print("✓ Recording complete!")
            print(f"\nRaw Audio Statistics:")
            print(f"  Samples: {len(recording)}")
            print(f"  Duration: {len(recording) / sample_rate:.2f} seconds")
            print(f"  Min amplitude: {np.min(recording):.4f}")
            print(f"  Max amplitude: {np.max(recording):.4f}")
            
            rms = np.sqrt(np.mean(recording**2))
            print(f"  RMS level: {rms:.4f}")

            # Audio quality check
            if rms < 0.01:
                print(f"\n⚠ WARNING: Audio level is very low (RMS: {rms:.4f})")
                print(f"  Please speak louder or check microphone")
            elif rms > 0.8:
                print(f"\n⚠ WARNING: Audio may be clipped (RMS: {rms:.4f})")
                print(f"  Please speak softer or adjust microphone gain")
            else:
                print(f"\n✓ Audio level is good")

        # Apply preprocessing if enabled
        if apply_preprocessing:
            if verbose:
                print(f"\n{'='*60}")
                print("Applying Audio Preprocessing")
                print(f"{'='*60}")
            
            try:
                recording, final_sample_rate, final_channels = preprocess_audio(
                    recording,
                    sample_rate,
                    apply_noise_reduction=apply_noise_reduction,
                    apply_normalization=apply_normalization,
                    target_sample_rate=target_sample_rate,
                    target_channels=target_channels,
                    verbose=verbose
                )
                
                # Update sample_rate and channels for saving
                sample_rate = final_sample_rate
                channels = final_channels
                
                if verbose:
                    print(f"\n✓ Preprocessing complete")
                    print(f"  Final sample rate: {sample_rate} Hz")
                    print(f"  Final channels: {channels}")
            except Exception as e:
                if verbose:
                    print(f"✗ Preprocessing failed: {e}")
                    print("Saving raw audio without preprocessing...")
                # Continue with raw audio if preprocessing fails

        # Save to WAV file
        try:
            import wave
            
            # Convert float32 [-1, 1] to int16 [-32768, 32767]
            recording_int16 = (recording * 32767).astype(np.int16)
            
            # Create directory if it doesn't exist
            output_dir = os.path.dirname(output_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)

            # Write WAV file
            with wave.open(output_file, 'wb') as wav_file:
                wav_file.setnchannels(channels)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(recording_int16.tobytes())

            if verbose:
                print(f"\n✓ Audio saved to: {output_file}")
                print(f"  Format: WAV 16-bit, {sample_rate} Hz, {channels} channel(s)")
                print(f"\n{'='*60}")
                print("Reference audio captured successfully!")
                print(f"{'='*60}\n")

            return True

        except Exception as e:
            print(f"Error saving audio file: {e}")
            return False

    except KeyboardInterrupt:
        print("\n\n✗ Recording cancelled by user")
        return False
    except Exception as e:
        print(f"Error during recording: {e}")
        import traceback
        traceback.print_exc()
        return False


def list_input_devices() -> list:
    """
    List all available input devices.
    
    Returns:
        List of dictionaries containing device information
    """
    if not SOUNDDEVICE_AVAILABLE:
        raise RuntimeError("sounddevice library is not available")
    
    devices = sd.query_devices()
    input_devices = []
    
    for i, dev in enumerate(devices):
        if dev['max_input_channels'] > 0:
            input_devices.append({
                'index': i,
                'name': dev['name'],
                'max_channels': dev['max_input_channels'],
                'sample_rates': dev['default_samplerate']
            })
    
    return input_devices


def check_microphone() -> bool:
    """
    Check if a microphone is available and accessible.
    
    Returns:
        True if microphone is available, False otherwise
    """
    try:
        devices = list_input_devices()
        return len(devices) > 0
    except Exception:
        return False


def main():
    """Command-line interface for voice capture."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Capture voice reference sample for voice cloning",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Record 10-second sample (recommended)
  python src/voice_capture.py --duration 10

  # Record with custom output file
  python src/voice_capture.py --duration 15 --output my_reference.wav

  # Record at different sample rate
  python src/voice_capture.py --duration 10 --rate 48000

Voice Cloning Guidelines:
  - Duration: 5-15 seconds for best results
  - Sample rate: 16kHz is preferred for most TTS models
  - Environment: Quiet, minimal background noise
  - Content: Natural speech, clear pronunciation
  - Volume: Consistent, not too loud or quiet
        """
    )
    
    parser.add_argument(
        '-d', '--duration',
        type=float,
        default=10.0,
        help='Recording duration in seconds (default: 10.0, recommended: 5-15)'
    )
    parser.add_argument(
        '-r', '--rate',
        type=int,
        default=16000,
        help='Sample rate in Hz (default: 16000, preferred for TTS)'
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
        default='reference_audio.wav',
        help='Output WAV file path (default: reference_audio.wav)'
    )
    parser.add_argument(
        '-q', '--quiet',
        action='store_true',
        help='Suppress verbose output'
    )
    parser.add_argument(
        '--list-devices',
        action='store_true',
        help='List available input devices and exit'
    )
    parser.add_argument(
        '--no-preprocessing',
        action='store_true',
        help='Disable audio preprocessing (noise reduction and normalization)'
    )
    parser.add_argument(
        '--no-noise-reduction',
        action='store_true',
        help='Disable noise reduction (keeps normalization)'
    )
    parser.add_argument(
        '--no-normalization',
        action='store_true',
        help='Disable normalization (keeps noise reduction)'
    )
    parser.add_argument(
        '--target-rate',
        type=int,
        default=None,
        help='Target sample rate after preprocessing (default: same as recording)'
    )
    parser.add_argument(
        '--target-channels',
        type=int,
        choices=[1, 2],
        default=None,
        help='Target channels after preprocessing (1=mono, 2=stereo, default: same as recording)'
    )
    
    args = parser.parse_args()
    
    # List devices if requested
    if args.list_devices:
        print("\nAvailable Input Devices:")
        print("-" * 60)
        devices = list_input_devices()
        for dev in devices:
            print(f"[{dev['index']}] {dev['name']}")
            print(f"    Max channels: {dev['max_channels']}")
            print(f"    Default rate: {dev['sample_rates']} Hz")
            print()
        return
    
    # Validate duration
    if args.duration < 1.0:
        print("Error: Duration must be at least 1 second")
        sys.exit(1)
    elif args.duration > 60:
        print("Warning: Duration is very long. 5-15 seconds is recommended.")
    
    # Check microphone availability
    if not check_microphone():
        print("Error: No microphone available")
        sys.exit(1)
    
    # Record voice reference
    success = capture_voice_reference(
        duration=args.duration,
        sample_rate=args.rate,
        channels=args.channels,
        output_file=args.output,
        apply_preprocessing=not args.no_preprocessing,
        apply_noise_reduction=not args.no_noise_reduction,
        apply_normalization=not args.no_normalization,
        target_sample_rate=args.target_rate,
        target_channels=args.target_channels,
        verbose=not args.quiet
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
