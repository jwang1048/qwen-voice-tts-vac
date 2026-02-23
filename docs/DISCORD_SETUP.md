# Discord Integration Guide for VoiceClone

**Version**: 1.0  
**Last Updated**: 2026-04-21  
**Ticket**: #5 - Discord audio routing and configuration

---

## Overview

This guide explains how to configure Discord to use the VoiceClone virtual microphone as input, allowing you to use your cloned voice in Discord voice channels.

---

## Discord Audio Requirements

Discord requires the following audio format for optimal performance:
- **Sample Rate**: 48 kHz (48000 Hz)
- **Format**: 16-bit PCM (s16le)
- **Channels**: Mono (1 channel) or Stereo (2 channels)
- **Latency**: < 100ms preferred

VoiceClone automatically outputs audio in Discord-compatible format (48kHz, 16-bit, mono/stereo).

---

## Platform-Specific Setup

### Windows Setup

#### Prerequisites
1. Install VB-Cable from https://vb-audio.com/Cable/
2. Install Python dependencies:
   ```bash
   pip install sounddevice soundfile numpy
   ```

#### Step-by-Step Configuration

1. **Create Virtual Microphone**
   ```bash
   cd /mnt/c/Users/fromt/Documents/projects/voiceclone
   python src/virtual_mic.py create
   ```
   
   Expected output:
   ```
   Platform: windows
   Strategy: windows_vb_cable
   ✓ Found: CABLE Output (VB-Audio Virtual Cable)
   ✓ Virtual microphone created successfully
   ```

2. **Configure Discord**
   - Open Discord
   - Go to **Settings** (gear icon, bottom-left)
   - Navigate to **Voice & Video**
   - In **Input Device**, select: **CABLE Output (VB-Audio Virtual Cable)**
   - Ensure **Input Volume** is at 100
   - Set **Input Sensitivity** appropriately (automatic mode recommended)

3. **Test the Setup**
   ```bash
   python src/virtual_mic.py test
   ```
   
   In Discord, check the input volume meter (green bar) - you should see it respond to the test tone.

4. **Use VoiceClone**
   ```bash
   python src/main_pipeline.py --mode batch
   ```
   
   Type text and press Enter - your cloned voice should play in Discord.

---

### WSL Setup

#### Prerequisites
1. Windows interop enabled (default in WSL2)
2. VB-Cable installed on Windows host
3. Python with sounddevice on Windows

#### Step-by-Step Configuration

1. **Create Virtual Microphone (from WSL)**
   ```bash
   cd /mnt/c/Users/fromt/Documents/projects/voiceclone
   python src/virtual_mic.py create
   ```
   
   Expected output:
   ```
   Platform: wsl
   Strategy: wsl_windows_bridge
   ✓ Windows VB-Cable is accessible
   ✓ Virtual microphone created successfully
   ```

2. **Configure Discord** (same as Windows setup above)

3. **Test and Use** (same as Windows setup above)

#### Troubleshooting WSL

If you get "Cannot access Windows VB-Cable" error:

**Option 1: Enable Windows Interop**
```powershell
# On Windows, edit %UserProfile%\.wslconfig
[wsl2]
interopEnabled=true
```

**Option 2: Restart WSL**
```powershell
wsl --shutdown
wsl
```

**Option 3: Use PulseAudio** (requires sudo access)
```bash
sudo apt-get install pulseaudio pulseaudio-utils
```

---

### Linux Setup

#### Prerequisites
1. PulseAudio OR PipeWire installed
2. User permissions to create audio devices

#### Step-by-Step Configuration

1. **Install Audio Server**
   
   **Ubuntu/Debian (PulseAudio):**
   ```bash
   sudo apt-get install pulseaudio pulseaudio-utils
   ```
   
   **Fedora/Ubuntu 22.04+ (PipeWire):**
   ```bash
   sudo apt-get install pipewire pipewire-pulseaudio
   ```

2. **Create Virtual Microphone**
   ```bash
   cd ~/voiceclone  # or your project directory
   python src/virtual_mic.py create
   ```
   
   Expected output:
   ```
   Platform: linux
   Strategy: linux_pulseaudio
   ✓ Null sink 'voiceclone_mic' created
   ✓ Loopback module loaded
   ✓ Virtual microphone created successfully
   ```

3. **Configure Discord**
   - Open Discord
   - Go to **Settings** → **Voice & Video**
   - In **Input Device**, select: **VoiceClone Virtual Microphone** or **voiceclone_mic.monitor**
   - Adjust **Input Volume** and **Sensitivity**

4. **Test the Setup**
   ```bash
   python src/virtual_mic.py test
   ```

5. **Use VoiceClone**
   ```bash
   python src/main_pipeline.py --mode batch
   ```

---

## Audio Switching Controls

VoiceClone provides several ways to switch between microphone sources:

### CLI Commands (in main_pipeline.py)

Once the pipeline is running, use these commands:

