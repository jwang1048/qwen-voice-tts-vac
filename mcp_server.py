#!/usr/bin/env python3
"""
mcp_server.py - FastMCP Server exposing the voice cloning engine as an AI tool.

Usage (for Hermes/Agents):
Add this to the agent's MCP configuration (mcp.json):
{
  "mcpServers": {
    "voice_clone": {
      "command": "conda",
      "args": ["run", "-n", "ai", "python", "c:/Users/fromt/Documents/projects/voiceclone/mcp_server.py"]
    }
  }
}
"""

import sys
import os

# [CRITICAL MCP FIX]: Redirect stdout to stderr during imports.
# Many libraries (like torch or transformers) print deprecation warnings or logs to stdout upon import.
# Since MCP uses stdout for its JSON-RPC communication, any text printed here breaks the connection.
_real_stdout = sys.stdout
sys.stdout = sys.stderr

import glob
import time
import queue
import threading
import numpy as np
import sounddevice as sd
from faster_qwen3_tts import FasterQwen3TTS
from mcp.server.fastmcp import FastMCP

# ─── Configuration ────────────────────────────────────────────────────────────
PROJECT_ROOT  = os.path.dirname(os.path.abspath(__file__))
PROFILES_DIR  = os.path.join(PROJECT_ROOT, "profiles")
DEFAULT_MODEL = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
DEVICE_NAME   = "CABLE Input"
CHUNK_SIZE    = 8

# Create the MCP server instance
mcp = FastMCP("VoiceCloneTTS")

# Global state for the model
global_model = None
agc_state = {}

# ─── Helpers ──────────────────────────────────────────────────────────────────

def load_model():
    """Load the model exactly once when the first tool is called."""
    global global_model
    if global_model is None:
        global_model = FasterQwen3TTS.from_pretrained(DEFAULT_MODEL)
    return global_model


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


# ─── MCP Tools ────────────────────────────────────────────────────────────────

@mcp.tool()
def list_profiles() -> str:
    """
    List all available voice profiles that can be used for TTS.
    Returns a comma-separated string of profile names.
    """
    profiles = get_available_profiles()
    if not profiles:
        return "No profiles found."
    return f"Available profiles: {', '.join(profiles.keys())}"


@mcp.tool()
def speak(text: str, profile: str = "default") -> str:
    """
    Synthesizes the given text into speech and routes it to the virtual microphone (VB-Cable).
    USE THIS TOOL TO SPEAK ALOUD INTO THE MICROPHONE SO OTHER USERS IN THE VOICE CHANNEL CAN HEAR YOU.
    This tool blocks until the audio finishes playing.
    
    Args:
        text: The exact text you want to speak into the microphone.
        profile: The name of the voice profile to use (use list_profiles to see options).
    """
    profiles = get_available_profiles()
    if not profiles:
        return f"Error: No voice profiles configured."
        
    if profile not in profiles:
        return f"Error: Profile '{profile}' not found. Available: {', '.join(profiles.keys())}"

    # Prepare model and device
    model = load_model()
    device_idx, device_sr = find_device(DEVICE_NAME)
    if device_idx is None:
        return f"Error: Audio device '{DEVICE_NAME}' not found."

    wav_path = profiles[profile]["wav"]
    txt_path = profiles[profile]["txt"]
    ref_text = load_profile_text(txt_path)

    # We use a blocking thread pattern so the MCP tool doesn't return
    # until the audio has actually finished playing through the microphone.
    chunk_q = queue.Queue(maxsize=3)
    error_ref = []
    
    global agc_state
    if profile not in agc_state:
        agc_state[profile] = StreamingAGC()
    agc = agc_state[profile]
    
    def producer():
        try:
            for audio_chunk, sr, _ in model.generate_voice_clone_streaming(
                text=text,
                language="English",
                ref_audio=wav_path,
                ref_text=ref_text,
                chunk_size=CHUNK_SIZE,
                max_new_tokens=512,
                repetition_penalty=1.1,
            ):
                resampled_chunk = resample(audio_chunk, sr, device_sr)
                # Dynamically adjust volume to a constant target RMS level
                normalized_chunk = agc.process(resampled_chunk)
                chunk_q.put(normalized_chunk)
        except Exception as e:
            error_ref.append(str(e))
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

    if error_ref:
        return f"Synthesis failed: {error_ref[0]}"

    return f"Successfully spoke the text using profile '{profile}'."


if __name__ == "__main__":
    # Warm up the model and capture CUDA graphs while stdout is safely redirected to stderr
    print("Pre-loading model and capturing CUDA graphs...", file=sys.stderr)
    model = load_model()
    
    profiles = get_available_profiles()
    if profiles:
        prof_name = list(profiles.keys())[0]
        wav_path = profiles[prof_name]["wav"]
        txt_path = profiles[prof_name]["txt"]
        ref_text = load_profile_text(txt_path)
        
        print(f"Running warmup inference using profile '{prof_name}'...", file=sys.stderr)
        try:
            # Do a tiny inference to trigger the CUDA graph capture and rich logging
            for _ in model.generate_voice_clone_streaming(
                text="Warmup.",
                language="English",
                ref_audio=wav_path,
                ref_text=ref_text,
                chunk_size=CHUNK_SIZE,
                max_new_tokens=10,
            ):
                pass
        except Exception as e:
            print(f"Warmup failed (this is usually okay): {e}", file=sys.stderr)
            
    print("Warmup complete. Starting MCP server.", file=sys.stderr)

    # Restore stdout strictly for the FastMCP JSON-RPC transport loop
    sys.stdout = _real_stdout
    mcp.run()
