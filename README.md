# VoiceClone - Virtual Microphone for TTS Output

A virtual audio device solution that routes TTS (Text-to-Speech) generated audio to appear as a microphone input for Discord and other applications.

## Platform Support

This project supports **both Windows and Linux** with different implementations:

| Platform | Implementation | Setup Guide |
|----------|----------------|------------|
| **Windows / WSL2** | VB-Cable virtual audio driver | See [Windows Setup](#windows-setup) below |
| **Linux** | PulseAudio null sink | See [Linux Setup](#linux-setup) below |

---

## Windows Setup

### Quick Start (Windows)

1. **Install VB-Cable**
   - Download from https://vb-audio.com/Cable/
   - Run installer as Administrator
   - Restart your computer

2. **Install Dependencies**
   ```powershell
   pip install -r windows/requirements.txt
   ```

3. **Verify Installation**
   ```powershell
   python windows/status.py
   ```

4. **Test Audio Routing**
   ```powershell
   python windows/route_audio.py --test
   ```

5. **Configure Discord**
   - Go to Settings → Voice & Video
   - Select "CABLE Output (VB-Audio Virtual Cable)" as Input Device

### Windows Documentation

For detailed Windows setup instructions, troubleshooting, and Python API usage, see:
- [Windows README](windows/README.md) - Complete Windows guide
- [VB-Cable Setup Guide](windows/VB_CABLE_SETUP.md) - VB-Cable installation and troubleshooting

### Windows Usage

**Route audio files:**
```powershell
python windows/route_audio.py file.wav
python windows/route_audio.py file.mp3 --loop
```

**Python integration:**
```python
from windows.route_audio import AudioRouter

router = AudioRouter(device_name="CABLE Input")
router.play_file("audio.wav")
```

---

## Linux Setup

### Python Dependencies (for Python integration)
```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install sounddevice>=0.4.6 numpy>=1.21.0
```

### Installing System Dependencies (Linux)

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install pulseaudio pulseaudio-utils pipewire pipewire-pulse jq
```

**Fedora:**
```bash
sudo dnf install pulseaudio pulseaudio-utils pipewire pipewire-pulseaudio jq
```

**Arch Linux:**
```bash
sudo pacman -S pulseaudio pulseaudio-utils pipewire pipewire-pulse jq
```

## Quick Start (Linux)

### 1. Create the Virtual Microphone

```bash
cd voiceclone
./scripts/setup.sh
```

This will:
- Detect your audio server (PulseAudio or PipeWire)
- Create a null sink named `voiceclone_mic`
- Configure a loopback to make it appear as a capture device
- Save configuration to `config/audio_config.json`

### 2. Verify the Setup

```bash
./scripts/status.sh
```

Check that:
- ✓ Virtual microphone is active
- ✓ Monitor source exists
- ✓ Loopback module is loaded

### 3. Use in Discord (or other apps)

1. Open Discord
2. Go to **Settings** → **Voice & Video**
3. Under **Input Device**, select **"VoiceClone Virtual Microphone"**
4. Test your microphone settings

### 4. Route Audio to the Virtual Microphone

**From an audio file:**
```bash
./scripts/route_audio.sh /path/to/audio.wav
```

**Loop a file continuously:**
```bash
./scripts/route_audio.sh /path/to/background.mp3 --loop
```

**From Python (TTS integration):**
```python
from src.audio_utils import play_tts_output, send_to_virtual_mic
import numpy as np

# Route TTS audio directly
tts_audio = generate_tts_audio("Hello world")  # Your TTS function
play_tts_output(tts_audio, sample_rate=22050)
```

### 5. Clean Up (when done)

```bash
./scripts/teardown.sh
```

This removes the virtual device and cleans up configuration.

## Project Structure

```
voiceclone/
├── scripts/                 # Linux scripts (PulseAudio)
│   ├── setup.sh            # Create virtual microphone device
│   ├── teardown.sh         # Remove virtual microphone device
│   ├── status.sh           # Check device status
│   └── route_audio.sh      # Route audio files to device
├── windows/                # Windows scripts (VB-Cable)
│   ├── setup.py           # Verify VB-Cable installation
│   ├── status.py          # Check Windows audio devices
│   ├── route_audio.py     # Route audio to VB-Cable
│   ├── requirements.txt    # Windows Python dependencies
│   ├── README.md          # Windows setup guide
│   └── VB_CABLE_SETUP.md  # VB-Cable installation guide
├── config/
│   └── audio_config.json   # Linux device configuration (auto-generated)
├── src/
│   └── audio_utils.py     # Linux Python audio routing utilities
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Configuration

The virtual microphone is configured with the following default settings:

- **Sink Name**: `voiceclone_mic`
- **Sample Rate**: 48000 Hz (CD quality)
- **Format**: s16le (16-bit PCM, little-endian)
- **Channels**: 2 (stereo)

These settings are stored in `config/audio_config.json` after running setup.

## Audio Server Compatibility

### PulseAudio
Works natively with PulseAudio (Ubuntu 18.04-21.04, etc.)

```bash
# Check if PulseAudio is running
pulseaudio --check
echo $?
# Returns 0 if running
```

### PipeWire
Works with PipeWire via PulseAudio compatibility layer (Ubuntu 22.04+, Fedora 34+)

```bash
# Check if PipeWire is running
pgrep -x pipewire
```

The setup script automatically detects which audio server is running and adapts accordingly.

## Python Integration

The `src/audio_utils.py` module provides utilities for routing TTS audio:

### Basic Usage

```python
from src.audio_utils import send_to_virtual_mic, VirtualMicConfig
import numpy as np

# Load configuration
config = VirtualMicConfig()
print(f"Using sink: {config.sink_name}")

# Send audio (numpy array, 22050 Hz)
audio_data = np.random.randn(22050).astype(np.float32)  # 1 second of noise
send_to_virtual_mic(audio_data, sample_rate=22050)
```

### TTS Integration

```python
from src.audio_utils import play_tts_output

# Your TTS model generates audio
tts_output = model.generate_speech("Hello, this is a test")

# Send to virtual microphone
play_tts_output(tts_output, sample_rate=model.sample_rate)
```

### File Routing

```python
from src.audio_utils import route_file_to_mic, VirtualMicConfig

config = VirtualMicConfig()
route_file_to_mic('/path/to/audio.wav', config, verbose=True)
```

## Sample Rate Handling

The virtual microphone operates at 48kHz. The audio utilities automatically handle sample rate conversion:

- TTS output at 22.05kHz → automatically resampled to 48kHz
- Audio files → converted using `ffmpeg` during routing
- NumPy arrays → resampled using linear interpolation

## ALSA Loopback (Alternative)

PulseAudio null sink is the primary solution, but ALSA loopback is an alternative:

```bash
# Load ALSA loopback module
sudo modprobe snd-aloop

# This creates /dev/snd/loopback devices
# Configure PulseAudio to use these devices
```

**Why PulseAudio is preferred:**
- Easier setup and teardown
- Better integration with modern Linux desktop environments
- Works seamlessly with PipeWire
- No root privileges required after initial module load

**When to use ALSA loopback:**
- PulseAudio is not available
- You need lower-latency audio routing
- You're working with embedded systems

## Troubleshooting

### Virtual microphone doesn't appear in Discord

1. **Verify the device is active:**
   ```bash
   ./scripts/status.sh
   ```

2. **Check that the sink exists:**
   ```bash
   pactl list sinks short | grep voiceclone_mic
   ```

3. **Restart Discord** (it may not detect new devices until restarted)

4. **Check PipeWire/PulseAudio is running:**
   ```bash
   pgrep -x pipewire || pgrep -x pulseaudio
   ```

### Audio is garbled or distorted

1. **Check sample rate mismatch:**
   ```bash
   ffprobe /path/to/audio.wav
   ```
   Ensure the audio is at or near 48kHz.

2. **Recreate the device:**
   ```bash
   ./scripts/teardown.sh
   ./scripts/setup.sh
   ```

### "pactl: command not found"

Install the PulseAudio utilities:
```bash
# Ubuntu/Debian
sudo apt-get install pulseaudio-utils

# Fedora
sudo dnf install pulseaudio-utils
```

### "jq: command not found"

Install jq for JSON parsing:
```bash
# Ubuntu/Debian
sudo apt-get install jq

# Fedora
sudo dnf install jq
```

### Device persists after teardown

Sometimes the sink module isn't fully unloaded. Manually remove it:

```bash
# Find the sink index
pactl list sinks short | grep voiceclone_mic

# Unload by index
pactl unload-module <INDEX>
```

### No sound coming through

1. **Verify audio routing:**
   ```bash
   ./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
   ```

2. **Check volume levels** in PulseAudio Volume Control (`pavucontrol`):
   - Open `pavucontrol`
   - Go to "Recording" tab
   - Find the application sending audio
   - Verify it's routing to `voiceclone_mic`

3. **Test with a simple beep:**
   ```bash
   paplay -d voiceclone_mic /usr/share/sounds/alsa/Front_Center.wav
   ```

## Advanced Usage

### Custom Device Name

Edit `scripts/setup.sh` and change:
```bash
SINK_NAME="custom_name"
```

Then run setup.sh and teardown.sh to apply.

### Different Sample Rate

Edit `scripts/setup.sh`:
```bash
SAMPLE_RATE=44100  # or 48000, 96000, etc.
```

Note: Lower sample rates may affect audio quality.

### Multiple Virtual Microphones

You can create multiple sinks by copying and modifying the setup script:
```bash
cp scripts/setup.sh scripts/setup_mic2.sh
# Edit SINK_NAME in the new file
./scripts/setup_mic2.sh
```

## Security Considerations

- The virtual microphone appears system-wide as an input device
- Other applications can potentially record from it
- Use only when needed and teardown when done
- Don't route sensitive audio unless necessary

## Limitations

### Linux Implementation (PulseAudio)
- **No hardware input**: The virtual microphone only receives routed audio, not physical microphone input
- **Latency**: There may be slight latency (~10-50ms) due to the null sink routing
- **Sample rate conversion**: May cause quality loss for non-48kHz audio

### Windows Implementation (VB-Cable)
- **Windows only**: VB-Cable driver is Windows-specific
- **Driver installation**: Requires Administrator privileges and system restart
- **No hardware input**: The virtual microphone only receives routed audio, not physical microphone input

### Cross-Platform Notes
- Different implementations for Windows and Linux (not compatible between platforms)
- WSL2: Use the Windows implementation (VB-Cable), not the Linux PulseAudio scripts
- Audio APIs differ: Windows uses WASAPI/sounddevice, Linux uses PulseAudio

## Contributing

Contributions welcome! Areas for improvement:
- GUI frontend for device management (cross-platform)
- Better error handling and recovery
- Support for JACK audio server (Linux)
- macOS implementation (BlackHole or similar)
- Additional virtual audio device options

## License

This project is part of voiceclone. See main project license for details.

## Acknowledgments

- PulseAudio null sink documentation
- PipeWire project
- Python sounddevice library

## Support

### Linux Issues
1. Check the troubleshooting section above
2. Run `./scripts/status.sh` for diagnostics
3. Verify your audio server is running
4. Check system logs: `journalctl -xe`

### Windows Issues
1. Check [Windows README](windows/README.md) troubleshooting section
2. Run `python windows/status.py` for diagnostics
3. Verify VB-Cable installation in Device Manager
4. Review [VB-Cable Setup Guide](windows/VB_CABLE_SETUP.md)

### General Issues
1. Verify you're using the correct implementation for your platform
2. WSL2 users should use the Windows (VB-Cable) implementation
3. Check Python dependencies are installed for your platform

---

**Happy voice cloning! 🎤**
