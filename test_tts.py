#!/usr/bin/env python3
"""
test_tts.py - Generate audio from text using faster-qwen3-tts,
              with optional real-time streaming to VB-Cable / Discord.

Usage examples:
  # Generate to file (non-streaming, fastest for saves)
  python test_tts.py --mode local --text "Hello!"

  # Generate AND stream live to VB-Cable (low-latency, chunk-by-chunk)
  python test_tts.py --mode local --text "Hello!" --route

  # Override model or chunk size
  python test_tts.py --mode local --text "Hello!" --route --chunk-size 4

  # Play an existing WAV through VB-Cable
  python test_tts.py --play-file output.wav --route

Modes:
  mock  - Sine-wave beep, no model needed (default)
  local - Local faster-qwen3-tts (conda ai env)
"""

import argparse
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR      = os.path.join(PROJECT_ROOT, "src")
for p in (PROJECT_ROOT, SRC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

DEFAULT_MODEL    = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
DEFAULT_REF_WAV  = "my_voice_sample.wav"
DEFAULT_REF_TXT  = "my_voice_sample.txt"


# ?? Helpers ???????????????????????????????????????????????????????????????????

def load_ref_text(ref_text_file: str, ref_text_inline: str = "") -> str:
    if ref_text_file and os.path.exists(ref_text_file):
        with open(ref_text_file, "r", encoding="utf-8") as f:
            text = f.read().strip()
        print(f"[INFO] Ref text loaded from {ref_text_file!r} ({len(text)} chars)")
        return text
    return ref_text_inline or ""


def find_device(name_fragment: str):
    """Return (device_index, device_sr) for the first output device matching name_fragment."""
    import sounddevice as sd
    for i, d in enumerate(sd.query_devices()):
        if name_fragment.lower() in d["name"].lower() and d["max_output_channels"] > 0:
            return i, int(d["default_samplerate"])
    return None, 48000


def resample(audio, from_sr: int, to_sr: int):
    """Quick integer-ratio resample (upsample/downsample)."""
    if from_sr == to_sr:
        return audio
    import numpy as np
    from fractions import Fraction
    ratio = Fraction(to_sr, from_sr).limit_denominator(128)
    from scipy.signal import resample_poly
    return resample_poly(audio, ratio.numerator, ratio.denominator).astype(np.float32)


def save_wav(audio, sr: int, path: str):
    import soundfile as sf
    sf.write(path, audio, sr)
    print(f"[OK] Saved -> {os.path.abspath(path)}")


# ?? Mock mode ?????????????????????????????????????????????????????????????????

def generate_mock(output: str):
    import numpy as np
    sr = 22050
    t  = np.linspace(0, 1.0, sr)
    audio = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    save_wav(audio, sr, output)
    print("[OK] Mock audio generated (440 Hz sine, 1s)")
    return audio, sr


# ?? Faster-qwen3-tts helpers ??????????????????????????????????????????????????

def load_faster_model(model_name: str):
    from faster_qwen3_tts import FasterQwen3TTS
    print(f"[INFO] Loading model: {model_name}")
    t0 = time.time()
    model = FasterQwen3TTS.from_pretrained(model_name)
    print(f"[OK] Model ready in {time.time()-t0:.1f}s")
    return model


def generate_local_to_file(
    text: str, model_name: str,
    ref_audio: str, ref_text: str,
    language: str, output: str,
):
    """Non-streaming generation -> save to WAV."""
    import numpy as np
    model = load_faster_model(model_name)

    print(f"\n[INFO] Synthesizing (non-streaming): {text!r}")
    t0 = time.time()
    audio_list, sr = model.generate_voice_clone(
        text=text,
        language=language,
        ref_audio=ref_audio,
        ref_text=ref_text,
        max_new_tokens=512,
        repetition_penalty=1.1,
    )
    elapsed = time.time() - t0

    audio = audio_list[0]
    save_wav(audio, sr, output)

    duration = len(audio) / sr
    rtf = elapsed / duration if duration else 0
    print(f"[OK] {duration:.2f}s audio in {elapsed:.2f}s wall time (RTF {1/rtf:.2f}x real-time)")
    return audio, sr


def generate_local_streaming(
    text: str, model_name: str,
    ref_audio: str, ref_text: str,
    language: str, output: str,
    device_name: str, chunk_size: int,
):
    """Streaming generation -> chunks fed live to VB-Cable, also saved to file."""
    import queue
    import threading
    import numpy as np
    import sounddevice as sd

    model = load_faster_model(model_name)

    device_idx, device_sr = find_device(device_name)
    if device_idx is None:
        print(f"[WARN] VB-Cable device '{device_name}' not found -- saving to file only.")
        return generate_local_to_file(text, model_name, ref_audio, ref_text, language, output)

    print(f"\n[INFO] Streaming to '{device_name}' (device {device_idx}, {device_sr}Hz)")
    print(f"[INFO] Synthesizing: {text!r}  [chunk_size={chunk_size}]")

    # Queue buffers ahead so playback never starves while GPU is busy.
    # maxsize=3 keeps ~2s of audio buffered without introducing long latency.
    chunk_q: queue.Queue = queue.Queue(maxsize=3)
    all_chunks = []
    model_sr_ref = [None]
    t0 = time.time()
    first_chunk_time_ref = [None]

    def producer():
        """Run in background thread: generate chunks and enqueue resampled audio."""
        try:
            for audio_chunk, sr, timing in model.generate_voice_clone_streaming(
                text=text,
                language=language,
                ref_audio=ref_audio,
                ref_text=ref_text,
                chunk_size=chunk_size,
                max_new_tokens=512,
                repetition_penalty=1.1,
            ):
                if model_sr_ref[0] is None:
                    model_sr_ref[0] = sr
                    print(f"[INFO] Model SR={sr}Hz -> Device SR={device_sr}Hz")
                if first_chunk_time_ref[0] is None:
                    first_chunk_time_ref[0] = time.time()
                    print(f"[OK] First chunk ready in {first_chunk_time_ref[0] - t0:.2f}s (TTFA)")

                all_chunks.append(audio_chunk)
                chunk_q.put(resample(audio_chunk, sr, device_sr))
        finally:
            chunk_q.put(None)  # sentinel -- done

    prod_thread = threading.Thread(target=producer, daemon=True)
    prod_thread.start()

    # Main thread: write chunks to sounddevice as they arrive.
    # stream.write() blocks for the chunk's playback duration, during which
    # the producer thread is free to generate the next chunk.
    with sd.OutputStream(
        device=device_idx,
        samplerate=device_sr,
        channels=1,
        dtype="float32",
        latency="low",
    ) as stream:
        while True:
            chunk_out = chunk_q.get(timeout=60)
            if chunk_out is None:
                break
            stream.write(chunk_out.reshape(-1, 1))

    prod_thread.join(timeout=5)
    total = time.time() - t0

    if all_chunks:
        full_audio = np.concatenate(all_chunks)
        model_sr = model_sr_ref[0] or 24000
        save_wav(full_audio, model_sr, output)
        duration = len(full_audio) / model_sr
        print(f"[OK] {duration:.2f}s audio streamed in {total:.2f}s total")

    return all_chunks, model_sr_ref[0]



# ?? VB-Cable file playback ????????????????????????????????????????????????????

def route_file_to_vbcable(wav_path: str, device_name: str = "CABLE Input"):
    """Play an existing WAV file through VB-Cable."""
    import sounddevice as sd
    import soundfile as sf
    import numpy as np

    device_idx, device_sr = find_device(device_name)
    if device_idx is None:
        print(f"[ERROR] VB-Cable device '{device_name}' not found.")
        return False

    audio, sr = sf.read(wav_path, dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    audio_out = resample(audio, sr, device_sr)

    print(f"\n[INFO] Playing {wav_path!r} -> '{device_name}'")
    sd.play(audio_out, samplerate=device_sr, device=device_idx)
    sd.wait()
    print("[OK] Playback complete.")
    return True


# ?? CLI ???????????????????????????????????????????????????????????????????????

def main():
    parser = argparse.ArgumentParser(
        description="TTS test -- generate audio and optionally stream to VB-Cable.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--text", "-t",
        default="Hello! This is a voice clone test.",
        help="Text to synthesise")
    parser.add_argument("--mode", "-m",
        choices=["local", "mock"],
        default="mock",
        help="Backend: local=faster-qwen3-tts, mock=sine wave (default: mock)")
    parser.add_argument("--output", "-o",
        default="test_tts_output.wav",
        help="Output WAV path (default: test_tts_output.wav)")

    # Voice clone
    parser.add_argument("--ref-audio",
        default=DEFAULT_REF_WAV,
        help=f"Reference WAV for voice cloning (default: {DEFAULT_REF_WAV})")
    parser.add_argument("--ref-text-file",
        default=DEFAULT_REF_TXT,
        help=f"File with ref-audio transcript (default: {DEFAULT_REF_TXT})")
    parser.add_argument("--ref-text",
        default="",
        help="Inline ref transcript (overridden by --ref-text-file if file exists)")
    parser.add_argument("--language", "-l",
        default="English",
        help="Synthesis language (default: English)")

    # Model
    parser.add_argument("--model",
        default=DEFAULT_MODEL,
        help=f"HuggingFace model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--chunk-size",
        type=int, default=8,
        help="Streaming chunk size in steps -- smaller=lower latency (default: 8 ~ 667ms/chunk)")

    # Routing
    parser.add_argument("--route", "-r",
        action="store_true",
        help="Stream/play audio through VB-Cable in real time")
    parser.add_argument("--play-file",
        metavar="WAV",
        help="Skip generation; route an existing WAV through VB-Cable")
    parser.add_argument("--device",
        default="CABLE Input",
        help="VB-Cable device name (default: 'CABLE Input')")

    args = parser.parse_args()

    # ?? Play-file shortcut ????????????????????????????????????????????????????
    if args.play_file:
        if not os.path.exists(args.play_file):
            print(f"[ERROR] Not found: {args.play_file}")
            sys.exit(1)
        route_file_to_vbcable(args.play_file, device_name=args.device)
        return

    print(f"\n{'='*60}")
    print(f"  TTS  |  mode={args.mode}  route={args.route}")
    print(f"  Text : {args.text!r}")
    print(f"{'='*60}\n")

    # ?? Mock ??????????????????????????????????????????????????????????????????
    if args.mode == "mock":
        audio, sr = generate_mock(args.output)
        if args.route:
            route_file_to_vbcable(args.output, device_name=args.device)
        return

    # ?? Local (faster-qwen3-tts) ??????????????????????????????????????????????
    ref_text = load_ref_text(args.ref_text_file, args.ref_text)

    if not os.path.exists(args.ref_audio):
        print(f"[WARN] Reference audio not found: {args.ref_audio!r}")
        print("       Voice cloning will use x-vector-only fallback.")

    if args.route:
        # Stream live to VB-Cable chunk by chunk
        generate_local_streaming(
            text        = args.text,
            model_name  = args.model,
            ref_audio   = args.ref_audio,
            ref_text    = ref_text,
            language    = args.language,
            output      = args.output,
            device_name = args.device,
            chunk_size  = args.chunk_size,
        )
    else:
        # Non-streaming -> file
        generate_local_to_file(
            text       = args.text,
            model_name = args.model,
            ref_audio  = args.ref_audio,
            ref_text   = ref_text,
            language   = args.language,
            output     = args.output,
        )
        print(f"\nTip: add --route to stream live to VB-Cable.")
        print(f"     Or: python test_tts.py --play-file {args.output} --route\n")


if __name__ == "__main__":
    main()
