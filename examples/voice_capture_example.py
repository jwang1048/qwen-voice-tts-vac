#!/usr/bin/env python3
"""
Simple example demonstrating the voice_capture module.

This script shows how to use the voice_capture module to record
voice reference samples for voice cloning.
"""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

try:
    from voice_capture import (
        capture_voice_reference,
        check_microphone,
        list_input_devices,
        SOUNDDEVICE_AVAILABLE
    )
except ImportError as e:
    print(f"Error importing voice_capture: {e}")
    print("\nPlease ensure sounddevice is installed:")
    print("  pip install sounddevice")
    sys.exit(1)


def main():
    """Run example demonstrations."""
    
    print("="*60)
    print("Voice Capture Module - Example Usage")
    print("="*60)
    
    # Check if sounddevice is available
    if not SOUNDDEVICE_AVAILABLE:
        print("\n✗ ERROR: sounddevice library not available")
        print("\nTo install:")
        print("  pip install sounddevice")
        print("\nNote: sounddevice requires PortAudio to be installed:")
        print("  Ubuntu/Debian: sudo apt-get install libportaudio2")
        print("  macOS: brew install portaudio")
        sys.exit(1)
    
    # Check microphone availability
    print("\n1. Checking microphone availability...")
    if check_microphone():
        print("   ✓ Microphone is available")
    else:
        print("   ✗ No microphone detected")
        sys.exit(1)
    
    # List available devices
    print("\n2. Listing available input devices...")
    try:
        devices = list_input_devices()
        if devices:
            print(f"   Found {len(devices)} input device(s):")
            for dev in devices:
                print(f"   [{dev['index']}] {dev['name']}")
        else:
            print("   No input devices found")
            sys.exit(1)
    except Exception as e:
        print(f"   Error listing devices: {e}")
        sys.exit(1)
    
    # Example 1: Record short sample for quick test
    print("\n3. Recording short sample (3 seconds)...")
    print("   This is a quick test to verify recording works.")
    output_file = "example_short.wav"
    
    try:
        success = capture_voice_reference(
            duration=3.0,
            sample_rate=16000,
            channels=1,
            output_file=output_file,
            verbose=True
        )
        
        if success:
            file_size = os.path.getsize(output_file)
            print(f"\n   ✓ Recording successful!")
            print(f"   ✓ File: {output_file} ({file_size} bytes)")
            print(f"\n   You can play the file with any audio player:")
            print(f"     aplay {output_file}  # Linux")
            print(f"     start {output_file}   # Windows")
            print(f"     open {output_file}    # macOS")
        else:
            print("   ✗ Recording failed")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n   ✗ Recording cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"   ✗ Error during recording: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # Example 2: Show how to record longer sample (commented out)
    print("\n4. Example: Recording longer sample (10 seconds)")
    print("   (This is just an example - not actually recording)")
    print("\n   To record a longer sample, you would use:")
    print("   ```python")
    print("   success = capture_voice_reference(")
    print("       duration=10.0,")
    print("       sample_rate=16000,")
    print("       channels=1,")
    print("       output_file='reference_audio.wav',")
    print("       verbose=True")
    print("   )")
    print("   ```")
    
    # Example 3: Show command-line usage
    print("\n5. Command-line usage examples:")
    print("   Record 10-second sample:")
    print("     $ python src/voice_capture.py --duration 10")
    print()
    print("   Record with custom output:")
    print("     $ python src/voice_capture.py --duration 15 --output my_voice.wav")
    print()
    print("   List available devices:")
    print("     $ python src/voice_capture.py --list-devices")
    
    print("\n" + "="*60)
    print("Example completed successfully!")
    print("="*60)
    print("\nFor more information, see: docs/voice_capture.md")
    print()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nExample interrupted by user")
        sys.exit(1)
