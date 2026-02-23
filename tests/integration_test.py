#!/usr/bin/env python3
"""
Integration test for VoiceCloner - Complete Pipeline Verification

This test verifies the full pipeline:
1. Reference audio loading
2. Voice profile creation
3. TTS synthesis
4. Audio output formatting (WAV, BytesIO, Stream)
5. Error handling
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from src.tts_voice_clone_enhanced import VoiceCloner
from src.tts_config import TTSConfig
from src.tts_audio import AudioStream
import numpy as np


def test_full_pipeline():
    """Test the complete voice cloning pipeline."""
    print("\n" + "="*70)
    print("Integration Test: Full Voice Cloning Pipeline")
    print("="*70)

    # Step 1: Initialize VoiceCloner
    print("\n[1] Initializing VoiceCloner in mock mode...")
    cloner = VoiceCloner(mode="mock")
    assert cloner.mode == "mock"
    print("    ✓ VoiceCloner initialized")

    # Step 2: Load model
    print("\n[2] Loading model...")
    cloner.load_model()
    print("    ✓ Model loaded successfully")

    # Step 3: Create voice profile from reference audio
    print("\n[3] Creating voice profile from reference audio...")
    profile_id = cloner.create_voice_profile(
        reference_audio="reference.wav",
        reference_text="This is my reference voice sample for cloning."
    )
    assert profile_id is not None
    print(f"    ✓ Voice profile created: {profile_id}")

    # Step 4: Synthesize speech
    print("\n[4] Synthesizing speech...")
    result = cloner.synthesize(
        text="Hello! This is an integration test of the voice cloning pipeline.",
        language="English"
    )
    assert result.success is True
    assert result.audio is not None
    assert len(result) > 0
    print(f"    ✓ Synthesis successful")
    print(f"      Duration: {result.duration():.2f}s")
    print(f"      Sample rate: {result.sample_rate} Hz")
    print(f"      Samples: {len(result)}")

    # Step 5: Test streaming output
    print("\n[5] Testing streaming output...")
    stream = result.to_stream(chunk_size=1024)
    assert isinstance(stream, AudioStream)

    chunks = list(stream)
    assert len(chunks) > 0
    print(f"    ✓ Streaming successful")
    print(f"      Chunks generated: {len(chunks)}")
    print(f"      First chunk size: {len(chunks[0])} samples")
    print(f"      Last chunk size: {len(chunks[-1])} samples")

    # Step 6: Test BytesIO output
    print("\n[6] Testing BytesIO output...")
    bio = result.to_bytesio(format='WAV')
    assert bio.getbuffer().nbytes > 0
    print(f"    ✓ BytesIO conversion successful")
    print(f"      Bytes: {bio.getbuffer().nbytes}")

    # Step 7: Test WAV file output
    print("\n[7] Testing WAV file output...")
    output_file = "/tmp/integration_test_output.wav"
    result.save(output_file)
    assert os.path.exists(output_file)
    assert os.path.getsize(output_file) > 0
    print(f"    ✓ WAV file saved successfully")
    print(f"      File: {output_file}")
    print(f"      Size: {os.path.getsize(output_file)} bytes")

    # Step 8: Test multiple syntheses
    print("\n[8] Testing multiple syntheses with same profile...")
    texts = [
        "First synthesis.",
        "Second synthesis with the same voice profile.",
        "Third synthesis to verify consistency."
    ]

    for i, text in enumerate(texts, 1):
        result = cloner.synthesize(text=text, language="English")
        assert result.success is True
        print(f"    ✓ Synthesis {i}: {result.duration():.2f}s")

    # Step 9: Test configuration
    print("\n[9] Testing custom configuration...")
    config = TTSConfig.streaming(chunk_size=2048)
    cloner2 = VoiceCloner(mode="mock", config=config)
    cloner2.load_model()
    assert cloner2.config.chunk_size == 2048
    print(f"    ✓ Custom config applied")
    print(f"      Chunk size: {cloner2.config.chunk_size}")

    # Step 10: Test error handling
    print("\n[10] Testing error handling...")
    result_no_audio = cloner.synthesize(text="")
    assert result_no_audio.success is True
    assert len(result_no_audio) == 0
    print("    ✓ Empty text handled correctly")

    # Test result with error
    from src.tts_config import SynthesisResult
    error_result = SynthesisResult(
        audio=None,
        sample_rate=22050,
        success=False,
        error="Test error"
    )
    assert error_result.success is False
    assert error_result.error == "Test error"
    print("    ✓ Error result created correctly")

    print("\n" + "="*70)
    print("Integration Test: ALL TESTS PASSED ✓")
    print("="*70)
    print("\nPipeline verified:")
    print("  ✓ VoiceCloner initialization")
    print("  ✓ Model loading")
    print("  ✓ Voice profile creation")
    print("  ✓ Speech synthesis")
    print("  ✓ Streaming output")
    print("  ✓ BytesIO conversion")
    print("  ✓ WAV file output")
    print("  ✓ Multiple syntheses")
    print("  ✓ Custom configuration")
    print("  ✓ Error handling")
    print("\nThe voice cloning module is ready for integration with virtual mic!")
    print()

    return True


if __name__ == '__main__':
    try:
        success = test_full_pipeline()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Integration test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
