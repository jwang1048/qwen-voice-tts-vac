# Quick Reference: VoiceClone Virtual Microphone

## Platform Selection

| Your Platform | Use This Implementation |
|---------------|------------------------|
| **Windows** | VB-Cable (windows/) |
| **Windows + WSL2** | VB-Cable (windows/) |
| **Native Linux** | PulseAudio (scripts/) |
| **WSL2 Only** | Use Windows side (VB-Cable) |

---

## Windows Quick Start

### 1. Install VB-Cable
- Download: https://vb-audio.com/Cable/
- Run as Administrator
- Restart computer

### 2. Install Dependencies
```powershell
pip install -r windows/requirements.txt
```

### 3. Verify Setup
```powershell
python windows/setup.py
python windows/status.py
```

### 4. Test
```powershell
python windows/route_audio.py --test
```

### 5. Configure Discord
- Settings → Voice & Video
- Input Device: "CABLE Output (VB-Audio Virtual Cable)"

---

## Linux Quick Start

### 1. Install Dependencies
```bash
sudo apt-get install pulseaudio pulseaudio-utils pipewire jq ffmpeg
pip install -r requirements.txt
```

### 2. Create Virtual Microphone
```bash
./scripts/setup.sh
```

### 3. Verify
```bash
./scripts/status.sh
```

### 4. Test
```bash
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

### 5. Configure Discord
- Settings → Voice & Video
- Input Device: "VoiceClone Virtual Microphone"

---

## Common Commands

### Windows

| Task | Command |
|------|---------|
| Check status | `python windows/status.py` |
| Test tone | `python windows/route_audio.py --test` |
| Play file | `python windows/route_audio.py file.wav` |
| Loop file | `python windows/route_audio.py file.mp3 --loop` |
| List devices | `python windows/route_audio.py --list` |
| Run tests | `python windows/test_audio.py` |

### Linux

| Task | Command |
|------|---------|
| Check status | `./scripts/status.sh` |
| Test tone | `./scripts/route_audio.sh test.wav` |
| Play file | `./scripts/route_audio.sh file.wav` |
| Loop file | `./scripts/route_audio.sh file.mp3 --loop` |
| Remove device | `./scripts/teardown.sh` |
| Create device | `./scripts/setup.sh` |

---

## Python API

### Windows

```python
from windows.route_audio import AudioRouter

router = AudioRouter()
router.play_file("audio.wav")
```

### Linux

```python
from src.audio_utils import send_to_virtual_mic

audio_data = generate_tts_audio("Hello")
send_to_virtual_mic(audio_data, sample_rate=48000)
```

---

## Troubleshooting

### Windows

| Problem | Solution |
|---------|----------|
| VB-Cable not found | Reinstall as Administrator |
| No sound in Discord | Select "CABLE Output" as input device |
| Module not found | `pip install sounddevice soundfile` |
| Run: | `python windows/setup.py` |

### Linux

| Problem | Solution |
|---------|----------|
| Device not visible | `./scripts/status.sh` |
| pactl not found | Install pulseaudio-utils |
| Audio garbled | Check sample rate (48kHz) |
| Run: | `./scripts/setup.sh` |

---

## Documentation

### Windows
- [Windows README](windows/README.md) - Complete guide
- [VB-Cable Setup](windows/VB_CABLE_SETUP.md) - Driver installation
- [Platform Comparison](PLATFORM_COMPARISON.md) - Linux vs Windows

### Linux
- [Main README](README.md) - Complete guide
- [Platform Comparison](PLATFORM_COMPARISON.md) - Technical details

---

## Quick Test

### Windows
```powershell
python windows/route_audio.py --test
```
You should hear a 440Hz tone through your speakers. If Discord is configured with CABLE Output, the mic indicator should react.

### Linux
```bash
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```
You should hear the test sound, and Discord's mic indicator should react if configured correctly.

---

## Key Files

### Windows
- `windows/setup.py` - Installation checker
- `windows/status.py` - Device status
- `windows/route_audio.py` - Audio routing
- `windows/test_audio.py` - Test suite
- `windows/README.md` - Full documentation

### Linux
- `scripts/setup.sh` - Create virtual device
- `scripts/status.sh` - Check device status
- `scripts/route_audio.sh` - Route audio
- `scripts/teardown.sh` - Remove device
- `src/audio_utils.py` - Python utilities

---

## Sample Rate Notes

- **Windows**: Auto-detects VB-Cable's rate (typically 48kHz)
- **Linux**: Fixed at 48kHz (configurable in setup.sh)
- **Resampling**: Both implementations auto-convert if needed

---

## Discord Configuration

### Windows
- Input Device: "CABLE Output (VB-Audio Virtual Cable)"
- Output Device: Your normal speakers

### Linux
- Input Device: "VoiceClone Virtual Microphone"
- Output Device: Your normal speakers

---

## Help

- Run status check: `python windows/status.py` (Windows) or `./scripts/status.sh` (Linux)
- Read troubleshooting section in platform-specific README
- Check [Platform Comparison](PLATFORM_COMPARISON.md) for technical details

---

**Tip**: Bookmark this page for quick reference! 📌