```
voiceclone> :mic normal    # Switch to normal microphone
voiceclone> :mic clone     # Switch to cloned voice (virtual mic)
voiceclone> :mic mixed     # Mix both inputs
voiceclone> :discord config  # Show Discord setup instructions
voiceclone> :status        # Check current configuration
```

### GUI Control (Optional)

For a visual interface:
```bash
python src/gui_control.py
```

This opens a simple window with buttons to switch between mic modes.

---

## Sample Rate Conversion

VoiceClone automatically handles sample rate conversion to Discord's requirements:

### Conversion Flow
```
TTS Output (22050 Hz) 
    ↓
[Resample to 48000 Hz]
    ↓
[Convert to 16-bit PCM]
    ↓
[Optional: Mono to Stereo]
    ↓
Discord Input (48000 Hz, 16-bit)
```

### Manual Sample Rate Control

If you need to adjust sample rates:
```python
from src.tts_config import TTSConfig

# Create streaming config optimized for Discord
config = TTSConfig.streaming(
    sample_rate=48000,      # Discord's preferred rate
    chunk_size=2048,        # Low latency
    channels=1              # Mono (change to 2 for stereo)
)
```

---

## Discord-Specific Tips

### 1. Input Volume
- Set Discord input volume to 100%
- Adjust gain in VoiceClone config if needed

### 2. Noise Suppression
- Disable Discord's noise suppression (Krisp) when using cloned voice
- VoiceClone handles noise during TTS generation

### 3. Echo Cancellation
- Usually not needed with virtual mic
- Enable only if you hear echo from your speakers

### 4. Audio Quality
- Discord uses Opus codec (48kHz, 16-bit)
- VoiceClone matches this format for best quality

### 5. Latency
- Discord buffer: 20-100ms (auto-adjusted)
- VoiceClone streaming: ~50ms latency
- Total latency: ~150ms (near real-time)

---

## Testing Checklist

Use this checklist to verify your setup:

- [ ] Virtual microphone created successfully
- [ ] Discord can detect the virtual microphone
- [ ] Test tone plays in Discord (audio meter responds)
- [ ] Cloned voice synthesizes and plays in Discord
- [ ] Can switch between normal mic and cloned voice
- [ ] Audio quality is clear and synchronized
- [ ] No echo or feedback loops
- [ ] Latency is acceptable for real-time use

---

## Troubleshooting

### Discord Can't Find Virtual Microphone

**Windows:**
- Verify VB-Cable is installed (check Device Manager)
- Restart Discord after installing VB-Cable
- Check Windows sound settings (Playback > Recording)

**Linux:**
- Verify PulseAudio/ PipeWire is running: `pactl info`
- Check if null sink exists: `pactl list sinks short`
- Restart Discord after creating virtual mic

### Audio Not Playing in Discord

1. Check if virtual mic is active:
   ```bash
   python src/virtual_mic.py status
   ```

2. Verify Discord input device is correct

3. Check Discord input volume meter (should be green)

4. Test with a known-good audio file:
   ```bash
   python src/virtual_mic.py test
   ```

### Poor Audio Quality

1. Ensure sample rate is 48kHz:
   ```bash
   python src/virtual_mic.py status
   ```

2. Check TTS configuration:
   ```python
   config = TTSConfig.streaming(sample_rate=48000)
   ```

3. Increase buffer size if audio is choppy:
   ```python
   config = TTSConfig.streaming(chunk_size=4096)
   ```

### High Latency

1. Reduce chunk size:
   ```python
   config = TTSConfig.streaming(chunk_size=1024)
   ```

2. Use mock mode for testing latency:
   ```bash
   python src/main_pipeline.py --mode batch --tts-mode mock
   ```

---

## Advanced Usage

### Custom Audio Routing

If you need to route audio differently:

**Windows:**
- Use VB-Audio VoiceMeeter (https://vb-audio.com/Voicemeeter/)
- More flexible routing options

**Linux:**
- Use PulseAudio volume control: `pavucontrol`
- Or PipeWire tools: `pw-cli`, `helvum`

### Multiple Discord Accounts

If you need multiple virtual microphones:
```bash
# Create additional virtual mic
python src/virtual_mic.py create --name voiceclone_mic_2
```

### Recording Discord Sessions

To record both your voice and Discord audio:
```bash
# Linux with PulseAudio
pactl load-module module-loopback source=voiceclone_mic.monitor sink=record_sink
```

---

## Summary

✓ Virtual microphone works on Windows, WSL, and Linux  
✓ Discord configuration is straightforward  
✓ Sample rate conversion is automatic  
✓ CLI and GUI controls available for switching  
✓ Latency is acceptable for real-time use  

For issues or questions, refer to the troubleshooting section or check the project documentation.

---

**Next Steps:**
- Try the voice cloning pipeline: `python src/main_pipeline.py --mode batch`
- Create voice profiles from your own recordings
- Experiment with different TTS settings
- Use GUI control for easy switching: `python src/gui_control.py`
