# WSL-to-Native Linux Migration Guide

**Purpose**: This document provides detailed requirements for migrating the VoiceClone project from WSL to native Linux to enable real integration testing.

---

## Why Migration is Required

### WSL Limitations

Windows Subsystem for Linux (WSL) cannot support end-to-end audio integration testing due to fundamental architectural constraints:

| Component | WSL Status | Native Linux Required |
|-----------|------------|----------------------|
| PulseAudio | ❌ Not available | ✅ Required for virtual mic |
| PipeWire | ❌ Not available | ✅ Required for virtual mic |
| Real Microphone Access | ❌ Not available | ✅ Required for voice recording |
| PortAudio/sounddevice | ❌ Limited support | ✅ Required for audio I/O |
| Discord Desktop App | ❌ Not available | ✅ Required for integration testing |
| ALSA Loopback Module | ❌ Not available | ✅ Required for audio routing |
| Kernel-level Audio Drivers | ❌ Not available | ✅ Required for low-latency routing |

### Why These Limitations Matter

1. **No Audio Server**: WSL lacks PulseAudio/PipeWire, which are required to create virtual audio devices
2. **No Microphone Access**: WSL cannot access physical microphones, preventing voice recording
3. **No Discord**: Discord desktop application only runs natively, not in WSL
4. **No Kernel Modules**: WSL cannot load Linux kernel modules like `snd-aloop` needed for audio loopback

