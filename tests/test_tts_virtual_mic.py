#!/usr/bin/env python3
"""
test_tts_virtual_mic.py - End-to-end test for TTS to virtual microphone

This script tests the complete audio path:
1. TTS text generation (synthesized audio)
2. Virtual microphone routing
3. Playback verification
"""

import os
import sys
import numpy as np
import tempfile
from pathlib import Path
from typing import Optional, Tuple

# Add project root to path
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.insert(0, str(project_root))

try:
    from src.virtual_mic import VirtualMicrophone, AudioRoutingError
    from src.audio_utils import resample_audio
except ImportError:
    from virtual_mic import VirtualMicrophone, AudioRoutingError
    from audio_utils import resample_audio


class TTSTestGenerator:
    """Generates test TTS audio for testing"""
    
    @staticmethod
    def generate_test_tone(
        frequency: float = 440.0,
        duration: float = 2.0,
        sample_rate: int = 48000
    ) -> np.ndarray:
        """
        Generate a test tone (sine wave).
        
        Args:
            frequency: Frequency in Hz
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            
        Returns:
            NumPy array of audio samples
        """
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        tone = np.sin(2 * np.pi * frequency * t) * 0.3  # 30% volume
        return tone.astype(np.float32)
    
    @staticmethod
    def generate_speech_like_audio(
        duration: float = 3.0,
        sample_rate: int = 48000
    ) -> np.ndarray:
        """
        Generate speech-like audio (white noise with formants).
        
        Args:
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            
        Returns:
            NumPy array of speech-like audio
        """
        n_samples = int(sample_rate * duration)
        
        # Generate white noise
        noise = np.random.normal(0, 0.1, n_samples)
        
        # Add some formants (simulating speech)
        t = np.linspace(0, duration, n_samples)
        formant1 = 0.2 * np.sin(2 * np.pi * 200 * t)
        formant2 = 0.15 * np.sin(2 * np.pi * 800 * t)
        formant3 = 0.1 * np.sin(2 * np.pi * 2500 * t)
        
        # Mix them
        audio = noise + formant1 + formant2 + formant3
        
        # Apply envelope to simulate speech dynamics
        envelope = np.ones_like(audio)
        envelope[:100] = np.linspace(0, 1, 100)  # Attack
        envelope[-100:] = np.linspace(1, 0, 100)  # Release
        
        # Add some pauses
        pause_start = n_samples // 3
        pause_end = pause_start + int(sample_rate * 0.2)
        envelope[pause_start:pause_end] *= 0.1  # Pause
        
        audio = audio * envelope
        
        return audio.astype(np.float32)
    
    @staticmethod
    def generate_multi_tone_chord(
        duration: float = 2.0,
        sample_rate: int = 48000
    ) -> np.ndarray:
        """
        Generate a musical chord (C major).
        
        Args:
            duration: Duration in seconds
            sample_rate: Sample rate in Hz
            
        Returns:
            NumPy array of audio samples
        """
        # C major chord: C4, E4, G4
        frequencies = [261.63, 329.63, 392.00]
        
        t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
        chord = np.zeros_like(t)
        
        for freq in frequencies:
            tone = np.sin(2 * np.pi * freq * t) * 0.2
            chord += tone
        
        # Add envelope
        envelope = np.ones_like(t)
        envelope[:200] = np.linspace(0, 1, 200)
        envelope[-200:] = np.linspace(1, 0, 200)
        
        chord = chord * envelope
        
        return chord.astype(np.float32)


