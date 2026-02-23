# VoiceClone User Testing Guide

This guide explains what end users need to do to confirm that VoiceClone works correctly on their system.

---

## Platform Identification

First, identify your platform:

| Platform | Detection Command | Implementation to Use |
|----------|-------------------|----------------------|
| **Native Windows** | `ver` or check Windows Explorer | VB-Cable (windows/) |
| **Windows + WSL2** | `uname -a` shows "microsoft" | VB-Cable (windows/) |
| **Native Linux** | `uname -a` shows "Linux" (not microsoft) | PulseAudio (scripts/) |

**Note**: WSL2 users must use the Windows implementation, not the Linux scripts.

---

## Windows User Testing Steps

### Prerequisites

1. **Operating System**: Windows 10 or 11
2. **Python**: 3.10 or higher (Windows native Python)
3. **Administrator privileges** (for driver installation)

### Step 1: Install VB-Cable Virtual Audio Driver

**What to do:**
1. Visit https://vb-audio.com/Cable/
2. Download VB-Cable
3. Right-click the installer and select "Run as Administrator"
4. Follow the installation prompts
5. **Restart your computer** (required for the driver to load)

**How to verify it worked:**
- Open Windows Sound Settings (Control Panel → Sound)
- You should see "CABLE Input" and "CABLE Output" in your audio devices
- Or check Device Manager → Sound, video and game controllers

### Step 2: Install Python Dependencies

**Open Command Prompt or PowerShell as Administrator:**

```powershell
cd C:\Users\fromt\voiceclone
pip install -r windows\requirements.txt
```

**What to expect:**
- Download and installation of sounddevice, soundfile, numpy, etc.
- No error messages
- Successfully installed packages listed

### Step 3: Verify VB-Cable Installation

**Run the status check:**

```powershell
python windows\status.py
```

**Expected output:**
```
============================================================
VoiceClone Windows Audio Device Status
============================================================

Detected Platform: Windows
Audio Backend: sounddevice (PortAudio)

Available Input Devices:
  - CABLE Output (VB-Audio Virtual Cable)

Available Output Devices:
  - CABLE Input (VB-Audio Virtual Cable)

============================================================
Status: VB-Cable is installed and detected
============================================================
```

**If you see errors:**
- "CABLE Input/Output not found" → VB-Cable not installed or computer not restarted
- "sounddevice import error" → Dependencies not installed correctly

### Step 4: Test Basic Audio Routing

**Run the test tone:**

```powershell
python windows\route_audio.py --test
```

**What should happen:**
- You hear a 440Hz test tone through your speakers
- No error messages

**If you don't hear sound:**
- Check Windows volume mixer (ensure VB-Cable output is not muted)
- Check your speakers are working normally
- Run `python windows\route_audio.py --list` to see all devices

### Step 5: Configure Discord

**Setup in Discord:**
1. Open Discord
2. Go to **Settings** (gear icon) → **Voice & Video**
3. Under **Input Device**, select **"CABLE Output (VB-Audio Virtual Cable)"**
4. Under **Output Device**, select your normal speakers
5. Click **"Let's Check"** to test your microphone

**What to verify:**
- Discord shows the virtual microphone as an option
- When you run audio routing, Discord's microphone level indicator moves
- You can hear test audio through Discord

### Step 6: Test with Real Audio Files

**Route an actual audio file:**

```powershell
python windows\route_audio.py test_voice_sample.wav
```

**What should happen:**
- Audio file plays through your speakers
- Discord microphone indicator shows activity
- Audio quality is clear, not distorted or garbled

### Step 7: Optional - Test Voice Cloning

If you want to test the full voice cloning feature:

1. **Install qwen-tts** (for local cloning):
   ```powershell
   pip install qwen-tts
   ```

2. **Or use cloud API** (requires DashScope API key):
   ```powershell
   pip install dashscope
   set DASHSCOPE_API_KEY=your-api-key-here
   ```

3. **Run the voice cloning script**:
   ```powershell
   python src\tts_voice_clone.py --mode local --create-profile test_voice_sample.wav --ref-text "test transcript"
   python src\tts_voice_clone.py --mode local --synthesize "Testing voice cloning" --output output.wav
   python windows\route_audio.py output.wav
   ```

**What to verify:**
- Synthesized audio sounds like the reference voice
- Audio quality is clear and intelligible
- No significant latency issues

### Step 8: End-to-End Verification

**Final test in a Discord call:**

1. Join a Discord voice channel with a friend
2. Run: `python windows\route_audio.py output.wav`
3. Ask your friend if they can hear the audio
4. Test multiple times to ensure consistency

**Success criteria:**
✓ Friend hears the audio clearly
✓ Voice quality is acceptable
✓ No dropouts or stuttering
✓ Latency is reasonable (<2 seconds acceptable for testing)

---

## Linux User Testing Steps

### Prerequisites

1. **Operating System**: Ubuntu 20.04+, Fedora 34+, or Arch Linux (native Linux, not WSL)
2. **Audio Server**: PulseAudio OR PipeWire with pipewire-pulse
3. **Python**: 3.10 or higher

### Step 1: Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y pulseaudio pulseaudio-utils pipewire pipewire-pulse jq ffmpeg
```

**Fedora:**
```bash
sudo dnf install -y pulseaudio pulseaudio-utils pipewire pipewire-pulseaudio jq ffmpeg
```

**Arch Linux:**
```bash
sudo pacman -S --noconfirm pulseaudio pulseaudio-utils pipewire pipewire-pulse jq ffmpeg
```

### Step 2: Install Python Dependencies

```bash
cd ~/voiceclone
pip install -r requirements.txt
```

### Step 3: Create Virtual Microphone

```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

