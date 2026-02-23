#!/usr/bin/env python3
"""
Test script for preprocessing functions only (no microphone required).

This script tests the audio preprocessing functions without needing PortAudio.
"""

import sys
import os
import numpy as np

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

# Import preprocessing functions directly
try:
    from voice_capture import (
        reduce_noise_spectral_subtraction,
        normalize_audio,
        resample_audio,
        convert_channels,
        convert_bit_depth,
        preprocess_audio,
    )
    print("✓ Successfully imported preprocessing functions")
except ImportError as e:
    print(f"✗ Failed to import: {e}")
    sys.exit(1)


def test_noise_reduction():
    """Test noise reduction on synthetic audio."""
    print("\n" + "="*60)
    print("Test 1: Noise Reduction")
    print("="*60)
    
    try:
        # Generate synthetic audio with noise
        sample_rate = 16000
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Create a simple signal (sine wave)
        clean_signal = 0.5 * np.sin(2 * np.pi * 440 * t)
        
        # Add noise
        noise = 0.1 * np.random.randn(len(t))
        noisy_signal = clean_signal + noise
        
        print(f"  Generated noisy signal (RMS: {np.sqrt(np.mean(noisy_signal**2)):.4f})")
        
        # Apply noise reduction
        denoised_signal = reduce_noise_spectral_subtraction(
            noisy_signal.astype(np.float32),
            sample_rate
        )
        
        print(f"  Denoised signal (RMS: {np.sqrt(np.mean(denoised_signal**2)):.4f})")
        print("✓ Noise reduction test passed")
        return True
        
    except Exception as e:
        print(f"✗ Noise reduction test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_normalization():
    """Test audio normalization."""
    print("\n" + "="*60)
    print("Test 2: Audio Normalization")
    print("="*60)
    
    try:
        # Create audio with low level
        sample_rate = 16000
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        low_audio = 0.01 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        print(f"  Input RMS: {np.sqrt(np.mean(low_audio**2)):.4f}")
        
        # Normalize
        normalized_audio = normalize_audio(low_audio, target_rms=0.2)
        
        print(f"  Output RMS: {np.sqrt(np.mean(normalized_audio**2)):.4f}")
        
        # Check if normalization worked
        output_rms = np.sqrt(np.mean(normalized_audio**2))
        if abs(output_rms - 0.2) < 0.01:
            print("✓ Normalization test passed")
            return True
        else:
            print(f"✗ Normalization did not reach target (expected ~0.2, got {output_rms:.4f})")
            return False
            
    except Exception as e:
        print(f"✗ Normalization test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_resampling():
    """Test audio resampling."""
    print("\n" + "="*60)
    print("Test 3: Audio Resampling")
    print("="*60)
    
    try:
        # Create audio at one sample rate
        orig_rate = 16000
        duration = 1.0
        t = np.linspace(0, duration, int(orig_rate * duration))
        audio = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        print(f"  Original: {len(audio)} samples at {orig_rate} Hz")
        
        # Resample to different rate
        target_rate = 22050
        resampled = resample_audio(audio, orig_rate, target_rate)
        
        expected_samples = int(len(audio) * target_rate / orig_rate)
        print(f"  Resampled: {len(resampled)} samples at {target_rate} Hz")
        print(f"  Expected: {expected_samples} samples")
        
        if len(resampled) == expected_samples:
            print("✓ Resampling test passed")
            return True
        else:
            print(f"✗ Resampling produced wrong number of samples")
            return False
            
    except Exception as e:
        print(f"✗ Resampling test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_channel_conversion():
    """Test channel conversion."""
    print("\n" + "="*60)
    print("Test 4: Channel Conversion")
    print("="*60)
    
    try:
        # Create mono audio
        duration = 1.0
        sample_rate = 16000
        t = np.linspace(0, duration, int(sample_rate * duration))
        mono_audio = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        print(f"  Original: mono, shape {mono_audio.shape}")
        
        # Convert to stereo
        stereo_audio = convert_channels(mono_audio, 1, 2)
        print(f"  Converted to stereo: shape {stereo_audio.shape}")
        
        if stereo_audio.shape == (len(mono_audio), 2):
            print("✓ Mono to stereo conversion passed")
        else:
            print(f"✗ Mono to stereo conversion failed")
            return False
        
        # Convert back to mono
        mono_again = convert_channels(stereo_audio, 2, 1)
        print(f"  Converted back to mono: shape {mono_again.shape}")
        
        if mono_again.shape == mono_audio.shape:
            print("✓ Stereo to mono conversion passed")
            return True
        else:
            print(f"✗ Stereo to mono conversion failed")
            return False
            
    except Exception as e:
        print(f"✗ Channel conversion test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_bit_depth_conversion():
    """Test bit depth conversion."""
    print("\n" + "="*60)
    print("Test 5: Bit Depth Conversion")
    print("="*60)
    
    try:
        # Create float32 audio
        duration = 1.0
        sample_rate = 16000
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio_float32 = 0.5 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
        
        print(f"  Original: float32, shape {audio_float32.shape}")
        
        # Convert to int16
        audio_int16 = convert_bit_depth(audio_float32, 32, 16)
        print(f"  Converted to int16: dtype {audio_int16.dtype}")
        
        if audio_int16.dtype == np.int16:
            print("✓ Float32 to int16 conversion passed")
            return True
        else:
            print(f"✗ Bit depth conversion failed")
            return False
            
    except Exception as e:
        print(f"✗ Bit depth conversion test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_preprocessing_pipeline():
    """Test full preprocessing pipeline."""
    print("\n" + "="*60)
    print("Test 6: Preprocessing Pipeline")
    print("="*60)
    
    try:
        # Create noisy, low-level audio
        sample_rate = 16000
        duration = 2.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        
        # Signal + noise at low level
        signal = 0.3 * np.sin(2 * np.pi * 440 * t)
        noise = 0.05 * np.random.randn(len(t))
        noisy_audio = (signal + noise).astype(np.float32)
        
        print(f"  Input RMS: {np.sqrt(np.mean(noisy_audio**2)):.4f}")
        print(f"  Input shape: {noisy_audio.shape}")
        
        # Apply full preprocessing
        processed, final_rate, final_channels = preprocess_audio(
            noisy_audio,
            sample_rate,
            apply_noise_reduction=True,
            apply_normalization=True,
            target_sample_rate=16000,
            target_channels=1,
            verbose=False
        )
        
        print(f"  Output RMS: {np.sqrt(np.mean(processed**2)):.4f}")
        print(f"  Output shape: {processed.shape}")
        print(f"  Final sample rate: {final_rate}")
        print(f"  Final channels: {final_channels}")
        
        print("✓ Preprocessing pipeline test passed")
        return True
        
    except Exception as e:
        print(f"✗ Preprocessing pipeline test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all tests."""
    print("\n" + "="*60)
    print("AUDIO PREPROCESSING TEST SUITE")
    print("="*60)
    
    tests = [
        ("Noise Reduction", test_noise_reduction),
        ("Normalization", test_normalization),
        ("Resampling", test_resampling),
        ("Channel Conversion", test_channel_conversion),
        ("Bit Depth Conversion", test_bit_depth_conversion),
        ("Preprocessing Pipeline", test_preprocessing_pipeline),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            passed = test_func()
            results[test_name] = passed
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
            break
        except Exception as e:
            print(f"\n✗ Test '{test_name}' raised exception: {e}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed_count}/{total_count} tests passed")
    print("="*60 + "\n")
    
    return passed_count == total_count


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
