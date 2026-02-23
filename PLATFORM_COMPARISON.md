# Platform Comparison: Linux vs Windows Virtual Microphone

This document compares the two implementations of the VoiceClone virtual microphone system across Linux and Windows platforms.

## Overview

Both implementations achieve the same goal: creating a virtual microphone that applications can select as an input device. However, they use different underlying technologies and have different characteristics.

## Technical Architecture

### Linux Implementation (PulseAudio/ALSA)

```
TTS Output → PulseAudio Client → Null Sink → Monitor Source → Loopback Module → Capture Device
```

**Components:**
- **PulseAudio Server**: Manages audio routing on Linux systems
- **Null Sink**: Virtual audio device that accepts audio input
- **Monitor Source**: Output of the null sink (can be captured)
- **Loopback Module**: Routes monitor source back as a capture device
- **ALSA**: Low-level audio framework (alternative approach)

**Audio Flow:**
1. TTS generates audio (Python/NumPy array)
2. Audio sent to PulseAudio via `pacat` or Python bindings
3. PulseAudio routes to null sink named `voiceclone_mic`
4. Loopback module makes sink output available as capture device
5. Discord (running natively) sees `VoiceClone Virtual Microphone` as an input

### Windows Implementation (VB-Cable)

```
TTS Output → Python/sounddevice → WASAPI → VB-Cable Input Driver → VB-Cable Output Driver → Discord
```

**Components:**
- **VB-Cable Driver**: Kernel-mode virtual audio driver
- **WASAPI**: Windows Audio Session API (audio I/O interface)
- **sounddevice**: Python library providing PortAudio bindings
- **PortAudio**: Cross-platform audio I/O library

**Audio Flow:**
1. TTS generates audio (Python/NumPy array)
2. Audio sent via sounddevice (PortAudio) using WASAPI backend
3. WASAPI routes audio to VB-Cable Input (virtual speaker)
4. VB-Cable driver internally routes to VB-Cable Output (virtual mic)
5. Discord sees `CABLE Output (VB-Audio Virtual Cable)` as an input

## Feature Comparison

| Feature | Linux (PulseAudio) | Windows (VB-Cable) |
|---------|-------------------|-------------------|
| **Installation** | System packages (apt/dnf/pacman) | Download installer, run as admin |
| **Setup Difficulty** | Moderate (shell scripts) | Easy (one-time driver install) |
| **Configuration** | JSON config file | Automatic device detection |
| **Audio APIs** | PulseAudio, ALSA, PipeWire | WASAPI, DirectSound, ASIO |
| **Sample Rate** | 48kHz (configurable) | 48kHz (device default) |
| **Latency** | 10-50ms | 10-30ms |
| **Dependencies** | pactl, pacmd, jq, ffmpeg | sounddevice, soundfile |
| **Restart Required** | No (daemon can reload) | Yes (driver installation) |
| **Multi-User** | Per-user sinks available | System-wide driver |
| **Debugging** | PulseAudio logs, pavucontrol | Windows Device Manager, Event Viewer |

## Installation Comparison

### Linux Installation Steps

```bash
# 1. Install system dependencies
sudo apt-get install pulseaudio pulseaudio-utils pipewire jq ffmpeg

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Run setup script
./scripts/setup.sh

# 4. Verify status
./scripts/status.sh
```

### Windows Installation Steps

```powershell
# 1. Download and install VB-Cable (requires restart)
# Download from https://vb-audio.com/Cable/

# 2. Install Python dependencies
pip install -r windows/requirements.txt

# 3. Verify installation
python windows/setup.py

# 4. Test audio routing
python windows/route_audio.py --test
```

## API Comparison

### Linux Python API

```python
from src.audio_utils import VirtualMicConfig, send_to_virtual_mic, play_tts_output
import numpy as np

# Load configuration
config = VirtualMicConfig()
print(f"Using sink: {config.sink_name}")

# Send audio to virtual microphone
audio_data = np.random.randn(48000).astype(np.float32)
send_to_virtual_mic(audio_data, sample_rate=48000)

# TTS integration
tts_output = model.generate_speech("Hello world")
play_tts_output(tts_output, sample_rate=22050)
```

### Windows Python API

```python
from windows.route_audio import AudioRouter
import numpy as np

# Initialize router (auto-detects VB-Cable)
router = AudioRouter(device_name="CABLE Input")
print(f"Using device: {router.device_name}")

# Send audio to virtual microphone
audio_data = np.random.randn(48000).astype(np.float32)
router.play_audio(audio_data, sample_rate=48000)

# TTS integration
tts_output = model.generate_speech("Hello world")
router.play_audio(tts_output, sample_rate=model.sample_rate)
```

## Command-Line Comparison

### Linux Commands

```bash
# Setup
./scripts/setup.sh

# Status check
./scripts/status.sh

# Route audio file
./scripts/route_audio.sh audio.wav

# Loop audio file
./scripts/route_audio.sh audio.mp3 --loop

# Cleanup
./scripts/teardown.sh
```

### Windows Commands

```powershell
# Setup (check installation)
python windows/setup.py

# Status check
python windows/status.py

# Route audio file
python windows/route_audio.py audio.wav

# Loop audio file
python windows/route_audio.py audio.mp3 --loop

# List devices
python windows/route_audio.py --list

# Test with generated tone
python windows/route_audio.py --test
```

## Device Naming