**Expected output:**
```
============================================================
VoiceClone Virtual Microphone Setup
============================================================

Detected audio server: pulseaudio
✓ Audio server running

Creating virtual microphone...
✓ Sink created: voiceclone_mic
✓ Monitor source: voiceclone_mic.monitor
✓ Loopback configured

Configuration saved to: config/audio_config.json

============================================================
Setup complete!
============================================================
```

### Step 4: Verify Virtual Microphone

```bash
./scripts/status.sh
```

**Expected output:**
```
============================================================
VoiceClone Virtual Microphone Status
============================================================

Audio Server: pulseaudio
Virtual Microphone: ACTIVE
Sink Name: voiceclone_mic
Sample Rate: 48000 Hz
Monitor Source: voiceclone_mic.monitor
Loopback: CONFIGURED

Capture Devices:
  - voiceclone_mic.monitor (VoiceClone Virtual Microphone)

============================================================
Status: READY
============================================================
```

### Step 5: Test Audio Routing

```bash
# Test with system sound
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

**What should happen:**
- You hear the test sound
- No error messages

### Step 6: Configure Discord

1. Open Discord
2. Go to **Settings** → **Voice & Video**
3. Under **Input Device**, select **"VoiceClone Virtual Microphone"**
4. Click **"Let's Check"** to test
5. Run audio routing and verify the indicator moves

### Step 7: Optional - Test Voice Cloning

```bash
# Install qwen-tts
pip install qwen-tts

# Create voice clone
python src/tts_voice_clone.py --mode local --create-profile test_voice_sample.wav --ref-text "test transcript"

# Test synthesis
python src/tts_voice_clone.py --mode local --synthesize "Testing voice cloning" --output output.wav

# Route to Discord
./scripts/route_audio.sh output.wav
```

### Step 8: End-to-End Verification

Join a Discord voice channel and have a friend verify they can hear the audio from the virtual microphone.

---

## Troubleshooting

### Common Issues

**1. Virtual microphone not appearing in Discord**
- Windows: Restart Discord (it may not detect new devices)
- Linux: Run `./scripts/status.sh` to verify device is active

**2. No sound output**
- Windows: Check Volume Mixer, ensure VB-Cable is not muted
- Linux: Check `pavucontrol` Recording tab

**3. Audio is distorted or garbled**
- Check sample rate (should be 48kHz)
- Recreate virtual device
- Windows: Reinstall VB-Cable
- Linux: Run `./scripts/teardown.sh && ./scripts/setup.sh`

**4. Permission errors**
- Windows: Run Command Prompt/PowerShell as Administrator
- Linux: Check user is in audio group: `groups | grep audio`

**5. Module not found errors**
- Reinstall dependencies: `pip install -r requirements.txt` (or windows/requirements.txt)

---

## Quick Verification Checklist

Use this checklist to confirm VoiceClone works:

### Windows
- [ ] VB-Cable installed and appears in Sound settings
- [ ] `python windows\status.py` shows VB-Cable detected
- [ ] `python windows\route_audio.py --test` produces sound
- [ ] Discord shows "CABLE Output" as an input option
- [ ] Discord microphone test responds to audio routing
- [ ] Voice cloning synthesis produces clear audio (optional)
- [ ] End-to-end test in Discord call successful

### Linux
- [ ] System dependencies installed (pulseaudio, pipewire, jq, ffmpeg)
- [ ] `./scripts/setup.sh` completes without errors
- [ ] `./scripts/status.sh` shows device is ACTIVE and READY
- [ ] `./scripts/route_audio.sh` with test file produces sound
- [ ] Discord shows "VoiceClone Virtual Microphone" as an input option
- [ ] Discord microphone test responds to audio routing
- [ ] Voice cloning synthesis produces clear audio (optional)
- [ ] End-to-end test in Discord call successful

---

## Success Criteria

VoiceClone is confirmed working when:

1. **Virtual device created successfully** - No errors during setup
2. **Audio routing works** - Test audio plays correctly
3. **Discord integration functional** - Virtual microphone appears and responds
4. **Audio quality acceptable** - Clear, intelligible sound with minimal latency
5. **Stable operation** - Works consistently across multiple tests

---

## Platform-Specific Notes

### WSL2 Users
- **Cannot use Linux implementation** - PulseAudio not available in WSL2
- **Must use Windows implementation** - Install and test from Windows Command Prompt/PowerShell
- **Don't run Python scripts from WSL bash** - Use Windows native Python

### Native Linux Users
- Ensure you're on actual Linux, not WSL (check `uname -a`)
- Use the scripts/ directory, not windows/
- May need to configure audio server permissions

### Windows Users
- Administrator privileges required for VB-Cable installation
- Computer restart required after driver installation
- Use Command Prompt or PowerShell, not WSL bash

---

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Run status check: `python windows\status.py` (Windows) or `./scripts/status.sh` (Linux)
3. Review platform-specific documentation in windows/README.md or README.md
4. Check error messages and search for solutions

---

## Next Steps

Once basic functionality is confirmed:
1. Test with various audio files
2. Experiment with voice cloning quality settings
3. Test latency and performance
4. Consider integrating into your application

---

**Testing Complete!** 🎉

If all checklist items are verified, VoiceClone is working correctly on your system.
