#!/usr/bin/env python3
"""
test_discord_integration.py - Test Discord audio routing and switching

This script tests:
1. Audio switcher mode switching
2. Sample rate consistency (48kHz for Discord)
3. Configuration loading
4. Virtual microphone availability
"""

import sys
import os
import time
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from src.audio_switcher import AudioSwitcher, AudioInputMode
    from src.audio_utils import VirtualMicConfig
    AUDIO_SWITCHER_AVAILABLE = True
except ImportError:
    from audio_switcher import AudioSwitcher, AudioInputMode
    from audio_utils import VirtualMicConfig
    AUDIO_SWITCHER_AVAILABLE = True


class DiscordIntegrationTest:
    """Test suite for Discord integration."""

    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []

    def run_test(self, name: str, test_func):
        """Run a single test."""
        print(f"\n{'='*60}")
        print(f"TEST: {name}")
        print('='*60)

        try:
            result = test_func()
            if result:
                self.passed += 1
                print(f"✓ PASSED: {name}")
                self.tests.append((name, "PASSED"))
            else:
                self.failed += 1
                print(f"✗ FAILED: {name}")
                self.tests.append((name, "FAILED"))
        except Exception as e:
            self.failed += 1
            print(f"✗ FAILED: {name}")
            print(f"  Error: {e}")
            self.tests.append((name, "FAILED"))

    def test_audio_switcher_init(self) -> bool:
        """Test audio switcher initialization."""
        try:
            switcher = AudioSwitcher(
                mode=AudioInputMode.OFF,
                sample_rate=48000,
                channels=1
            )
            status = switcher.get_status()

            print(f"  Sample Rate: {status['sample_rate']} Hz")
            print(f"  Channels: {status['channels']}")
            print(f"  Mode: {status['mode']}")

            # Verify Discord-compatible settings
            if status['sample_rate'] != 48000:
                print(f"  ✗ Sample rate should be 48000 Hz (Discord requirement)")
                return False

            if status['channels'] != 1:
                print(f"  ✗ Channels should be 1 (mono)")
                return False

            switcher.cleanup()
            return True

        except Exception as e:
            print(f"  ✗ Initialization failed: {e}")
            return False

    def test_mode_switching(self) -> bool:
        """Test audio mode switching."""
        try:
            switcher = AudioSwitcher(
                mode=AudioInputMode.OFF,
                sample_rate=48000,
                channels=1
            )

            modes_to_test = [
                AudioInputMode.NORMAL,
                AudioInputMode.CLONE,
                AudioInputMode.MIXED,
                AudioInputMode.OFF
            ]

            for mode in modes_to_test:
                print(f"  Switching to {mode.value} mode...")
                success = switcher.set_mode(mode)

                if not success:
                    print(f"    ✗ Failed to switch to {mode.value}")
                    switcher.cleanup()
                    return False

                # Verify mode changed
                current_mode = switcher.get_mode()
                if current_mode != mode:
                    print(f"    ✗ Mode mismatch: expected {mode.value}, got {current_mode.value}")
                    switcher.cleanup()
                    return False

                print(f"    ✓ Successfully switched to {mode.value}")
                time.sleep(0.5)  # Small delay between switches

            switcher.cleanup()
            return True

        except Exception as e:
            print(f"  ✗ Mode switching failed: {e}")
            return False

    def test_virtual_mic_config(self) -> bool:
        """Test virtual microphone configuration."""
        try:
            config = VirtualMicConfig()

            print(f"  Sink Name: {config.sink_name}")
            print(f"  Sample Rate: {config.sample_rate} Hz")
            print(f"  Format: {config.format}")
            print(f"  Channels: {config.channels}")
            print(f"  Status: {config.status}")

            # Verify Discord-compatible settings
            if config.sample_rate != 48000:
                print(f"  ✗ Sample rate should be 48000 Hz (Discord requirement)")
                return False

            # Check if configured
            is_configured = config.is_configured()
            if is_configured:
                print(f"  ✓ Virtual microphone is configured")
            else:
                print(f"  ⚠ Virtual microphone not configured (may not work without setup)")

            return True

        except Exception as e:
            print(f"  ✗ Config test failed: {e}")
            return False

    def test_sample_rate_consistency(self) -> bool:
        """Test sample rate consistency across components."""
        try:
            # Create audio switcher
            switcher = AudioSwitcher(sample_rate=48000, channels=1)
            switcher_status = switcher.get_status()

            # Create virtual mic config
            config = VirtualMicConfig()

            print(f"  Audio Switcher Sample Rate: {switcher_status['sample_rate']} Hz")
            print(f"  Virtual Mic Sample Rate: {config.sample_rate} Hz")

            # Verify all are 48kHz (Discord requirement)
            if switcher_status['sample_rate'] != 48000:
                print(f"  ✗ Audio switcher sample rate mismatch")
                switcher.cleanup()
                return False

            if config.sample_rate != 48000:
                print(f"  ✗ Virtual mic sample rate mismatch")
                switcher.cleanup()
                return False

            print(f"  ✓ All sample rates are consistent at 48kHz")
            switcher.cleanup()
            return True

        except Exception as e:
            print(f"  ✗ Sample rate test failed: {e}")
            return False

    def test_audio_format_compatibility(self) -> bool:
        """Test audio format compatibility with Discord."""
        try:
            # Discord requirements
            discord_sample_rate = 48000
            discord_format = "s16le"  # 16-bit PCM

            # Check audio switcher
            switcher = AudioSwitcher(sample_rate=discord_sample_rate, channels=1)
            status = switcher.get_status()

            # Check virtual mic config
            config = VirtualMicConfig()

            print(f"  Discord Requirements:")
            print(f"    Sample Rate: {discord_sample_rate} Hz")
            print(f"    Format: {discord_format}")
            print(f"    Channels: Mono (1) or Stereo (2)")

            print(f"\n  Audio Switcher:")
            print(f"    Sample Rate: {status['sample_rate']} Hz")
            print(f"    Channels: {status['channels']}")

            print(f"\n  Virtual Mic Config:")
            print(f"    Sample Rate: {config.sample_rate} Hz")
            print(f"    Format: {config.format}")
            print(f"    Channels: {config.channels}")

            # Verify compatibility
            if status['sample_rate'] != discord_sample_rate:
                print(f"  ✗ Audio switcher sample rate incompatible")
                switcher.cleanup()
                return False

            if config.sample_rate != discord_sample_rate:
                print(f"  ✗ Virtual mic sample rate incompatible")
                switcher.cleanup()
                return False

            if config.format != discord_format:
                print(f"  ⚠ Virtual mic format may not be optimal: {config.format}")

            if status['channels'] not in [1, 2]:
                print(f"  ✗ Audio switcher channels incompatible")
                switcher.cleanup()
                return False

            print(f"  ✓ Audio formats are Discord-compatible")
            switcher.cleanup()
            return True

        except Exception as e:
            print(f"  ✗ Format compatibility test failed: {e}")
            return False

    def test_status_reporting(self) -> bool:
        """Test status reporting functionality."""
        try:
            switcher = AudioSwitcher(
                mode=AudioInputMode.OFF,
                sample_rate=48000,
                channels=1
            )

            status = switcher.get_status()

            print(f"  Status Keys: {list(status.keys())}")

            # Verify required keys
            required_keys = ['mode', 'sample_rate', 'channels', 'is_running']
            for key in required_keys:
                if key not in status:
                    print(f"  ✗ Missing status key: {key}")
                    switcher.cleanup()
                    return False

            # Verify values
            if status['mode'] != 'off':
                print(f"  ✗ Mode mismatch")
                switcher.cleanup()
                return False

            if status['sample_rate'] != 48000:
                print(f"  ✗ Sample rate mismatch")
                switcher.cleanup()
                return False

            print(f"  ✓ Status reporting works correctly")
            switcher.cleanup()
            return True

        except Exception as e:
            print(f"  ✗ Status reporting test failed: {e}")
            return False

    def run_all_tests(self):
        """Run all tests."""
        print("\n" + "="*60)
        print("DISCORD INTEGRATION TEST SUITE")
        print("="*60)
        print("\nTesting Discord audio routing and switching...")

        # Run all tests
        self.run_test("Audio Switcher Initialization", self.test_audio_switcher_init)
        self.run_test("Virtual Microphone Configuration", self.test_virtual_mic_config)
        self.run_test("Mode Switching", self.test_mode_switching)
        self.run_test("Sample Rate Consistency", self.test_sample_rate_consistency)
        self.run_test("Audio Format Compatibility", self.test_audio_format_compatibility)
        self.run_test("Status Reporting", self.test_status_reporting)

        # Print summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {self.passed + self.failed}")
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Success Rate: {100 * self.passed / (self.passed + self.failed):.1f}%")

        print("\n" + "="*60)
        print("DETAILED RESULTS")
        print("="*60)
        for name, result in self.tests:
            symbol = "✓" if result == "PASSED" else "✗"
            print(f"{symbol} {name}: {result}")

        print("\n" + "="*60)
        print("NEXT STEPS")
        print("="*60)
        print("\n1. Create virtual microphone:")
        print("   python src/virtual_mic.py create")
        print("\n2. Test with GUI:")
        print("   python src/gui_control.py")
        print("\n3. Test with CLI:")
        print("   python src/main_pipeline.py --mode batch")
        print("   (Use :mic <mode> commands to switch)")
        print("\n4. Configure Discord:")
        print("   - Settings → Voice & Video")
        print("   - Select virtual microphone as Input Device")
        print("   - Test audio in Discord voice channel")

        print("\n" + "="*60)
        return self.failed == 0


def main():
    """Main entry point."""
    tester = DiscordIntegrationTest()
    success = tester.run_all_tests()

    if success:
        print("\n✓ All tests passed! Discord integration is ready.")
        return 0
    else:
        print("\n⚠ Some tests failed. Please check the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