### Linux
- **Null Sink Name**: `voiceclone_mic`
- **Capture Device Name**: `VoiceClone Virtual Microphone`
- **Monitor Source**: `voiceclone_mic.monitor`
- **Config File**: `config/audio_config.json`

### Windows
- **Input Device (send here)**: `CABLE Input (VB-Audio Virtual Cable)`
- **Output Device (select in apps)**: `CABLE Output (VB-Audio Virtual Cable)`
- **Driver Name**: `VB-Audio Cable`
- **Config**: Automatic detection

## Troubleshooting Comparison

### Linux Common Issues

| Issue | Diagnosis | Solution |
|-------|-----------|----------|
| Device not visible | `./scripts/status.sh` | Check PulseAudio/pipeWire running |
| Audio not routing | `pavucontrol` → Recording tab | Verify app routing to sink |
| Garbled audio | Check sample rates | Ensure TTS at 48kHz |
| Device persists | `pactl list modules` | Manually unload module |

### Windows Common Issues

| Issue | Diagnosis | Solution |
|-------|-----------|----------|
| VB-Cable not found | Device Manager | Reinstall as Administrator |
| No sound in Discord | Test with `--test` flag | Check Discord input device selection |
| Distorted audio | File format | Convert to WAV or use soundfile |
| Python module error | Check pip list | Install `sounddevice soundfile` |

## Performance Characteristics

### Linux Performance

- **Latency**: 10-50ms (depends on PulseAudio buffer size)
- **CPU Usage**: Low (PulseAudio daemon + client overhead)
- **Memory**: Minimal (PulseAudio shared memory)
- **Scalability**: Good (supports multiple sinks)
- **Stability**: High (well-tested in desktop environments)

### Windows Performance

- **Latency**: 10-30ms (WASAPI exclusive mode)
- **CPU Usage**: Very low (kernel driver)
- **Memory**: Minimal (shared kernel buffers)
- **Scalability**: Limited (single pair per VB-Cable install)
- **Stability**: High (signed driver, mature implementation)

## Audio Quality

### Linux
- **Sample Rate**: Configurable (default: 48kHz)
- **Bit Depth**: 16-bit (s16le)
- **Channels**: Stereo (2 channels)
- **Sample Rate Conversion**: PulseAudio handles resampling
- **Quality**: Good for voice, acceptable for music

### Windows
- **Sample Rate**: Device-dependent (typically 48kHz)
- **Bit Depth**: 32-bit float (sounddevice default)
- **Channels**: Stereo (2 channels)
- **Sample Rate Conversion**: sounddevice handles resampling
- **Quality**: Excellent (higher precision float32)

## Use Case Recommendations

### Choose Linux (PulseAudio) if:
- You're running native Linux (Ubuntu, Fedora, Arch, etc.)
- You need per-user device isolation
- You want fine-grained configuration
- You're comfortable with shell scripts
- You need multiple virtual microphones
- You're using PipeWire and want compatibility

### Choose Windows (VB-Cable) if:
- You're running Windows or WSL2
- You want a simple one-time setup
- You prefer GUI configuration (Device Manager)
- You're using Windows-only applications
- You need low-latency kernel-level routing
- You want minimal command-line interaction

## WSL2 Considerations

**Important**: WSL2 users should use the **Windows (VB-Cable)** implementation, not the Linux scripts.

**Why:**
- WSL2 runs a Linux kernel inside Windows
- Windows apps (Discord) use Windows audio stack
- WSL2's PulseAudio is for Linux apps only
- VB-Cable works across the Windows/WSL2 boundary

**WSL2 Workflow:**
```bash
# In WSL2: Generate TTS audio to file
python3 generate_tts.py --output test.wav

# In Windows PowerShell: Route to VB-Cable
python windows/route_audio.py test.wav

# Discord (Windows): Detects audio through CABLE Output
```

## Future Enhancements

### Linux Potential Improvements
- GUI for device management
- Real-time audio visualization
- Integration with JACK audio server
- Auto-configuration based on detected apps

### Windows Potential Improvements
- GUI for device testing and routing
- Real-time audio level meters
- Multiple VB-Cable pairs (VoiceMeeter integration)
- System tray integration

## Conclusion

Both implementations provide robust virtual microphone functionality. The choice depends primarily on your operating system:

- **Linux users**: Use the PulseAudio/ALSA scripts
- **Windows/WSL2 users**: Use VB-Cable with the Windows Python utilities

The Python APIs are intentionally similar to make cross-platform TTS integration straightforward. If you need to support both platforms, use conditional imports:

```python
import platform

if platform.system() == 'Windows':
    from windows.route_audio import AudioRouter
    router = AudioRouter()
    router.play_audio(audio_data, sample_rate)
else:
    from src.audio_utils import send_to_virtual_mic
    send_to_virtual_mic(audio_data, sample_rate)
```

## References

### Linux
- [PulseAudio Documentation](https://www.freedesktop.org/wiki/Software/PulseAudio/)
- [PipeWire Documentation](https://docs.pipewire.org/)
- [ALSA Loopback](https://www.kernel.org/doc/html/latest/sound/kernel-api/alsa-loopback.html)

### Windows
- [VB-Audio Website](https://vb-audio.com/)
- [WASAPI Documentation](https://docs.microsoft.com/en-us/windows/win32/coreaudio/wasapi)
- [PortAudio Documentation](http://www.portaudio.com/docs/)

---

**Last Updated**: 2026-04-20
**Version**: 1.0
