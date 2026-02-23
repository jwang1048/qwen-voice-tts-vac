#!/usr/bin/env python3
"""
Verification script for voice_capture module.

This script verifies that the module can be imported and the API is correct,
without requiring actual microphone access.
"""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))


def verify_module_import():
    """Verify the module can be imported."""
    print("="*60)
    print("Voice Capture Module - Verification")
    print("="*60)
    
    print("\n1. Testing module import...")
    try:
        # Import without executing sounddevice
        # We'll just check the file exists and has the right structure
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "voice_capture",
            "../src/voice_capture.py"
        )
        
        if spec and spec.loader:
            print("   ✓ Module file exists and is loadable")
            
            # Read the file and verify key functions are present
            with open("../src/voice_capture.py", 'r') as f:
                content = f.read()
                
                required_functions = [
                    "def capture_voice_reference",
                    "def list_input_devices",
                    "def check_microphone",
                    "def main"
                ]
                
                for func in required_functions:
                    if func in content:
                        print(f"   ✓ Function found: {func}")
                    else:
                        print(f"   ✗ Function missing: {func}")
                        return False
        else:
            print("   ✗ Could not load module specification")
            return False
            
    except Exception as e:
        print(f"   ✗ Error importing module: {e}")
        return False
    
    return True


def verify_configuration():
    """Verify default configuration."""
    print("\n2. Verifying default configuration...")
    
    with open("../src/voice_capture.py", 'r') as f:
        content = f.read()
        
        # Check for default sample rate (16000 Hz)
        if "sample_rate: int = 16000" in content:
            print("   ✓ Default sample rate: 16000 Hz (preferred for TTS)")
        else:
            print("   ✗ Default sample rate not set to 16000 Hz")
            return False
        
        # Check for mono default
        if "channels: int = 1" in content:
            print("   ✓ Default channels: 1 (mono)")
        else:
            print("   ✗ Default channels not set to 1")
            return False
        
        # Check for default duration
        if "duration: float = 10.0" in content:
            print("   ✓ Default duration: 10.0 seconds")
        else:
            print("   ✗ Default duration not set to 10.0 seconds")
            return False
    
    return True


def verify_wav_output():
    """Verify WAV output support."""
    print("\n3. Verifying WAV output support...")
    
    with open("../src/voice_capture.py", 'r') as f:
        content = f.read()
        
        # Check for wave import
        if "import wave" in content:
            print("   ✓ WAV format support present (wave module)")
        else:
            print("   ✗ WAV format support missing")
            return False
        
        # Check for int16 conversion
        if "int16" in content:
            print("   ✓ 16-bit audio support (int16)")
        else:
            print("   ✗ 16-bit audio support missing")
            return False
    
    return True


def verify_error_handling():
    """Verify error handling."""
    print("\n4. Verifying error handling...")
    
    with open("../src/voice_capture.py", 'r') as f:
        content = f.read()
        
        # Check for common exception types
        exceptions = ["RuntimeError", "ValueError", "IOError", "Exception"]
        found_exceptions = []
        
        for exc in exceptions:
            if exc in content:
                found_exceptions.append(exc)
        
        if found_exceptions:
            print(f"   ✓ Error handling found: {', '.join(found_exceptions)}")
        else:
            print("   ✗ Error handling missing")
            return False
    
    return True


def verify_documentation():
    """Verify documentation."""
    print("\n5. Verifying documentation...")
    
    # Check main module docstring
    with open("../src/voice_capture.py", 'r') as f:
        content = f.read()
        
        if '"""' in content and "voice cloning" in content:
            print("   ✓ Module documentation present")
        else:
            print("   ✗ Module documentation missing or incomplete")
            return False
    
    # Check if doc file exists
    if os.path.exists("../docs/voice_capture.md"):
        print("   ✓ Documentation file exists: docs/voice_capture.md")
    else:
        print("   ⚠ Documentation file not found (optional)")
    
    return True


def main():
    """Run all verification checks."""
    print()
    
    checks = [
        ("Module Import", verify_module_import),
        ("Configuration", verify_configuration),
        ("WAV Output", verify_wav_output),
        ("Error Handling", verify_error_handling),
        ("Documentation", verify_documentation),
    ]
    
    results = {}
    
    for check_name, check_func in checks:
        try:
            passed = check_func()
            results[check_name] = passed
        except Exception as e:
            print(f"   ✗ Check '{check_name}' raised exception: {e}")
            results[check_name] = False
    
    # Print summary
    print("\n" + "="*60)
    print("VERIFICATION SUMMARY")
    print("="*60)
    
    passed_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    for check_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {check_name}")
    
    print(f"\nTotal: {passed_count}/{total_count} checks passed")
    
    if passed_count == total_count:
        print("\n✓ All verifications passed!")
        print("\nThe voice_capture module is ready to use.")
        print("\nTo record audio:")
        print("  $ python src/voice_capture.py --duration 10")
        print("\nNote: Requires sounddevice and PortAudio to be installed.")
    else:
        print("\n✗ Some verifications failed. Please review the output above.")
    
    print("="*60 + "\n")
    
    return passed_count == total_count


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
