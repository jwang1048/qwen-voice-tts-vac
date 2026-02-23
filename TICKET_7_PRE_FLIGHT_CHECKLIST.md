# Pre-Flight Checklist for Ticket #7 Reactivation

**Ticket**: Integration Testing with Discord
**Current Status**: BLOCKED - Awaiting implementation completion
**Purpose**: This checklist ensures all prerequisites are met before unblocking integration testing

---

## Checklist Overview

Before reactivating Ticket #7, complete ALL items in each section below. Any single failure in the "Critical" section blocks reactivation.

---

## 1. Critical Implementation Dependencies

### 1.1 Voice Capture Module (Ticket #2)

- [ ] Voice recording module is implemented
  - [ ] `src/record_voice.py` contains real microphone recording logic
  - [ ] Function `record_voice(duration, output_file, sample_rate, channels)` works
  - [ ] Audio quality validation is implemented
  - [ ] Error handling for microphone access failures is in place
  - [ ] Test: Record 15-second sample from real microphone
  ```bash
  python3 src/record_voice.py --duration 15 --output test_recording.wav --sample-rate 48000
  ```

### 1.2 Qwen TTS Integration (Ticket #3)

- [ ] **Either** Local Qwen TTS **OR** Cloud DashScope is fully functional

#### Option A: Local Qwen TTS
- [ ] `qwen-tts` package is installed
  ```bash
  pip install -U qwen-tts
  python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"
  ```
- [ ] Voice profile creation works
  - [ ] Function `create_voice_profile(reference_audio, reference_text)` exists
  - [ ] Successfully creates profile from 15-second reference
  - [ ] Returns valid profile_id that can be stored/retrieved
- [ ] Speech synthesis works
  - [ ] Function `synthesize_speech(text, voice_profile)` exists
  - [ ] Generates audio from text input
  - [ ] Returns audio in proper format (numpy array or WAV file)
  - [ ] Sample rate matches virtual mic expectations (22050Hz or 48000Hz)
- [ ] Test: End-to-end voice cloning workflow
  ```bash
  # Record reference
  python3 src/record_voice.py --duration 15 --output reference.wav

  # Create voice profile
  python3 src/tts_voice_clone.py --mode local --create-profile reference.wav "This is my voice sample." --profile my_voice

  # Generate speech
  python3 src/tts_voice_clone.py --mode local --synthesize "Hello world" --profile my_voice --output test_speech.wav
  ```

#### Option B: Cloud DashScope API
- [ ] DashScope API key is obtained and configured
  ```bash
  export DASHSCOPE_API_KEY="your_api_key_here"
  ```
- [ ] `dashscope` package is installed
  ```bash
  pip install dashscope
  python3 -c "import dashscope; print('OK')"
  ```
- [ ] Voice enrollment works
  - [ ] Function `enroll_voice(reference_audio, target_model)` exists
  - [ ] Uses `qwen-voice-enrollment` model
  - [ ] Returns valid voice_profile_id
- [ ] Speech synthesis works
  - [ ] Function `synthesize_speech(text, voice_profile_id)` exists
  - [ ] Uses `qwen3-tts-vc-realtime` model
  - [ ] Generates audio from text input
  - [ ] Returns audio in proper format
- [ ] Test: End-to-end cloud voice cloning
  ```bash
  # Record reference
  python3 src/record_voice.py --duration 15 --output reference.wav

  # Enroll voice
  python3 src/tts_voice_clone.py --mode cloud --enroll reference.wav --model qwen-voice-enrollment

  # Generate speech
  python3 src/tts_voice_clone.py --mode cloud --synthesize "Hello world" --profile-id <returned_id> --output test_speech.wav
  ```

### 1.3 Virtual Microphone Output (Ticket #4)

- [ ] Virtual microphone infrastructure is deployed to native Linux
  - [ ] Project is deployed to Linux system (Ubuntu 22.04+, Fedora, Arch, etc.)
  - [ ] Audio server is installed (PulseAudio **OR** PipeWire)
    ```bash
    # PulseAudio
    sudo apt-get install pulseaudio pulseaudio-utils pulseaudio-module-loopback

    # OR PipeWire (recommended)
    sudo apt-get install pipewire pipewire-pulse pipewire-alsa
    ```
  - [ ] Kernel module `snd-aloop` is loaded (required for ALSA loopback)
    ```bash
    sudo modprobe snd-aloop
    lsmod | grep snd_aloop  # Should show module is loaded
    ```
- [ ] Virtual microphone setup works
  ```bash
  cd /path/to/voiceclone
  ./scripts/setup.sh
  ```
- [ ] Status check shows virtual microphone is active
  ```bash
  ./scripts/status.sh
  # Expected: Virtual microphone created and active
  ```
- [ ] Audio routing to virtual mic works
  ```bash
  ./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
  # Should play through virtual mic
  ```

### 1.4 Main Pipeline (Ticket #5)

