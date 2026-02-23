# Ticket #7 Reactivation Checklist

**Ticket**: Integration Testing with Discord
**Current Status**: BLOCKED
**Last Updated**: April 21, 2026
**Maintained By**: Worker-Gamma-3cc5

---

## Reactivation Prerequisites

Before unblocking and reassigning Ticket #7, verify ALL of the following criteria are met.

---

## 1. Implementation Tickets Complete (MUST BE CLOSED)

### Required Tickets

- [ ] **Ticket #2: Implement Voice Capture Module** - Status: `_________`
  - Microphone recording module functional
  - Audio quality validation implemented
  - Voice sample library created

- [ ] **Ticket #3: Implement Qwen TTS Integration** - Status: `_________`
  - Local Qwen TTS model installed and configured
  - OR Cloud DashScope API integration complete
  - Voice profile creation workflow implemented
  - Speech synthesis pipeline functional

- [ ] **Ticket #4: Implement Virtual Microphone Output** - Status: `_________`
  - Virtual microphone device setup verified
  - Audio routing from TTS to virtual mic working
  - Null sink and loopback modules configured

- [ ] **Ticket #5: Build Main Pipeline** - Status: `_________`
  - End-to-end pipeline orchestrator implemented
  - Voice capture → TTS → virtual mic flow working
  - Error handling and logging complete

**✅ ALL FOUR TICKETS MUST BE CLOSED BEFORE TICKET #7 CAN PROCEED**

---

## 2. Native Linux Environment Deployed

### System Requirements

- [ ] **Operating System**: Native Linux (Ubuntu 22.04+ recommended)
  - ❌ NOT: Windows Subsystem for Linux (WSL)
  - ❌ NOT: Container without audio passthrough
  - ✅ REQUIRED: Bare metal or VM with full audio support

- [ ] **Audio Server Installed**: PulseAudio OR PipeWire
  ```bash
  # Verify PulseAudio
  pulseaudio --check && echo "PulseAudio running: $?"

  # OR Verify PipeWire
  pipewire --version
  ```

- [ ] **Kernel Modules Available**:
  ```bash
  # Check for snd-aloop (virtual loopback)
  lsmod | grep snd_loop
  # OR verify module can be loaded
  sudo modprobe snd-aloop
  ```

- [ ] **Real Microphone Hardware**:
  ```bash
  # List capture devices
  arecord -l
  # Should show at least one hardware capture device
  ```

- [ ] **PortAudio Library**:
  ```bash
  # Check for PortAudio development headers
  dpkg -l | grep portaudio19-dev
  # OR
  yum list installed | grep portaudio-devel
  ```

---

## 3. TTS Backend Operational

### Option A: Local Qwen TTS

- [ ] **Package Installed**:
  ```bash
  pip list | grep qwen-tts
  ```

- [ ] **Model Downloaded**:
  - Qwen3-TTS model files present
  - Model accessible from application code

- [ ] **Import Test Passes**:
  ```bash
  python3 -c "from qwen_tts import Qwen3TTSModel; print('OK')"
  ```

- [ ] **Synthesis Test Works**:
  ```bash
  python3 src/tts_voice_clone.py --mode local --synthesize "Hello world" --profile my_voice --output test_speech.wav
  # Should generate valid WAV file
  ```

### Option B: Cloud DashScope API

- [ ] **API Key Configured**:
  ```bash
  echo $DASHSCOPE_API_KEY
  # Should return a non-empty string
  ```

- [ ] **Package Installed**:
  ```bash
  pip list | grep dashscope
  ```

- [ ] **Import Test Passes**:
  ```bash
  python3 -c "import dashscope; print('OK')"
  ```

- [ ] **Enrollment Test Works**:
  ```bash
  # Voice enrollment should succeed
  python3 src/tts_voice_clone.py --mode cloud --enroll reference.wav --target-model qwen-voice-enrollment
  ```

**✅ AT LEAST ONE TTS BACKEND MUST BE FULLY OPERATIONAL**

---

## 4. Virtual Microphone Configured

- [ ] **Setup Script Executed**:
  ```bash
  ./scripts/setup.sh
  # Should complete without errors
  ```

