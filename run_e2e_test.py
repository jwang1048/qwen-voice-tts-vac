#!/usr/bin/env python3
"""
run_e2e_test.py - One-click end-to-end test for VoiceClone

Does everything:
  1. Checks your environment (conda, dependencies, VB-Cable)
  2. Records a voice sample from your mic
  3. Creates a voice clone profile
  4. Synthesizes test speech
  5. Routes the audio to VB-Cable (virtual mic)
  6. Opens an interactive prompt so you can type and hear yourself

Usage:
    conda activate ai
    python run_e2e_test.py

Options:
    --skip-record       Skip voice recording, reuse existing WAV file
    --sample FILE       Use FILE as voice sample (default: my_voice_sample.wav)
    --mode MODE         TTS mode: local, cloud, mock, auto (default: mock)
    --duration SECS     Recording duration in seconds (default: 15)
    --quick             Quick test: mock mode, no recording, just verify pipeline works
"""

import os
import sys
import time
import subprocess
import argparse
import json

# ── Fix OpenMP warning ──────────────────────────────────────────
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# ── Make sure we're in the right directory ──────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# ── ANSI colors (works in Windows Terminal / PowerShell) ────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def banner(msg):
    print(f"\n{BOLD}{CYAN}{'='*60}")
    print(f"  {msg}")
    print(f"{'='*60}{RESET}\n")

def ok(msg):
    print(f"  {GREEN}[OK]{RESET} {msg}")

def fail(msg):
    print(f"  {RED}[FAIL]{RESET} {msg}")

def warn(msg):
    print(f"  {YELLOW}[WARN]{RESET} {msg}")

def info(msg):
    print(f"  {CYAN}[INFO]{RESET} {msg}")

def step(n, total, msg):
    print(f"\n{BOLD}--- Step {n}/{total}: {msg} ---{RESET}")


# ════════════════════════════════════════════════════════════════
# CHECKS
# ════════════════════════════════════════════════════════════════

def check_python_version():
    ver = sys.version_info
    if ver >= (3, 9):
        ok(f"Python {ver.major}.{ver.minor}.{ver.micro}")
        return True
    fail(f"Python {ver.major}.{ver.minor} is too old. Need 3.9+.")
    return False

def check_import(module_name, friendly_name=None, required=True):
    friendly = friendly_name or module_name
    try:
        __import__(module_name)
        ok(f"{friendly} is installed")
        return True
    except ImportError:
        if required:
            fail(f"{friendly} not found  →  pip install {module_name}")
        else:
            warn(f"{friendly} not found (optional)")
        return False

def check_vb_cable():
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        found = [d['name'] for d in devices if 'CABLE' in d['name'].upper()]
        if found:
            for name in found:
                ok(f"Audio device: {name}")
            return True
        else:
            fail("VB-Cable not found. Install from https://vb-audio.com/Cable/")
            return False
    except Exception as e:
        fail(f"Could not query audio devices: {e}")
        return False


# ════════════════════════════════════════════════════════════════
# ACTIONS
# ════════════════════════════════════════════════════════════════

def record_voice_sample(output_path, duration):
    """Record voice using the project's record_voice module."""
    from src.record_voice import record_voice
    info(f"Recording {duration}s to {output_path} ...")
    info("Speak clearly and naturally when prompted.")
    success = record_voice(duration=duration, output_file=output_path)
    if success and os.path.exists(output_path):
        size_kb = os.path.getsize(output_path) / 1024
        ok(f"Saved {output_path} ({size_kb:.1f} KB)")
        return True
    fail("Recording failed")
    return False

def create_voice_profile(sample_path, mode, ref_text):
    """Create a voice profile using VoiceCloner."""
    from src.tts_voice_clone import VoiceCloner
    cloner = VoiceCloner(mode=mode)
    cloner.load_model()

    profile_id = cloner.create_voice_profile(
        reference_audio=sample_path,
        reference_text=ref_text
    )
    ok(f"Voice profile created: {profile_id}")
    return cloner

