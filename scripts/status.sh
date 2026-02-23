#!/bin/bash
#
# status.sh - Check status of virtual microphone device
#
# This script verifies the virtual microphone is working and shows detailed status.
#

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$PROJECT_ROOT/config"
CONFIG_FILE="$CONFIG_DIR/audio_config.json"
SINK_NAME="voiceclone_mic"

echo "=== VoiceClone Virtual Microphone Status ==="
echo ""

# Detect audio server
echo "Audio Server:"
if pgrep -x "pipewire" > /dev/null; then
    AUDIO_SERVER="pipewire"
    echo "  ✓ PipeWire (with PulseAudio compatibility)"
elif pgrep -x "pulseaudio" > /dev/null; then
    AUDIO_SERVER="pulseaudio"
    echo "  ✓ PulseAudio"
else
    echo "  ✗ No supported audio server detected"
    echo "  Please start PulseAudio or PipeWire"
    exit 1
fi
echo ""

# Check config file
echo "Configuration:"
if [[ -f "$CONFIG_FILE" ]]; then
    echo "  ✓ Configuration file found: $CONFIG_FILE"
    echo ""
    echo "Configuration Details:"
    jq -r 'to_entries | .[] | "  \(.key): \(.value)"' "$CONFIG_FILE" 2>/dev/null || echo "  (Unable to parse config)"
    
    SINK_NAME=$(jq -r '.sink_name' "$CONFIG_FILE" 2>/dev/null || echo "$SINK_NAME")
    SAMPLE_RATE=$(jq -r '.sample_rate' "$CONFIG_FILE" 2>/dev/null || echo "unknown")
    STATUS=$(jq -r '.status' "$CONFIG_FILE" 2>/dev/null || echo "unknown")
    echo ""
    echo "  Status: $STATUS"
else
    echo "  ✗ Configuration file not found: $CONFIG_FILE"
    echo "  Run ./scripts/setup.sh first"
fi
echo ""

# Check sink
echo "Null Sink:"
if pactl list sinks short | grep -q "$SINK_NAME"; then
    SINK_INDEX=$(pactl list sinks short | grep "$SINK_NAME" | awk '{print $1}')
    SINK_INFO=$(pactl list sinks | grep -A 10 "Name: $SINK_NAME")
    echo "  ✓ Sink exists: $SINK_NAME (index: $SINK_INDEX)"
    echo ""
    echo "  Sink Details:"
    echo "$SINK_INFO" | sed 's/^/    /'
else
    echo "  ✗ Sink not found: $SINK_NAME"
    echo "  Run ./scripts/setup.sh to create it"
fi
echo ""

# Check monitor source
echo "Monitor Source:"
MONITOR_SOURCE="${SINK_NAME}.monitor"
if pactl list sources short | grep -q "$MONITOR_SOURCE"; then
    SOURCE_INDEX=$(pactl list sources short | grep "$MONITOR_SOURCE" | awk '{print $1}')
    echo "  ✓ Monitor source exists: $MONITOR_SOURCE (index: $SOURCE_INDEX)"
else
    echo "  ✗ Monitor source not found: $MONITOR_SOURCE"
fi
echo ""

# Check for loopback modules
echo "Loopback Module:"
LOOPBACK_FOUND=false
for MODULE in $(pactl list modules short | grep module-loopback | awk '{print $1}'); do
    MODULE_ARGS=$(pactl list modules | grep -A 5 "Molecule #${MODULE}" | grep "Argument:" | sed 's/Argument: //' || true)
    if echo "$MODULE_ARGS" | grep -q "$MONITOR_SOURCE"; then
        echo "  ✓ Loopback module found (index: $MODULE)"
        LOOPBACK_FOUND=true
        break
    fi
done

if [[ "$LOOPBACK_FOUND" == false ]]; then
    echo "  ✗ No loopback module found for this sink"
    echo "  The sink may not appear as a capture device"
fi
echo ""

# List all capture devices
echo "Available Capture Devices:"
pactl list sources short | grep -v ".monitor" | while read -r line; do
    INDEX=$(echo "$line" | awk '{print $1}')
    NAME=$(echo "$line" | awk '{print $2}')
    echo "  [$INDEX] $NAME"
done
echo ""

# Check if our device appears as a capture device
echo "Virtual Microphone as Capture Device:"
# Note: The loopback creates a virtual capture source
# We check for sources that might be related to our setup
CAPTURE_AVAILABLE=false
pactl list sources | grep -B 20 "Name:.*loopback" | grep -q "device.description.*VoiceClone" && CAPTURE_AVAILABLE=true

if [[ "$CAPTURE_AVAILABLE" == true ]]; then
    echo "  ✓ VoiceClone appears as a capture device"
else
    echo "  ℹ Virtual microphone may appear differently in applications"
    echo "  Look for: 'VoiceClone Virtual Microphone' or similar"
fi
echo ""

# Test audio flow (optional)
echo "Audio Flow Test:"
if pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "  To test audio flow, play a test beep:"
    echo "  paplay -d $SINK_NAME /usr/share/sounds/alsa/Front_Center.wav"
    echo "  Or run: ./scripts/route_audio.sh <audio_file>"
else
    echo "  ⚠ Sink not available, cannot test audio flow"
fi
echo ""

# Summary
echo "=== Summary ==="
if [[ -f "$CONFIG_FILE" ]] && pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "✓ Virtual microphone is configured and active"
    echo ""
    echo "Next steps:"
    echo "  1. Open Discord or other audio application"
    echo "  2. Go to Voice/Video settings"
    echo "  3. Select 'VoiceClone Virtual Microphone' as input device"
    echo "  4. Test by routing audio: ./scripts/route_audio.sh <file>"
else
    echo "✗ Virtual microphone is not properly configured"
    echo ""
    echo "To fix:"
    echo "  1. Run: ./scripts/setup.sh"
    echo "  2. Check status again: ./scripts/status.sh"
fi
echo ""