- [ ] **Virtual Device Created**:
  ```bash
  ./scripts/status.sh
  # Should show "Virtual Microphone: ONLINE"
  ```

- [ ] **Device Listed in System**:
  ```bash
  # PulseAudio
  pactl list sources short | grep VoiceClone
  
  # OR PipeWire
  pw-link -i | grep VoiceClone
  ```

- [ ] **Audio Routing Test**:
  ```bash
  ./scripts/route_audio.sh /usr/share/sounds/alsa/Front_Center.wav
  # Should route audio successfully
  ```

---

## 5. Discord Application Available

- [ ] **Discord Installed**:
  ```bash
  which discord
  # OR
  flatpak list | grep discord
  ```

- [ ] **Discord Launches**:
  ```bash
  discord &
  # Should open GUI application
  ```

- [ ] **Virtual Mic Detectable in Discord**:
  - Open Discord → Settings → Voice & Video
  - Check Input Device dropdown
  - "VoiceClone Virtual Microphone" should appear
  - Select it as input device

- [ ] **Mic Test in Discord**:
  - Use Discord's microphone test feature
  - Test audio should be audible in test playback

---

## 6. Test Suite Ready for Real Mode

- [ ] **Mock Mode Switch Disabled**:
  - In `src/integration_test.py`: `mode = "mock"` → `mode = "local"` OR `mode = "cloud"`
  - In `src/tts_voice_clone.py`: `MOCK_MODE = False`
  - In `src/record_voice.py`: `WSL_MOCK_MODE = False`

- [ ] **Test Dependencies Installed**:
  ```bash
  pip install pytest pytest-cov
  pip install -r requirements.txt  # or equivalent
  ```

- [ ] **Test Configuration Updated**:
  - `config/audio_config.json` updated with real device names
  - Test parameters set for actual hardware

- [ ] **Dry Run Successful**:
  ```bash
  python3 src/integration_test.py --dry-run --mode local
  # Should validate all components without executing
  ```

---

## 7. Pre-Flight Test Suite

Before full integration testing, run this quick validation:

```bash
#!/bin/bash
# Quick pre-flight validation script

echo "=== Ticket #7 Pre-Flight Check ==="

# Check 1: Audio server
echo "1. Audio server..."
if pulseaudio --check 2>/dev/null || pgrep pipewire >/dev/null; then
    echo "   ✅ Audio server running"
else
    echo "   ❌ Audio server not running"
    exit 1
fi

# Check 2: Virtual microphone
echo "2. Virtual microphone..."
if ./scripts/status.sh | grep -q "ONLINE"; then
    echo "   ✅ Virtual microphone online"
else
    echo "   ❌ Virtual microphone not configured"
    exit 1
fi

# Check 3: TTS backend
echo "3. TTS backend..."
if python3 -c "from qwen_tts import Qwen3TTSModel" 2>/dev/null || \
   python3 -c "import dashscope" 2>/dev/null; then
    echo "   ✅ TTS backend available"
else
    echo "   ❌ TTS backend not available"
    exit 1
fi

# Check 4: Microphone
echo "4. Microphone access..."
if arecord -l | grep -q "card"; then
    echo "   ✅ Microphone available"
else
    echo "   ❌ No microphone found"
    exit 1
fi

# Check 5: Discord
echo "5. Discord..."
if which discord >/dev/null 2>&1 || flatpak list | grep -q discord; then
    echo "   ✅ Discord installed"
else
    echo "   ⚠️  Discord not found (manual verification required)"
fi

echo ""
echo "=== Pre-Flight Complete ==="
echo "Ready to execute integration tests!"
```

Run with:
```bash
bash /mnt/c/Users/fromt/voiceclone/TICKET_7_PRE_FLIGHT_VALIDATION.sh
```

---

## 8. Performance Targets (To Be Measured When Unblocked)

### Latency Requirements

- [ ] **End-to-End Latency**: < 200ms (target: 130-160ms)
  - Voice capture: < 50ms
  - TTS inference: < 150ms (local) or < 200ms (cloud)
  - Virtual mic routing: < 50ms
  - Discord transmission: < 100ms

### Quality Requirements