def synthesize_test(cloner, text, output_path):
    """Synthesize speech and save to file."""
    result = cloner.synthesize(text=text)
    if isinstance(result, tuple):
        audio, sr = result
    else:
        audio = result.audio
        sr = result.sample_rate
    cloner.save_audio(audio, sr, output_path)
    if os.path.exists(output_path):
        size_kb = os.path.getsize(output_path) / 1024
        ok(f"Synthesized audio saved: {output_path} ({size_kb:.1f} KB)")
        return True
    fail("Synthesis failed")
    return False

def route_audio_to_vbcable(audio_path):
    """Route an audio file through VB-Cable."""
    try:
        from windows.route_audio import AudioRouter
        router = AudioRouter()
        if router.device_index is None:
            fail("Could not find VB-Cable device for routing")
            return False
        ok(f"Routing {audio_path} through VB-Cable...")
        success = router.play_file(audio_path, verbose=True)
        if success:
            ok("Audio played through VB-Cable!")
            return True
        else:
            fail("Audio routing failed")
            return False
    except Exception as e:
        fail(f"Routing error: {e}")
        return False

def test_tone():
    """Play a test tone through VB-Cable."""
    from windows.route_audio import AudioRouter
    router = AudioRouter()
    if router.device_index is None:
        fail("No VB-Cable device found")
        return False
    info("Playing 440Hz test tone for 2 seconds...")
    ok("If you hear a tone on your CABLE Output device, audio routing works!")
    return router.test_device()

def run_interactive_pipeline(mode, sample_path, ref_text):
    """Run the full pipeline in interactive batch mode."""
    from src.main_pipeline import VoiceClonePipeline, PipelineMode

    pipeline = VoiceClonePipeline(
        mode=PipelineMode.BATCH,
        tts_mode=mode,
        enable_ipc=False,  # IPC uses Unix sockets, broken on Windows
    )

    if not pipeline.initialize():
        fail("Pipeline initialization failed")
        return False

    # Create voice profile
    if sample_path and ref_text:
        try:
            pipeline.create_voice_profile(
                reference_audio=sample_path,
                reference_text=ref_text
            )
        except Exception as e:
            warn(f"Could not create profile: {e}")
            warn("Continuing without voice profile...")

    if not pipeline.start():
        fail("Pipeline failed to start")
        return False

    print(f"\n{BOLD}{GREEN}{'='*60}")
    print("  VoiceClone is LIVE!")
    print(f"{'='*60}{RESET}")
    print(f"""
  Type any text and press Enter — it will be spoken through VB-Cable.
  
  Commands:
    :quit   - Exit
    :status - Show pipeline status
    :voices - List voice profiles
    :discord config - Show Discord setup instructions

  {YELLOW}Discord Setup:{RESET}
    1. Open Discord -> Settings -> Voice & Video
    2. Set Input Device to: {BOLD}CABLE Output (VB-Audio Virtual Cable){RESET}
    3. Join a voice channel
    4. Type here — your cloned voice speaks in Discord!
""")

    pipeline.run_interactive()
    return True


