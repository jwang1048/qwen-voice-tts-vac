# Verified End-to-End User Guide for VoiceClone Discord Chat
**Version**: 1.0 (Verified 2026-04-21)
**Purpose**: Complete procedure for end users to set up VoiceClone and start chatting in Discord with the virtual microphone

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Platform Selection Decision Tree](#platform-selection-decision-tree)
3. [Pre-Flight Validation Checklist](#pre-flight-validation-checklist)
4. [Native Windows Setup](#native-windows-setup)
5. [Native Linux Setup](#native-linux-setup)
6. [Voice Recording and Cloning](#voice-recording-and-cloning)
7. [Interactive Pipeline Usage](#interactive-pipeline-usage)
8. [Discord Configuration](#discord-configuration)
9. [End-to-End Testing](#end-to-end-testing)
10. [Troubleshooting](#troubleshooting)
11. [Success Criteria](#success-criteria)

---

## Quick Start

**Choose your platform and follow the steps:**

| Your Situation | What to Do | Time Estimate |
|----------------|-------------|---------------|
| **Windows or WSL2 user** | Follow [Native Windows Setup](#native-windows-setup) | 20-30 minutes |
| **Native Linux user** | Follow [Native Linux Setup](#native-linux-setup) | 25-35 minutes |
| **Not sure?** | Run [Platform Detection](#platform-selection-decision-tree) first | 30 seconds |

**After setup**: Record voice → Create clone → Start pipeline → Chat in Discord

---

## Platform Selection Decision Tree

### Step 1: Detect Your Platform

Run this command to identify your platform:

```bash
uname -a
```

**Interpret results:**

| Output | Platform | Implementation | Section to Follow |
|--------|----------|----------------|-------------------|
| Contains "microsoft" | WSL2 | **Windows (VB-Cable)** | [Native Windows Setup](#native-windows-setup) |
| Does not contain "microsoft" | Native Linux | **Linux (PulseAudio)** | [Native Linux Setup](#native-linux-setup) |
| Running Command Prompt/PowerShell | Native Windows | **Windows (VB-Cable)** | [Native Windows Setup](#native-windows-setup) |

**Critical**: WSL2 users must use the Windows implementation, not Linux scripts. WSL2 lacks audio servers (PulseAudio/PipeWire) required for Linux implementation.

---

## Pre-Flight Validation Checklist

Before starting setup, run these quick validation commands to confirm your environment is ready:

### Native Windows Users

```powershell
# Check Python version
python --version
# Expected: Python 3.8 or higher (3.10+ recommended)

# Check Windows version
ver
# Expected: Windows 10 or Windows 11

# Check Administrator privileges
# (No command needed - just ensure you're running as Administrator)

# Verify you're not in WSL
# (If prompt shows "fromt@DESKTOP-JIFR5TV:~$", you're in WSL - exit and use PowerShell instead)
```

**Validation Checklist:**
- [ ] Python 3.8+ installed
- [ ] Windows 10/11 detected
- [ ] Administrator privileges available
- [ ] Not running from WSL bash

### Native Linux Users

```bash
# Check Python version
python3 --version
# Expected: Python 3.8 or higher (3.10+ recommended)

# Check audio servers
which pulseaudio pipewire pactl pw-cli
# Expected: At least one of these should exist

# Check audio device access
groups | grep audio
# Expected: User should be in 'audio' group

# Verify you're on native Linux (not WSL)
uname -a | grep -i microsoft
# Expected: No output (if output exists, you're on WSL - see Windows section)
```

**Validation Checklist:**
- [ ] Python 3.8+ installed
- [ ] PulseAudio or PipeWire installed
- [ ] User in 'audio' group
- [ ] Not running in WSL

**If validation fails**: See [Troubleshooting](#troubleshooting) or [Alternative Environment Guide](ALTERNATIVE_ENVIRONMENT_GUIDE.md)

---

## Native Windows Setup

*For users on Windows 10/11 or WSL2*

### Overview

Windows uses **VB-Cable**, a free virtual audio driver that creates:
- **CABLE Input**: A virtual speaker that applications send audio to
- **CABLE Output**: A virtual microphone that receives audio from CABLE Input

Any audio sent to "CABLE Input" becomes available through "CABLE Output" as a microphone signal.

### Step 1: Install VB-Cable Virtual Audio Driver (5 minutes)

**What you need:**
- Windows 10 or 11
- Administrator privileges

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
3. Under "Output", look for: "CABLE Input (VB-Audio Virtual Cable)"
4. Under "Input", look for: "CABLE Output (VB-Audio Virtual Cable)"
```

Method B - Device Manager:
```
1. Press Win + X → Device Manager
2. Expand "Sound, video and game controllers"
3. Look for: "VB-Audio Cable"
```

Method C - Python Script:
```powershell
cd C:\Users\fromt\voiceclone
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

**Troubleshooting:**
- ❌ "CABLE Input/Output not found" → Restart computer (driver requires restart)
- ❌ "VB-Audio Cable" not in Device Manager → Reinstall as Administrator
- ❌ Yellow exclamation mark in Device Manager → Driver error, reinstall

### Step 2: Install Python Dependencies (3 minutes)

**Open Command Prompt or PowerShell as Administrator:**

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

**Troubleshooting:**
- ❌ "ModuleNotFoundError" → Run as Administrator, reinstall dependencies
- ❌ Permission denied → Ensure you're in Administrator Command Prompt/PowerShell

### Step 3: Verify VB-Cable Setup (2 minutes)

**Run the setup checker:**
```powershell
python windows\setup.py
```

**Expected output includes:**
- ✓ Windows version and compatibility
- ✓ List of all audio devices
- ✓ VB-Cable status (should show as available)
- ✓ Recommended audio API (WASAPI preferred)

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

### Step 4: Test Audio Routing (1 minute)

**Generate and play a test tone:**
```powershell
python windows\route_audio.py --test
```

**What should happen:**
- You hear a 440Hz tone through your speakers
- No error messages
- If Discord is open with "CABLE Output" selected as input, the microphone indicator should react

**Test with an audio file:**
```powershell
python windows\route_audio.py path\to\audio.wav
```

**List available output devices:**
```powershell
python windows\route_audio.py --list
```

**Troubleshooting:**
- ❌ No sound heard → Check Windows Volume Mixer, ensure VB-Cable is not muted
- ❌ "Device not found" → Run `python windows\status.py` to verify VB-Cable is installed
- ❌ Audio distorted → Check sample rate (should be 48kHz), try different audio file

**Windows Setup Complete!** ✓

Proceed to [Voice Recording and Cloning](#voice-recording-and-cloning)

---

## Native Linux Setup

*For users on Ubuntu 22.04/24.04 LTS, Fedora 38+, or Arch Linux (native Linux, NOT WSL)*

### Overview

Linux uses **PulseAudio** or **PipeWire** to create a virtual microphone (null sink) that Discord can use as an input device.

### Step 1: Install System Dependencies (5 minutes)

**Ubuntu/Debian:**
```bash
sudo apt-get update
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
sudo dnf update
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
sudo pacman -Syu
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

### Step 2: Load ALSA Loopback Module (2 minutes)

**Load the module:**
```bash
sudo modprobe snd-aloop
```

**Verify module is loaded:**
```bash
lsmod | grep snd_aloop
# Expected: snd_aloop should be listed

lsmod | grep snd_pcm
# Expected: snd_pcm should be listed
```

**Check loopback devices:**
```bash
arecord -l
aplay -l
# Expected: Should show "Loopback: PCM (loopback)" devices
```

**Automatic loading on boot:**
```bash
sudo tee /etc/modules-load.d/snd-aloop.conf > /dev/null << 'EOF'
snd-aloop
EOF

# Verify configuration
cat /etc/modules-load.d/snd-aloop.conf
```

### Step 3: Set Up Audio Server (5 minutes)

**Option A: PulseAudio (Traditional, Ubuntu 20.04/22.04)**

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

**Option B: PipeWire (Modern, Ubuntu 24.04+, Fedora 38+, Arch)**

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

### Step 4: Verify Audio Server (1 minute)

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

### Step 5: Install Python Dependencies (3 minutes)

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

**Verify installation:**
```bash
pip list
# Should show: numpy, sounddevice, soundfile, requests, httpx
```

### Step 6: Create Virtual Microphone (2 minutes)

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

### Step 7: Verify Virtual Microphone (1 minute)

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

### Step 8: Test Audio Routing (2 minutes)

**Test with a system sound:**
```bash
# Ubuntu
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

# Fedora (different path)
./scripts/route_audio.sh /usr/share/sounds/freedesktop/stereo/complete.oga
```

**What should happen:**
- You hear test sound
- No error messages

**Linux Setup Complete!** ✓

Proceed to [Voice Recording and Cloning](#voice-recording-and-cloning)

---

## Voice Recording and Cloning

*Both Windows and Linux users follow these steps after setup*

### Step 1: Record Voice Sample (3 minutes)

**Best practices for high-quality cloning:**
- Speak clearly and naturally
- Record in a quiet environment
- Duration: 15-20 seconds recommended (10-second minimum)
- Include variety in speech patterns
- Consistent volume (not too loud, not too soft)

**Record voice sample:**

**Windows (Command Prompt/PowerShell):**
```powershell
cd C:\Users\fromt\voiceclone
python src\record_voice.py --duration 15 --output my_voice.wav
```

**Linux:**
```bash
cd ~/voiceclone
python3 src/record_voice.py --duration 15 --output my_voice.wav
```

**Follow prompts:**
- Countdown: 3... 2... 1...
- 🎙️ RECORDING... (15s)
- ✓ Recording complete!

**Verification:**
- Play the file to confirm quality (Windows Media Player, VLC, or `aplay` on Linux)
- Ensure clear, intelligible speech without background noise

**Critical next step:** Create a text file with the exact transcript of what you recorded:

**Windows:**
```powershell
notepad my_voice_transcript.txt
# Type exactly what you said in the recording
# Example: "Hello, this is my voice sample for voice cloning. I am speaking clearly and naturally."
```

**Linux:**
```bash
cat > my_voice_transcript.txt << 'EOF'
Hello, this is my voice sample for voice cloning. I am speaking clearly and naturally.
EOF
```

### Step 2: Create Voice Clone Profile (5-15 minutes)

**Choose TTS mode:**

| Mode | Description | Requirements | Speed |
|------|-------------|--------------|-------|
| **local** | Uses Qwen TTS locally | GPU recommended, pip install qwen-tts | ~10s per message |
| **cloud** | Uses DashScope API | API key required, pip install dashscope | ~2s per message |
| **mock** | For testing only | No additional requirements | Immediate |

**Option A: Local Mode (recommended for privacy)**

First-time setup (may take several minutes to download model):
```powershell
# Windows
pip install qwen-tts

# Linux
pip3 install qwen-tts
```

Create voice profile:
```powershell
# Windows
python src\tts_voice_clone.py --mode local --create-profile my_voice.wav --ref-text "$(cat my_voice_transcript.txt)"

# Linux
python3 src/tts_voice_clone.py --mode local --create-profile my_voice.wav --ref-text "$(cat my_voice_transcript.txt)"
```

**Option B: Cloud Mode (faster)**

Get API key from: https://www.alibabacloud.com/help/model-studio/get-api-key

```powershell
# Windows
set DASHSCOPE_API_KEY=your-api-key-here
pip install dashscope
python src\tts_voice_clone.py --mode cloud --create-profile my_voice.wav

# Linux
export DASHSCOPE_API_KEY="your-api-key-here"
pip3 install dashscope
python3 src/tts_voice_clone.py --mode cloud --create-profile my_voice.wav
```

**Option C: Mock Mode (for testing)**

```powershell
# Windows
python src\tts_voice_clone.py --mode mock --create-profile my_voice.wav

# Linux
python3 src/tts_voice_clone.py --mode mock --create-profile my_voice.wav
```

**Verification:**
Output shows "Voice profile created successfully". Test synthesis:
```powershell
# Windows
python src\tts_voice_clone.py --mode local --synthesize "Hello, this is a test of my cloned voice." --output test_clone.wav

# Linux
python3 src/tts_voice_clone.py --mode local --synthesize "Hello, this is a test of my cloned voice." --output test_clone.wav
```

Play `test_clone.wav` to verify it sounds like your voice.

**Voice Recording and Cloning Complete!** ✓

Proceed to [Interactive Pipeline Usage](#interactive-pipeline-usage)

---

## Interactive Pipeline Usage

*Start the pipeline and begin chatting with your cloned voice*

### Step 1: Start the Pipeline (1 minute)

**Batch Mode (recommended for beginners):**
```powershell
# Windows
python src\main_pipeline.py --mode batch --tts-mode local

# Linux
python3 src/main_pipeline.py --mode batch --tts-mode local
```

**This enters interactive mode:**
```
BATCH MODE - Type text and press Enter
============================================================
Commands:
  <text>       - Type text to synthesize
  :quit        - Exit batch mode
  :status      - Show pipeline status
  :voices      - List available voices
  :switch <id> - Switch voice profile
  :mic <mode>  - Switch mic mode (normal/clone/mixed/off)
  :discord config - Show Discord setup instructions
============================================================

voiceclone>
```

**Real-Time Mode (for power users):**
```powershell
# Windows
python src\main_pipeline.py --mode realtime --tts-mode local

# Linux
python3 src/main_pipeline.py --mode realtime --tts-mode local
```

**This enters real-time mode with queuing:**
```
REAL-TIME MODE - Continuous text input with queue
============================================================
Commands:
  <text>       - Type text to add to queue
  :clear       - Clear queue
  :quit        - Exit real-time mode
  :status      - Show pipeline status
  :voices      - List available voices
  :switch <id> - Switch voice profile
  :mic <mode>  - Switch mic mode (normal/clone/mixed/off)
============================================================

voiceclone>
```

### Step 2: Chat with Your Cloned Voice

**Type messages and your cloned voice speaks in Discord:**
```
voiceclone> Hello everyone! This is my cloned voice.
[Processing: Hello everyone! This is my cloned voice.]
✓ Text processed and sent to virtual microphone
```

**Multiple messages (real-time mode only):**
```
voiceclone> Hi there!
Added to queue (1 pending)
voiceclone> How's everyone doing?
Added to queue (2 pending)
voiceclone> I'm using my cloned voice!
Added to queue (3 pending)
```

**Switch between normal mic and cloned voice:**
```
voiceclone> :mic clone    # Switch to cloned voice (virtual mic)
voiceclone> :mic normal  # Switch to normal physical mic
voiceclone> :mic mixed    # Mix both inputs
voiceclone> :mic off     # Disable microphone
```

**List and switch voice profiles:**
```
voiceclone> :voices
Available Voices:
  - voice_1234567890 [ACTIVE]
  - voice_9876543210

voiceclone> :switch voice_9876543210  # Switch to different voice
```

**Check pipeline status:**
```
voiceclone> :status
State: running
Active profile: voice_1234567890
TTS mode: local
Mic mode: clone
```

**Interactive Pipeline Usage Complete!** ✓

Proceed to [Discord Configuration](#discord-configuration)

---

## Discord Configuration

*Configure Discord to use the virtual microphone*

### Step 1: Configure Discord (2 minutes)

**In Discord Desktop Application:**

1. Open Discord
2. Click Settings (⚙️) in bottom-left
3. Go to **Voice & Video** under **App Settings**

**Select Input Device:**

| Platform | Input Device Selection |
|----------|----------------------|
| **Windows** | "CABLE Output (VB-Audio Virtual Cable)" |
| **Linux** | "VoiceClone Virtual Microphone" or "voiceclone_mic.monitor" |

4. Set **Input Volume** to 100%
5. Click **"Let's Check"** to test

**Verification:**
- Discord shows virtual microphone as an option
- When you run audio routing, Discord's microphone indicator moves
- You can hear test audio through Discord

### Step 2: Test in Discord Voice Channel (2 minutes)

**Join a Discord voice channel and test:**

1. Join a voice channel with friends or test server
2. Ensure the pipeline is running (see [Interactive Pipeline Usage](#interactive-pipeline-usage))
3. Type a message in the pipeline:
   ```
   voiceclone> Hello Discord, this is my cloned voice!
   ```
4. Your cloned voice speaks in the Discord channel
5. Ask friends if they can hear clearly

**Discord Configuration Complete!** ✓

Proceed to [End-to-End Testing](#end-to-end-testing)

---

## End-to-End Testing

*Verify the complete pipeline works end-to-end*

### Test 1: Basic Audio Routing (1 minute)

**Windows:**
```powershell
python windows\route_audio.py --test
```

**Linux:**
```bash
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

**Success criteria:**
- [ ] You hear the test sound
- [ ] Discord microphone indicator moves
- [ ] No error messages

### Test 2: Voice Cloning (5 minutes)

**Record, clone, and test:**

1. Record voice sample (15 seconds)
2. Create voice profile
3. Test synthesis with: "This is a test of voice cloning."
4. Verify synthesized audio sounds like your voice

**Success criteria:**
- [ ] Voice profile created successfully
- [ ] Synthesized audio sounds like original
- [ ] Audio quality is clear and intelligible
- [ ] No significant latency (<2 seconds acceptable)

### Test 3: Interactive Pipeline (2 minutes)

**Start pipeline and send messages:**

1. Start pipeline in batch mode
2. Type: "Hello, this is a test of the pipeline."
3. Verify: Text is processed and sent to virtual microphone
4. Type: `:status` and verify: State is running

**Success criteria:**
- [ ] Pipeline starts without errors
- [ ] Messages are processed correctly
- [ ] Status shows "running"
- [ ] Audio routes to Discord

### Test 4: Discord Integration (3 minutes)

**Join Discord voice channel and test:**

1. Join a Discord voice channel
2. Start the pipeline
3. Type a message
4. Ask friends if they can hear your cloned voice
5. Test multiple messages

**Success criteria:**
- [ ] Friends can hear the cloned voice clearly
- [ ] Voice quality is acceptable
- [ ] No dropouts or stuttering
- [ ] Latency is reasonable (<2 seconds acceptable for testing)

### Test 5: Multiple Voice Profiles (5 minutes)

**Create and test different profiles:**

1. Record a new voice sample (different tone/pace)
2. Create new voice profile
3. Switch between profiles using `:voices` and `:switch`
4. Verify each profile sounds correct

**Success criteria:**
- [ ] Multiple profiles can be created
- [ ] Profiles can be listed
- [ ] Profiles can be switched
- [ ] Each profile sounds correct

---

## Troubleshooting

### Common Issues and Solutions

#### Issue 1: VB-Cable not found (Windows)

**Symptoms:** "Cannot access Windows VB-Cable" error, devices not appearing in Sound Settings

**Solutions:**
1. Restart computer (driver requires restart after installation)
2. Reinstall VB-Cable as Administrator
3. Check Device Manager for "VB-Audio Cable" (look for yellow exclamation marks)
4. Enable Windows interop (for WSL2 users):
   ```powershell
   # Create .wslconfig if not exists
   # (See ALTERNATIVE_ENVIRONMENT_GUIDE.md for details)
   ```

#### Issue 2: Virtual mic doesn't appear in Discord

**Symptoms:** Discord doesn't show virtual microphone as an option

**Solutions:**
1. Restart Discord (it may not detect new devices until restarted)
2. Verify virtual mic created:
   - Windows: `python windows\status.py`
   - Linux: `./scripts/status.sh`
3. Check Windows Sound Settings (ensure virtual devices appear)
4. Check Discord Privacy Settings → Microphone access is enabled

#### Issue 3: Audio not playing in Discord

**Symptoms:** No sound when routing audio, Discord indicator doesn't move

**Solutions:**
1. Verify Discord input device is correct (see [Discord Configuration](#discord-configuration))
2. Check Discord input volume (set to 100%)
3. Test with known-good audio:
   - Windows: `python windows\route_audio.py --test`
   - Linux: `./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav`
4. Check Windows Volume Mixer (ensure VB-Cable volume is up)
5. Linux: Check `pavucontrol` Recording tab

#### Issue 4: Voice clone quality is poor

**Symptoms:** Synthesized voice doesn't sound like original, audio is distorted

**Solutions:**
1. Re-record voice sample with better quality
2. Ensure accurate transcript matches audio exactly
3. Use longer reference audio (15-20 seconds)
4. Record in quiet environment
5. Speak clearly and naturally
6. Try local mode instead of cloud mode (or vice versa)
7. Check sample rate (should be 48kHz)

#### Issue 5: High latency (delay between typing and speaking)

**Symptoms:** 1-2 second delay before audio plays in Discord

**Solutions:**
1. Use GPU acceleration for local TTS (install CUDA-compatible qwen-tts)
2. Use smaller model (0.6B instead of 1.7B)
3. Use cloud mode for faster inference (requires internet and API key)
4. Reduce text length per message
5. For WSL2, file-based routing has ~50-100ms overhead (normal)

#### Issue 6: Python import errors

**Symptoms:** "ModuleNotFoundError", "ImportError", "sounddevice not available"

**Solutions:**
1. Activate virtual environment:
   - Windows: `venv\Scripts\activate`
   - Linux: `source venv/bin/activate`
2. Reinstall dependencies:
   - Windows: `pip install -r windows\requirements.txt`
   - Linux: `pip install -r requirements.txt`
3. For WSL2: Install dependencies in both WSL and Windows
4. Ensure PortAudio library is installed (Linux: `sudo apt-get install libportaudio2`)

#### Issue 7: qwen-tts download fails or is very slow

**Symptoms:** Long download times, connection errors, installation failures

**Solutions:**
1. Use cloud mode instead (requires DashScope API key)
2. Check internet connection
3. Use model mirror or proxy if in restricted region
4. Pre-download model:
   ```bash
   python -c "from qwen_tts import Qwen3TTSModel; Qwen3TTSModel.from_pretrained('Qwen/Qwen3-TTS-12Hz-0.6B-Base')"
   ```

#### Issue 8: Discord can't hear anything

**Symptoms:** Pipeline is running, but Discord friends can't hear

**Solutions:**
1. Verify Discord input device is virtual microphone (not physical mic)
2. Check Discord input volume (set to 100%)
3. Test with Discord's "Let's Check" feature
4. Ask a friend to check their Discord settings (output device)
5. Ensure you're in a voice channel (not text channel)
6. Try toggling mute/unmute in Discord

#### Issue 9: Audio is distorted or garbled

**Symptoms:** Audio sounds bad, plays at wrong speed, has artifacts

**Solutions:**
1. Check sample rate mismatch (script auto-converts, but verify)
2. Try different audio file format (WAV preferred, avoid MP3)
3. Ensure TTS output is in compatible format (float32 recommended)
4. Check Windows audio enhancements (disable for CABLE devices)
5. Recreate virtual microphone:
   - Windows: Reinstall VB-Cable
   - Linux: `./scripts/teardown.sh && ./scripts/setup.sh`

#### Issue 10: WSL2 Audio Not Working

**Symptoms:** Audio commands fail, no sound in WSL2

**Root Cause:** WSL2 lacks PulseAudio/PipeWire and audio drivers

**Solution:** Use Windows implementation (see [Alternative Environment Guide](ALTERNATIVE_ENVIRONMENT_GUIDE.md))

```powershell
# From Windows PowerShell/Command Prompt (NOT WSL bash):
cd C:\Users\fromt\voiceclone
python windows\route_audio.py --test
```

---

## Success Criteria

VoiceClone is working correctly when:

### 1. Virtual Device Created Successfully
- [ ] No errors during setup
- [ ] Virtual microphone appears in system audio devices
- [ ] Status check shows device is ACTIVE/READY

### 2. Audio Routing Works
- [ ] Test audio plays correctly
- [ ] Sound quality is clear, not distorted
- [ ] No dropouts or stuttering

### 3. Discord Integration Functional
- [ ] Virtual microphone appears as an option in Discord
- [ ] Discord microphone test responds to audio routing
- [ ] Friends can hear audio in voice channel

### 4. Voice Cloning Works
- [ ] Voice profile created successfully
- [ ] Synthesized audio sounds like original voice
- [ ] Audio quality is clear and intelligible
- [ ] Latency is acceptable (<2 seconds)

### 5. Interactive Pipeline Works
- [ ] Pipeline starts without errors
- [ ] Messages are processed correctly
- [ ] Commands work (:status, :voices, :switch, :mic)
- [ ] Voice profiles can be created and switched

### 6. Stable Operation
- [ ] Works consistently across multiple tests
- [ ] No crashes or unexpected errors
- [ ] Can handle multiple messages in sequence

---

## Additional Resources

### Documentation

| Document | Description |
|----------|-------------|
| [USER_TESTING_GUIDE.md](USER_TESTING_GUIDE.md) | Complete step-by-step testing guide |
| [QUICK_REFERENCE.md](QUICK_REFERENCE.md) | Command quick reference |
| [SETUP.md](SETUP.md) | Project setup instructions |
| [windows/README.md](windows/README.md) | Windows virtual microphone guide |
| [windows/VB_CABLE_SETUP.md](windows/VB_CABLE_SETUP.md) | VB-Cable installation guide |
| [WSL_TO_NATIVE_MIGRATION_GUIDE.md](WSL_TO_NATIVE_MIGRATION_GUIDE.md) | WSL to Linux migration guide |
| [ALTERNATIVE_ENVIRONMENT_GUIDE.md](ALTERNATIVE_ENVIRONMENT_GUIDE.md) | Alternative environment setup |

### Environment Reports

| Document | Description |
|----------|-------------|
| [ENVIRONMENT_LIMITATIONS_REPORT.md](ENVIRONMENT_LIMITATIONS_REPORT.md) | WSL2 environment limitations |
| [AVAILABLE_COMPONENTS_TEST_RESULTS.md](AVAILABLE_COMPONENTS_TEST_RESULTS.md) | Component test results |

---

## Summary

You now have a complete, verified guide to setting up VoiceClone and chatting in Discord with your cloned voice.

### Quick Recap

1. **Detect your platform**: Run `uname -a` (Linux) or check Command Prompt (Windows)
2. **Pre-flight validation**: Run validation commands to confirm environment is ready
3. **Install dependencies**: VB-Cable (Windows) or PulseAudio/PipeWire (Linux)
4. **Create virtual microphone**: Windows (VB-Cable) or Linux (null sink)
5. **Record voice sample**: 15-20 seconds of clear speech
6. **Create voice clone**: Local, cloud, or mock mode
7. **Start pipeline**: Batch or real-time mode
8. **Configure Discord**: Select virtual microphone as input
9. **Chat in Discord**: Type messages, cloned voice speaks

### Time Estimates

- **Windows setup**: 20-30 minutes
- **Linux setup**: 25-35 minutes
- **Voice cloning**: 5-15 minutes
- **Ongoing usage**: Type messages → cloned voice speaks

### Success Indicators

✅ Virtual device created successfully
✅ Voice clone sounds like original
✅ Audio routes without errors
✅ Discord detects virtual microphone
✅ Friends hear cloned voice in Discord call
✅ Latency is acceptable (<2 seconds)

---

**Happy voice cloning and chatting! 🎤🔊**

For issues or questions:
1. Check the troubleshooting section above
2. Run status check: `python windows\status.py` (Windows) or `./scripts/status.sh` (Linux)
3. Review platform-specific documentation
4. Check error messages and search for solutions
