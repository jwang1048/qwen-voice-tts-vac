#!/usr/bin/env python3
"""Quick test to verify audio_utils fix works."""
import os
import sys

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# Add project to path
sys.path.insert(0, r"C:\Users\fromt\Documents\projects\voiceclone")
os.chdir(r"C:\Users\fromt\Documents\projects\voiceclone")

import sounddevice as sd
import soundfile as sf
import numpy as np

# Check devices
print("=== Audio Devices ===")
devices = sd.query_devices()
cable_devices = [d['name'] for d in devices if 'CABLE' in d['name'].upper()]
print(f"VB-Cable devices: {cable_devices}")

# Test _find_device_index
from src.audio_utils import _find_device_index, VirtualMicConfig, send_to_virtual_mic

idx = _find_device_index("CABLE Input")
print(f"Device index for 'CABLE Input': {idx}")

# Load config
config = VirtualMicConfig()
print(f"Config: {config}")
print(f"Configured: {config.is_configured()}")

# Generate test tone
sr = 48000
duration = 1.0
t = np.linspace(0, duration, int(sr * duration), endpoint=False)
tone = (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

# Test send_to_virtual_mic with numpy array
print("\n=== Testing send_to_virtual_mic with numpy array ===")
success = send_to_virtual_mic(tone, sr, config=config, verbose=True)
print(f"Result: {'PASS' if success else 'FAIL'}")

# Test with file
test_wav = "test_tone_fix.wav"
sf.write(test_wav, tone, sr)
print(f"\n=== Testing send_to_virtual_mic with file ===")
success2 = send_to_virtual_mic(test_wav, config=config, verbose=True)
print(f"Result: {'PASS' if success2 else 'FAIL'}")

# Cleanup
if os.path.exists(test_wav):
    os.remove(test_wav)

print("\n=== All tests complete ===")
