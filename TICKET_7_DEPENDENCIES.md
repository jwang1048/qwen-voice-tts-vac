# Dependency Checklist for Ticket #7

**Ticket**: Integration Testing with Discord
**Status**: BLOCKED - Awaiting Implementation

---

## Pre-Flight Checklist

Before unblocking Ticket #7, verify the following dependencies are complete.

---

## 1. Core Infrastructure (✅ COMPLETE)

- [x] Virtual microphone setup script (`scripts/setup.sh`)
- [x] Virtual microphone teardown script (`scripts/teardown.sh`)
- [x] Status checking script (`scripts/status.sh`)
- [x] Audio routing script (`scripts/route_audio.sh`)
- [x] Python audio utilities (`src/audio_utils.py`)
- [x] Configuration file (`config/audio_config.json`)

**Status**: ✅ READY - 1,330 lines of working infrastructure

---

## 2. TTS Voice Cloning (❌ NOT IMPLEMENTED)

### Option A: Local Qwen TTS (Choose One)

- [ ] Install `qwen-tts` package
  ```bash
  pip install -U qwen-tts
  ```

- [ ] Verify installation works
  ```bash
  python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"
  ```

- [ ] Implement voice profile creation in `src/tts_voice_clone.py`
  - Function: `create_voice_profile(reference_audio, reference_text)`
  - Returns: profile_id or profile object
  - Stores: profile in local filesystem

- [ ] Implement speech synthesis in `src/tts_voice_clone.py`
  - Function: `synthesize_speech(text, voice_profile)`
  - Returns: audio data (numpy array or WAV file)
  - Parameters: sample_rate, format, quality settings

- [ ] Test with sample voice and text
  - Record 15-second sample
  - Create profile
  - Generate speech
  - Verify audio quality

### Option B: Cloud DashScope API (Choose One)

- [ ] Obtain DashScope API key
  - Visit: https://www.alibabacloud.com/help/model-studio/get-api-key
  - Create account and generate API key

- [ ] Set environment variable
  ```bash
  export DASHSCOPE_API_KEY="your-key-here"
  ```

- [ ] Install `dashscope` package
  ```bash
  pip install dashscope
  ```

- [ ] Verify installation works
  ```bash
  python3 -c "import dashscope; print('OK')"
  ```

- [ ] Implement voice profile enrollment in `src/tts_voice_clone.py`
  - Function: `enroll_voice(reference_audio, target_model)`
  - Returns: voice_profile_id
  - Uses: `qwen-voice-enrollment` model

- [ ] Implement speech synthesis in `src/tts_voice_clone.py`
  - Function: `synthesize_speech(text, voice_profile_id)`
  - Returns: audio data
  - Uses: `qwen3-tts-vc-realtime` model

- [ ] Test with sample voice and text
  - Enroll voice profile
  - Generate speech
  - Verify audio quality

**Status**: ❌ BLOCKED - Neither option implemented yet

---

## 3. Voice Recording (❌ NOT FUNCTIONAL - WSL Limitation)

- [ ] Deploy to native Linux system
- [ ] Verify microphone access works
  ```bash
  arecord -l  # List recording devices
  ```
- [ ] Test `src/record_voice.py` with real microphone
  ```bash
  python3 src/record_voice.py --duration 15 --output test.wav
  ```
- [ ] Verify audio quality of recording
- [ ] Test various audio quality settings
  - Sample rate: 44100 Hz (standard) or 48000 Hz (CD quality)
  - Bit depth: 16-bit (standard)
  - Channels: Mono (for voice)

**Status**: ❌ BLOCKED - Requires native Linux deployment

---

## 4. Audio Server Setup (❌ NOT AVAILABLE - WSL Limitation)

- [ ] Deploy to native Linux system
- [ ] Install PulseAudio OR PipeWire
  ```bash
  # Ubuntu/Debian
  sudo apt-get install -y pulseaudio pulseaudio-utils

  # OR PipeWire
  sudo apt-get install -y pipewire pipewire-pulse
  ```
- [ ] Verify audio server is running
  ```bash
  pulseaudio --check
  echo $?  # Should be 0
  ```
- [ ] Run virtual microphone setup
  ```bash
  ./scripts/setup.sh
  ```
- [ ] Verify virtual microphone created
  ```bash
  ./scripts/status.sh
  ```
- [ ] Test audio routing
  ```bash
  ./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
  ```

**Status**: ❌ BLOCKED - Requires native Linux deployment

---

## 5. Discord Application (❌ NOT AVAILABLE - WSL Limitation)

- [ ] Install Discord on Linux
  ```bash
  # Download from discord.com or use package manager
  ```
- [ ] Launch Discord
- [ ] Navigate to Settings → Voice & Video
- [ ] Verify "VoiceClone Virtual Microphone" appears in Input Device list
- [ ] Test microphone in Discord settings
- [ ] Join a voice channel and verify audio transmission

