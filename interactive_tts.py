#!/usr/bin/env python3
"""
interactive_tts.py - Interactive loop for real-time voice cloning.
Type a line, hit Enter, and it streams to VB-Cable immediately.
Use `/profile <name>` to switch voices on the fly!

Usage:
  python interactive_tts.py
"""

import os
import sys
import time
import glob

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR      = os.path.join(PROJECT_ROOT, "src")
for p in (PROJECT_ROOT, SRC_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import queue
import threading
import numpy as np
import sounddevice as sd
from faster_qwen3_tts import FasterQwen3TTS

# Defaults
DEFAULT_MODEL   = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
PROFILES_DIR    = os.path.join(PROJECT_ROOT, "profiles")
DEVICE_NAME     = "CABLE Input"
CHUNK_SIZE      = 8


def get_available_profiles():
    """Scan profiles/ directory for folders containing a .wav and .txt file."""
    profiles = {}
    if not os.path.exists(PROFILES_DIR):
        return profiles
        
    for entry in os.scandir(PROFILES_DIR):
        if entry.is_dir():
            wav_files = glob.glob(os.path.join(entry.path, "*.wav"))
            txt_files = glob.glob(os.path.join(entry.path, "*.txt"))
            if wav_files and txt_files:
                profiles[entry.name] = {
                    "wav": wav_files[0],
                    "txt": txt_files[0]
                }
    return profiles


def load_profile_text(txt_path):
    with open(txt_path, "r", encoding="utf-8") as f:
        return f.read().strip()


def resample(audio, from_sr: int, to_sr: int):
    if from_sr == to_sr:
        return audio
    from fractions import Fraction
    ratio = Fraction(to_sr, from_sr).limit_denominator(128)
    from scipy.signal import resample_poly
    return resample_poly(audio, ratio.numerator, ratio.denominator).astype(np.float32)


def find_device(name_fragment: str):
    for i, d in enumerate(sd.query_devices()):
        if name_fragment.lower() in d["name"].lower() and d["max_output_channels"] > 0:
            return i, int(d["default_samplerate"])
    return None, 48000


class StreamingAGC:
    """Dynamic Automatic Gain Control with fast attack and slow release."""
    def __init__(self, target_rms=0.15, max_gain=20.0, attack=0.8, release=0.05):
        self.target_rms = target_rms
        self.max_gain = max_gain
        self.current_gain = 1.0
        self.current_rms = None
        self.attack = attack
        self.release = release

    def process(self, chunk: np.ndarray) -> np.ndarray:
        chunk_rms = np.sqrt(np.mean(chunk**2) + 1e-8)
        
        if self.current_rms is None:
            self.current_rms = chunk_rms
        else:
            # Fast attack (gets loud -> drop gain quickly), slow release (gets quiet -> raise gain slowly)
            if chunk_rms > self.current_rms:
                self.current_rms = (self.attack * chunk_rms) + ((1 - self.attack) * self.current_rms)
            else:
                self.current_rms = (self.release * chunk_rms) + ((1 - self.release) * self.current_rms)

        if self.current_rms < 0.005:  # Silence/noise floor; don't amplify static
            target_gain = 1.0
        else:
            target_gain = min(self.target_rms / self.current_rms, self.max_gain)

        # Smoothly interpolate gain across the chunk to prevent popping/clicking at boundaries
        gain_curve = np.linspace(self.current_gain, target_gain, len(chunk), dtype=np.float32)
        self.current_gain = target_gain
        
        return np.clip(chunk * gain_curve, -1.0, 1.0)


def main():
    # 1. Load profiles
    profiles = get_available_profiles()
    if not profiles:
        print(f"[ERROR] No profiles found in {PROFILES_DIR}")
        print("Please create a folder (e.g. profiles/default) with a .wav and .txt file.")
        sys.exit(1)

    # Pick default (prefer 'default' if it exists, otherwise grab the first one)
    current_profile_name = "default" if "default" in profiles else list(profiles.keys())[0]
    current_wav = profiles[current_profile_name]["wav"]
    current_txt_path = profiles[current_profile_name]["txt"]
    current_text = load_profile_text(current_txt_path)

    # 2. Setup Device
    device_idx, device_sr = find_device(DEVICE_NAME)
    if device_idx is None:
        print(f"[ERROR] VB-Cable device '{DEVICE_NAME}' not found.")
        sys.exit(1)

    # 3. Load Model
    print(f"Loading model {DEFAULT_MODEL}...")
    t0 = time.time()
    model = FasterQwen3TTS.from_pretrained(DEFAULT_MODEL)
    print(f"[OK] Model ready in {time.time()-t0:.1f}s")

    print(f"\n[OK] Ready! Routing audio to: '{DEVICE_NAME}' ({device_sr}Hz)")
    print(f"[INFO] Available profiles: {', '.join(profiles.keys())}")
    print(f"[INFO] Active profile: {current_profile_name}\n")
    print("Commands:")
    print("  /profile <name>  - Switch to a different voice profile")
    print("  /exit            - Quit the app")
    print("Or just type your message and press Enter.\n")

    agc_state = {}

    while True:
        try:
            user_input = input(f"[{current_profile_name}] > ")
            user_input = user_input.strip()
            
            if not user_input:
                continue
                
            if user_input.lower() in ('exit', 'quit', '/exit', '/quit'):
                break

            # Handle slash commands
            if user_input.startswith('/profile '):
                target_profile = user_input.split(' ', 1)[1].strip()
                if target_profile in profiles:
                    current_profile_name = target_profile
                    current_wav = profiles[current_profile_name]["wav"]
                    current_txt_path = profiles[current_profile_name]["txt"]
                    current_text = load_profile_text(current_txt_path)
                    print(f"[OK] Switched to profile '{current_profile_name}'")
                else:
                    print(f"[WARN] Profile '{target_profile}' not found. Available: {', '.join(profiles.keys())}")
                continue
            elif user_input.startswith('/'):
                print(f"[WARN] Unknown command. Use /profile <name> or /exit")
                continue

            # Synthesis
            chunk_q = queue.Queue(maxsize=3)
            
            if current_profile_name not in agc_state:
                agc_state[current_profile_name] = StreamingAGC()
            agc = agc_state[current_profile_name]
            
            def producer():
                try:
                    for audio_chunk, sr, _ in model.generate_voice_clone_streaming(
                        text=user_input,
                        language="English",
                        ref_audio=current_wav,
                        ref_text=current_text,
                        chunk_size=CHUNK_SIZE,
                        max_new_tokens=512,
                        repetition_penalty=1.1,
                    ):
                        resampled_chunk = resample(audio_chunk, sr, device_sr)
                        normalized_chunk = agc.process(resampled_chunk)
                        chunk_q.put(normalized_chunk)
                except Exception as e:
                    print(f"\n[ERROR in generation] {e}")
                finally:
                    chunk_q.put(None)

            prod_thread = threading.Thread(target=producer, daemon=True)
            prod_thread.start()

            with sd.OutputStream(
                device=device_idx,
                samplerate=device_sr,
                channels=1,
                dtype="float32",
                latency="low",
            ) as stream:
                while True:
                    chunk_out = chunk_q.get()
                    if chunk_out is None:
                        break
                    stream.write(chunk_out.reshape(-1, 1))
            
            prod_thread.join()

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\n[ERROR] {e}")

if __name__ == "__main__":
    main()
