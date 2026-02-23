#!/usr/bin/env python3
"""
Voice Cloning Example - Qwen TTS Integration

This example demonstrates how to use the VoiceCloner to:
1. Load reference audio samples
2. Create voice profiles
3. Synthesize speech with cloned voice
4. Stream audio output
"""

import os
import sys
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

try:
    from tts_voice_clone_enhanced import VoiceCloner
    from tts_config import TTSConfig, SynthesisResult
    from tts_audio import AudioStream
except ImportError as e:
    print(f"Error importing TTS modules: {e}")
    print("\nMake sure you have the required packages:")
    print("  pip install numpy")
    print("  pip install qwen-tts  # for local mode")
    print("  pip install dashscope  # for cloud mode")
    sys.exit(1)


def example_basic_synthesis():
    """
    Basic voice cloning example with mock mode (no dependencies required).
    """
    print("\n" + "="*60)
    print("Example 1: Basic Synthesis (Mock Mode)")
    print("="*60)

    # Initialize cloner in mock mode (works without actual TTS)
    cloner = VoiceCloner(mode="mock")

    # Load model (mock mode doesn't need actual model)
    cloner.load_model()

    # Create voice profile from reference audio
    print("\nCreating voice profile...")
    profile_id = cloner.create_voice_profile(
        reference_audio="reference.wav",  # File path
        reference_text="This is my reference voice sample."
    )
    print(f"✓ Voice profile created: {profile_id}")

    # Synthesize speech
    print("\nSynthesizing speech...")
    result = cloner.synthesize(
        text="Hello, this is a test of voice cloning.",
        language="English"
    )

    print(f"\nResult:")
    print(f"  Status: {'SUCCESS' if result.success else 'FAILED'}")
    print(f"  Duration: {result.duration():.2f}s")
    print(f"  Sample rate: {result.sample_rate} Hz")
    print(f"  Number of samples: {len(result)}")
    print(f"  Generation time: {result.generation_time:.2f}s" if result.generation_time else "  Generation time: N/A")

    # Save audio
    output_file = "output_mock.wav"
    result.save(output_file)
    print(f"\n✓ Audio saved to: {output_file}")

    return result


def example_enhanced_synthesis():
    """
    Enhanced voice cloning example with custom configuration.
    """
    print("\n" + "="*60)
    print("Example 2: Enhanced Synthesis with Custom Config")
    print("="*60)

    # Create custom configuration
    config = TTSConfig(
        mode=TTSMode.AUTO,
        model_name="Qwen/Qwen3-TTS-12Hz-0.6B-Base",
        device="cpu",  # Use "cuda:0" for GPU
        temperature=0.9,
        sample_rate=22050,
        enable_streaming=False,
        max_tokens=2048
    )

    # Initialize cloner with custom config
    cloner = VoiceCloner(mode="auto", config=config)

    # Load model (auto-detects best available backend)
    try:
        cloner.load_model()
    except Exception as e:
        print(f"Note: Could not load model ({e})")
        print("This is expected if qwen-tts is not installed.")
        print("Falling back to mock mode...")
        cloner.mode = "mock"
        cloner._load_mock_model()

    # Create voice profile
    print("\nCreating voice profile...")
    try:
        profile_id = cloner.create_voice_profile(
            reference_audio="reference.wav",
            reference_text="This is my reference voice sample."
        )
        print(f"✓ Voice profile created: {profile_id}")
    except Exception as e:
        print(f"Note: Using mock profile ({e})")
        cloner.voice_prompt = "mock_voice_prompt"

    # Synthesize with custom parameters
    print("\nSynthesizing with custom parameters...")
    result = cloner.synthesize(
        text="Hello! This is a test of enhanced voice cloning with custom configuration.",
        language="English",
        temperature=0.8,  # Override config
        max_tokens=1500    # Override config
    )

    print(f"\nResult:")
    print(f"  Status: {'SUCCESS' if result.success else 'FAILED'}")
    print(f"  Duration: {result.duration():.2f}s")
    print(f"  Sample rate: {result.sample_rate} Hz")

    # Save audio
    output_file = "output_enhanced.wav"
    result.save(output_file)
    print(f"\n✓ Audio saved to: {output_file}")

    return result


def example_streaming_synthesis():
    """
    Streaming synthesis example for real-time audio playback.
    """
    print("\n" + "="*60)
    print("Example 3: Streaming Synthesis")
    print("="*60)

    # Create streaming configuration
    config = TTSConfig.streaming(
        chunk_size=1024,  # 1024 samples per chunk (~46ms at 22050Hz)
        enable_streaming=True
    )

    # Initialize cloner with streaming config
    cloner = VoiceCloner(mode="mock", config=config)
    cloner.load_model()

    # Create voice profile
    print("\nCreating voice profile...")
    cloner.create_voice_profile(
        reference_audio="reference.wav",
        reference_text="This is my reference voice sample."
    )

    # Synthesize with streaming
    print("\nSynthesizing with streaming...")
    audio_stream = cloner.synthesize_stream(
        text="This is a streaming synthesis example. Audio chunks will be generated incrementally.",
        language="English"
    )

    print(f"\nStreaming audio (chunk_size={config.chunk_size} samples):")

    # Process audio chunks
    chunk_count = 0
    total_samples = 0

    for chunk in audio_stream:
        chunk_count += 1
        total_samples += len(chunk)
        print(f"  Chunk {chunk_count}: {len(chunk)} samples")

        # In a real application, you would send chunks to virtual mic:
        # virtual_mic.send_audio(chunk, sample_rate=22050)

    print(f"\n✓ Streaming complete!")
    print(f"  Total chunks: {chunk_count}")
    print(f"  Total samples: {total_samples}")
    print(f"  Duration: {total_samples / 22050:.2f}s")

    return audio_stream


