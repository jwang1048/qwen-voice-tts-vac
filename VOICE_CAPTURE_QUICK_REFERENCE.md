# Voice Capture Module - Quick Reference

## Quick Start

### Install Dependencies
```bash
# System dependency (Linux)
sudo apt-get install libportaudio2

# Python dependencies (already in requirements.txt)
pip install sounddevice numpy
```

### Record Audio (Command Line)
```bash
# Record 10-second reference sample
python src/voice_capture.py --duration 10

# Record 15-second sample
python src/voice_capture.py --duration 15 --output my_voice.wav

# List available devices
python src/voice_capture.py --list-devices
```

### Record Audio (Python API)
```python
from voice_capture import capture_voice_reference

# Default settings (10s, 16kHz, mono)
capture_voice_reference(duration=10.0, output_file="reference.wav")

# Custom settings
capture_voice_reference(
    duration=15.0,
    sample_rate=16000,
    channels=1,
    output_file="my_voice.wav"
)
```

## Configuration

| Parameter | Default | Description |
|-----------|---------|-------------|
| `duration` | 10.0 seconds | Recording length (recommended: 5-15s) |
| `sample_rate` | 16000 Hz | Audio sample rate (preferred for TTS) |
| `channels` | 1 (mono) | Number of audio channels |
| `output_file` | "reference_audio.wav" | Output WAV file path |

## Key Functions

```python
# Record voice reference
capture_voice_reference(duration=10.0, output_file="ref.wav")

# Check if microphone is available
check_microphone()  # Returns True/False

# List all input devices
list_input_devices()  # Returns list of device info
```

## Command-Line Options

```
-d, --duration  Recording duration in seconds (default: 10.0)
-r, --rate      Sample rate in Hz (default: 16000)
-c, --channels  Channels: 1=mono, 2=stereo (default: 1)
-o, --output    Output WAV file path (default: reference_audio.wav)
-q, --quiet     Suppress verbose output
--list-devices  List available input devices and exit
```

## Audio Quality Checks

The module automatically checks audio quality:
- ✓ RMS level monitoring
- ⚠ Warning if level too low (< 0.01)
- ⚠ Warning if clipping detected (> 0.8)
- ✓ Audio statistics displayed after recording

## Best Practices

1. **Duration**: 5-15 seconds (10s is optimal)
2. **Environment**: Quiet room, minimal background noise
3. **Speech**: Natural, clear pronunciation
4. **Volume**: Consistent, moderate level
5. **Distance**: Consistent microphone distance

## Output Format

- **Format**: WAV (uncompressed)
- **Bit Depth**: 16-bit PCM
- **Sample Rate**: 16000 Hz (configurable)
- **Channels**: 1 mono (configurable)

## File Locations

```
src/voice_capture.py              # Main module
docs/voice_capture.md             # Full documentation
tests/test_voice_capture.py       # Test suite
tests/verify_voice_capture.py     # Verification script
examples/voice_capture_example.py # Usage examples
```

## Troubleshooting

**Error**: "PortAudio library not found"
- **Fix**: Install PortAudio system library

**Error**: "No input devices found"
- **Fix**: Check microphone is connected and enabled

**Warning**: "Audio level is very low"
- **Fix**: Speak closer to microphone or increase gain

**Warning**: "Audio may be clipped"
- **Fix**: Speak further from microphone or decrease gain

## Integration Example

```python
from voice_capture import capture_voice_reference

# Capture reference audio
reference_file = "my_voice.wav"
success = capture_voice_reference(duration=10.0, output_file=reference_file)

if success:
    # Use with TTS voice cloning
    # from tts_system import VoiceCloner
    # cloner = VoiceCloner()
    # cloner.load_reference(reference_file)
    print("Ready for voice cloning!")
```

## Testing

```bash
# Verify module structure (no microphone needed)
python tests/verify_voice_capture.py

# Run full test suite (requires microphone)
python tests/test_voice_capture.py

# Run example (requires microphone)
python examples/voice_capture_example.py
```

## Support

- Full documentation: `docs/voice_capture.md`
- Implementation details: `VOICE_CAPTURE_IMPLEMENTATION.md`
- Example code: `examples/voice_capture_example.py`