class TTSTestRunner:
    """Test runner for TTS to virtual microphone integration"""
    
    def __init__(self, vm: Optional[VirtualMicrophone] = None):
        """
        Initialize test runner.
        
        Args:
            vm: VirtualMicrophone instance (creates new if None)
        """
        self.vm = vm or VirtualMicrophone()
        self.test_generator = TTSTestGenerator()
        self.results = []
    
    def run_all_tests(self, verbose: bool = True) -> bool:
        """
        Run all integration tests.
        
        Args:
            verbose: Print detailed output
            
        Returns:
            True if all tests pass, False otherwise
        """
        print("\n" + "="*60)
        print("TTS to Virtual Microphone Integration Tests")
        print("="*60)
        
        # Test suite
        tests = [
            ("Device Creation", self.test_device_creation),
            ("Test Tone Generation", self.test_tone_generation),
            ("Speech-like Audio", self.test_speech_like_audio),
            ("Multi-tone Chord", self.test_multi_tone),
            ("Sample Rate Conversion", self.test_sample_rate_conversion),
            ("File-based Routing", self.test_file_routing),
            ("Cleanup", self.test_cleanup),
        ]
        
        all_passed = True
        
        for test_name, test_func in tests:
            if verbose:
                print(f"\n{'='*60}")
                print(f"Test: {test_name}")
                print(f"{'='*60}")
            
            try:
                result = test_func(verbose=verbose)
                self.results.append({
                    'name': test_name,
                    'passed': result,
                    'error': None
                })
                
                if result:
                    print(f"✓ {test_name}: PASSED")
                else:
                    print(f"✗ {test_name}: FAILED")
                    all_passed = False
            
            except Exception as e:
                self.results.append({
                    'name': test_name,
                    'passed': False,
                    'error': str(e)
                })
                print(f"✗ {test_name}: ERROR - {e}")
                all_passed = False
        
        # Print summary
        self.print_test_summary()
        
        return all_passed
    
    def test_device_creation(self, verbose: bool = True) -> bool:
        """Test virtual microphone device creation"""
        if verbose:
            print("\n[Step 1] Creating virtual microphone...")
        
        try:
            success = self.vm.create()
            
            if verbose:
                if success:
                    print("✓ Device created successfully")
                    status = self.vm.status()
                    print(f"  Platform: {status['platform']}")
                    print(f"  Strategy: {status['strategy']}")
                else:
                    print("✗ Device creation failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Device creation error: {e}")
            return False
    
    def test_tone_generation(self, verbose: bool = True) -> bool:
        """Test routing a simple test tone"""
        if verbose:
            print("\n[Step 2] Generating test tone (440Hz)...")
        
        try:
            # Generate test tone
            sample_rate = self.vm.load_config().sample_rate
            tone = self.test_generator.generate_test_tone(
                frequency=440.0,
                duration=2.0,
                sample_rate=sample_rate
            )
            
            if verbose:
                print(f"✓ Generated {len(tone)} samples at {sample_rate}Hz")
            
            # Route to virtual microphone
            if verbose:
                print("\n[Step 3] Routing test tone to virtual microphone...")
            
            success = self.vm.send_audio(tone, sample_rate, verbose=verbose)
            
            if verbose:
                if success:
                    print("✓ Test tone routed successfully")
                else:
                    print("✗ Test tone routing failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Test tone error: {e}")
            return False
    
    def test_speech_like_audio(self, verbose: bool = True) -> bool:
        """Test routing speech-like audio"""
        if verbose:
            print("\n[Step 4] Generating speech-like audio...")
        
        try:
            # Generate speech-like audio
            sample_rate = self.vm.load_config().sample_rate
            speech = self.test_generator.generate_speech_like_audio(
                duration=3.0,
                sample_rate=sample_rate
            )
            
            if verbose:
                print(f"✓ Generated speech-like audio ({len(speech)} samples)")
            
            # Route to virtual microphone
            if verbose:
                print("\n[Step 5] Routing speech-like audio to virtual microphone...")
            
            success = self.vm.send_audio(speech, sample_rate, verbose=verbose)
            
            if verbose:
                if success:
                    print("✓ Speech-like audio routed successfully")
                else:
                    print("✗ Speech-like audio routing failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Speech-like audio error: {e}")
            return False
    
    def test_multi_tone(self, verbose: bool = True) -> bool:
        """Test routing a multi-tone chord"""
        if verbose:
            print("\n[Step 6] Generating multi-tone chord (C major)...")
        
        try:
            # Generate chord
            sample_rate = self.vm.load_config().sample_rate
            chord = self.test_generator.generate_multi_tone_chord(
                duration=2.0,
                sample_rate=sample_rate
            )
            
            if verbose:
                print(f"✓ Generated chord ({len(chord)} samples)")
            
            # Route to virtual microphone
            if verbose:
                print("\n[Step 7] Routing chord to virtual microphone...")
            
            success = self.vm.send_audio(chord, sample_rate, verbose=verbose)
            
            if verbose:
                if success:
                    print("✓ Chord routed successfully")
                else:
                    print("✗ Chord routing failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Chord error: {e}")
            return False
    
    def test_sample_rate_conversion(self, verbose: bool = True) -> bool:
        """Test automatic sample rate conversion"""
        if verbose:
            print("\n[Step 8] Testing sample rate conversion...")
        
        try:
            # Generate audio at different sample rate
            original_rate = 22050  # Common TTS output rate
            target_rate = self.vm.load_config().sample_rate
            
            tone = self.test_generator.generate_test_tone(
                frequency=440.0,
                duration=2.0,
                sample_rate=original_rate
            )
            
            if verbose:
                print(f"✓ Generated audio at {original_rate}Hz")
                print(f"  Target rate: {target_rate}Hz")
                print(f"  Conversion needed: {original_rate != target_rate}")
            
            # Route (should automatically resample)
            if verbose:
                print("\n[Step 9] Routing with automatic resampling...")
            
            success = self.vm.send_audio(tone, original_rate, verbose=verbose)
            
            if verbose:
                if success:
                    print("✓ Sample rate conversion successful")
                else:
                    print("✗ Sample rate conversion failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Sample rate conversion error: {e}")
            return False
    
    def test_file_routing(self, verbose: bool = True) -> bool:
        """Test routing an audio file"""
        if verbose:
            print("\n[Step 10] Testing file-based routing...")
        
        try:
            # Create temporary audio file
            sample_rate = self.vm.load_config().sample_rate
            audio = self.test_generator.generate_test_tone(
                frequency=880.0,
                duration=2.0,
                sample_rate=sample_rate
            )
            
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                temp_file = f.name
                
                # Need soundfile
                try:
                    import soundfile as sf
                    sf.write(temp_file, audio, sample_rate)
                except ImportError:
                    if verbose:
                        print("✗ soundfile not available for file test")
                    return False
            
            if verbose:
                print(f"✓ Created temporary file: {temp_file}")
            
            # Route file
            if verbose:
                print("\n[Step 11] Routing audio file to virtual microphone...")
            
            success = self.vm.send_audio(temp_file, sample_rate, verbose=verbose)
            
            # Cleanup
            os.unlink(temp_file)
            
            if verbose:
                if success:
                    print("✓ File routing successful")
                else:
                    print("✗ File routing failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ File routing error: {e}")
            return False
    
    def test_cleanup(self, verbose: bool = True) -> bool:
        """Test device cleanup"""
        if verbose:
            print("\n[Step 12] Testing device cleanup...")
        
        try:
            success = self.vm.teardown()
            
            if verbose:
                if success:
                    print("✓ Device cleanup successful")
                    
                    # Verify cleanup
                    status = self.vm.status()
                    if not status['device_created']:
                        print("✓ Cleanup verification passed")
                    else:
                        print("⚠ Device still marked as created")
                else:
                    print("✗ Device cleanup failed")
            
            return success
        
        except Exception as e:
            if verbose:
                print(f"✗ Cleanup error: {e}")
            return False
    
    def print_test_summary(self):
        """Print test summary"""
        print("\n" + "="*60)
        print("Test Summary")
        print("="*60)
        
        passed = sum(1 for r in self.results if r['passed'])
        total = len(self.results)
        
        print(f"\nTotal Tests: {total}")
        print(f"Passed: {passed}")
        print(f"Failed: {total - passed}")
        
        if passed == total:
            print("\n✓ All tests PASSED!")
        else:
            print("\n✗ Some tests FAILED:")
            for result in self.results:
                if not result['passed']:
                    print(f"  ✗ {result['name']}")
                    if result['error']:
                        print(f"     Error: {result['error']}")


def main():
    """Command-line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Test TTS to virtual microphone integration"
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help="Enable verbose output"
    )
    parser.add_argument(
        '--test',
        choices=['all', 'tone', 'speech', 'chord', 'file', 'cleanup'],
        default='all',
        help="Specific test to run"
    )
    
    args = parser.parse_args()
    
    # Create test runner
    runner = TTSTestRunner()
    
    # Run tests
    if args.test == 'all':
        success = runner.run_all_tests(verbose=args.verbose)
    elif args.test == 'tone':
        success = runner.test_device_creation(args.verbose) and runner.test_tone_generation(args.verbose)
    elif args.test == 'speech':
        success = runner.test_device_creation(args.verbose) and runner.test_speech_like_audio(args.verbose)
    elif args.test == 'chord':
        success = runner.test_device_creation(args.verbose) and runner.test_multi_tone(args.verbose)
    elif args.test == 'file':
        success = runner.test_device_creation(args.verbose) and runner.test_file_routing(args.verbose)
    elif args.test == 'cleanup':
        success = runner.test_cleanup(args.verbose)
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
