#!/usr/bin/env python3
"""
test_audio.py - Comprehensive audio routing tests for Windows

This script runs a series of tests to verify the VB-Cable setup is working correctly.
"""

import sys
import time
import numpy as np
from typing import List, Dict

# Import the audio router
try:
    sys.path.append('.')
    from windows.route_audio import AudioRouter
except ImportError:
    print("[ERROR] Cannot import AudioRouter. Are you in the voiceclone directory?")
    sys.exit(1)

# ANSI colors
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def enable_colors():
    """Enable ANSI colors on Windows"""
    import platform
    if platform.system() == 'Windows':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except:
            pass

def print_header(msg: str):
    """Print test header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{msg:^60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")

def print_test(name: str, passed: bool, message: str = ""):
    """Print test result"""
    status = f"{Colors.GREEN}[PASS]{Colors.RESET}" if passed else f"{Colors.RED}[FAIL]{Colors.RESET}"
    print(f"  {status} {name}")
    if message:
        print(f"       {message}")

class AudioTestSuite:
    """Test suite for audio routing"""

    def __init__(self):
        self.router = None
        self.results: List[Dict] = []

    def setup(self) -> bool:
        """Initialize the audio router"""
        print_header("Audio Routing Test Suite")
        print("[INFO] Initializing audio router...")

        self.router = AudioRouter(device_name="CABLE Input")

        if self.router.device_index is None:
            print("[ERROR] Could not initialize audio router")
            print("       VB-Cable may not be installed properly")
            print("       Run: python windows/setup.py")
            return False

        print(f"[OK] Audio router initialized")
        print(f"    Device: {self.router.device_name}")
        print(f"    Index: {self.router.device_index}")
        print(f"    Sample Rate: {self.router.sample_rate}Hz")
        return True

    def test_device_detection(self) -> bool:
        """Test 1: Verify VB-Cable device is detected"""
        print("\n[TEST 1] Device Detection")
        passed = self.router.device_index is not None
        message = f"Found device at index {self.router.device_index}" if passed else "Device not found"
        print_test("VB-Cable Input detected", passed, message)
        self.results.append({'name': 'Device Detection', 'passed': passed})
        return passed

    def test_tone_generation(self) -> bool:
        """Test 2: Generate and verify test tone"""
        print("\n[TEST 2] Test Tone Generation")

        try:
            tone = self.router.generate_test_tone(frequency=440.0, duration=1.0)
            passed = len(tone) == self.router.sample_rate
            message = f"Generated {len(tone)} samples at {self.router.sample_rate}Hz"
        except Exception as e:
            passed = False
            message = f"Error: {e}"

        print_test("Test tone generated", passed, message)
        self.results.append({'name': 'Tone Generation', 'passed': passed})
        return passed

    def test_playback_short(self) -> bool:
        """Test 3: Play short test tone"""
        print("\n[TEST 3] Short Playback (440Hz, 1s)")

        try:
            tone = self.router.generate_test_tone(frequency=440.0, duration=1.0)
            self.router.play_audio(tone, self.router.sample_rate, loop=False, verbose=False)
            passed = True
            message = "Played 1-second test tone"
        except Exception as e:
            passed = False
            message = f"Playback error: {e}"

        print_test("Short playback successful", passed, message)
        self.results.append({'name': 'Short Playback', 'passed': passed})
        return passed

    def test_playback_longer(self) -> bool:
        """Test 4: Play longer test tone"""
        print("\n[TEST 4] Longer Playback (880Hz, 2s)")

        try:
            tone = self.router.generate_test_tone(frequency=880.0, duration=2.0)
            self.router.play_audio(tone, self.router.sample_rate, loop=False, verbose=False)
            passed = True
            message = "Played 2-second test tone at 880Hz"
        except Exception as e:
            passed = False
            message = f"Playback error: {e}"

        print_test("Longer playback successful", passed, message)
        self.results.append({'name': 'Longer Playback', 'passed': passed})
        return passed

    def test_multi_frequency(self) -> bool:
        """Test 5: Play multiple frequencies in sequence"""
        print("\n[TEST 5] Multi-Frequency Sequence")

        frequencies = [220.0, 440.0, 880.0, 1760.0]  # A3, A4, A5, A6

        try:
            for i, freq in enumerate(frequencies):
                print(f"        Playing {freq}Hz ({i+1}/{len(frequencies)})...")
                tone = self.router.generate_test_tone(frequency=freq, duration=0.5)
                self.router.play_audio(tone, self.router.sample_rate, loop=False, verbose=False)
                time.sleep(0.1)  # Small pause between tones
            passed = True
            message = f"Played {len(frequencies)} different frequencies"
        except Exception as e:
            passed = False
            message = f"Error: {e}"

        print_test("Multi-frequency sequence", passed, message)
        self.results.append({'name': 'Multi-Frequency', 'passed': passed})
        return passed

    def test_stereo_handling(self) -> bool:
        """Test 6: Test stereo audio handling"""
        print("\n[TEST 6] Stereo Audio Handling")

        try:
            # Generate stereo test tone
            duration = 1.0
            sample_rate = self.router.sample_rate
            t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)

            # Left channel: 440Hz, Right channel: 554Hz (C#5)
            left = np.sin(2 * np.pi * 440 * t) * 0.3
            right = np.sin(2 * np.pi * 554 * t) * 0.3
            stereo_tone = np.column_stack((left, right))

            self.router.play_audio(stereo_tone, sample_rate, loop=False, verbose=False)
            passed = True
            message = "Played stereo audio (440Hz left, 554Hz right)"
        except Exception as e:
            passed = False
            message = f"Error: {e}"

        print_test("Stereo handling", passed, message)
        self.results.append({'name': 'Stereo Handling', 'passed': passed})
        return passed

    def test_file_playback(self) -> bool:
        """Test 7: Test file playback (if test file exists)"""
        print("\n[TEST 7] File Playback")

        import os
        test_files = ['test_voice_sample.wav', 'test_output.wav']

        found_file = None
        for file in test_files:
            if os.path.exists(file):
                found_file = file
                break

        if found_file is None:
            print_test("File playback", None, "No test audio files found (skipped)")
            self.results.append({'name': 'File Playback', 'passed': None})
            return True

        try:
            self.router.play_file(found_file, loop=False, verbose=False)
            passed = True
            message = f"Played {found_file}"
        except Exception as e:
            passed = False
            message = f"Error: {e}"

        print_test("File playback", passed, message)
        self.results.append({'name': 'File Playback', 'passed': passed})
        return passed

    def print_summary(self):
        """Print test summary"""
        print_header("Test Summary")

        total = len(self.results)
        passed = sum(1 for r in self.results if r['passed'] is True)
        failed = sum(1 for r in self.results if r['passed'] is False)
        skipped = sum(1 for r in self.results if r['passed'] is None)

        print(f"\nTotal Tests: {total}")
        print(f"{Colors.GREEN}Passed:{Colors.RESET} {passed}")
        print(f"{Colors.RED}Failed:{Colors.RESET} {failed}")
        print(f"{Colors.YELLOW}Skipped:{Colors.RESET} {skipped}")

        print("\nDetailed Results:")
        for result in self.results:
            status = f"{Colors.GREEN}[PASS]{Colors.RESET}" if result['passed'] is True else \
                     f"{Colors.RED}[FAIL]{Colors.RESET}" if result['passed'] is False else \
                     f"{Colors.YELLOW}[SKIP]{Colors.RESET}"
            print(f"  {status} {result['name']}")

        print("\n" + "=" * 60)

        if failed == 0:
            print(f"{Colors.GREEN}[SUCCESS]{Colors.RESET} All tests passed!")
            print("\nYour audio routing setup is working correctly.")
            print("Next steps:")
            print("  1. Configure Discord: Settings -> Voice & Video")
            print("  2. Set Input Device to 'CABLE Output (VB-Audio Virtual Cable)'")
            print("  3. Test with: python windows/route_audio.py --test")
        else:
            print(f"{Colors.RED}[WARNING]{Colors.RESET} Some tests failed")
            print("\nTroubleshooting:")
            print("  1. Run: python windows/setup.py")
            print("  2. Check VB-Cable installation in Device Manager")
            print("  3. Review: windows/VB_CABLE_SETUP.md")

    def run_all(self):
        """Run all tests"""
        if not self.setup():
            return 1

        self.test_device_detection()
        self.test_tone_generation()
        self.test_playback_short()
        self.test_playback_longer()
        self.test_multi_frequency()
        self.test_stereo_handling()
        self.test_file_playback()

        self.print_summary()

        failed = sum(1 for r in self.results if r['passed'] is False)
        return 1 if failed > 0 else 0


def main():
    """Main entry point"""
    enable_colors()

    print("VoiceClone Windows Audio Test Suite")
    print("=" * 60)
    print()
    print("This test suite will play various audio tones through VB-Cable.")
    print("Make sure your speakers are connected and Discord is configured")
    print("if you want to verify microphone input detection.")
    print()
    input("Press Enter to start tests...")
    print()

    suite = AudioTestSuite()
    return suite.run_all()


if __name__ == '__main__':
    sys.exit(main())
