#!/usr/bin/env python3
"""
generate_speech.py - Generate speech from text using a voice clone profile.

Usage:
    # List available profiles
    python generate_speech.py --list-profiles

    # Generate speech with a profile
    python generate_speech.py --profile voice_1776911580 --text "Hello world" --output hello.wav

    # Generate speech with mock mode (no TTS model needed)
    python generate_speech.py --profile test_mock --mode mock --text "Testing" --output test.wav

    # Use local qwen-tts model
    python generate_speech.py --profile voice_1776911580 --mode local --text "Hello" --output hello.wav
"""

import argparse
import json
import os
import sys
import time

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
SRC_DIR = os.path.join(PROJECT_ROOT, 'src')
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)


def load_pipeline_config():
    """Load pipeline config from config/pipeline_config.json."""
    config_path = os.path.join(PROJECT_ROOT, 'config', 'pipeline_config.json')
    if not os.path.exists(config_path):
        print(f"Error: Pipeline config not found at {config_path}")
        sys.exit(1)
    with open(config_path, 'r') as f:
        return json.load(f)


def list_profiles(config):
    """Print available voice profiles."""
    profiles = config.get('voice_profiles', [])
    active = config.get('active_profile_id', '')
    if not profiles:
        print("No voice profiles found.")
        print("Create one with: python src/tts_voice_clone.py --mode local --create-profile voice.wav --ref-text 'your transcript'")
        return
    print(f"{'Profile ID':<30} {'Reference Audio':<25} {'Active'}")
    print("-" * 70)
    for p in profiles:
        marker = " <-- active" if p['profile_id'] == active else ""
        print(f"{p['profile_id']:<30} {p['reference_audio']:<25} {marker}")
    print(f"\nTotal: {len(profiles)} profile(s)")


def resolve_profile(profile_id, config):
    """Find a profile by ID and return its data dict."""
    for p in config.get('voice_profiles', []):
        if p['profile_id'] == profile_id:
            return p
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Generate speech from text using a voice clone profile.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--profile', '-p', type=str, help='Voice profile ID (use --list-profiles to see available)')
    parser.add_argument('--text', '-t', type=str, help='Text to synthesize')
    parser.add_argument('--output', '-o', type=str, default='output.wav', help='Output WAV file path (default: output.wav)')
    parser.add_argument('--mode', '-m', type=str, choices=['auto', 'local', 'cloud', 'mock'], default='auto',
                        help='TTS mode (default: auto)')
    parser.add_argument('--list-profiles', '-l', action='store_true', help='List available voice profiles and exit')
    parser.add_argument('--ref-text', type=str, help='Override reference text for the profile')
    parser.add_argument('--sample-rate', type=int, default=22050, help='Sample rate for mock mode (default: 22050)')
    parser.add_argument('--language', type=str, default='English', help='Language (default: English)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')

    args = parser.parse_args()

    # Handle --list-profiles
    if args.list_profiles:
        config = load_pipeline_config()
        list_profiles(config)
        return

    # Validate required args
    if not args.profile:
        parser.error("--profile is required (or use --list-profiles)")
    if not args.text:
        parser.error("--text is required")

    # Load config
    config = load_pipeline_config()

    # Resolve profile
    profile = resolve_profile(args.profile, config)
    if profile is None:
        print(f"Error: Profile '{args.profile}' not found.")
        print("Available profiles:")
        for p in config.get('voice_profiles', []):
            print(f"  - {p['profile_id']}")
        sys.exit(1)

    ref_audio = profile.get('reference_audio', '')
    ref_text = args.ref_text or profile.get('reference_text', '')

    if args.verbose:
        print(f"Profile: {profile['profile_id']}")
        print(f"Reference audio: {ref_audio}")
        print(f"Reference text: {ref_text[:80]}...")
        print(f"Mode: {args.mode}")
        print(f"Output: {args.output}")

    # Resolve reference audio path
    if ref_audio and not os.path.isabs(ref_audio):
        ref_audio = os.path.join(PROJECT_ROOT, ref_audio)

    # Import VoiceCloner
    from src.tts_voice_clone import VoiceCloner
    from src.tts_config import TTSConfig

    # Determine effective mode
    effective_mode = args.mode

    # Create cloner with enhanced config
    tts_config = TTSConfig(
        sample_rate=args.sample_rate,
    )

    cloner = VoiceCloner(mode=effective_mode, config=tts_config)

    # Load model
    if args.verbose:
        print("Loading model...")
    cloner.load_model()

    # Create voice profile (sets up voice_prompt / voice_id internally)
    if ref_audio and os.path.exists(ref_audio):
        if args.verbose:
            print(f"Creating voice profile from: {ref_audio}")
        cloner.create_voice_profile(
            reference_audio=ref_audio,
            reference_text=ref_text
        )
    else:
        if effective_mode != 'mock':
            print(f"Warning: Reference audio not found at {ref_audio}")
            print("Falling back to mock mode")
            cloner = VoiceCloner(mode='mock', config=tts_config)
            cloner.load_model()
            cloner.create_voice_profile(
                reference_audio='',
                reference_text=ref_text
            )

    # Synthesize
    if args.verbose:
        print(f"Synthesizing: {args.text}")

    start = time.time()
    result = cloner.synthesize(text=args.text, language=args.language)

    # Extract audio and sample rate from result
    from src.tts_config import SynthesisResult
    if isinstance(result, SynthesisResult):
        audio = result.audio
        sr = result.sample_rate
    elif isinstance(result, tuple):
        audio, sr = result
    else:
        print(f"Error: Unexpected result type: {type(result)}")
        sys.exit(1)

    elapsed = time.time() - start

    # Save to WAV
    cloner.save_audio(audio, sr, args.output)

    duration = len(audio) / sr if sr > 0 else 0
    print(f"\n[OK] Generated {duration:.2f}s of audio in {elapsed:.2f}s")
    print(f"[OK] Saved to: {os.path.abspath(args.output)}")


if __name__ == '__main__':
    main()
