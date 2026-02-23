# WSL Audio Setup Guide

## Overview

This guide explains how to set up the virtual microphone for VoiceClone on Windows Subsystem for Linux (WSL). WSL requires special audio handling since it doesn't have native audio support.

## Prerequisites

- Windows 10/11 with WSL2 installed
- Ubuntu or other WSL2 distribution
- Python 3.8+ on both Windows and WSL
- Administrator access (for VB-Cable installation)

## Quick Start (5 Minutes)

### Option 1: Windows Python Bridge (Recommended)

This is the simplest method and works reliably.

1. **Install VB-Cable on Windows**
   ```
   1. Download from https://vb-audio.com/Cable/
   2. Run installer as Administrator
   3. Restart your computer
   ```

2. **Install Windows Python dependencies**
   ```powershell
   # From Windows Command Prompt or PowerShell
   pip install sounddevice soundfile numpy
   ```

3. **Verify VB-Cable on Windows**
   ```powershell
   python windows/setup.py
   ```

4. **Install WSL Python dependencies**
   ```bash
   # From WSL terminal
   pip install soundfile numpy scipy
   ```

5. **Create virtual microphone**
   ```bash
   python src/virtual_mic.py create
   ```

6. **Test the setup**
   ```bash
   python tests/test_tts_virtual_mic.py --verbose
   ```

7. **Configure Discord**
   - Open Discord → Settings → Voice & Video
   - Input Device: Select "CABLE Output (VB-Audio Virtual Cable)"

✅ Done! Your WSL VoiceClone can now output to Discord.

---

### Option 2: PulseAudio TCP Bridge (Advanced)

This method provides lower latency but requires more complex setup.

#### Step 1: Install PulseAudio on WSL

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install pulseaudio pulseaudio-utils pulseaudio-equalizer

# Verify installation
pactl --version
```

#### Step 2: Configure PulseAudio for WSL

Edit `/etc/pulse/default.pa`:

```bash
sudo nano /etc/pulse/default.pa
```

Add these lines at the end:

```
### WSL Audio Bridge Configuration
load-module module-native-protocol-tcp auth-ip-acl=127.0.0.1
load-module module-null-sink sink_name=voiceclone_mic sink_properties=device.description="VoiceClone Virtual Microphone"
```

#### Step 3: Install PulseAudio on Windows (Optional)

You can install PulseAudio on Windows or use a bridge tool:

**Option A: PulseAudio for Windows**
```
1. Download from https://www.freedesktop.org/wiki/Software/PulseAudio/Ports/Windows/Support/
2. Extract to C:\pulseaudio
3. Configure to accept TCP connections
```

**Option B: Use audio bridge tools**
- VB-Cable (already installed)
- VB-Audio VoiceMeeter

#### Step 4: Start PulseAudio on WSL

```bash
# Start PulseAudio server
pulseaudio --start

# Create null sink
pactl load-module module-null-sink sink_name=voiceclone_mic

# Verify
pactl list sinks short
```

#### Step 5: Test PulseAudio Bridge

```bash
# Test audio routing
echo "Test" | festival --tts  # or use your TTS

# Route to sink
aplay -D pulse:voiceclone_mic test.wav
```

---

## Troubleshooting

### Common Issues

#### Issue 1: "sounddevice not available" on WSL

**Problem:** WSL can't access PortAudio directly

**Solution:** Use Windows Python bridge (Option 1)
```bash
# The system automatically detects WSL and uses Windows Python
python src/virtual_mic.py status
# Should show: Strategy: wsl_windows_bridge
```

#### Issue 2: VB-Cable not found on Windows

**Problem:** VB-Cable driver not installed or not recognized

**Solution:**
```powershell
# From Windows
python windows/setup.py