# ════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="VoiceClone End-to-End Test Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--skip-record", action="store_true",
                        help="Skip voice recording, reuse existing sample")
    parser.add_argument("--sample", default="my_voice_sample.wav",
                        help="Voice sample file (default: my_voice_sample.wav)")
    parser.add_argument("--mode", choices=["auto", "local", "cloud", "mock"],
                        default="mock", help="TTS mode (default: mock)")
    parser.add_argument("--duration", type=int, default=15,
                        help="Recording duration in seconds (default: 15)")
    parser.add_argument("--quick", action="store_true",
                        help="Quick test: mock mode, skip recording, verify pipeline")
    parser.add_argument("--test-tone", action="store_true",
                        help="Just play a test tone through VB-Cable and exit")
    parser.add_argument("--ref-text", default=None,
                        help="Reference transcript for the voice sample")
    args = parser.parse_args()

    # ── Test tone only ──
    if args.test_tone:
        banner("VB-Cable Test Tone")
        check_import("sounddevice", "sounddevice")
        test_tone()
        print("\nDone.")
        return 0

    # ── Quick mode ──
    if args.quick:
        args.mode = "mock"
        args.skip_record = True
        args.sample = "test_mock.wav"
        # Make sure we have a dummy file for mock mode
        if not os.path.exists(args.sample):
            info("Creating dummy audio file for mock mode...")
            import numpy as np
            sr = 22050
            t = np.linspace(0, 3, sr * 3)
            audio = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
            import soundfile as sf
            sf.write(args.sample, audio, sr)
            ok(f"Created {args.sample}")

    TOTAL_STEPS = 6

    # ═══════════════════════════════════════════════════════
    # STEP 1: Environment check
    # ═══════════════════════════════════════════════════════
    banner("VoiceClone E2E Test")
    step(1, TOTAL_STEPS, "Environment Check")

    env_ok = True
    env_ok &= check_python_version()
    env_ok &= check_import("numpy", "NumPy")
    env_ok &= check_import("sounddevice", "sounddevice")
    env_ok &= check_import("soundfile", "soundfile")
    env_ok &= check_import("torch", "PyTorch", required=False)
    env_ok &= check_vb_cable()

    if not env_ok:
        fail("Environment check failed. Fix the issues above and re-run.")
        info("Quick fix:  conda activate ai && pip install numpy sounddevice soundfile")
        return 1
    ok("All environment checks passed")

    # ═══════════════════════════════════════════════════════
    # STEP 2: Record voice sample
    # ═══════════════════════════════════════════════════════
    step(2, TOTAL_STEPS, "Voice Recording")

    ref_text = args.ref_text or "Hello, my name is fromt and this is a voice sample for cloning. I am recording this to create a virtual voice that can speak on my behalf."

    if args.skip_record:
        if os.path.exists(args.sample):
            ok(f"Using existing sample: {args.sample}")
        else:
            fail(f"File not found: {args.sample}")
            info("Remove --skip-record to record a new sample")
            return 1
    else:
        if not record_voice_sample(args.sample, args.duration):
            fail("Cannot continue without a voice sample")
            return 1

    # ═══════════════════════════════════════════════════════
    # STEP 3: Create voice profile
    # ═══════════════════════════════════════════════════════
    step(3, TOTAL_STEPS, f"Voice Profile ({args.mode} mode)")

    try:
        cloner = create_voice_profile(args.sample, args.mode, ref_text)
    except Exception as e:
        fail(f"Profile creation failed: {e}")
        if args.mode == "local":
            info("Local mode requires the Qwen TTS model (1.2GB download). Try --mode mock first.")
        elif args.mode == "cloud":
            info("Cloud mode requires DASHSCOPE_API_KEY. Try --mode mock first.")
        return 1

    # ═══════════════════════════════════════════════════════
    # STEP 4: Synthesize test speech
    # ═══════════════════════════════════════════════════════
    step(4, TOTAL_STEPS, "Synthesize Test Speech")

    test_output = "e2e_test_output.wav"
    try:
        if not synthesize_test(cloner, "Hello! This is a test of the voice cloning system.", test_output):
            return 1
    except Exception as e:
        fail(f"Synthesis failed: {e}")
        return 1

    # ═══════════════════════════════════════════════════════
    # STEP 5: Route audio to VB-Cable
    # ═══════════════════════════════════════════════════════
    step(5, TOTAL_STEPS, "Route Audio to VB-Cable")

    if not route_audio_to_vbcable(test_output):
        warn("Audio routing had issues. The pipeline may still work interactively.")

    # ═══════════════════════════════════════════════════════
    # STEP 6: Interactive pipeline
    # ═══════════════════════════════════════════════════════
    step(6, TOTAL_STEPS, "Launch Interactive Pipeline")

    # Summary
    print(f"\n{BOLD}Test Summary:{RESET}")
    ok(f"TTS Mode: {args.mode}")
    ok(f"Voice Sample: {args.sample}")
    ok(f"Synthesized: {test_output}")
    ok(f"VB-Cable: Active")
    print()

    try:
        run_interactive_pipeline(args.mode, args.sample, ref_text)
    except KeyboardInterrupt:
        print(f"\n{YELLOW}Interrupted.{RESET} Bye!")
    except Exception as e:
        fail(f"Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
