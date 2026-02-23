# VoiceClone - Quick Testing Checklist

## Platform Detection

First, determine your platform:

```bash
# Run this command
uname -a
```

- **Contains "microsoft"** → You're on WSL2 → Use **Windows** implementation
- **Does not contain "microsoft"** → You're on native Linux → Use **Linux** implementation

---

## Windows Testing Checklist (including WSL2)

### Pre-Installation Check
- [ ] You have Windows 10 or 11
- [ ] You have Administrator privileges
- [ ] You have Python 3.10+ installed

### Step 1: Install VB-Cable
- [ ] Downloaded from https://vb-audio.com/Cable/
- [ ] Ran installer as Administrator
- [ ] Restarted computer

**Verify:** Open Windows Sound Settings → Look for "CABLE Input" and "CABLE Output"

### Step 2: Install Dependencies
Open **Command Prompt or PowerShell** (NOT WSL bash):

```powershell
cd C:\Users\fromt\voiceclone
pip install -r windows\requirements.txt
```

- [ ] No error messages
- [ ] All packages installed successfully

### Step 3: Check Status
```powershell
python windows\status.py
```

- [ ] Output shows "VB-Cable is installed and detected"
- [ ] Lists CABLE Input and CABLE Output devices

### Step 4: Test Audio
```powershell
python windows\route_audio.py --test
```

- [ ] You hear a test tone through speakers
- [ ] No errors

### Step 5: Configure Discord
- [ ] Open Discord Settings → Voice & Video
- [ ] Input Device: "CABLE Output (VB-Audio Virtual Cable)"
- [ ] Click "Let's Check"
- [ ] Mic indicator moves when routing audio

### Step 6: End-to-End Test
- [ ] Join Discord voice channel
- [ ] Run: `python windows\route_audio.py test_voice_sample.wav`
- [ ] Friend can hear the audio clearly

---

## Linux Testing Checklist (Native Linux only)

### Pre-Installation Check
- [ ] You are on native Linux (not WSL2)
- [ ] You have Python 3.10+ installed
- [ ] You have sudo access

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

- [ ] No error messages
- [ ] All packages installed

### Step 2: Install Python Dependencies
```bash
cd ~/voiceclone
pip install -r requirements.txt
```

- [ ] No error messages
- [ ] All packages installed

### Step 3: Create Virtual Microphone
```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

- [ ] Output shows "Setup complete!"
- [ ] No errors
- [ ] Sink created: voiceclone_mic

### Step 4: Check Status
```bash
./scripts/status.sh
```

- [ ] Status: READY
- [ ] Virtual Microphone: ACTIVE
- [ ] Loopback: CONFIGURED

### Step 5: Test Audio
```bash
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

- [ ] You hear the test sound
- [ ] No errors

### Step 6: Configure Discord
- [ ] Open Discord Settings → Voice & Video
- [ ] Input Device: "VoiceClone Virtual Microphone"
- [ ] Click "Let's Check"
- [ ] Mic indicator moves when routing audio

### Step 7: End-to-End Test
- [ ] Join Discord voice channel
- [ ] Run: `./scripts/route_audio.sh test_voice_sample.wav`
- [ ] Friend can hear the audio clearly

---

## Quick Test Summary

### Windows Quick Test (5 minutes)
```powershell
# Open Command Prompt (NOT WSL bash)
cd C:\Users\fromt\voiceclone
python windows\status.py        # Check device
python windows\route_audio.py --test  # Test sound
```

✅ **If you hear sound:** Basic functionality confirmed!

### Linux Quick Test (5 minutes)
```bash
cd ~/voiceclone
./scripts/setup.sh              # Create device
./scripts/status.sh             # Check status
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav  # Test sound
```

✅ **If you hear sound:** Basic functionality confirmed!

---

## Troubleshooting Quick Fixes

### Windows Issues

**VB-Cable not found:**
- Restart computer
- Reinstall VB-Cable as Administrator

**No sound in Discord:**
- Restart Discord
- Check Windows Volume Mixer
- Verify "CABLE Output" selected as input

**Import errors:**
```powershell
pip install --upgrade -r windows\requirements.txt
```

### Linux Issues

**Device not appearing:**
```bash
./scripts/teardown.sh
./scripts/setup.sh
```

**pactl not found:**
```bash
sudo apt-get install pulseaudio-utils
```

**Audio garbled:**
- Check sample rate (should be 48kHz)
- Recreate device

---

## Success Indicators

### If VoiceClone is working, you should see:

**Windows:**
- ✅ VB-Cable devices in Windows Sound settings
- ✅ `python windows\status.py` shows detected devices
- ✅ Test tone plays clearly
- ✅ Discord shows "CABLE Output" as input option
- ✅ Friend can hear audio in Discord call

**Linux:**
- ✅ `./scripts/setup.sh` completes successfully
- ✅ `./scripts/status.sh` shows READY status
- ✅ Test sound plays clearly
- ✅ Discord shows "VoiceClone Virtual Microphone" as input option
- ✅ Friend can hear audio in Discord call

---

## Next Steps (Optional)

If basic tests pass, you can test voice cloning:

**Windows:**
```powershell
pip install qwen-tts
python src\tts_voice_clone.py --mode local --create-profile test_voice_sample.wav --ref-text "test"
python src\tts_voice_clone.py --mode local --synthesize "Hello world" --output test.wav
python windows\route_audio.py test.wav
```

**Linux:**
```bash
pip install qwen-tts
python src/tts_voice_clone.py --mode local --create-profile test_voice_sample.wav --ref-text "test"
python src/tts_voice_clone.py --mode local --synthesize "Hello world" --output test.wav
./scripts/route_audio.sh test.wav
```

---

## Documentation Reference

For detailed instructions:
- **USER_TESTING_GUIDE.md** - Complete step-by-step guide
- **README.md** - Full project documentation
- **QUICK_REFERENCE.md** - Command quick reference
- **windows/README.md** - Windows-specific guide

---

## Final Verification

**To confirm VoiceClone works:**

1. ✅ Virtual audio device created successfully
2. ✅ Test audio plays without errors
3. ✅ Discord detects and uses virtual microphone
4. ✅ Audio quality is clear and intelligible
5. ✅ End-to-end test in Discord call successful

**All checked?** VoiceClone is working! 🎉

---

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review detailed guides in the repository
3. Ensure you're using the correct implementation for your platform
4. Run status check for diagnostics: `python windows\status.py` (Windows) or `./scripts/status.sh` (Linux)

---

**Remember:**
- **WSL2 users** must use Windows implementation (Command Prompt/PowerShell)
- **Native Linux users** use Linux implementation (bash terminal)
- **Windows users** use Windows implementation (Command Prompt/PowerShell)

Don't mix implementations!