# If not found:
# 1. Reinstall VB-Cable as Administrator
# 2. Restart computer
# 3. Run setup.py again
```

#### Issue 3: Audio not reaching Discord

**Problem:** VB-Cable configured but Discord doesn't receive audio

**Solution:**
1. Test audio output:
```bash
python src/virtual_mic.py test
```

2. Check Discord settings:
   - Input Device: "CABLE Output (VB-Audio Virtual Cable)"
   - Input Sensitivity: Auto or manual (adjust if too quiet)

3. Verify VB-Cable is working:
```powershell
# From Windows
python windows/route_audio.py --test
```

#### Issue 4: File I/O errors in WSL

**Problem:** Can't access Windows files from WSL

**Solution:**
```bash
# Check if Windows mount is accessible
ls /mnt/c/Users/

# If not, check WSL mount configuration:
# In /etc/wsl.conf (create if not exists):
[automount]
enabled = true
options = "metadata"
```

#### Issue 5: High latency with Windows Python bridge

**Problem:** Audio takes 1-2 seconds to reach Discord

**Solution:**
- This is normal for file-based routing (~50-100ms)
- For lower latency, use PulseAudio TCP bridge (Option 2)
- Or use streaming instead of file I/O (future enhancement)

#### Issue 6: PulseAudio server won't start on WSL

**Problem:** `pulseaudio --start` fails

**Solution:**
```bash
# Check for existing processes
ps aux | grep pulseaudio
killall pulseaudio

# Check log
cat ~/.pulse.log

# Try with verbose output
pulseaudio --start -vvvv
```

#### Issue 7: Windows interop not working (cmd.exe won't run)

**Problem:** WSL cannot execute Windows commands, strategy falls back to PulseAudio

**Symptoms:**
- `cmd.exe` not found or fails to execute
- System detects: `Strategy: wsl_pulseaudio_tcp` instead of `wsl_windows_bridge`
- Error: "Failed to call Windows Python for audio routing"

**Solution:**

**Option 1: Enable WSL Interop via wslconfig**
```powershell
# On Windows, create or edit %UserProfile%\.wslconfig
# File content:
[wsl2]
interopEnabled=true
appendWindowsPath=true
```

**Option 2: Enable from PowerShell**
```powershell
# Ensure WSL2 is the default version
wsl --set-default-version 2

# Restart WSL for changes to take effect
wsl --shutdown
```

**Option 3: Verify interop is enabled in WSL**
```bash
# Check if cmd.exe is accessible
cmd.exe /c echo "WSL Interop is working"

# If this fails, you may need to reinstall WSL
wsl --unregister Ubuntu  # Replace Ubuntu with your distro name
wsl --install -d Ubuntu
```

**Option 4: Manual Python Bridge**
If interop cannot be enabled, manually route audio:
```bash
# From WSL, save audio to file
python -c "import numpy as np; np.save('/mnt/c/tmp/audio.npy', np.sin(np.linspace(0, 10, 48000*2)))"

# From Windows PowerShell, play to VB-Cable
cd C:\path\to\voiceclone
python windows/route_audio.py C:\tmp\audio.npy
```

---

## Configuration Files

### WSL Config: `/etc/pulse/default.pa`

```
### Default PulseAudio configuration for WSL

### Load audio drivers
load-module module-alsa-card device_id="0" name="onboard"
load-module module-alsa-sink device_id="0" name="onboard"
load-module module-alsa-source device_id="0" name="onboard"

### Network access for Windows bridge
load-module module-native-protocol-tcp auth-ip-acl=127.0.0.1

### VoiceClone virtual microphone
load-module module-null-sink sink_name=voiceclone_mic sink_properties=device.description="VoiceClone Virtual Microphone"

