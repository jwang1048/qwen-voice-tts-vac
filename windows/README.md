# VoiceClone Virtual Microphone - Windows/WSL2 Setup Guide

This guide explains how to set up the virtual microphone on Windows or WSL2 using VB-Cable.

## Overview

On Windows, we use **VB-Cable** (a virtual audio cable) to create a virtual microphone that Discord and other applications can use. The TTS audio is routed to this virtual device, making it available as a microphone input.

## Quick Start

### Prerequisites

1. **Windows 10/11** or WSL2
2. **Python 3.7+** with pip
3. **VB-Cable** virtual audio driver

### Installation Steps

1. **Install VB-Cable**
   - Download from https://vb-audio.com/Cable/
   - Run installer as Administrator
   - Restart your computer

2. **Install Python Dependencies**
   ```bash
   cd voiceclone
   pip install -r windows/requirements.txt
   ```

3. **Verify Setup**
   ```bash
   python windows/status.py
   ```

4. **Test Audio Routing**
   ```bash
   python windows/route_audio.py --test
   ```

5. **Configure Discord**
   - Open Discord
   - Go to Settings → Voice & Video
   - Under "Input Device", select "CABLE Output (VB-Audio Virtual Cable)"
   - Test your microphone settings

## Detailed Setup

### Step 1: Install VB-Cable

**Why VB-Cable?**
- Free and reliable virtual audio driver
- Creates a virtual input/output pair that appear as standard Windows devices
- Low latency and works with all major applications
- No special configuration needed

**Installation Instructions:**

1. Visit https://vb-audio.com/Cable/
2. Download the appropriate version (x64 recommended for 64-bit Windows)
3. Right-click the installer and select "Run as administrator"
4. Follow the installation wizard
5. **Restart your computer** (required for driver installation)

**Verification:**
- Open Windows Sound Settings
- Under "Output", you should see "CABLE Input (VB-Audio Virtual Cable)"
- Under "Input", you should see "CABLE Output (VB-Audio Virtual Cable)"

See [VB_CABLE_SETUP.md](VB_CABLE_SETUP.md) for detailed troubleshooting.

### Step 2: Install Python Dependencies

The Windows setup requires these Python packages:

```bash
# Install all dependencies
pip install -r windows/requirements.txt

# Or install manually
pip install sounddevice soundfile numpy
```

**What these packages do:**
- `sounddevice`: Provides Python bindings to PortAudio, enabling cross-platform audio I/O with WASAPI support on Windows
- `soundfile`: Reads and writes audio files (WAV, FLAC, OGG, etc.)
- `numpy`: Efficient audio data processing and resampling

### Step 3: Verify VB-Cable Installation

Run the setup checker:

```bash
python windows/setup.py
```

This will:
- Check Windows version and compatibility
- List all available audio devices
- Verify VB-Cable is properly installed
- Show recommended audio APIs (WASAPI preferred)

Or run the status checker:

```bash
python windows/status.py
```

This provides:
- System information
- Audio API status
- Complete device listing
- VB-Cable status
- Usage recommendations

### Step 4: Test Audio Routing

Test with a generated tone:

```bash
python windows/route_audio.py --test
```

You should hear a 440Hz tone through the virtual cable. If you have Discord open with the correct input selected, you should see the microphone indicator react.

Test with an audio file:

```bash
python windows/route_audio.py path/to/audio.wav
```

Loop an audio file continuously:

```bash
python windows/route_audio.py path/to/background.mp3 --loop
```

### Step 5: Configure Discord

1. Open Discord and go to **Settings** → **Voice & Video**
2. Under **Input Device**, select **"CABLE Output (VB-Audio Virtual Cable)"**
3. Adjust the input volume if needed
4. Click **"Let's Check"** to test the microphone
5. You should see the microphone indicator react when audio is routed

## Usage

### Command Line Usage

**List available output devices:**
```bash
python windows/route_audio.py --list
```

**Play an audio file:**
```bash
python windows/route_audio.py file.wav
python windows/route_audio.py file.mp3
python windows/route_audio.py file.flac
```

**Loop an audio file:**
```bash
python windows/route_audio.py file.mp3 --loop
# Press Ctrl+C to stop
```

**Use a specific device:**
```bash
python windows/route_audio.py file.wav --device "CABLE Input"
```

**Enable verbose output:**
```bash
python windows/route_audio.py file.wav --verbose
```

### Python API Usage

Import the `AudioRouter` class:

```python
import sys
sys.path.append('.')

from windows.route_audio import AudioRouter
import numpy as np

# Initialize router
router = AudioRouter(device_name="CABLE Input")

# Play an audio file
router.play_file("path/to/audio.wav", verbose=True)

# Play a numpy array (e.g., from TTS)
audio_data = np.random.randn(48000).astype(np.float32)  # 1 second of audio
router.play_audio(audio_data, sample_rate=48000, verbose=True)

# Generate and play a test tone
tone = router.generate_test_tone(frequency=440.0, duration=2.0)
router.play_audio(tone, router.sample_rate, verbose=True)
```

## Integration with TTS

### Example: Routing Qwen TTS Output

```python
import sys
sys.path.append('.')

from windows.route_audio import AudioRouter
# Import your TTS model
# from your_tts_module import generate_speech

# Initialize audio router
router = AudioRouter(device_name="CABLE Input")

# Generate speech from text
text = "Hello, this is a test of the voice clone system."
# audio_data, sample_rate = generate_speech(text)

# For demonstration, generate a simple test tone
audio_data = router.generate_test_tone(440.0, 3.0)
sample_rate = router.sample_rate

# Route to virtual microphone
router.play_audio(audio_data, sample_rate, verbose=True)
```

