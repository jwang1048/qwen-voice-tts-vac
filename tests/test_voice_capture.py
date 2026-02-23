#!/usr/bin/env python3
"""
Test script for voice_capture module.

This script verifies that the voice_capture module can record audio
and save it as a WAV file without errors.
"""

import os
import sys
import time
import numpy as np

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from voice_capture import (
    capture_voice_reference,
    list_input_devices,
    check_microphone,
    preprocess_audio,
    reduce_noise_spectral_subtraction,
    normalize_audio,
    resample_audio,
    convert_channels,
    convert_bit_depth,
    SOUNDDEVICE_AVAILABLE
)


def test_microphone_check():
    """Test microphone availability check."""
    print("\n" + "="*60)
    print("Test 1: Microphone Availability Check")
    print("="*60)
    
    available = check_microphone()
    
    if available:
        print("✓ Microphone is available")
    else:
        print("✗ No microphone detected")
        return False
    
    return True


def test_list_devices():
    """Test listing input devices."""
    print("\n" + "="*60)
    print("Test 2: List Input Devices")
    print("="*60)
    
    try:
        devices = list_input_devices()
        
        if not devices:
            print("✗ No input devices found")
            return False
        
        print(f"✓ Found {len(devices)} input device(s):")
        for dev in devices:
            print(f"  [{dev['index']}] {dev['name']}")
        
        return True
    except Exception as e:
        print(f"✗ Error listing devices: {e}")
        return False


def test_short_recording():
    """Test short recording (3 seconds) for quick verification."""
    print("\n" + "="*60)
    print("Test 3: Short Recording (3 seconds)")
    print("="*60)
    
    output_file = "test_reference_short.wav"
    
    try:
        print("Recording for 3 seconds...")
        success = capture_voice_reference(
            duration=3.0,
            sample_rate=16000,
            channels=1,
            output_file=output_file,
            verbose=True
        )
        
        if success and os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"✓ Recording successful")
            print(f"✓ File saved: {output_file} ({file_size} bytes)")
            
            # Clean up
            os.remove(output_file)
            print(f"✓ Cleaned up test file")
            return True
        else:
            print("✗ Recording failed or file not created")
            return False
            
    except Exception as e:
        print(f"✗ Error during recording: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_configurable_duration():
    """Test recording with different durations."""
    print("\n" + "="*60)
    print("Test 4: Configurable Duration")
    print("="*60)
    
    test_cases = [
        (5.0, "test_5s.wav"),
        (8.0, "test_8s.wav"),
    ]
    
    all_passed = True
    
    for duration, filename in test_cases:
        try:
            print(f"\nRecording {duration} seconds to {filename}...")
            success = capture_voice_reference(
                duration=duration,
                sample_rate=16000,
                channels=1,
                output_file=filename,
                verbose=False
            )
            
            if success and os.path.exists(filename):
                file_size = os.path.getsize(filename)
                print(f"✓ {duration}s recording successful ({file_size} bytes)")
                os.remove(filename)
            else:
                print(f"✗ {duration}s recording failed")
                all_passed = False
                
        except Exception as e:
            print(f"✗ Error in {duration}s recording: {e}")
            all_passed = False
    
    return all_passed


def test_default_parameters():
    """Test recording with default parameters."""
    print("\n" + "="*60)
    print("Test 5: Default Parameters")
    print("="*60)
    
    output_file = "test_default.wav"
    
    try:
        print("Recording with default parameters (10s, 16kHz, mono)...")
        success = capture_voice_reference(
            output_file=output_file,
            verbose=False
        )
        
        if success and os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"✓ Default parameters test successful ({file_size} bytes)")
            os.remove(output_file)
            return True
        else:
            print("✗ Default parameters test failed")
            return False
            
    except Exception as e:
        print(f"✗ Error in default parameters test: {e}")
        return False


def test_noise_reduction():
    """Test noise reduction on synthetic audio."""
    print("\n" + "="*60)
    print("Test 6: Noise Reduction")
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
    print("Test 7: Audio Normalization")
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
    print("Test 8: Audio Resampling")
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
    print("Test 9: Channel Conversion")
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


def test_preprocessing_pipeline():
    """Test full preprocessing pipeline."""
    print("\n" + "="*60)
    print("Test 10: Preprocessing Pipeline")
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
    print("VOICE CAPTURE MODULE TEST SUITE")
    print("="*60)
    
    if not SOUNDDEVICE_AVAILABLE:
        print("\n✗ ERROR: sounddevice library not available")
        print("Install with: pip install sounddevice")
        return False
    
    tests = [
        ("Microphone Check", test_microphone_check),
        ("List Devices", test_list_devices),
        ("Short Recording", test_short_recording),
        ("Configurable Duration", test_configurable_duration),
        ("Default Parameters", test_default_parameters),
        ("Noise Reduction", test_noise_reduction),
        ("Normalization", test_normalization),
        ("Resampling", test_resampling),
        ("Channel Conversion", test_channel_conversion),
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