- [ ] Main pipeline orchestrates all components
  - [ ] Pipeline module exists (`src/pipeline.py` or similar)
  - [ ] Connects voice capture → TTS → virtual mic routing
  - [ ] Handles error conditions gracefully
  - [ ] Latency tracking is implemented
- [ ] End-to-end test passes
  ```bash
  python3 src/integration_test.py --mode local --full-test
  # Expected: All tests pass, latency measurements recorded
  ```

---

## 2. Audio Server Setup

### 2.1 PulseAudio Configuration (if using PulseAudio)

- [ ] PulseAudio is installed and running
  ```bash
  pulseaudio --check
  echo $?  # Should be 0
  pulseaudio --version
  ```
- [ ] Null sink is created
  ```bash
  pactl list sinks | grep voiceclone_mic
  # Should show sink exists
  ```
- [ ] Loopback module is loaded
  ```bash
  pactl list modules | grep loopback
  # Should show module is loaded
  ```
- [ ] Capture device is visible to applications
  ```bash
  pactl list sources | grep VoiceClone
  # Should show virtual microphone
  ```
- [ ] Device name matches config
  ```bash
  cat config/audio_config.json
  # Should show: "device_name": "VoiceClone Virtual Microphone"
  ```

### 2.2 PipeWire Configuration (if using PipeWire)

- [ ] PipeWire is installed and running
  ```bash
  pipewire --version
  systemctl --user status pipewire
  ```
- [ ] PipeWire-Pulse compatibility layer is running
  ```bash
  systemctl --user status pipewire-pulse
  ```
- [ ] Virtual sink is created
  ```bash
  pw-cli ls Node | grep voiceclone_mic
  # Should show sink exists
  ```
- [ ] Capture device is visible to applications
  ```bash
  pw-cli ls Node | grep -i capture
  # Should show virtual microphone
  ```
- [ ] Configuration is applied
  ```bash
  ~/.config/pipewire/pipewire.conf.d/voiceclone.conf  # Should exist
  ```

### 2.3 Audio Routing Verification

- [ ] Test audio routing with sample file
  ```bash
  # Generate test audio
  aplay -D default /usr/share/sounds/alsa/Front_Center.wav

  # Route to virtual mic
  ./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav

  # Verify routing
  ./scripts/status.sh
  ```
- [ ] Latency measurement works
  ```bash
  python3 src/audio_utils.py --measure-latency
  # Expected: Latency < 50ms for audio routing
  ```

---

## 3. Discord Integration

### 3.1 Discord Installation

- [ ] Discord is installed on native Linux
  ```bash
  # Download from https://discord.com/download
  sudo dpkg -i discord-*.deb  # Ubuntu/Debian
  # OR
  sudo dnf install discord  # Fedora
  ```
- [ ] Discord launches successfully
  ```bash
  discord --version
  ```
- [ ] Discord detects microphone devices
  - Open Discord
  - Navigate to Settings → Voice & Video
  - Verify microphone list includes "VoiceClone Virtual Microphone"

### 3.2 Discord Configuration

- [ ] Virtual microphone is selected as input
  - Settings → Voice & Video → Input Device
  - Select "VoiceClone Virtual Microphone"
  - Click "Let's Check" to test
- [ ] Input volume is detectable
  - Speak while Discord input test is active
  - Verify volume meter moves
- [ ] Output device is configured (for receiving Discord audio)
  - Settings → Voice & Video → Output Device
  - Select appropriate output device

### 3.3 Discord Transmission Test

- [ ] Join a test voice channel
  - Create or join a voice server
  - Enter a voice channel
- [ ] Voice clone audio is transmissible
  - Generate test speech: `python3 src/tts_voice_clone.py --mode local --synthesize "Testing Discord transmission" --output test.wav`
  - Route to virtual mic: `./scripts/route_audio.sh test.wav`
  - Verify audio is heard by Discord receivers
- [ ] Audio quality is acceptable
  - Voice is intelligible
  - No significant distortion
  - Latency is acceptable (<200ms)

---

## 4. Test Framework Readiness

### 4.1 Test Suite Configuration

- [ ] Integration test suite exists
  ```bash
  ls -la src/integration_test.py  # Should exist
  ```
- [ ] Test mode is switchable from mock to real
  - [ ] Test framework accepts `--mode` parameter
  - [ ] Valid modes: `mock`, `local`, `cloud`, `auto`
  - [ ] Default mode can be changed
- [ ] All test dependencies are installed
  ```bash
  pip install -r requirements.txt
  pip install pytest pytest-cov pytest-xdist
  ```

### 4.2 Test Execution Verification

- [ ] Mock mode tests pass (sanity check)
  ```bash
  python3 src/integration_test.py --mode mock
  # Expected: All tests pass
  ```
- [ ] Local mode tests are executable
  ```bash
  python3 src/integration_test.py --mode local
  # Expected: Tests run (may fail if TTS not fully functional)
  ```
- [ ] Latency measurement is implemented
  ```bash
  python3 src/integration_test.py --mode local --measure-latency
  # Expected: Latency measurements for each component
  ```