**Status**: ❌ BLOCKED - Requires native Linux with GUI

---

## 6. Integration Test Suite (✅ READY - Needs Mode Switch)

- [x] Test framework exists (`src/integration_test.py`)
- [x] Mock mode works (already validated)
- [ ] Switch from mock mode to real mode
  - Modify `mode="mock"` → `mode="local"` or `mode="cloud"`
  - Remove mock audio generation
  - Use real microphone input
  - Use real TTS backend
- [ ] Test voice recording (real)
- [ ] Test voice cloning (real)
- [ ] Test audio routing (real)
- [ ] Measure actual latency
- [ ] Document real test results

**Status**: ⏸️ READY - Cannot execute until dependencies resolved

---

## 7. Performance Requirements (⏸️ TO BE MEASURED)

When unblocked, measure and verify:

- [ ] End-to-end latency < 200ms
  - Target: 130-160ms
- [ ] Voice cloning latency
  - Local: < 150ms
  - Cloud: < 200ms
- [ ] Audio routing latency < 50ms
- [ ] Discord transmission latency < 100ms
- [ ] Audio quality assessment
  - Voice clone intelligibility > 80%
  - No significant distortion
  - Voice consistency maintained

**Status**: ⏸️ CANNOT MEASURE - Dependencies not met

---

## 8. Documentation (✅ READY - Needs Updates)

- [x] Test framework documentation exists
- [x] Discord testing guide exists
- [ ] Update with real test results
- [ ] Document actual latency measurements
- [ ] Document audio quality assessment
- [ ] Document any issues or workarounds
- [ ] Create final integration test report

**Status**: ⏸️ PARTIAL - Updates pending real test execution

---

## Unblock Criteria

Ticket #7 is ready to proceed when ALL of the following are complete:

### Must-Have (Critical Path)

- [ ] **TTS Implementation Complete**
  - Either Qwen TTS local OR DashScope cloud is fully functional
  - Voice profile creation works
  - Speech synthesis works
  - Audio quality is acceptable

- [ ] **Native Linux Deployment**
  - Project deployed to Linux with PulseAudio/PipeWire
  - Virtual microphone setup and verified
  - Audio routing functional

- [ ] **Voice Recording Functional**
  - Real microphone access works
  - Recording module produces high-quality audio

- [ ] **Discord Available**
  - Discord installed on Linux
  - Virtual microphone detectable in Discord
  - Audio transmission verifiable

### Nice-to-Have (Performance)

- [ ] Latency meets targets (< 200ms end-to-end)
- [ ] Voice quality is high (> 80% intelligibility)
- [ ] Audio processing is optimized
- [ ] Error handling is robust

---

## Implementation Tickets Required

The following implementation tickets should be created:

1. **Implement Qwen TTS Local Integration**
   - Install and configure qwen-tts
   - Implement voice profile creation
   - Implement speech synthesis
   - Test and validate

2. **OR Implement DashScope Cloud API Integration**
   - Get API key
   - Install dashscope package
   - Implement voice enrollment
   - Implement speech synthesis
   - Test and validate

3. **Deploy to Native Linux Environment**
   - Set up Linux system
   - Install audio server (PulseAudio/PipeWire)
   - Configure virtual microphone
   - Install Discord
   - Test environment

**Note**: Tickets 1 and 2 are alternatives - complete ONE. Ticket 3 is required.

---

## Next Actions

### For Project Manager

1. Create implementation tickets (see above)
2. Assign tickets to appropriate workers
3. Track implementation progress
4. When implementation complete, re-assign Ticket #7

### For Implementation Workers

1. Complete assigned implementation tickets
2. Test implementation thoroughly
3. Provide clear documentation of what was built
4. Mark tickets as complete

### For Future Ticket #7 Worker (When Unblocked)

1. Review this checklist
2. Verify all dependencies are met
3. Switch test suite from mock to real mode
4. Execute integration tests
5. Measure and document results
6. Update final documentation

---

## Quick Reference: What's Done vs. What's Missing

| Component | Status | Lines | Ready? |
|-----------|--------|-------|--------|
| **Infrastructure** | ✅ Complete | 1,330 | ✅ Yes |
| **Test Framework** | ✅ Complete | 1,546 | ⏸️ Needs mode switch |
| **Documentation** | ✅ Complete | 34.2 KB | ⏸️ Needs updates |
| **TTS Local** | ❌ Missing | 0 | ❌ No |
| **TTS Cloud** | ❌ Missing | 0 | ❌ No |
| **Real Recording** | ❌ Missing | 0 | ❌ No |
| **Linux Deployment** | ❌ Missing | 0 | ❌ No |

---

**Last Updated**: April 20, 2026
**Maintained By**: Worker-Gamma-3cc5
**Status**: BLOCKED - Awaiting implementation tickets