### Example: Continuous TTS Stream

```python
import sys
sys.path.append('.')

from windows.route_audio import AudioRouter
import time

router = AudioRouter(device_name="CABLE Input")

def text_to_speech_stream(text_chunks):
    """Stream TTS audio to virtual microphone"""
    for chunk in text_chunks:
        # Generate TTS audio for this chunk
        audio_data, sample_rate = generate_tts(chunk)  # Your TTS function

        # Play through virtual microphone
        router.play_audio(audio_data, sample_rate, verbose=True)

        # Optional: Small delay between chunks
        time.sleep(0.1)

# Example usage
text_chunks = [
    "Hello, welcome to the voice clone system.",
    "This audio is being routed through a virtual microphone.",
    "Discord can hear me now!"
]

text_to_speech_stream(text_chunks)
```

## Troubleshooting

### VB-Cable Not Detected

**Problem:** `python windows/status.py` shows VB-Cable not found.

**Solutions:**
1. Restart your computer (driver may not be loaded)
2. Reinstall VB-Cable as Administrator
3. Check Device Manager for "VB-Audio Cable"
4. Ensure no other virtual audio software is conflicting (Voicemeeter, etc.)

### No Sound in Discord

**Problem:** Discord doesn't detect audio or shows no activity.

**Solutions:**
1. Verify Discord input device is set to "CABLE Output (VB-Audio Virtual Cable)"
2. Test with `python windows/route_audio.py --test`
3. Check Discord Privacy Settings → Microphone access is enabled
4. Restart Discord after changing audio devices
5. Check Windows Volume Mixer for CABLE Output volume

### Audio is Distorted or Garbled

**Problem:** Audio sounds bad or plays at wrong speed.

**Solutions:**
1. Check sample rate mismatch (script auto-converts, but verify)
2. Try a different audio file format
3. Ensure TTS output is in a compatible format (float32 recommended)
4. Check Windows audio enhancements are disabled for CABLE devices

### Python Module Not Found

**Problem:** `ModuleNotFoundError: No module named 'sounddevice'`

**Solutions:**
1. Install dependencies: `pip install -r windows/requirements.txt`
2. Ensure you're using the correct Python environment
3. Try: `pip install sounddevice soundfile numpy`

### WSL2 Specific Issues

**Problem:** Running from WSL2 can't access Windows audio.

**Solutions:**
1. The Windows Python environment must have the packages installed
2. Run commands from Windows PowerShell or Command Prompt, not WSL2
3. If running TTS in WSL2, pipe audio to Windows or use a shared file:
   ```bash
   # In WSL2, generate audio to file
   python3 generate_tts.py --output test.wav

   # In Windows, route to VB-Cable
   python windows/route_audio.py test.wav
   ```

## Advanced Configuration

### Multiple Virtual Cables

If you need multiple virtual microphones:
- Install **VB-Audio VoiceMeeter** (free)
- Or **VoiceMeeter Banana** (donation, more features)
- These provide multiple virtual I/O pairs

### Custom Sample Rates

By default, the router uses the device's default sample rate (usually 48000Hz). To override:

```python
router = AudioRouter(device_name="CABLE Input")
router.sample_rate = 44100  # Override if needed
```

### Stereo/Mono Handling

The router automatically handles mono-to-stereo conversion for stereo devices. For mono devices, it mixes stereo input down to mono.

### Low Latency Configuration

For lower latency:
1. Use WASAPI (default on Windows)
2. Reduce audio buffer size in sounddevice if needed
3. Close unnecessary applications consuming audio resources

## Windows vs Linux Implementation

| Feature | Windows (VB-Cable) | Linux (PulseAudio) |
|---------|-------------------|-------------------|
| Virtual Device | VB-Cable driver | PulseAudio null sink |
| Device Names | CABLE Input/Output | voiceclone_mic |
| Audio API | WASAPI (sounddevice) | PulseAudio/ALSA |
| Setup Complexity | Moderate (driver install) | Moderate (PulseAudio config) |
| Latency | Low (~10-30ms) | Low (~10-50ms) |
| Multi-platform | Windows only | Linux only |

Both implementations achieve the same goal: creating a virtual microphone that applications can use. The Windows version is generally easier to set up for Windows users, while the Linux version is native to Linux systems.

## Security Considerations

- The virtual microphone appears system-wide
- Any application can access it as a recording device
- Use only when needed
- Disable in Windows privacy settings when not in use
- VB-Cable is a signed driver with no known security issues

## Performance Tips

1. **Use WAV format** for best performance (no transcoding)
2. **Avoid MP3** if possible (decoding adds latency)
3. **Batch process** multiple TTS outputs and route together
4. **Use float32** audio format for best quality
5. **Close unused** audio applications to reduce conflicts

## Next Steps

- Configure your TTS model to output audio
- Integrate the `AudioRouter` class into your TTS workflow
- Test end-to-end with Discord
- Adjust sample rates and format as needed
- Explore advanced features (looping, multiple devices)

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Run `python windows/status.py` for diagnostics
3. Review [VB_CABLE_SETUP.md](VB_CABLE_SETUP.md) for VB-Cable issues
4. Check the main project README for general information

## License

This project is part of voiceclone. See main project license for details.

---

**Happy voice cloning on Windows! 🎤**