### 4.3 Test Results Reporting

- [ ] Test results are saved to file
  ```bash
  python3 src/integration_test.py --mode local --output results.json
  ls -la results.json  # Should exist
  ```
- [ ] Results include latency breakdown
  - Voice capture latency
  - TTS generation latency
  - Audio routing latency
  - End-to-end latency
- [ ] Results include pass/fail status
  - Each test has clear pass/fail indicator
  - Summary shows total passed/failed

---

## 5. Performance Requirements

### 5.1 Latency Targets

- [ ] End-to-end latency < 200ms (target: 130-160ms)
  ```bash
  python3 src/integration_test.py --mode local --measure-latency
  # Check: end_to_end_latency < 0.200
  ```
- [ ] Voice cloning latency < 150ms (local) or < 200ms (cloud)
  - Local TTS: `tts_generation_latency < 0.150`
  - Cloud TTS: `tts_generation_latency < 0.200`
- [ ] Audio routing latency < 50ms
  ```bash
  python3 src/audio_utils.py --measure-routing-latency
  # Check: routing_latency < 0.050
  ```
- [ ] Discord transmission latency < 100ms
  - Measured from audio generation to Discord reception
  - Requires two Discord clients to measure

### 5.2 Audio Quality Requirements

- [ ] Voice clone intelligibility > 80%
  - Word accuracy test: Play cloned voice sample to multiple listeners
  - Count correctly transcribed words
  - Accuracy = (correct_words / total_words) * 100
- [ ] No significant distortion
  - No crackling, popping, or digital artifacts
  - Consistent volume levels
  - Proper frequency response (human voice range: 300-3400Hz)
- [ ] Voice consistency maintained
  - Cloned voice sounds like reference voice
  - Same speaking rate and pitch
  - Consistent across multiple generations

---

## 6. Documentation Completeness

### 6.1 Technical Documentation

- [ ] Implementation tickets are closed
  - Ticket #2: Voice Capture Module → Status: Done
  - Ticket #3: Qwen TTS Integration → Status: Done
  - Ticket #4: Virtual Microphone Output → Status: Done
  - Ticket #5: Main Pipeline → Status: Done
- [ ] Code documentation is complete
  - All functions have docstrings
  - Parameters and return types are documented
  - Usage examples are provided
- [ ] API documentation is updated
  - Python API reference exists
  - Command-line interface documented
  - Configuration file format documented

### 6.2 User Documentation

- [ ] Setup instructions are clear
  - Step-by-step installation guide
  - Configuration steps documented
  - Troubleshooting section included
- [ ] Discord testing guide is complete
  - `DISCORD_TESTING_GUIDE.md` exists and is accurate
  - Screenshots or diagrams provided
  - Common issues and solutions listed
- [ ] Results documentation template exists
  - `INTEGRATION_TEST_RESULTS.md` template ready
  - Latency measurement format defined
  - Audio quality assessment criteria documented

---

## 7. Final Verification

### 7.1 System Readiness

- [ ] All critical dependencies are satisfied
  - Review Sections 1-6 above
  - All items marked as complete
- [ ] No blocking issues remain
  - No unresolved bugs
  - No missing dependencies
  - No known workarounds required

### 7.2 Test Execution

- [ ] Full integration test suite passes
  ```bash
  python3 src/integration_test.py --mode local --full-test
  # Expected: All tests pass
  ```
- [ ] Manual Discord test succeeds
  - Record voice sample
  - Create voice clone
  - Generate speech
  - Route to virtual mic
  - Verify audio in Discord
- [ ] Performance targets met
  - All latency measurements within thresholds
  - Audio quality acceptable
  - No critical issues identified

### 7.3 Documentation Update

- [ ] Integration test results documented
  - `INTEGRATION_TEST_RESULTS.md` created with actual results
  - Latency measurements recorded
  - Audio quality assessment included
  - Any issues or workarounds documented
- [ ] Handoff documentation is complete
  - Next worker can pick up and continue
  - All configuration values documented
  - Known issues and solutions recorded
  - Future enhancement suggestions included

---

## Unblock Criteria Summary

**Ticket #7 is ready to proceed when ALL of the following are TRUE:**

1. ✅ Implementation tickets #2, #3, #4, #5 are all marked as Done
2. ✅ Project is deployed to native Linux with PulseAudio or PipeWire
3. ✅ Virtual microphone is created and verified working
4. ✅ TTS backend (local or cloud) is functional
5. ✅ Voice recording works with real microphone
6. ✅ Discord is installed and can detect virtual microphone
7. ✅ Test suite runs in real mode (not mock)
8. ✅ All performance targets are met (latency < 200ms end-to-end)
9. ✅ Documentation is updated with actual test results

---

**If any item is incomplete, DO NOT unblock Ticket #7.**

---

**Last Updated**: April 21, 2026
**Version**: 1.0
**Maintained By**: Worker-Gamma-3cc5
