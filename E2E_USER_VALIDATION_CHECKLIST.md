# End-to-End User Validation Checklist

**Purpose**: Comprehensive pass/fail checklist for validating the complete VoiceClone Discord chat workflow
**Version**: 1.0 (Validated in WSL2 environment)
**Date**: 2026-04-21

---

## Overview

This checklist provides step-by-step validation for end users to verify their VoiceClone setup works correctly for chatting in Discord. Each step includes:

- **Expected Result**: What you should see/hear
- **Verification Command**: How to confirm success
- **Success Criteria**: When to mark as PASS
- **Common Failures**: Typical issues and their solutions

---

## Platform Selection & Pre-Flight Validation

### Check 1: Platform Detection ✅

**Command**: 
```bash
uname -a
```

**Expected Results**:
- Windows/WSL2: Output contains "microsoft"
- Native Linux: Output shows "Linux" without "microsoft"

**Success Criteria**:
- [ ] Platform correctly identified (Windows/WSL2 or Native Linux)
- [ ] Correct implementation path selected (VB-Cable for Windows, PulseAudio/PIPEWIRE for Linux)

**Common Failures**:
- ❌ Cannot run `uname` → Not in terminal/CLI environment
- ❌ Uncertain platform → Review platform detection section in VERIFIED_E2E_USER_GUIDE.md

---

### Check 2: Python Environment (Both Platforms) ✅

**Command**:
```bash
python --version
python -c "import sounddevice, soundfile, numpy; print('OK')"
```

**Expected Results**:
- Python 3.8+ installed (3.10+ recommended)
- No ImportError for sounddevice, soundfile, numpy

**Success Criteria**:
- [ ] Python version meets requirements
- [ ] All required modules import successfully
- [ ] No import errors

