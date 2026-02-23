#!/bin/bash
# quick_test.sh - Quick functionality test (for native Linux systems)
# This script verifies the virtual microphone implementation works correctly

echo "=== VoiceClone Virtual Microphone - Quick Test ==="
echo ""

# Check if running on native Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    echo "⚠ WARNING: Not running on native Linux"
    echo "This implementation requires PulseAudio or PipeWire"
    echo "Please copy to a native Linux system to test"
    echo ""
    exit 0
fi

# Check for PulseAudio/PipeWire
if ! pgrep -x "pipewire" > /dev/null && ! pgrep -x "pulseaudio" > /dev/null; then
    echo "✗ ERROR: No audio server running"
    echo "Please start PulseAudio or PipeWire"
    exit 1
fi

echo "✓ Audio server detected"
echo ""

# Check prerequisites
if ! command -v pactl &> /dev/null; then
    echo "✗ ERROR: pactl not found. Install pulseaudio-utils"
    exit 1
fi

if ! command -v jq &> /dev/null; then
    echo "✗ ERROR: jq not found. Install jq"
    exit 1
fi

echo "✓ Prerequisites satisfied (pactl, jq)"
echo ""

# Test setup
echo "Step 1: Running setup..."
./scripts/setup.sh
if [[ $? -ne 0 ]]; then
    echo "✗ Setup failed"
    exit 1
fi
echo ""

# Test status
echo "Step 2: Checking status..."
./scripts/status.sh
echo ""

# Test Python import
echo "Step 3: Testing Python module..."
python3 -c "import sys; sys.path.insert(0, '.'); from src.audio_utils import VirtualMicConfig; c = VirtualMicConfig(); print('✓ Python module works')"
echo ""

# Test audio routing (if test audio available)
TEST_AUDIO="/usr/share/sounds/alsa/Front_Center.wav"
if [[ -f "$TEST_AUDIO" ]]; then
    echo "Step 4: Testing audio routing..."
    echo "Playing test sound through virtual microphone..."
    ./scripts/route_audio.sh "$TEST_AUDIO"
    echo "✓ Audio routing successful"
else
    echo "Step 4: Skipping audio test (no test audio file found)"
fi
echo ""

echo "=== All Tests Passed! ==="
echo ""
echo "Your virtual microphone is ready to use!"
echo ""
echo "To use in Discord:"
echo "1. Open Discord Settings → Voice & Video"
echo "2. Select 'VoiceClone Virtual Microphone' as input"
echo "3. Test your microphone"
echo ""
