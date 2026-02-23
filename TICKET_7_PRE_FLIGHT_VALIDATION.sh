#!/bin/bash
# Ticket #7 Pre-Flight Validation Script
# Run this script to verify all dependencies are met before unblocking Ticket #7

set -e  # Exit on error

echo "=================================="
echo "Ticket #7 Pre-Flight Validation"
echo "=================================="
echo ""

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

PASS_COUNT=0
FAIL_COUNT=0
WARN_COUNT=0

check_pass() {
    echo -e "   ${GREEN}✓ PASS${NC}: $1"
    ((PASS_COUNT++))
}

check_fail() {
    echo -e "   ${RED}✗ FAIL${NC}: $1"
    ((FAIL_COUNT++))
}

check_warn() {
    echo -e "   ${YELLOW}⚠ WARN${NC}: $1"
    ((WARN_COUNT++))
}

# Check 1: Native Linux (not WSL)
echo "1. Environment Check"
if grep -qi microsoft /proc/version 2>/dev/null; then
    check_fail "Running in WSL - Native Linux required"
else
    check_pass "Running in native Linux"
fi

# Check 2: Audio Server
echo ""
echo "2. Audio Server"
AUDIO_SERVER_OK=false

if pulseaudio --check 2>/dev/null; then
    check_pass "PulseAudio is running"
    AUDIO_SERVER_OK=true
elif pgrep -x pipewire >/dev/null; then
    check_pass "PipeWire is running"
    AUDIO_SERVER_OK=true
else
    check_fail "No audio server running (PulseAudio or PipeWire required)"
fi

# Check 3: Kernel Modules
echo ""
echo "3. Audio Kernel Modules"
if lsmod | grep -q snd_loop; then
    check_pass "snd-aloop module loaded"
else
    check_warn "snd-aloop module not loaded (may need: sudo modprobe snd-aloop)"
fi

# Check 4: Real Microphone
echo ""
echo "4. Microphone Hardware"
if arecord -l 2>/dev/null | grep -q "card"; then
    check_pass "Microphone device available"
    echo "     Devices:"
    arecord -l 2>/dev/null | grep -A1 "card" | head -5 | sed 's/^/       /'
else
    check_fail "No microphone found"
fi

# Check 5: PortAudio
echo ""
echo "5. PortAudio Library"
if dpkg -l 2>/dev/null | grep -q portaudio19-dev || \
   rpm -qa 2>/dev/null | grep -q portaudio-devel || \
   which portaudio-config >/dev/null 2>&1; then
    check_pass "PortAudio development files installed"
else
    check_warn "PortAudio not found (may need: sudo apt-get install portaudio19-dev)"
fi

# Check 6: TTS Backend
echo ""
echo "6. TTS Backend"
TTS_OK=false

# Check for qwen-tts (local)
if python3 -c "from qwen_tts import Qwen3TTSModel" 2>/dev/null; then
    check_pass "Qwen TTS (local) available"
    TTS_OK=true
else
    echo "     Qwen TTS not available"
fi

# Check for dashscope (cloud)
if python3 -c "import dashscope" 2>/dev/null; then
    check_pass "DashScope API (cloud) available"
    TTS_OK=true
else
    echo "     DashScope not available"
fi

if [ "$TTS_OK" = false ]; then
    check_fail "No TTS backend available (install qwen-tts or dashscope)"
fi

# Check 7: Virtual Microphone Scripts
echo ""
echo "7. Virtual Microphone Infrastructure"
SCRIPT_DIR="/mnt/c/Users/fromt/voiceclone/scripts"

if [ -d "$SCRIPT_DIR" ]; then
    if [ -f "$SCRIPT_DIR/setup.sh" ]; then
        check_pass "setup.sh exists"
    else
        check_fail "setup.sh not found"
    fi
    
    if [ -f "$SCRIPT_DIR/status.sh" ]; then
        check_pass "status.sh exists"
    else
        check_fail "status.sh not found"
    fi
else
    check_fail "Scripts directory not found"
fi

# Check 8: Test Framework
echo ""
echo "8. Test Framework"
SRC_DIR="/mnt/c/Users/fromt/voiceclone/src"

if [ -f "$SRC_DIR/integration_test.py" ]; then
    check_pass "integration_test.py exists"
else
    check_fail "integration_test.py not found"
fi

if [ -f "$SRC_DIR/tts_voice_clone.py" ]; then
    check_pass "tts_voice_clone.py exists"
else
    check_fail "tts_voice_clone.py not found"
fi

if [ -f "$SRC_DIR/record_voice.py" ]; then
    check_pass "record_voice.py exists"
else
    check_fail "record_voice.py not found"
fi

# Check 9: Discord
echo ""
echo "9. Discord Application"
if which discord >/dev/null 2>&1; then
    check_pass "Discord installed ($(which discord))"
elif flatpak list 2>/dev/null | grep -qi discord; then
    check_pass "Discord installed (Flatpak)"
elif [ -f "/usr/share/discord/Discord" ]; then
    check_pass "Discord installed (system package)"
else
    check_warn "Discord not found (manual verification required in GUI)"
fi

# Check 10: Configuration
echo ""
echo "10. Configuration"
CONFIG_DIR="/mnt/c/Users/fromt/voiceclone/config"

if [ -f "$CONFIG_DIR/audio_config.json" ]; then
    check_pass "audio_config.json exists"
else
    check_fail "audio_config.json not found"
fi

# Summary
echo ""
echo "=================================="
echo "Validation Summary"
echo "=================================="
echo -e "${GREEN}Passed${NC}: $PASS_COUNT"
echo -e "${YELLOW}Warnings${NC}: $WARN_COUNT"
echo -e "${RED}Failed${NC}: $FAIL_COUNT"
echo ""

if [ $FAIL_COUNT -eq 0 ] && [ $WARN_COUNT -le 1 ]; then
    echo -e "${GREEN}✓ Environment is ready for Ticket #7 execution${NC}"
    exit 0
elif [ $FAIL_COUNT -eq 0 ]; then
    echo -e "${YELLOW}⚠ Environment mostly ready, check warnings above${NC}"
    exit 0
else
    echo -e "${RED}✗ Environment not ready - fix failures above${NC}"
    exit 1
fi