**Conclusion**: Integration testing (Ticket #7) **cannot** proceed in WSL. Migration to native Linux is mandatory.

---

## Target Platform Specifications

### Recommended Distributions

The following Linux distributions are recommended for VoiceClone:

| Distribution | Version | PulseAudio | PipeWire | Status |
|--------------|---------|------------|----------|--------|
| **Ubuntu** | 22.04 LTS or later | ✅ Native | ✅ Available | ✅ Recommended |
| **Ubuntu** | 24.04 LTS | ⚠️ Default PipeWire | ✅ Default | ✅ Recommended |
| **Fedora** | 38 or later | ⚠️ Deprecated | ✅ Default | ✅ Recommended |
| **Debian** | 12 (Bookworm) | ✅ Native | ✅ Available | ✅ Recommended |
| **Arch Linux** | Rolling | ✅ Available | ✅ Default | ⚠️ Advanced |

**Recommended**: Ubuntu 22.04 LTS or Ubuntu 24.04 LTS (long-term support, well-tested)

### Minimum Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores, 2.0 GHz | 4+ cores, 3.0+ GHz |
| RAM | 4 GB | 8+ GB |
| Storage | 10 GB free | 20+ GB free |
| Audio Hardware | Any ALSA-compatible sound card | Dedicated audio interface |
| Network | 100 Mbps (for cloud TTS) | 1 Gbps (for cloud TTS) |
| Microphone | USB or 3.5mm | High-quality USB microphone |

---

## System Dependencies

### Core Operating System

#### Ubuntu/Debian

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

#### Fedora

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

#### Arch Linux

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

### Python Dependencies

```bash
# Create virtual environment (recommended)
cd /path/to/voiceclone
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### Required Python Packages

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | >= 1.21.0 | Audio data manipulation |
| sounddevice | >= 0.4.6 | Real-time audio I/O |
| soundfile | >= 0.12.1 | Audio file I/O |
| qwen-tts | latest | Local TTS (Option A) |
| dashscope | >= 1.14.0 | Cloud TTS (Option B) |
| scipy | >= 1.7.0 | Audio processing |
| requests | >= 2.26.0 | HTTP requests (cloud TTS) |

---

## Audio Server Setup

### Option A: PulseAudio (Traditional)

#### Installation

```bash
# Ubuntu/Debian
sudo apt-get install -y pulseaudio pulseaudio-utils pulseaudio-module-loopback

# Fedora
sudo dnf install -y pulseaudio pulseaudio-utils

# Arch Linux
sudo pacman -S pulseaudio pulseaudio-jack
```

#### Configuration

1. **Start PulseAudio Service**

```bash
# Start PulseAudio in system mode (for virtual devices)
pulseaudio --start --log-target=syslog

# Verify PulseAudio is running
pulseaudio --check
echo $?  # Should be 0
```

2. **Load Required Modules**

```bash
# Load loopback module for virtual routing
pactl load-module module-loopback \
    sink=voiceclone_mic \
    source=voiceclone_mic.monitor

# Verify modules are loaded
pactl list modules | grep loopback
```

3. **Create Configuration**

```bash
# Create PulseAudio configuration directory
mkdir -p ~/.config/pulse

# Create custom configuration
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

4. **Restart PulseAudio**

```bash
# Stop PulseAudio
pulseaudio --kill

# Start PulseAudio with custom config
pulseaudio --start --file ~/.config/pulse/voiceclone.conf

# Verify
pactl list sinks | grep voiceclone_mic
```

#### Verification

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

---

### Option B: PipeWire (Modern, Recommended)

#### Installation

```bash
# Ubuntu 24.04+ (PipeWire is default)
sudo apt-get install -y pipewire pipewire-pulse pipewire-alsa wireplumber

# Ubuntu 22.04 (needs manual installation)
sudo apt-get install -y pipewire pipewire-pulse pipewire-alsa wireplumber
sudo systemctl --user disable pulseaudio.service
sudo systemctl --user --now disable pulseaudio.socket
systemctl --user enable --now pipewire pipewire-pulse pipewire-alsa wireplumber

# Fedora (PipeWire is default)
sudo dnf install -y pipewire pipewire-pulseaudio pipewire-alsa wireplumber

# Arch Linux (PipeWire is default)
sudo pacman -S pipewire pipewire-pulse pipewire-alsa wireplumber
```

#### Configuration

1. **Start PipeWire Services**

```bash
# Start PipeWire and related services
systemctl --user enable --now pipewire
systemctl --user enable --now pipewire-pulse
systemctl --user enable --now pipewire-alsa
systemctl --user enable --now wireplumber

# Verify services are running
systemctl --user status pipewire
systemctl --user status pipewire-pulse
systemctl --user status wireplumber
```

2. **Create Virtual Sink Configuration**

```bash
# Create PipeWire configuration directory
mkdir -p ~/.config/pipewire/pipewire.conf.d

# Create virtual sink configuration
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

3. **Restart PipeWire**

```bash
# Restart PipeWire to apply configuration
systemctl --user restart pipewire pipewire-pulse

# Verify PipeWire is running
systemctl --user status pipewire
```

#### Verification

```bash
# Check PipeWire version
pipewire --version

# List available nodes (sinks/sources)
pw-cli ls Node

# Check for VoiceClone virtual mic
pw-cli ls Node | grep voiceclone_mic
pw-cli ls Node | grep "VoiceClone Virtual Microphone"
```

---

## Kernel Module Requirements

### snd-aloop (ALSA Loopback)

The `snd-aloop` kernel module is required for creating virtual audio devices via ALSA.

#### Loading the Module

```bash
# Load the module
sudo modprobe snd-aloop

# Verify module is loaded
lsmod | grep snd_aloop
lsmod | grep snd_pcm

# Check loopback devices
arecord -l
aplay -l
# Should show "Loopback: PCM (loopback)" devices
```

#### Automatic Loading on Boot

```bash
# Create module configuration
cat > /etc/modules-load.d/snd-aloop.conf << 'EOF'
snd-aloop
EOF

# Verify configuration
cat /etc/modules-load.d/snd-aloop.conf
```

---

## Discord Installation

### Native Linux Discord

#### Ubuntu/Debian

```bash
# Download Discord from official website
wget https://discord.com/api/download?platform=linux&format=deb -O discord.deb

# Install Discord
sudo dpkg -i discord.deb

# Fix missing dependencies (if any)
sudo apt-get install -f

# Verify installation
discord --version
```

#### Fedora

```bash
# Download Discord from official website
wget https://discord.com/api/download?platform=linux&format=rpm -O discord.rpm

# Install Discord
sudo dnf install -y discord.rpm

# Verify installation
discord --version
```

#### Arch Linux (via AUR)

```bash
# Install yay AUR helper (if not already installed)
sudo pacman -S --needed base-devel git
git clone https://aur.archlinux.org/yay.git
cd yay
makepkg -si

# Install Discord via yay
yay -S discord

# Verify installation
discord --version
```

### Discord Flatpak (Alternative)

```bash
# Install Flatpak (if not already installed)
sudo apt-get install flatpak  # Ubuntu/Debian
sudo dnf install flatpak      # Fedora
sudo pacman -S flatpak        # Arch Linux

# Add Flathub repository
flatpak remote-add --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo

# Install Discord
flatpak install flathub com.discordapp.Discord

# Run Discord
flatpak run com.discordapp.Discord
```

### Discord Configuration

1. **Launch Discord**

```bash
discord
```

2. **Navigate to Settings**

- Click the gear icon (⚙️) in the bottom left
- Go to "Voice & Video" under "App Settings"

3. **Configure Input Device**

- Under "Input Device", select "VoiceClone Virtual Microphone"
- Click "Let's Check" to test the microphone
- Speak while the test is running - verify the volume meter moves
- Adjust "Input Volume" if needed (default: 100%)

4. **Configure Output Device** (Optional)

- Under "Output Device", select your speaker/headphones
- Test by clicking "Let's Check" for output

---

## Project Migration Steps

### 1. Copy Project Files

```bash
# From WSL, copy project to native Linux
# Option A: Using scp (from Windows PowerShell)
scp -r /mnt/c/Users/fromt/voiceclone user@linux-host:/home/user/

# Option B: Using git (if project is in version control)
git clone <repository_url> /home/user/voiceclone

# Option C: Using rsync
rsync -avz /mnt/c/Users/fromt/voiceclone/ user@linux-host:/home/user/voiceclone/
```

### 2. Install Dependencies

```bash
cd /home/user/voiceclone

# Install system dependencies (see sections above)
# For Ubuntu:
sudo apt-get install -y pulseaudio pulseaudio-utils pulseaudio-module-loopback \
    ffmpeg jq sox alsa-utils python3 python3-pip python3-venv

# Install Python dependencies
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Install TTS Backend

#### Option A: Local Qwen TTS

```bash
# Install qwen-tts
pip install -U qwen-tts

# Verify installation
python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"
```

#### Option B: Cloud DashScope API

```bash
# Install dashscope
pip install dashscope

# Set API key (replace with your actual key)
export DASHSCOPE_API_KEY="your_api_key_here"

# Add to .bashrc for persistence
echo 'export DASHSCOPE_API_KEY="your_api_key_here"' >> ~/.bashrc

# Verify installation
python3 -c "import dashscope; print('OK')"
```

### 4. Setup Virtual Microphone

```bash
# Run setup script
./scripts/setup.sh

# Verify setup
./scripts/status.sh

# Expected output:
# - Virtual microphone created
# - Audio routing configured
# - Device status: Active
```

### 5. Test Audio Routing

```bash
# Test with sample audio file
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

# Verify audio is routed
./scripts/status.sh
```

### 6. Run Integration Tests

```bash
# Run tests in mock mode (sanity check)
python3 src/integration_test.py --mode mock

# Run tests in real mode
python3 src/integration_test.py --mode local

# Run with latency measurement
python3 src/integration_test.py --mode local --measure-latency
```

---

## Post-Migration Verification Checklist

### Audio System

- [ ] PulseAudio or PipeWire is running
  ```bash
  pulseaudio --check  # For PulseAudio
  systemctl --user status pipewire  # For PipeWire
  ```

- [ ] Virtual microphone device exists
  ```bash
  pactl list sinks | grep voiceclone_mic  # PulseAudio
  pw-cli ls Node | grep voiceclone_mic  # PipeWire
  ```

- [ ] Kernel module `snd-aloop` is loaded
  ```bash
  lsmod | grep snd_aloop
  ```

- [ ] Microphone access works
  ```bash
  # Record test audio
  arecord -f cd -d 5 test_recording.wav

  # Verify file was created
  ls -lh test_recording.wav
  ```

### TTS Backend

- [ ] Local Qwen TTS is installed (if using local)
  ```bash
  python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"
  ```

- [ ] Cloud DashScope is configured (if using cloud)
  ```bash
  echo $DASHSCOPE_API_KEY  # Should show API key
  python3 -c "import dashscope; print('OK')"
  ```

### Discord Integration

- [ ] Discord is installed
  ```bash
  discord --version
  ```

- [ ] Discord detects virtual microphone
  - Open Discord
  - Settings → Voice & Video
  - Verify "VoiceClone Virtual Microphone" appears in Input Device list

- [ ] Discord audio test works
  - Select "VoiceClone Virtual Microphone" as input
  - Click "Let's Check"
  - Speak and verify volume meter moves

### Test Framework

- [ ] Integration tests run successfully
  ```bash
  python3 src/integration_test.py --mode local
  ```

- [ ] Latency measurements are recorded
  ```bash
  python3 src/integration_test.py --mode local --measure-latency
  ```

- [ ] Test results are saved
  ```bash
  ls -lh integration_test_report.json
  ```

---

## Troubleshooting

### Common Issues

#### Issue: Virtual microphone not visible in Discord

**Diagnosis**:
```bash
pactl list sinks  # PulseAudio
pw-cli ls Node  # PipeWire
```

**Solution**:
1. Verify virtual sink is created
2. Restart audio server
3. Check Discord permissions

```bash
# Restart PulseAudio
pulseaudio --kill
pulseaudio --start

# Restart PipeWire
systemctl --user restart pipewire pipewire-pulse
```

#### Issue: Microphone not accessible

**Diagnosis**:
```bash
arecord -l
```

**Solution**:
1. Check ALSA permissions
2. Add user to audio group

```bash
# Add user to audio group
sudo usermod -aG audio $USER
# Log out and log back in for changes to take effect
```

#### Issue: Audio not routing to virtual mic

**Diagnosis**:
```bash
./scripts/status.sh
```

**Solution**:
1. Verify sink is created
2. Check loopback module is loaded
3. Test with simple audio file

```bash
# Test routing
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

#### Issue: TTS backend not working

**Diagnosis**:
```bash
# For local TTS
python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"

# For cloud TTS
echo $DASHSCOPE_API_KEY
python3 -c "import dashscope; print('OK')"
```

**Solution**:
1. Reinstall TTS package
2. Verify API key is set (for cloud)
3. Check network connection (for cloud)

---

## Performance Optimization

### Audio Latency

#### PulseAudio Latency Tuning

```bash
# Edit PulseAudio configuration
cat > ~/.config/pulse/daemon.conf << 'EOF'
default-sample-format = s16le
default-sample-rate = 48000
default-sample-channels = 2
default-fragments = 2
default-fragment-size-msec = 10
EOF

# Restart PulseAudio
pulseaudio --kill
pulseaudio --start
```

#### PipeWire Latency Tuning

```bash
# Edit PipeWire configuration
cat > ~/.config/pipewire/pipewire.conf << 'EOF'
context.properties = {
    default.clock.rate = 48000
    default.clock.allowed-rates = [ 48000 ]
    default.clock.quantum = 1024
    default.clock.min-quantum = 256
    default.clock.max-quantum = 8192
}
EOF

# Restart PipeWire
systemctl --user restart pipewire pipewire-pulse
```

### CPU Optimization

```bash
# Set CPU governor to performance
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Verify
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
```

---

## Security Considerations

### API Key Management

```bash
# Store API key in secure file
echo 'export DASHSCOPE_API_KEY="your_api_key_here"' >> ~/.bashrc.local
chmod 600 ~/.bashrc.local

# Source the file
source ~/.bashrc.local
```

### File Permissions

```bash
# Secure configuration files
chmod 600 ~/.config/pulse/voiceclone.conf
chmod 600 ~/.config/pipewire/pipewire.conf.d/voiceclone.conf

# Secure API key
chmod 600 ~/.bashrc.local
```

---

## References

### Audio Server Documentation

- [PulseAudio Documentation](https://www.freedesktop.org/wiki/Software/PulseAudio/)
- [PipeWire Documentation](https://docs.pipewire.org/)
- [ALSA Loopback](https://www.kernel.org/doc/html/latest/sound/kernel-api/alsa-loopback.html)

### TTS Documentation

- [Qwen TTS GitHub](https://github.com/QwenLM/Qwen-TTS)
- [DashScope Documentation](https://help.aliyun.com/zh/model-studio/developer-reference/use-qwen-by-calling-api)

### Discord Documentation

- [Discord Linux Installation](https://discord.com/download)
- [Discord Voice & Video Settings](https://support.discord.com/hc/en-us/articles/115001584883-Voice-and-Video-Settings)

---

**Last Updated**: April 21, 2026
**Version**: 1.0
**Maintained By**: Worker-Gamma-3cc5
