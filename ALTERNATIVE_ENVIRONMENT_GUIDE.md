# Alternative Environment Guide for VoiceClone Testing
**Date**: 2026-04-21
**Worker**: Worker-Echo-833f
**Purpose**: Provide setup instructions for native Windows and native Linux environments

---

## Overview

WSL2 cannot perform end-to-end VoiceClone Discord testing due to fundamental audio limitations. This document provides two alternative environments where full testing is possible:

- **Option A**: Native Windows (recommended for this user - you're already on Windows)
- **Option B**: Native Linux (Ubuntu 22.04/24.04 LTS)

---

## Option A: Native Windows Setup

### Why Native Windows?

You're already running Windows! Running VoiceClone from native Windows Command Prompt or PowerShell gives you:

- ✅ Direct access to VB-Cable virtual audio driver
- ✅ Full Windows audio subsystem (WASAPI/DirectSound)
- ✅ No cross-platform compatibility issues
- ✅ Easy Discord integration
- ✅ Lower latency than WSL bridge

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Windows Version | Windows 10 | Windows 11 |
| Python | 3.8+ | 3.10+ |
| RAM | 4 GB | 8+ GB |
| Processor | 2 cores, 2.0 GHz | 4+ cores, 3.0+ GHz |
| Microphone | USB or 3.5mm | High-quality USB |
| Internet | 100 Mbps (cloud TTS) | 1 Gbps (cloud TTS) |

### Installation Steps

#### Step 1: Install VB-Cable Virtual Audio Driver (5 minutes)

**Download:**
1. Visit: https://vb-audio.com/Cable/
2. Click "Download VB-CABLE"
3. Save: `VBCable_Setup_x64.exe` (recommended for 64-bit Windows)

**Install:**
1. Right-click `VBCable_Setup_x64.exe`
2. Select "Run as administrator"
3. Follow installation prompts
4. **Restart your computer** (required!)

**Verify Installation:**

Method A - Windows Sound Settings:
```
1. Press Win + I (Settings)
2. Go to System → Sound
3. Check "Output" for "CABLE Input (VB-Audio Virtual Cable)"
4. Check "Input" for "CABLE Output (VB-Audio Virtual Cable)"
```

Method B - Device Manager:
```
1. Press Win + X → Device Manager
2. Expand "Sound, video and game controllers"
3. Look for "VB-Audio Cable"
```

Method C - Python Script (from project):
```powershell
cd C:\Users\fromt\voiceclone
python windows\status.py
```

**Troubleshooting:**
- If devices don't appear: Restart computer (driver requires restart)
- If still missing: Reinstall as Administrator
- Check Device Manager for yellow exclamation marks (driver errors)

#### Step 2: Install Python Dependencies (3 minutes)

**Open Command Prompt or PowerShell:**

```powershell
# Navigate to project directory
cd C:\Users\fromt\voiceclone

# Install Python dependencies
pip install -r windows\requirements.txt
```

**Or install manually:**
```powershell
pip install sounddevice soundfile numpy requests httpx
```

**What these packages do:**
- `sounddevice`: Real-time audio I/O with WASAPI support
- `soundfile`: Audio file reading/writing (WAV, FLAC, OGG, MP3)
- `numpy`: Audio data manipulation and resampling
- `requests`: HTTP requests for cloud TTS
- `httpx`: Modern HTTP client for cloud TTS

**Verify Installation:**
```powershell
pip list
# Should show: sounddevice, soundfile, numpy, requests, httpx
```

#### Step 3: Verify VB-Cable Setup (2 minutes)

**Run the setup checker:**
```powershell
python windows\setup.py
```

**Expected output includes:**
- Windows version and compatibility
- List of all audio devices
- VB-Cable status (should show as available)
- Recommended audio API (WASAPI)

**Or run the detailed status checker:**
```powershell
python windows\status.py
```

**Expected sections:**
- ✓ System information
- ✓ Audio API status (WASAPI should be available)
- ✓ Complete device listing
- ✓ VB-Cable detected
- ✓ Usage recommendations

#### Step 4: Test Audio Routing (1 minute)

**Generate and play a test tone:**
```powershell
python windows\route_audio.py --test
```

**Expected result:** You should hear a 440Hz tone through speakers, and if Discord is open with "CABLE Output" selected as input, you should see the microphone indicator react.

**Test with an audio file:**
```powershell
python windows\route_audio.py path\to\audio.wav
```

**Loop an audio file:**
```powershell
python windows\route_audio.py path\to\background.mp3 --loop
# Press Ctrl+C to stop
```

**List available output devices:**
```powershell
python windows\route_audio.py --list
```

#### Step 5: Configure Discord (2 minutes)

**In Discord Desktop Application:**

1. Open Discord
2. Click Settings (⚙️) in bottom-left
3. Go to "Voice & Video" under "App Settings"
4. Under "Input Device", select: **"CABLE Output (VB-Audio Virtual Cable)"**
5. Set "Input Volume" to 100%
6. Click "Let's Check" to test
7. Play a test tone (from Step 4) and verify the microphone indicator moves

**Verification Checklist:**
- [ ] Discord detects "CABLE Output" as an input device
- [ ] Microphone test passes (green bar moves when audio plays)
- [ ] Audio is clear without distortion
- [ ] Volume level is appropriate (not too quiet, not clipping)

### Quick Reference Commands (Native Windows)

```powershell
# Verify environment
python --version
pip list

# Check VB-Cable status
python windows\status.py

# Test audio routing
python windows\route_audio.py --test

# Route audio file
python windows\route_audio.py file.wav

# Route with specific device
python windows\route_audio.py file.wav --device "CABLE Input"

# Enable verbose output
python windows\route_audio.py file.wav --verbose

# Create voice profile (see main guide for details)
python src\tts_voice_clone.py --mode local --create-profile voice.wav --ref-text "transcript"

# Run interactive pipeline
python src\main_pipeline.py --mode batch
```

---

## Option B: Native Linux Setup

### Why Native Linux?

If you prefer Linux or need to test in a Linux environment:

- ✅ Native PulseAudio/PipeWire support
- ✅ Full Linux audio stack (ALSA, JACK, etc.)
- ✅ Open-source audio tools
- ✅ Direct kernel module access
- ✅ No Windows compatibility layers

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Distribution | Ubuntu 20.04 | Ubuntu 22.04/24.04 LTS |
| Python | 3.8 | 3.10+ |
| RAM | 4 GB | 8+ GB |
| Processor | 2 cores, 2.0 GHz | 4+ cores, 3.0+ GHz |
| Storage | 10 GB free | 20+ GB free |
| Audio Hardware | Any ALSA-compatible | Dedicated audio interface |
| Microphone | USB or 3.5mm | High-quality USB |

### Recommended Distributions

| Distribution | PulseAudio | PipeWire | Status |
|--------------|------------|----------|--------|
| Ubuntu 22.04 LTS | ✅ Native | ✅ Available | ✅ Recommended |
| Ubuntu 24.04 LTS | ⚠️ Default PipeWire | ✅ Default | ✅ Recommended |
| Fedora 38+ | ⚠️ Deprecated | ✅ Default | ✅ Recommended |
| Debian 12 (Bookworm) | ✅ Native | ✅ Available | ✅ Recommended |
| Arch Linux (Rolling) | ✅ Available | ✅ Default | ⚠️ Advanced |

**Recommended**: Ubuntu 22.04 LTS or Ubuntu 24.04 LTS (long-term support, well-tested)

### Installation Steps

#### Step 1: Install System Dependencies (5 minutes)

**Ubuntu/Debian:**
```bash
# Update package lists
sudo apt-get update

# Install required system packages
sudo apt-get install -y \
    build-essential \
    git \
    curl \
    wget \
    python3 \
    python3-pip \
    python3-venv \
    ffmpeg \
    jq \
    sox \
    alsa-utils \
    pulseaudio \
    pulseaudio-utils \
    pulseaudio-module-loopback \
    pavucontrol \
    pipewire \
    pipewire-pulse \
    pipewire-alsa \
    wireplumber \
    libpulse-dev \
    libasound2-dev
```

**Fedora:**
```bash
# Update package lists
sudo dnf update

# Install required system packages
sudo dnf install -y \
    gcc \
    git \
    curl \
    wget \
    python3 \
    python3-pip \
    python3-devel \
    ffmpeg \
    jq \
    sox \
    alsa-utils \
    pulseaudio \
    pulseaudio-utils \
    pipewire \
    pipewire-pulseaudio \
    pipewire-alsa \
    wireplumber \
    pulseaudio-libs-devel \
    alsa-lib-devel
```

**Arch Linux:**
```bash
# Update package lists
sudo pacman -Syu

# Install required system packages
sudo pacman -S --needed \
    base-devel \
    git \
    curl \
    wget \
    python \
    python-pip \
    ffmpeg \
    jq \
    sox \
    alsa-utils \
    pulseaudio \
    pulseaudio-jack \
    pavucontrol \
    pipewire \
    pipewire-pulse \
    pipewire-alsa \
    wireplumber
```

#### Step 2: Load ALSA Loopback Module (2 minutes)

**Load the module:**
```bash
sudo modprobe snd-aloop
```

**Verify module is loaded:**
```bash
lsmod | grep snd_aloop
lsmod | grep snd_pcm
```

**Check loopback devices:**
```bash
arecord -l
aplay -l
# Should show "Loopback: PCM (loopback)" devices
```

**Automatic loading on boot:**
```bash
sudo tee /etc/modules-load.d/snd-aloop.conf > /dev/null << 'EOF'
snd-aloop
EOF

# Verify configuration
cat /etc/modules-load.d/snd-aloop.conf
```

#### Step 3: Set Up Audio Server (5 minutes)

**Option A: PulseAudio (Traditional)**

Start PulseAudio:
```bash
pulseaudio --start --log-target=syslog

# Verify PulseAudio is running
pulseaudio --check
echo $?  # Should be 0
```

Load required modules:
```bash
# Load loopback module for virtual routing
pactl load-module module-loopback \
    sink=voiceclone_mic \
    source=voiceclone_mic.monitor

# Verify modules are loaded
pactl list modules | grep loopback
```

Create PulseAudio configuration:
```bash
mkdir -p ~/.config/pulse

cat > ~/.config/pulse/voiceclone.conf << 'EOF'
#!/usr/bin/pulseaudio -nF

# Load null sink for virtual microphone
load-module module-null-sink sink_name=voiceclone_mic \
    sink_properties=device.description="VoiceClone Virtual Microphone"

# Load loopback to make sink available as capture device
load-module module-loopback source=voiceclone_mic.monitor

# Set default sink (optional)
set-default-sink voiceclone_mic
EOF
```

Restart PulseAudio:
```bash
pulseaudio --kill
pulseaudio --start --file ~/.config/pulse/voiceclone.conf

# Verify
pactl list sinks | grep voiceclone_mic
```

**Option B: PipeWire (Modern, Recommended for Ubuntu 24.04+)**

Start PipeWire services:
```bash
systemctl --user enable --now pipewire
systemctl --user enable --now pipewire-pulse
systemctl --user enable --now pipewire-alsa
systemctl --user enable --now wireplumber

# Verify services are running
systemctl --user status pipewire
systemctl --user status pipewire-pulse
systemctl --user status wireplumber
```

Create virtual sink configuration:
```bash
mkdir -p ~/.config/pipewire/pipewire.conf.d

cat > ~/.config/pipewire/pipewire.conf.d/voiceclone.conf << 'EOF'
# VoiceClone Virtual Microphone Configuration
context.modules = [
    {   name = libpipewire-module-null-sink
        args = {
            sink.name = "voiceclone_mic"
            node.name = "VoiceClone Virtual Microphone"
            node.description = "VoiceClone Virtual Microphone"
        }
    }
]
EOF
```

Restart PipeWire:
```bash
systemctl --user restart pipewire pipewire-pulse

# Verify PipeWire is running
systemctl --user status pipewire
```

#### Step 4: Verify Audio Server (1 minute)

**For PulseAudio:**
```bash
# Check PulseAudio version
pulseaudio --version

# List available sinks
pactl list sinks

# List available sources
pactl list sources

# Check for VoiceClone virtual mic
pactl list sinks | grep "VoiceClone Virtual Microphone"
pactl list sources | grep "VoiceClone Virtual Microphone"
```

**For PipeWire:**
```bash
# Check PipeWire version
pipewire --version

# List available nodes (sinks/sources)
pw-cli ls Node

# Check for VoiceClone virtual mic
pw-cli ls Node | grep voiceclone_mic
pw-cli ls Node | grep "VoiceClone Virtual Microphone"
```

#### Step 5: Install Python Dependencies (3 minutes)

**Create virtual environment:**
```bash
cd ~/voiceclone
python3 -m venv venv
source venv/bin/activate
```

**Install Python dependencies:**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Required Python Packages:**

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | >= 1.21.0 | Audio data manipulation |
| sounddevice | >= 0.4.6 | Real-time audio I/O |
| soundfile | >= 0.12.1 | Audio file I/O |
| qwen-tts | latest | Local TTS (Option A) |
| dashscope | >= 1.14.0 | Cloud TTS (Option B) |
| scipy | >= 1.7.0 | Audio processing |
| requests | >= 2.26.0 | HTTP requests (cloud TTS) |

**Verify installation:**
```bash
pip list
# Should show: numpy, sounddevice, soundfile, requests, httpx
```

#### Step 6: Test Audio Routing (2 minutes)

**Test with a system sound:**
```bash
# Ubuntu
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

# Fedora (different path)
./scripts/route_audio.sh /usr/share/sounds/freedesktop/stereo/complete.oga

# Custom file
./scripts/route_audio.sh ~/test_audio.wav
```

**Expected result:** Audio plays through speakers and virtual microphone

#### Step 7: Configure Discord (2 minutes)

**Install Discord:**

Ubuntu/Debian (.deb):
```bash
wget https://discord.com/api/download?platform=linux&format=deb -O discord.deb
sudo dpkg -i discord.deb
sudo apt-get install -f  # Fix missing dependencies if any
discord --version
```

Fedora (.rpm):
```bash
wget https://discord.com/api/download?platform=linux&format=rpm -O discord.rpm
sudo dnf install -y discord.rpm
discord --version
```

Arch Linux (AUR):
```bash
# Install yay AUR helper (if not already installed)
sudo pacman -S --needed base-devel git
git clone https://aur.archlinux.org/yay.git
cd yay
makepkg -si

# Install Discord via yay
yay -S discord
discord --version
```

**Configure Discord:**

1. Launch Discord: `discord`
2. Click Settings (⚙️) in bottom-left
3. Go to "Voice & Video" under "App Settings"
4. Under "Input Device", select: **"VoiceClone Virtual Microphone"** or **"voiceclone_mic.monitor"**
5. Set "Input Volume" to 100%
6. Click "Let's Check" to test
7. Play a test sound and verify the microphone indicator moves

### Quick Reference Commands (Native Linux)

```bash
# Verify environment
python3 --version
pip list

# Check audio servers
pactl list sinks    # PulseAudio
pw-cli ls Node      # PipeWire

# Load ALSA loopback
sudo modprobe snd-aloop
lsmod | grep snd_aloop

# Test audio routing
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

# Create virtual microphone
./scripts/setup.sh

# Check virtual mic status
./scripts/status.sh

# Record voice sample
python3 src/record_voice.py --duration 15 --output voice.wav

# Create voice profile
python3 src/tts_voice_clone.py --mode local --create-profile voice.wav --ref-text "transcript"

# Run interactive pipeline
python3 src/main_pipeline.py --mode batch
```

---

## Platform Comparison

| Feature | Native Windows | Native Linux | WSL2 (Current) |
|---------|----------------|--------------|----------------|
| **Virtual Device** | VB-Cable driver | PulseAudio null sink | ❌ None |
| **Audio API** | WASAPI/DirectSound | PulseAudio/ALSA | ❌ None |
| **Microphone Access** | ✅ Direct | ✅ Direct | ❌ None |
| **Speaker Access** | ✅ Direct | ✅ Direct | ❌ None |
| **Discord Integration** | ✅ Native | ✅ Native | ❌ N/A |
| **Setup Complexity** | Low | Moderate | N/A |
| **Latency** | Low (~10-30ms) | Low (~10-50ms) | N/A |
| **Recommended for User** | ✅ Yes (you're on Windows) | ✅ Alternative | ❌ No |

---

## Next Steps

1. **Choose your environment:**
   - If you're on Windows (you are): Use Option A (Native Windows)
   - If you prefer Linux: Use Option B (Native Linux)

2. **Follow the setup steps** for your chosen environment

3. **Proceed to Step 3** - Test Available Components in Current Environment

---

## Cross-References

- **ENVIRONMENT_LIMITATIONS_REPORT.md**: WSL2 limitations documented
- **WSL_TO_NATIVE_MIGRATION_GUIDE.md**: Detailed Linux migration guide
- **SETUP.md**: General project setup instructions
- **windows/VB_CABLE_SETUP.md**: Detailed VB-Cable installation
- **windows/README.md**: Windows virtual microphone guide

**Next**: Step 3 - Test Available Components in Current Environment
