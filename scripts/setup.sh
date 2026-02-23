#!/bin/bash
#
# setup.sh - Create and configure virtual microphone device for voiceclone
#
# This script creates a PulseAudio null sink that appears as a microphone input
# and routes audio output to it so Discord and other apps can select it.
#

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$PROJECT_ROOT/config"
CONFIG_FILE="$CONFIG_DIR/audio_config.json"
SINK_NAME="voiceclone_mic"
SAMPLE_RATE=48000
FORMAT="s16le"
CHANNELS=2

echo "=== VoiceClone Virtual Microphone Setup ==="
echo ""

# Check if running on Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    echo "ERROR: This script requires Linux with PulseAudio or PipeWire."
    echo "Current OS: $OSTYPE"
    exit 1
fi

# Detect audio server
echo "Detecting audio server..."
if pgrep -x "pipewire" > /dev/null; then
    AUDIO_SERVER="pipewire"
    echo "✓ Detected PipeWire (with PulseAudio compatibility layer)"
elif pgrep -x "pulseaudio" > /dev/null; then
    AUDIO_SERVER="pulseaudio"
    echo "✓ Detected PulseAudio"
else
    echo "ERROR: No supported audio server detected."
    echo "Please ensure PulseAudio or PipeWire is running."
    exit 1
fi

# Verify prerequisites
echo ""
echo "Verifying prerequisites..."

if [[ "$AUDIO_SERVER" == "pipewire" ]]; then
    if ! command -v pactl &> /dev/null; then
        echo "ERROR: 'pactl' not found. Please install pipewire-pulse."
        exit 1
    fi
    echo "✓ pactl available"
else
    if ! command -v pactl &> /dev/null; then
        echo "ERROR: 'pactl' not found. Please install pulseaudio-utils."
        exit 1
    fi
    if ! command -v pacmd &> /dev/null; then
        echo "ERROR: 'pacmd' not found. Please install pulseaudio-utils."
        exit 1
    fi
    echo "✓ pactl available"
    echo "✓ pacmd available"
fi

# Check if sink already exists
echo ""
echo "Checking for existing sink..."
if pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "WARNING: Sink '$SINK_NAME' already exists."
    echo "To recreate, run teardown.sh first."
    
    # Try to get existing sink info
    SINK_INFO=$(pactl list sinks | grep -A 20 "Name: $SINK_NAME" || true)
    if [[ -n "$SINK_INFO" ]]; then
        echo "Existing sink configuration found."
        
        # Update config with existing info
        mkdir -p "$CONFIG_DIR"
        cat > "$CONFIG_FILE" << EOF
{
  "sink_name": "$SINK_NAME",
  "sample_rate": $SAMPLE_RATE,
  "format": "$FORMAT",
  "channels": $CHANNELS,
  "audio_server": "$AUDIO_SERVER",
  "created_at": "$(date -Iseconds)",
  "status": "existing"
}
EOF
        echo "✓ Configuration updated in $CONFIG_FILE"
    fi
    exit 0
fi
echo "✓ No existing sink found, ready to create"

# Create the null sink
echo ""
echo "Creating null sink '$SINK_NAME'..."
echo "Configuration: ${SAMPLE_RATE}Hz, $FORMAT, $CHANNELS channels"

# Create null sink with specific configuration
pactl load-module module-null-sink \
    sink_name="$SINK_NAME" \
    sink_properties=device.description="VoiceClone\ Virtual\ Microphone" \
    rate=$SAMPLE_RATE \
    format="$FORMAT" \
    channels=$CHANNELS

if ! pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "ERROR: Failed to create sink '$SINK_NAME'"
    exit 1
fi
echo "✓ Null sink created successfully"

# Get sink info
SINK_INDEX=$(pactl list sinks short | grep "$SINK_NAME" | awk '{print $1}')
echo "✓ Sink index: $SINK_INDEX"

# Load loopback module to route sink monitor as capture device
echo ""
echo "Loading loopback module to route sink monitor as capture..."

# Find the monitor source for our sink
MONITOR_SOURCE="${SINK_NAME}.monitor"
if ! pactl list sources short | grep -q "$MONITOR_SOURCE"; then
    echo "ERROR: Monitor source '$MONITOR_SOURCE' not found"
    exit 1
fi
echo "✓ Monitor source found: $MONITOR_SOURCE"

# Load loopback - this creates a virtual capture device
LOOPBACK_INDEX=$(pactl load-module module-loopback \
    source="$MONITOR_SOURCE" \
    sink='auto_null' \
    latency_msec=1)

echo "✓ Loopback module loaded (index: $LOOPBACK_INDEX)"

# Save configuration
echo ""
echo "Saving configuration..."
mkdir -p "$CONFIG_DIR"

cat > "$CONFIG_FILE" << EOF
{
  "sink_name": "$SINK_NAME",
  "sink_index": $SINK_INDEX,
  "monitor_source": "$MONITOR_SOURCE",
  "loopback_index": $LOOPBACK_INDEX,
  "sample_rate": $SAMPLE_RATE,
  "format": "$FORMAT",
  "channels": $CHANNELS,
  "audio_server": "$AUDIO_SERVER",
  "created_at": "$(date -Iseconds)",
  "status": "active"
}
EOF

echo "✓ Configuration saved to $CONFIG_FILE"

# Verify setup
echo ""
echo "=== Verification ==="
echo "Sink: $SINK_NAME"
pactl list sinks short | grep "$SINK_NAME"
echo ""
echo "Monitor Source: $MONITOR_SOURCE"
pactl list sources short | grep "$MONITOR_SOURCE"
echo ""
echo "Capture Devices Available:"
pactl list sources short | grep -v ".monitor" || echo "  (No additional capture devices)"

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Virtual microphone '$SINK_NAME' is now ready!"
echo ""
echo "In Discord or other apps, look for 'VoiceClone Virtual Microphone'"
echo "as an available input device."
echo ""
echo "To check status, run: ./scripts/status.sh"
echo "To route audio, run: ./scripts/route_audio.sh <audio_file>"
echo "To remove the device, run: ./scripts/teardown.sh"
echo ""