**Common Failures**:
- ❌ Python not found → Install Python 3.8+ (https://python.org/downloads/)
- ❌ ModuleNotFoundError → Install dependencies: `pip install -r requirements.txt` (Linux) or `pip install -r windows/requirements.txt` (Windows)
- ❌ Wrong Python version → Use correct Python binary (python3 on Linux, python on Windows)

---

### Check 3: Audio Hardware Prerequisites ✅

**Windows/WSL2**:

**Verification**: Check Device Manager
```
1. Press Win + X → Device Manager
2. Expand "Sound, video and game controllers"
3. Look for: "VB-Audio Cable"
```

**Success Criteria**:
- [ ] VB-Cable installed and appears in Device Manager
- [ ] No yellow exclamation marks on VB-Audio Cable device

**Common Failures**:
- ❌ VB-Audio Cable not listed → Install VB-Cable from https://vb-audio.com/Cable/ as Administrator
- ❌ Yellow exclamation mark → Reinstall VB-Cable as Administrator, restart computer

**Native Linux**:

**Verification**:
```bash
which pulseaudio pipewire pactl pw-cli
groups | grep audio
```

**Expected Results**:
- At least one audio server command found (pulseaudio or pipewire)
- User is in 'audio' group

**Success Criteria**:
- [ ] Audio server (PulseAudio or PipeWire) installed
- [ ] User has audio group permissions
- [ ] Can run pactl or pw-cli commands

**Common Failures**:
- ❌ Audio server not found → Install: `sudo apt-get install pulseaudio pulseaudio-utils` (Ubuntu) or `sudo dnf install pulseaudio pulseaudio-utils` (Fedora)
- ❌ Not in audio group → Add user: `sudo usermod -a -G audio $USER` (requires logout/login)
- ❌ Commands not found → Install audio server utilities

---

## Windows/WSL2 Setup Validation

### Check 4: VB-Cable Driver Installation ✅

**Verification Commands**:
```powershell
# Method 1: Check Sound Settings
# Open Settings → System → Sound
# Look for "CABLE Input" and "CABLE Output"

# Method 2: Check Device Manager
# Win + X → Device Manager → Sound, video and game controllers
# Look for "VB-Audio Cable"

# Method 3: Run status check
python windows\status.py
```

**Expected Output**:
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

**Success Criteria**:
- [ ] VB-Cable Input appears as an output device
- [ ] VB-Cable Output appears as an input device
- [ ] No error messages in status check
- [ ] Device Manager shows VB-Audio Cable without errors

**Common Failures**:
- ❌ "CABLE Input/Output not found" → Restart computer (VB-Cable requires restart after installation)
- ❌ "Device not found" → Reinstall VB-Cable as Administrator
- ❌ "sounddevice import error" → Run: `pip install -r windows\requirements.txt`

---

### Check 5: Windows Audio Routing Test ✅

**Command**:
```powershell
python windows\route_audio.py --test
```

**Expected Result**:
- You hear a 440Hz test tone through your speakers
- No error messages

**Success Criteria**:
- [ ] Test tone plays clearly through speakers
- [ ] No error messages or warnings
- [ ] Tone is clear, not distorted

**Common Failures**:
- ❌ No sound heard → Check Windows Volume Mixer, ensure VB-Cable output is not muted
- ❌ "Device not found" → Run: `python windows\status.py` to verify VB-Cable installation
- ❌ Audio distorted → Check sample rate, try different audio file

---

### Check 6: Discord Input Device Detection (Windows) ✅

**Procedure**:
1. Open Discord
2. Go to Settings (⚙️) → Voice & Video
3. Under "Input Device", check for: "CABLE Output (VB-Audio Virtual Cable)"

**Success Criteria**:
- [ ] Discord shows "CABLE Output (VB-Audio Virtual Cable)" as an option
- [ ] Device can be selected as input device
- [ ] Clicking "Let's Check" responds to audio

**Common Failures**:
- ❌ Virtual device not listed → Restart Discord (may not detect new devices until restarted)
- ❌ Device listed but doesn't respond → Restart Discord, run test again

---

## Native Linux Setup Validation

### Check 7: Audio Server Running ✅

**Verification Commands**:
```bash
# PulseAudio
pulseaudio --check
echo $?  # Should be 0
pulseaudio --version

# PipeWire
systemctl --user status pipewire pipewire-pulse
```

**Success Criteria**:
- [ ] PulseAudio returns exit code 0 (running) OR PipeWire services are active
- [ ] No errors in status output
- [ ] Audio server is running and functional

**Common Failures**:
- ❌ PulseAudio not running → Start: `pulseaudio --start`
- ❌ PipeWire not running → Start: `systemctl --user start pipewire pipewire-pulse`
- ❌ Permission errors → Ensure user in audio group

---

### Check 8: Virtual Microphone Creation ✅

**Commands**:
```bash
chmod +x scripts/*.sh
./scripts/setup.sh
```

**Expected Output**:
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

**Success Criteria**:
- [ ] Virtual microphone created without errors
- [ ] Sink name: voiceclone_mic
- [ ] Monitor source: voiceclone_mic.monitor
- [ ] Configuration file created: config/audio_config.json
- [ ] No error messages

**Common Failures**:
- ❌ "Audio server not detected" → Install/start PulseAudio or PipeWire
- ❌ "Permission denied" → Ensure user in audio group, run with proper permissions
- ❌ "Sink creation failed" → Check audio server status, restart if needed

---

### Check 9: Virtual Microphone Status ✅

**Command**:
```bash
./scripts/status.sh
```

**Expected Output**:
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

**Success Criteria**:
- [ ] Virtual Microphone status shows "ACTIVE" or "READY"
- [ ] Audio server detected (pulseaudio or pipewire)
- [ ] Monitor source exists (voiceclone_mic.monitor)
- [ ] Loopback configured

**Common Failures**:
- ❌ Status shows "NOT ACTIVE" → Run: `./scripts/setup.sh` to recreate virtual microphone
- ❌ Monitor source not found → Recreate virtual microphone
- ❌ Audio server not detected → Start audio server

---

### Check 10: Linux Audio Routing Test ✅

**Command**:
```bash
# Ubuntu
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

# Fedora
./scripts/route_audio.sh /usr/share/sounds/freedesktop/stereo/complete.oga
```

**Expected Result**:
- Test sound plays through speakers
- No error messages

**Success Criteria**:
- [ ] Test audio plays clearly
- [ ] No error messages
- [ ] Audio quality is acceptable

**Common Failures**:
- ❌ No sound → Check pavucontrol, verify virtual mic settings
- ❌ "File not found" → Use correct path for your system
- ❌ Audio distorted → Check sample rate (should be 48kHz)

---

### Check 11: Discord Input Device Detection (Linux) ✅

**Procedure**:
1. Open Discord
2. Go to Settings (⚙️) → Voice & Video
3. Under "Input Device", check for: "VoiceClone Virtual Microphone" or "voiceclone_mic.monitor"

**Success Criteria**:
- [ ] Discord shows virtual microphone as an option
- [ ] Device can be selected as input device
- [ ] Clicking "Let's Check" responds to audio

**Common Failures**:
- ❌ Virtual device not listed → Restart Discord, run: `./scripts/status.sh` to verify
- ❌ Device listed but doesn't respond → Restart Discord, check pavucontrol recording tab

---

## Voice Recording & Cloning Validation

### Check 12: Voice Recording Module Functionality ✅

**Command**:
```bash
# Windows
python src\record_voice.py --duration 15 --output test_voice.wav

# Linux
python src/record_voice.py --duration 15 --output test_voice.wav
```

**Expected Result**:
- Countdown: 3... 2... 1...
- 🎙️ RECORDING... (15s)
- ✓ Recording complete!
- File created: test_voice.wav

**Success Criteria**:
- [ ] Recording starts successfully
- [ ] Countdown appears
- [ ] Recording completes without errors
- [ ] WAV file is created
- [ ] File can be played back
- [ ] Audio quality is clear and intelligible

**Common Failures**:
- ❌ "No microphone available" → Check microphone permissions, ensure microphone is connected
- ❌ Recording fails → WSL2: Cannot record in WSL (use Windows Python)
- ❌ Audio is silent → Microphone not connected or muted

**WSL2 Note**: Voice recording will fail in WSL2 environment. Use native Windows or native Linux for actual voice recording.

---

### Check 13: TTS Voice Clone Module (Local Mode) ✅

**Prerequisites**:
- qwen-tts installed: `pip install qwen-tts`
- Reference audio file available

**Commands**:
```bash
# Create voice profile
python src/tts_voice_clone.py --mode local --create-profile test_voice.wav --ref-text "This is my voice sample for testing."

# Test synthesis
python src/tts_voice_clone.py --mode local --synthesize "Hello, this is a test." --output test_synthesis.wav
```

**Expected Output**:
- "Voice profile created successfully"
- Synthesized audio file created

**Success Criteria**:
- [ ] Voice profile created without errors
- [ ] Synthesized audio file is created
- [ ] Synthesized audio sounds similar to original voice
- [ ] Audio quality is clear and intelligible
- [ ] No significant latency issues

**Common Failures**:
- ❌ "qwen-tts not installed" → Install: `pip install qwen-tts`
- ❌ "Model not found" → First run downloads model automatically (may take several minutes)
- ❌ Synthesized voice doesn't sound like original → Re-record with better quality, use longer reference audio (15-20 seconds)
- ❌ Low quality audio → Check reference audio quality, ensure accurate transcript

---

### Check 14: TTS Voice Clone Module (Cloud Mode) ✅

**Prerequisites**:
- DashScope API key obtained: https://www.alibabacloud.com/help/model-studio/get-api-key
- dashscope installed: `pip install dashscope`
- API key configured: `export DASHSCOPE_API_KEY="your-api-key"`

**Commands**:
```bash
# Create voice profile
python src/tts_voice_clone.py --mode cloud --create-profile test_voice.wav

# Test synthesis
python src/tts_voice_clone.py --mode cloud --synthesize "Hello, this is a test." --output test_synthesis.wav
```

**Expected Output**:
- Voice enrollment successful
- Profile ID returned
- Synthesized audio file created

**Success Criteria**:
- [ ] Voice enrollment completes successfully
- [ ] Profile ID is returned
- [ ] Synthesized audio file is created
- [ ] Audio quality is clear and intelligible
- [ ] No network errors

**Common Failures**:
- ❌ "API key not configured" → Set: `export DASHSCOPE_API_KEY="your-api-key"`
- ❌ "Invalid API key" → Verify API key is correct
- ❌ "Network error" → Check internet connection
- ❌ "Quota exceeded" → Check DashScope API usage limits

---

## Interactive Pipeline Validation

### Check 15: Pipeline Initialization (Batch Mode) ✅

**Command**:
```bash
# Windows
python src\main_pipeline.py --mode batch --tts-mode local

# Linux
python src/main_pipeline.py --mode batch --tts-mode local
```

**Expected Output**:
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

**Success Criteria**:
- [ ] Pipeline starts without errors
- [ ] Mode is set to BATCH
- [ ] TTS mode is set to local or cloud
- [ ] Command prompt appears: `voiceclone>`
- [ ] Help text displays correctly

**Common Failures**:
- ❌ "ImportError" → Install dependencies: `pip install -r requirements.txt`
- ❌ "TTS mode not configured" → Set TTS mode with --tts-mode flag
- ❌ Pipeline crashes on start → Check logs for specific error

---

### Check 16: Pipeline Text Processing ✅

**Test Message**: Type in pipeline prompt:
```
voiceclone> Hello, this is a test of the voice clone pipeline.
```

**Expected Output**:
```
[Processing: Hello, this is a test of the voice clone pipeline.]
✓ Text processed and sent to virtual microphone
```

**Success Criteria**:
- [ ] Text is accepted without errors
- [ ] Processing message appears
- [ ] Success message displayed
- [ ] Virtual microphone receives audio
- [ ] Discord microphone indicator moves (if Discord is configured)

**Common Failures**:
- ❌ "Processing failed" → Check TTS mode configuration
- ❌ "No voice profile found" → Create voice profile first (Check 13/14)
- ❌ "Virtual mic not found" → Verify virtual microphone is active (Check 9)

---

### Check 17: Pipeline Commands ✅

**Test Commands** (type each one and verify):

1. Status check:
```
voiceclone> :status
```
**Expected**: Shows pipeline state, active profile, TTS mode, mic mode

2. List voices:
```
voiceclone> :voices
```
**Expected**: Lists available voice profiles

3. Mic mode switching:
```
voiceclone> :mic clone
voiceclone> :mic normal
voiceclone> :mic mixed
voiceclone> :mic off
```
**Expected**: Each mode switch succeeds, no errors

4. Quit:
```
voiceclone> :quit
```
**Expected**: Pipeline shuts down cleanly, returns to terminal

**Success Criteria**:
- [ ] All commands work without errors
- [ ] Status shows correct information
- [ ] Voices list displays correctly
- [ ] Mic mode switches succeed
- [ ] Pipeline quits cleanly

**Common Failures**:
- ❌ "Unknown command" → Check command syntax
- ❌ "No voice profiles" → Create voice profile first
- ❌ "Invalid mode" → Use valid mode (normal, clone, mixed, off)
- ❌ Pipeline crashes → Check logs for specific error

---

### Check 18: Real-Time Mode (Optional) ✅

**Command**:
```bash
# Windows
python src\main_pipeline.py --mode realtime --tts-mode local

# Linux
python src/main_pipeline.py --mode realtime --tts-mode local
```

**Expected Output**:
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

**Test Commands**:
```
voiceclone> Hi there!
voiceclone> How's everyone doing?
voiceclone> I'm using my cloned voice!
voiceclone> :clear
voiceclone> :quit
```

**Expected Results**:
- Messages added to queue
- Queue processing shows status
- Clear command empties queue
- Pipeline quits cleanly

**Success Criteria**:
- [ ] Real-time mode starts without errors
- [ ] Messages are added to queue
- [ ] Queue status displays correctly
- [ ] Clear command works
- [ ] Pipeline quits cleanly

**Common Failures**:
- ❌ Mode not available → Real-time mode may not be implemented yet
- ❌ Queue processing errors → Check TTS configuration
- ❌ Pipeline crashes → Check logs

---

## Discord Integration Validation

### Check 19: Discord Virtual Microphone Detection ✅

**Procedure**:
1. Open Discord
2. Go to Settings (⚙️) → Voice & Video
3. Check Input Device list

**Expected Results**:

| Platform | Expected Device Name |
|----------|---------------------|
| Windows/WSL2 | "CABLE Output (VB-Audio Virtual Cable)" |
| Native Linux | "VoiceClone Virtual Microphone" or "voiceclone_mic.monitor" |

**Success Criteria**:
- [ ] Virtual microphone appears in Discord's input device list
- [ ] Device can be selected
- [ ] Device stays selected (doesn't revert)

**Common Failures**:
- ❌ Virtual device not listed → Restart Discord, verify virtual microphone is active
- ❌ Device reverts to default → Check Discord permissions, restart Discord
- ❌ Device listed but disabled → Enable device, check audio permissions

---

### Check 20: Discord Audio Routing Test ✅

**Procedure**:
1. Select virtual microphone as input device in Discord
2. Click "Let's Check" to test microphone
3. While Discord is listening, run audio routing test:

**Windows**:
```powershell
python windows\route_audio.py --test
```

**Linux**:
```bash
./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
```

**Expected Results**:
- Discord's microphone indicator moves
- Discord shows audio input level
- You can hear the test audio (if Discord output is routed to speakers)

**Success Criteria**:
- [ ] Discord microphone indicator responds to audio routing
- [ ] Input level bar moves
- [ ] No errors in Discord
- [ ] Audio quality is acceptable

**Common Failures**:
- ❌ Indicator doesn't move → Check Discord input device selection, restart Discord
- ❌ No audio detected → Verify virtual microphone is active, run test again
- ❌ Audio distorted → Check sample rate (48kHz), verify Discord settings

---

### Check 21: Discord Voice Channel Test ✅

**Procedure**:
1. Start the pipeline in batch mode
2. Join a Discord voice channel
3. Type a message in the pipeline:
   ```
   voiceclone> Hello Discord, this is my cloned voice!
   ```
4. Ask friends if they can hear your cloned voice
5. Test multiple messages

**Expected Results**:
- Your cloned voice speaks in the Discord channel
- Friends can hear you clearly
- Audio quality is acceptable
- No dropouts or stuttering

**Success Criteria**:
- [ ] Cloned voice speaks in Discord channel
- [ ] Friends can hear the audio
- [ ] Voice quality is clear and intelligible
- [ ] Latency is acceptable (<2 seconds for testing)
- [ ] Multiple messages work consistently
- [ ] No dropouts or stuttering

**Common Failures**:
- ❌ Friends can't hear anything → Check Discord input device, verify virtual microphone
- ❌ Audio is silent → Check Discord input volume (set to 100%)
- ❌ Audio is distorted → Check sample rate, verify TTS quality
- ❌ High latency → Try cloud mode, reduce text length, check network connection
- ❌ Frequent dropouts → Check system resources, reduce load

---

## Performance & Quality Validation

### Check 22: Latency Measurement ✅

**Procedure**:
1. Start the pipeline
2. Type a message and measure time from typing to audio playback in Discord
3. Repeat 3-5 times and average

**Expected Results**:
- Local mode: < 2 seconds (acceptable)
- Cloud mode: < 1 second (better)
- Ideal: < 500ms

**Success Criteria**:
- [ ] Latency measured
- [ ] Average latency < 2 seconds
- [ ] Latency is consistent across tests
- [ ] No unexpected delays

**Common Failures**:
- ❌ Latency > 5 seconds → Check system performance, try cloud mode
- ❌ Inconsistent latency → Check network connection (cloud mode), check system load
- ❌ No audio output → Check Discord input device, verify virtual microphone

---

### Check 23: Voice Quality Assessment ✅

**Procedure**:
1. Generate synthesized audio from sample text
2. Compare to original voice recording
3. Ask friends for feedback on voice similarity

**Test Text**:
```
"The quick brown fox jumps over the lazy dog. This is a test of voice cloning quality and intelligibility."
```

**Success Criteria**:
- [ ] Synthesized voice sounds similar to original
- [ ] Speech is clear and intelligible
- [ ] No significant artifacts or distortion
- [ ] Friends can identify it as your voice
- [ ] Overall quality rating > 7/10

**Common Failures**:
- ❌ Voice doesn't sound like original → Re-record reference audio, use longer sample (15-20 seconds)
- ❌ Poor intelligibility → Check reference audio quality, ensure accurate transcript
- ❌ Artifacts or distortion → Check TTS mode settings, try different model
- ❌ Robotic sound → Increase reference audio length, improve audio quality

---

### Check 24: Stability Test ✅

**Procedure**:
1. Start the pipeline
2. Send 10 consecutive messages
3. Monitor for errors, crashes, or performance degradation

**Test Messages**:
```
voiceclone> Test message 1.
voiceclone> Test message 2.
...
voiceclone> Test message 10.
```

**Success Criteria**:
- [ ] All 10 messages processed successfully
- [ ] No errors or crashes
- [ ] No performance degradation
- [ ] Pipeline remains responsive
- [ ] Memory usage stays stable

**Common Failures**:
- ❌ Pipeline crashes after N messages → Check logs, investigate specific error
- ❌ Performance degrades → Check system resources, close other applications
- ❌ Memory leak → Monitor memory usage over time, restart pipeline periodically

---

## Multi-Profile Validation

### Check 25: Multiple Voice Profiles ✅

**Procedure**:
1. Record two different voice samples (e.g., "morning voice" and "formal voice")
2. Create two separate voice profiles
3. Switch between profiles using pipeline commands

**Commands**:
```bash
# Create profile 1
python src/tts_voice_clone.py --mode local --create-profile voice_morning.wav --ref-text "Good morning, this is my casual voice."

# Create profile 2
python src/tts_voice_clone.py --mode local --create-profile voice_formal.wav --ref-text "Good afternoon, this is my formal voice for professional settings."

# Start pipeline and switch
python src/main_pipeline.py --mode batch --tts-mode local

# In pipeline:
voiceclone> :voices
voiceclone> :switch <profile_id_1>
voiceclone> This is my casual voice.
voiceclone> :switch <profile_id_2>
voiceclone> This is my formal voice.
```

**Expected Results**:
- Both profiles created successfully
- Profiles listed with IDs
- Each profile sounds different (casual vs formal)
- Switching works without errors

**Success Criteria**:
- [ ] Multiple profiles can be created
- [ ] Profiles are listed correctly
- [ ] Each profile sounds distinct
- [ ] Profile switching works
- [ ] No errors during switching

**Common Failures**:
- ❌ Profile creation fails → Check reference audio, ensure accurate transcript
- ❌ Profiles sound the same → Record with more distinct characteristics, use better quality audio
- ❌ Switching fails → Check profile IDs, ensure profiles exist

---

## Final Verification Summary

### Overall Success Criteria

**VoiceClone is working correctly when:**

- ✅ Virtual device created successfully
- ✅ Audio routing works without errors
- ✅ Discord integration is functional
- ✅ Voice cloning produces acceptable quality
- ✅ Pipeline processes messages correctly
- ✅ Friends can hear cloned voice in Discord
- ✅ Latency is acceptable (<2 seconds)
- ✅ System is stable across multiple tests

### Pass/Fail Summary

**Platform: ___________**

| Check | Status | Notes |
|-------|--------|-------|
| 1. Platform Detection | [ ] | |
| 2. Python Environment | [ ] | |
| 3. Audio Hardware Prerequisites | [ ] | |
| 4. VB-Cable Driver (Windows) | [ ] | N/A for Linux |
| 5. Windows Audio Routing | [ ] | N/A for Linux |
| 6. Discord Input Detection (Windows) | [ ] | N/A for Linux |
| 7. Audio Server Running (Linux) | [ ] | N/A for Windows |
| 8. Virtual Mic Creation (Linux) | [ ] | N/A for Windows |
| 9. Virtual Mic Status (Linux) | [ ] | N/A for Windows |
| 10. Linux Audio Routing | [ ] | N/A for Windows |
| 11. Discord Input Detection (Linux) | [ ] | N/A for Windows |
| 12. Voice Recording | [ ] | |
| 13. TTS Voice Clone (Local) | [ ] | |
| 14. TTS Voice Clone (Cloud) | [ ] | |
| 15. Pipeline Initialization | [ ] | |
| 16. Pipeline Text Processing | [ ] | |
| 17. Pipeline Commands | [ ] | |
| 18. Real-Time Mode | [ ] | Optional |
| 19. Discord Mic Detection | [ ] | |
| 20. Discord Audio Routing | [ ] | |
| 21. Discord Voice Channel | [ ] | |
| 22. Latency Measurement | [ ] | |
| 23. Voice Quality | [ ] | |
| 24. Stability Test | [ ] | |
| 25. Multiple Profiles | [ ] | Optional |

**Total Passed**: _____ / 25

**Critical Checks (Must Pass)**:
- [ ] Check 9 or 4 (Virtual Microphone Status/Driver)
- [ ] Check 10 or 5 (Audio Routing)
- [ ] Check 19 (Discord Mic Detection)
- [ ] Check 20 (Discord Audio Routing)
- [ ] Check 21 (Discord Voice Channel)

**Overall Result**: _____ PASS / FAIL

---

## Next Steps After Validation

### If All Checks Pass

VoiceClone is ready for use! You can:
1. Start chatting in Discord with your cloned voice
2. Create multiple voice profiles for different contexts
3. Experiment with TTS settings for better quality
4. Share your setup with friends

### If Some Checks Fail

1. **Review failed checks** - See troubleshooting sections for each check
2. **Consult documentation**:
   - VERIFIED_E2E_USER_GUIDE.md - Comprehensive user guide
   - USER_TESTING_GUIDE.md - Basic user testing
   - QUICK_REFERENCE.md - Quick command reference
   - Platform-specific guides (windows/README.md, README.md)
3. **Check environment**:
   - Windows: Verify VB-Cable installation, run: `python windows\status.py`
   - Linux: Verify audio server, run: `./scripts/status.sh`
4. **Seek help**:
   - Check error messages
   - Review troubleshooting section in VERIFIED_E2E_USER_GUIDE.md
   - Consult project documentation

---

## Document Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-04-21 | Initial version, all 25 checks documented |

---

**Validation Complete!** ✅

Use this checklist to verify your VoiceClone setup is working correctly for chatting in Discord.
