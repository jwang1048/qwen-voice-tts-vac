#!/usr/bin/env python3
"""
Example script demonstrating audio preprocessing features.

This script shows how to use the audio preprocessing functions
to improve the quality of voice reference audio.
"""

import os
import sys
import numpy as np

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

try:
    from voice_capture import (
        preprocess_audio,
        reduce_noise_spectral_subtraction,
        normalize_audio,
        resample_audio,
        convert_channels,
    )
    print("✓ Successfully imported preprocessing functions")
except ImportError as e:
    print(f"Error importing preprocessing functions: {e}")
    sys.exit(1)


def create_test_audio(duration=2.0, sample_rate=16000):
    """Create synthetic test audio with noise."""
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Create a voice-like signal (multiple sine waves)
    signal = (
        0.3 * np.sin(2 * np.pi * 220 * t) +  # A3
        0.2 * np.sin(2 * np.pi * 440 * t) +  # A4
        0.1 * np.sin(2 * np.pi * 880 * t)    # A5
    )
    
    # Add background noise
    noise = 0.05 * np.random.randn(len(t))
    
    # Combine and normalize
    audio = signal + noise
    
    # Scale to float32 range [-1, 1]
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = audio / max_val * 0.7
    
    return audio.astype(np.float32), sample_rate


def example_1_noise_reduction():
    """Example 1: Noise reduction only."""
    print("\n" + "="*60)
    print("Example 1: Noise Reduction")
    print("="*60)
    
    # Create noisy audio
    audio, sample_rate = create_test_audio(duration=2.0)
    
    print(f"Input audio:")
    print(f"  Duration: {len(audio) / sample_rate:.2f} seconds")
    print(f"  RMS level: {np.sqrt(np.mean(audio**2)):.4f}")
    
    # Apply noise reduction
    denoised = reduce_noise_spectral_subtraction(audio, sample_rate)
    
    print(f"\nDenoised audio:")
    print(f"  Duration: {len(denoised) / sample_rate:.2f} seconds")
    print(f"  RMS level: {np.sqrt(np.mean(denoised**2)):.4f}")
    print(f"  Noise reduction: ~{100 * (1 - np.sqrt(np.mean(denoised**2)) / np.sqrt(np.mean(audio**2))):.1f}%")
    
    print("\n✓ Example 1 complete")


def example_2_normalization():
    """Example 2: Normalization only."""
    print("\n" + "="*60)
    print("Example 2: Normalization")
    print("="*60)
    
    # Create low-level audio
    audio, sample_rate = create_test_audio(duration=2.0)
    audio = audio * 0.2  # Make it quieter
    
    print(f"Input audio:")
    print(f"  RMS level: {np.sqrt(np.mean(audio**2)):.4f}")
    print(f"  Max amplitude: {np.max(np.abs(audio)):.4f}")
    
    # Apply normalization
    normalized = normalize_audio(audio, target_rms=0.2)
    
    print(f"\nNormalized audio:")
    print(f"  RMS level: {np.sqrt(np.mean(normalized**2)):.4f}")
    print(f"  Max amplitude: {np.max(np.abs(normalized)):.4f}")
    print(f"  Gain applied: {np.sqrt(np.mean(normalized**2)) / np.sqrt(np.mean(audio**2)):.2f}x")
    
    print("\n✓ Example 2 complete")


def example_3_resampling():
    """Example 3: Resampling."""
    print("\n" + "="*60)
    print("Example 3: Resampling")
    print("="*60)
    
    # Create audio at 44.1kHz
    audio, orig_rate = create_test_audio(duration=2.0, sample_rate=44100)
    
    print(f"Input audio:")
    print(f"  Sample rate: {orig_rate} Hz")
    print(f"  Samples: {len(audio)}")
    print(f"  Duration: {len(audio) / orig_rate:.2f} seconds")
    
    # Resample to 16kHz
    target_rate = 16000
    resampled = resample_audio(audio, orig_rate, target_rate)
    
    print(f"\nResampled audio:")
    print(f"  Sample rate: {target_rate} Hz")
    print(f"  Samples: {len(resampled)}")
    print(f"  Duration: {len(resampled) / target_rate:.2f} seconds")
    print(f"  Compression ratio: {len(audio) / len(resampled):.2f}x")
    
    print("\n✓ Example 3 complete")