- [ ] **Voice Intelligibility**: > 80% word accuracy
- [ ] **Audio Quality**: Clear, no significant distortion
- [ ] **Voice Consistency**: Cloned voice sounds like reference
- [ ] **No Artifacts**: No clicks, pops, or dropouts

---

## 9. Documentation Updates Required

Before ticket closure, update these documents:

- [ ] **INTEGRATION_TEST_RESULTS.md**
  - Replace mock results with real measurements
  - Add actual latency breakdown
  - Include audio quality assessment

- [ ] **DISCORD_TESTING_GUIDE.md**
  - Verify steps work with real environment
  - Add screenshots (optional)
  - Document any workarounds found

- [ ] **TICKET_7_BLOCKED_STATUS.md**
  - Update status to "COMPLETED"
  - Archive blocker information
  - Link to final results

---

## 10. Handoff Checklist for Reassignment

When all above criteria are met and ticket is ready to proceed:

- [ ] All 4 implementation tickets (#2, #3, #4, #5) are CLOSED
- [ ] Native Linux environment is set up and validated
- [ ] TTS backend (local OR cloud) is operational
- [ ] Virtual microphone is configured and tested
- [ ] Discord is installed and recognizes virtual mic
- [ ] Test suite is switched from mock to real mode
- [ ] Pre-flight validation script passes
- [ ] Project manager is notified of readiness
- [ ] Worker is assigned to native Linux environment
- [ ] All blocking documentation is archived

---

## Reactivation Procedure

1. **Verify All Checkboxes**: Ensure all items in this checklist are marked as complete
2. **Run Pre-Flight Script**: Execute the validation script above
3. **Update Ticket Status**: Change ticket status from "BLOCKED" to "TODO"
4. **Assign to Worker**: Assign ticket to a worker with access to native Linux environment
5. **Notify Team**: Send notification that Ticket #7 is ready for execution
6. **Monitor Progress**: Track integration test execution and results

---

## Quick Reference: What's Already Done

These deliverables are complete and ready to use when ticket reactivates:

### Code (2,662 lines total)
- ✅ **Virtual Mic Infrastructure** (961 lines)
  - `scripts/setup.sh` - Virtual microphone creation
  - `scripts/teardown.sh` - Virtual microphone removal
  - `scripts/status.sh` - System status checking
  - `scripts/route_audio.sh` - Audio routing
  - `src/audio_utils.py` - Python audio utilities

- ✅ **Test Framework** (1,701 lines)
  - `src/integration_test.py` - Test suite (needs mode switch)
  - `src/record_voice.py` - Recording module (ready for real mic)
  - `src/tts_voice_clone.py` - TTS module (needs backend integration)

### Documentation (Ready for Updates)
- ✅ `TICKET_7_BLOCKED_STATUS.md` - Blocker analysis
- ✅ `TICKET_7_DEPENDENCIES.md` - Dependency checklist
- ✅ `TICKET_7_HANDOFF.md` - Handoff guide
- ✅ `DISCORD_TESTING_GUIDE.md` - User testing instructions
- ✅ `INTEGRATION_TEST_RESULTS.md` - Results template
- ✅ `TICKET_7_PRE_FLIGHT_CHECKLIST.md` - Pre-flight validation

### Configuration
- ✅ `config/audio_config.json` - Device configuration (may need updates)

---

## Contact Information

**For Questions About Blockers**:
- Review `TICKET_7_BLOCKED_STATUS.md`
- Review `TICKET_7_DEPENDENCIES.md`
- Contact Worker-Gamma-3cc5 (creator of this checklist)

**For Implementation Status**:
- Check tickets #2, #3, #4, #5 status
- Review implementation ticket documentation
- Contact assigned implementation workers

**For Reactivation**:
- Contact Project Manager
- Ensure native Linux environment is provisioned
- Verify all TTS backend components are operational

---

## Reactivation Signature

When ready to reactivate, sign below:

**Project Manager**: _______________________ Date: ___________

**Implementation Lead**: _______________________ Date: ___________

**Assigned Worker**: _______________________ Date: ___________

---

**Document Version**: 1.0
**Created**: April 21, 2026
**Last Updated**: April 21, 2026
**Status**: ACTIVE - Use for reactivation verification