def example_multiple_synthesis():
    """
    Multiple synthesis example using the same voice profile.
    """
    print("\n" + "="*60)
    print("Example 4: Multiple Synthesis with Reusable Profile")
    print("="*60)

    # Initialize cloner
    cloner = VoiceCloner(mode="mock")
    cloner.load_model()

    # Create voice profile once
    print("\nCreating voice profile...")
    cloner.create_voice_profile(
        reference_audio="reference.wav",
        reference_text="This is my reference voice sample."
    )
    print("✓ Voice profile created")

    # Synthesize multiple texts with the same profile
    texts = [
        "Hello, this is the first sentence.",
        "And this is the second sentence.",
        "Finally, this is the third sentence."
    ]

    print("\nSynthesizing multiple texts...")

    for i, text in enumerate(texts, 1):
        print(f"\n  Text {i}: {text}")
        result = cloner.synthesize(text=text, language="English")

        # Save each output
        output_file = f"output_multi_{i}.wav"
        result.save(output_file)
        print(f"  → Saved to: {output_file}")
        print(f"  → Duration: {result.duration():.2f}s")

        # Small delay to simulate real-time processing
        time.sleep(0.1)

    print("\n✓ All syntheses complete!")


def example_error_handling():
    """
    Error handling example demonstrating robust synthesis.
    """
    print("\n" + "="*60)
    print("Example 5: Error Handling")
    print("="*60)

    # Create robust configuration with aggressive retries
    from tts_config import TTSConfig
    from tts_retry import AGGRESSIVE_RETRY_CONFIG

    config = TTSConfig.robust(
        retry_config=AGGRESSIVE_RETRY_CONFIG,
        request_timeout=60.0
    )

    cloner = VoiceCloner(mode="mock", config=config)
    cloner.load_model()

    # Test error handling
    print("\nTesting error scenarios...")

    # Test 1: Empty text
    print("\n  Test 1: Empty text input")
    try:
        result = cloner.synthesize(text="")
        print(f"    ✗ Should have raised error")
    except ValueError as e:
        print(f"    ✓ Caught expected error: {e}")

    # Test 2: Invalid mode
    print("\n  Test 2: Invalid mode")
    try:
        invalid_cloner = VoiceCloner(mode="invalid")
        print(f"    ✓ Cloner initialized in mode: {invalid_cloner.mode}")
    except Exception as e:
        print(f"    ✓ Caught error: {e}")

    # Test 3: Successful synthesis with error tracking
    print("\n  Test 3: Successful synthesis")
    try:
        result = cloner.synthesize(text="This should work fine.")
        if result.success:
            print(f"    ✓ Success: {result}")
        else:
            print(f"    ✗ Failed: {result.error}")
    except Exception as e:
        print(f"    ✗ Unexpected error: {e}")

    print("\n✓ Error handling tests complete!")


def example_result_utilities():
    """
    Example showing SynthesisResult utility methods.
    """
    print("\n" + "="*60)
    print("Example 6: SynthesisResult Utilities")
    print("="*60)

    cloner = VoiceCloner(mode="mock")
    cloner.load_model()
    cloner.create_voice_profile(
        reference_audio="reference.wav",
        reference_text="This is my reference voice sample."
    )

    # Synthesize
    result = cloner.synthesize(
        text="Testing SynthesisResult utility methods.",
        language="English"
    )

    # Demonstrate utility methods
    print("\nSynthesisResult utility methods:")
    print(f"  __len__():        {len(result)} samples")
    print(f"  get_audio():       Available")
    print(f"  duration():        {result.duration():.2f} seconds")
    print(f"  get_num_samples(): {result.get_num_samples()}")
    print(f"  get_sample_rate(): {result.get_sample_rate()} Hz")
    print(f"  to_dict():        {result.to_dict()}")
    print(f"  __str__():        {result}")

    # Test to_stream()
    print("\n  to_stream():")
    try:
        stream = result.to_stream(chunk_size=512)
        print(f"    ✓ AudioStream created")
        print(f"      chunk_size: 512 samples")
    except Exception as e:
        print(f"    ✗ Error: {e}")

    # Test to_bytesio()
    print("\n  to_bytesio():")
    try:
        bio = result.to_bytesio(format='WAV')
        print(f"    ✓ BytesIO created")
        print(f"      size: {bio.getbuffer().nbytes} bytes")
        bio.close()
    except Exception as e:
        print(f"    ✗ Error: {e}")

    print("\n✓ Utility methods demo complete!")


def main():
    """Run all examples."""
    print("\n" + "="*60)
    print("Voice Cloning Example - Qwen TTS Integration")
    print("="*60)
    print("\nThis example demonstrates the VoiceCloner functionality.")
    print("Running in mock mode (no actual TTS required).\n")

    try:
        # Run examples
        example_basic_synthesis()
        example_enhanced_synthesis()
        example_streaming_synthesis()
        example_multiple_synthesis()
        example_error_handling()
        example_result_utilities()

        print("\n" + "="*60)
        print("All examples completed successfully!")
        print("="*60)
        print("\nTo use with actual TTS:")
        print("  1. Install qwen-tts: pip install qwen-tts")
        print("  2. Provide reference audio file")
        print("  3. Use mode='local' or mode='auto'")
        print("\nTo use cloud API:")
        print("  1. Install dashscope: pip install dashscope")
        print("  2. Set DASHSCOPE_API_KEY environment variable")
        print("  3. Use mode='cloud' or mode='auto'")
        print()

    except KeyboardInterrupt:
        print("\n\nExamples interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    # Fix import issue
    from tts_config import TTSMode
    main()