def example_4_channel_conversion():
    """Example 4: Channel conversion."""
    print("\n" + "="*60)
    print("Example 4: Channel Conversion")
    print("="*60)
    
    # Create mono audio
    audio, sample_rate = create_test_audio(duration=2.0)
    
    print(f"Input audio:")
    print(f"  Channels: 1 (mono)")
    print(f"  Shape: {audio.shape}")
    
    # Convert to stereo
    stereo = convert_channels(audio, 1, 2)
    
    print(f"\nStereo audio:")
    print(f"  Channels: 2 (stereo)")
    print(f"  Shape: {stereo.shape}")
    print(f"  Size increase: {stereo.nbytes / audio.nbytes:.1f}x")
    
    # Convert back to mono
    mono = convert_channels(stereo, 2, 1)
    
    print(f"\nBack to mono:")
    print(f"  Channels: 1 (mono)")
    print(f"  Shape: {mono.shape}")
    
    print("\n✓ Example 4 complete")


def example_5_full_pipeline():
    """Example 5: Full preprocessing pipeline."""
    print("\n" + "="*60)
    print("Example 5: Full Preprocessing Pipeline")
    print("="*60)
    
    # Create noisy, low-level audio at 44.1kHz
    audio, sample_rate = create_test_audio(duration=2.0, sample_rate=44100)
    audio = audio * 0.3  # Make it quieter
    
    print(f"Input audio:")
    print(f"  Sample rate: {sample_rate} Hz")
    print(f"  Duration: {len(audio) / sample_rate:.2f} seconds")
    print(f"  RMS level: {np.sqrt(np.mean(audio**2)):.4f}")
    print(f"  Max amplitude: {np.max(np.abs(audio)):.4f}")
    
    # Apply full preprocessing
    print("\nApplying preprocessing...")
    processed, final_rate, final_channels = preprocess_audio(
        audio,
        sample_rate,
        apply_noise_reduction=True,
        apply_normalization=True,
        target_sample_rate=16000,      # Downsample to 16kHz
        target_channels=1,              # Keep mono
        verbose=True
    )
    
    print(f"\nProcessed audio:")
    print(f"  Sample rate: {final_rate} Hz")
    print(f"  Duration: {len(processed) / final_rate:.2f} seconds")
    print(f"  RMS level: {np.sqrt(np.mean(processed**2)):.4f}")
    print(f"  Max amplitude: {np.max(np.abs(processed)):.4f}")
    print(f"  Channels: {final_channels}")
    
    print("\n✓ Example 5 complete")


def example_6_custom_pipeline():
    """Example 6: Custom preprocessing steps."""
    print("\n" + "="*60)
    print("Example 6: Custom Preprocessing Steps")
    print("="*60)
    
    # Create noisy audio
    audio, sample_rate = create_test_audio(duration=2.0)
    
    print(f"Input audio:")
    print(f"  RMS level: {np.sqrt(np.mean(audio**2)):.4f}")
    
    # Step 1: Noise reduction (more aggressive)
    print("\nStep 1: Aggressive noise reduction...")
    step1 = reduce_noise_spectral_subtraction(
        audio,
        sample_rate,
        noise_frames=5,
        alpha=3.0,  # More aggressive
        beta=0.01
    )
    print(f"  After noise reduction: RMS = {np.sqrt(np.mean(step1**2)):.4f}")
    
    # Step 2: Normalization
    print("\nStep 2: Normalization...")
    step2 = normalize_audio(step1, target_rms=0.25)
    print(f"  After normalization: RMS = {np.sqrt(np.mean(step2**2)):.4f}")
    
    # Step 3: Resample
    print("\nStep 3: Resampling...")
    step3 = resample_audio(step2, sample_rate, 16000)
    print(f"  After resampling: {len(step3)} samples at 16000 Hz")
    
    print("\n✓ Example 6 complete")


def main():
    """Run all examples."""
    print("="*60)
    print("Audio Preprocessing Examples")
    print("="*60)
    print("\nThis script demonstrates various audio preprocessing")
    print("techniques to improve voice reference audio quality.")
    
    try:
        example_1_noise_reduction()
        example_2_normalization()
        example_3_resampling()
        example_4_channel_conversion()
        example_5_full_pipeline()
        example_6_custom_pipeline()
        
        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60)
        print("\nKey takeaways:")
        print("  1. Noise reduction removes background noise")
        print("  2. Normalization ensures consistent audio levels")
        print("  3. Resampling converts between sample rates")
        print("  4. Channel conversion handles mono/stereo formats")
        print("  5. Full pipeline combines all steps automatically")
        print("  6. Custom pipelines allow fine-tuned control")
        print()
        
    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError running examples: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
