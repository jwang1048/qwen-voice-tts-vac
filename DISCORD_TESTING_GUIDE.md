# VoiceClone Discord Integration Guide

This guide provides step-by-step instructions for testing VoiceClone with Discord.

---

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Installation](#installation)
3. [Setup on Native Linux](#setup-on-native-linux)
4. [Voice Cloning Workflow](#voice-cloning-workflow)
5. [Discord Integration Testing](#discord-integration-testing)
6. [Troubleshooting](#troubleshooting)
7. [Performance Tips](#performance-tips)

---

## System Requirements

### Hardware Requirements
- **Operating System**: Native Linux (Ubuntu 20.04+, Fedora 34+, Arch Linux)
- **Audio**: PulseAudio or PipeWire with pipewire-pulse compatibility layer
- **Memory**: 4GB minimum (8GB recommended)
- **Storage**: 2GB free space
- **Network**: Internet connection (for cloud API mode)

### Software Requirements
- **Python**: 3.10 or higher
- **Audio Server**: PulseAudio OR PipeWire
- **Dependencies**:
  - pulseaudio-utils (for pactl, pacmd)
  - jq (for JSON parsing)
  - ffmpeg (for audio conversion)

### Optional Requirements
- **GPU**: NVIDIA CUDA-capable GPU (for faster local TTS)
- **Microphone**: High-quality microphone for voice recording
- **DashScope API Key**: For cloud-based voice cloning

---

## Installation

### Step 1: Clone Repository

```bash
cd ~
git clone <repository-url>
cd voiceclone
```

### Step 2: Install System Dependencies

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

### Step 3: Install Python Dependencies

```bash
# Run setup script
chmod +x scripts/setup_test_env.sh
./scripts/setup_test_env.sh
```

Or install manually:
```bash
pip3 install --upgrade pip
pip3 install numpy sounddevice

# Optional: Install TTS backends
pip3 install -U qwen-tts  # For local voice cloning
pip3 install dashscope    # For cloud API voice cloning
```

### Step 4: Verify Installation

```bash
# Check audio server
pulseaudio --check
echo $?
# Should return 0 if running

# Check Python packages
python3 -c "import numpy; print('numpy:', numpy.__version__)"
python3 -c "import sounddevice; print('sounddevice:', sounddevice.__version__)"

# Run quick test
python3 -c "from src.audio_utils import VirtualMicConfig; print(VirtualMicConfig())"
```

---

## Setup on Native Linux

### Step 1: Create Virtual Microphone

```bash
./scripts/setup.sh
```

This will:
- Detect your audio server (PulseAudio or PipeWire)
- Create a null sink named `voiceclone_mic`
- Configure loopback routing
- Save configuration to `config/audio_config.json`

Expected output:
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

To use in Discord:
1. Open Discord Settings → Voice & Video
2. Select 'VoiceClone Virtual Microphone' as input
3. Test your microphone
```

### Step 2: Verify Virtual Microphone

```bash
./scripts/status.sh
```

Expected output:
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

### Step 3: Test Virtual Microphone

```bash
# Test with system sound
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

If you hear sound from the virtual microphone in your recording test, it's working!

---

## Voice Cloning Workflow

### Option A: Use Local Qwen TTS (Recommended for Privacy)

**Step 1: Install qwen-tts**

```bash
pip3 install -U qwen-tts

# Optional: Install FlashAttention for GPU acceleration
pip3 install -U flash-attn --no-build-isolation
```

**Step 2: Record Voice Sample**

```bash
# Record 15-second sample
python3 src/record_voice.py --duration 15 --output my_voice.wav
```

Tips for best results:
- Speak clearly and naturally
- Record in a quiet environment
- Include variety of speech patterns
- Read a prepared text or introduce yourself
- Duration: 10-20 seconds recommended

**Step 3: Transcribe Voice Sample**

Accurately transcribe what you said in the recording. Save it to a text file:

```bash
cat > my_voice_transcript.txt << EOF
Hello, this is my voice sample for voice cloning.
I am speaking clearly and naturally to ensure good results.
This sample will be used to create my AI voice clone.
EOF
```

**Step 4: Create Voice Clone and Test**

```bash
# Clone your voice
python3 src/tts_voice_clone.py \
  --mode local \
  --create-profile my_voice.wav \
  --ref-text "$(cat my_voice_transcript.txt)"

# Test synthesis
python3 src/tts_voice_clone.py \
  --mode local \
  --synthesize "Hello, this is a test of my cloned voice." \
  --output test_clone.wav
```

### Option B: Use Cloud API (DashScope)

**Step 1: Get API Key**

1. Visit: https://www.alibabacloud.com/help/model-studio/get-api-key
2. Sign up or log in to Alibaba Cloud
3. Create an API key
4. Set environment variable:

```bash
export DASHSCOPE_API_KEY="your-api-key-here"
```

**Step 2: Install DashScope**

```bash
pip3 install dashscope
```

**Step 3: Create Voice Clone**

```bash
# Enroll voice (one-time)
python3 src/tts_voice_clone.py \
  --mode cloud \
  --create-profile my_voice.wav

# Test synthesis
python3 src/tts_voice_clone.py \
  --mode cloud \
  --synthesize "Testing cloud voice cloning." \
  --output test_cloud_clone.wav
```

### Option C: Use Mock Mode (Testing Only)

```bash
# Create mock voice sample
python3 src/record_voice.py --duration 15 --output mock_voice.wav

# Test with mock mode
python3 src/tts_voice_clone.py \
  --mode mock \
  --create-profile mock_voice.wav \
  --ref-text "Mock voice sample."

# Synthesize
python3 src/tts_voice_clone.py \
  --mode mock \
  --synthesize "Mock voice cloning test." \
  --output test_mock.wav
```

---

## Discord Integration Testing

### Step 1: Configure Discord

1. **Open Discord**
2. Go to **Settings** → **Voice & Video**
3. Under **Input Device**, select **"VoiceClone Virtual Microphone"**
4. Click **"Let's Check"** to test microphone
5. You should see audio level indicator move

### Step 2: Test Voice Cloning with Discord

**Method A: Route Generated Audio**

```bash
# Route the synthesized voice to Discord
./scripts/route_audio.sh test_clone.wav
```

You should hear your cloned voice through Discord!

**Method B: Real-Time Synthesis (Advanced)**

Create a script to synthesize and route in real-time:

```bash
#!/bin/bash
# realtime_tts.sh

TEXT="Hello, this is a real-time voice cloning test."

# Synthesize
python3 src/tts_voice_clone.py \
  --mode local \
  --synthesize "$TEXT" \
  --output /tmp/tts_output.wav

# Route to Discord
./scripts/route_audio.sh /tmp/tts_output.wav
```

### Step 3: Verify in Discord Call

1. **Join a voice channel** in Discord
2. **Run synthesis command**:
   ```bash
   ./scripts/route_audio.sh test_clone.wav
   ```
3. **Ask others** if they can hear your cloned voice
4. **Test different texts** to verify voice consistency

### Step 4: Measure Latency

Use the integration test to measure latency:

```bash
# Run full test with actual voice
python3 src/integration_test.py \
  --mode local \
  --voice-sample my_voice.wav \
  --text "Testing latency measurement." \
  --verbose

# View report
cat integration_test_report.json
```

---

## Troubleshooting

### Issue: Virtual microphone doesn't appear in Discord

**Solution:**
1. Check if virtual mic is active:
   ```bash
   ./scripts/status.sh
   ```
2. Restart Discord (it may not detect new devices)
3. Recreate virtual mic:
   ```bash
   ./scripts/teardown.sh
   ./scripts/setup.sh
   ```

### Issue: No sound or distorted audio

**Solution:**
1. Check sample rate mismatch:
   ```bash
   ffprobe your_audio.wav
   ```
   Ensure it's 48kHz or convert:
   ```bash
   ffmpeg -i your_audio.wav -ar 48000 output.wav
   ```
2. Check volume levels in `pavucontrol`:
   ```bash
   pavucontrol
   ```
   Go to "Recording" tab and verify routing

### Issue: Voice cloning quality is poor

**Solution:**
1. Re-record voice sample with better quality
2. Ensure accurate transcript matches audio
3. Use longer reference audio (15-20 seconds)
4. Record in quiet environment
5. Speak clearly and naturally

### Issue: High latency in Discord

**Solution:**
1. Use GPU acceleration for local TTS
2. Use streaming mode if available
3. Reduce text length per synthesis
4. Use 0.6B model instead of 1.7B
5. Check network latency (cloud mode)

### Issue: qwen-tts import error

**Solution:**
```bash
# Reinstall with correct Python version
pip3 uninstall qwen-tts -y
pip3 install -U qwen-tts

# Or use cloud API instead
pip3 install dashscope
```

---

## Performance Tips

### 1. Use GPU Acceleration

```python
from qwen_tts import Qwen3TTSModel

model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-Base",
    device_map="cuda:0",  # Use GPU
    dtype=torch.bfloat16,
    attn_implementation="flash_attention_2"
)
```

### 2. Use Smaller Model

```python
# 0.6B model is faster than 1.7B
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-0.6B-Base"  # Faster
)
```

### 3. Implement Streaming

For real-time Discord use, implement streaming synthesis:

```python
# Generate in chunks
for chunk in stream_synthesis(text, chunk_size=1024):
    send_to_virtual_mic(chunk, sample_rate=22050)
```

### 4. Cache Voice Profile

```python
# Create prompt once (reusable)
prompt = model.create_voice_clone_prompt(
    ref_audio="my_voice.wav",
    ref_text="transcript"
)

# Use for multiple generations
for text in texts:
    audio = model.generate_voice_clone(
        text=text,
        voice_clone_prompt=prompt  # Reuse cached prompt
    )
```

### 5. Optimize Audio Routing

Use appropriate buffer sizes for Discord:

```python
# 100ms buffer for Discord
BUFFER_SIZE = 4800  # samples at 48kHz

# Process in chunks
chunks = [audio[i:i+BUFFER_SIZE] for i in range(0, len(audio), BUFFER_SIZE)]
for chunk in chunks:
    send_to_virtual_mic(chunk, sample_rate=48000)
```

---

## Quick Reference

### Essential Commands

```bash
# Setup
./scripts/setup.sh              # Create virtual microphone
./scripts/status.sh              # Check status
./scripts/teardown.sh            # Remove virtual mic

# Voice Cloning
python3 src/record_voice.py --duration 15
python3 src/tts_voice_clone.py --mode local --create-profile voice.wav --ref-text "..."
python3 src/tts_voice_clone.py --mode local --synthesize "..." --output output.wav

# Audio Routing
./scripts/route_audio.sh audio.wav
./scripts/route_audio.sh audio.mp3 --loop  # Loop continuously

# Testing
python3 src/integration_test.py --mode local --verbose
```

### File Locations

| File | Purpose |
|------|---------|
| `config/audio_config.json` | Virtual microphone configuration |
| `src/audio_utils.py` | Audio routing utilities |
| `src/record_voice.py` | Voice recording script |
| `src/tts_voice_clone.py` | Voice cloning script |
| `src/integration_test.py` | Integration test suite |
| `scripts/setup.sh` | Virtual mic setup |
| `scripts/route_audio.sh` | Audio routing |

### Virtual Microphone Settings

- **Name**: voiceclone_mic
- **Sample Rate**: 48,000 Hz
- **Format**: s16le (16-bit PCM)
- **Channels**: 2 (stereo)

---

## Additional Resources

- **Qwen TTS Documentation**: https://github.com/QwenLM/Qwen3-TTS
- **DashScope API**: https://www.alibabacloud.com/help/model-studio
- **PulseAudio Guide**: https://wiki.archlinux.org/title/PulseAudio
- **Project README**: [README.md](README.md)
- **Implementation Summary**: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- **Qwen TTS Research**: [RESEARCH_QWEN_TTS.md](RESEARCH_QWEN_TTS.md)

---

## Support

For issues and questions:

1. Check the troubleshooting section above
2. Run `./scripts/status.sh` for diagnostics
3. Check test reports: `integration_test_report.json`
4. Review system logs: `journalctl -xe`

---

**Version**: 1.0
**Last Updated**: April 20, 2026
**Status**: ✅ Ready for Production