### Loopback for capture
load-module module-loopback source=voiceclone_mic.monitor
```

### VoiceClone Config: `config/audio_config.json`

```json
{
  "sink_name": "CABLE Input",
  "sample_rate": 48000,
  "format": "float32",
  "channels": 2,
  "audio_server": "WASAPI",
  "platform": "wsl",
  "strategy": "wsl_windows_bridge",
  "status": "active"
}
```

---

## Performance Tuning

### Optimizing Windows Python Bridge

1. **Reduce latency:**
```bash
# Use smaller audio chunks
export PYTHONBUFFERED=1
```

2. **Optimize file I/O:**
```python
# In virtual_mic.py, consider using /dev/shm for temp files
# (RAM disk, faster I/O)
temp_file = "/dev/shm/voiceclone_temp.wav"
```

3. **Preload libraries:**
```bash
# Preload Windows Python libraries at startup
python -c "import sounddevice, soundfile"
```

### Optimizing PulseAudio TCP Bridge

1. **Configure buffer size:**
```
# In /etc/pulse/daemon.conf
default-fragments = 8
default-fragment-size-msec = 10
```

2. **Enable real-time scheduling:**
```bash
# Add user to audio group
sudo usermod -aG audio $USER
```

3. **Use PIPEWIRE instead** (if supported):
```bash
# PipeWire provides lower latency
sudo apt install pipewire pipewire-pulse
```

---

## Advanced Topics

### Accessing WSL Audio from Windows

If you want Windows applications to access WSL audio:

```bash
# Use PulseAudio TCP to expose WSL audio
pactl load-module module-native-protocol-tcp auth-ip-acl=0.0.0.0

# Then from Windows, configure audio device to point to WSL IP
```

### Multiple Virtual Microphones

To create multiple virtual microphones:

```python
# In virtual_mic.py, customize sink names
vm = VirtualMicrophone(config_path="config/audio_config_2.json")
vm.create()
```

### Automatic Startup on WSL

Add to `~/.bashrc` or `~/.zshrc`:

```bash
# Auto-start VoiceClone virtual mic on WSL login
if command -v python &> /dev/null; then
    python /path/to/voiceclone/src/virtual_mic.py create
fi
```

---

## Testing and Validation

### Test Windows VB-Cable

```powershell
# From Windows PowerShell
python windows/setup.py
python windows/route_audio.py --test
```

### Test WSL Bridge

```bash
# From WSL
python src/virtual_mic.py status
python tests/test_tts_virtual_mic.py --verbose
```

### Test Discord Integration

1. Join a Discord voice channel
2. Run test tone:
```bash
python src/virtual_mic.py test
```
3. Ask friends if they can hear the tone

---

## Getting Help

### Check System Status

```bash
# Platform detection
python -c "from src.virtual_mic import PlatformDetection; print(PlatformDetection.detect_platform())"

# Audio strategy
python -c "from src.virtual_mic import PlatformDetection; print(PlatformDetection.get_audio_strategy())"

# Full status
python src/virtual_mic.py status
```

### Debug Mode

```bash
# Enable verbose output
python src/virtual_mic.py create -v

# Check audio servers
pactl --version
pipewire --version
```

### Cleanup and Reset

```bash
# Remove virtual microphone
python src/virtual_mic.py teardown

# Force cleanup
python src/cleanup.py force-cleanup

# Reset all configuration
rm -rf config/audio_config.json
```

---

## Comparison: Windows Bridge vs PulseAudio TCP

| Feature | Windows Bridge | PulseAudio TCP |
|---------|---------------|----------------|
| Setup Difficulty | Easy (5 min) | Hard (30 min) |
| Latency | 50-100ms | 5-20ms |
| CPU Usage | Low (Windows) | Medium (WSL) |
| Reliability | Very High | Medium |
| Dependencies | VB-Cable | PulseAudio + Bridge |
| WSL Native | No | Yes |

**Recommendation:** Start with Windows Bridge, use PulseAudio TCP if you need lower latency.

---

## Next Steps

1. ✅ Complete setup using this guide
2. ✅ Test with `python tests/test_tts_virtual_mic.py`
3. ✅ Configure Discord input device
4. ✅ Set up persistence: `python src/persist.py setup`
5. ✅ Read full documentation: `README.md`

---

## References

- **VB-Cable:** https://vb-audio.com/Cable/
- **PulseAudio on WSL:** https://github.com/microsoft/WSL/issues/4432
- **WSL Audio Issues:** https://github.com/microsoft/WSL/issues/4432
- **VoiceClone Docs:** README.md
- **Windows Setup:** windows/README.md

---

## Version History

- **v1.0** (2024) - Initial WSL setup guide with Windows Python bridge
- **v1.1** (2024) - Added PulseAudio TCP bridge instructions
- **v1.2** (2024) - Added troubleshooting section and performance tuning
