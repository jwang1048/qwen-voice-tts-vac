#!/bin/bash
#
# teardown.sh - Remove virtual microphone device for voiceclone
#
# This script removes the PulseAudio null sink and associated modules.
# It is idempotent - safe to run even if device doesn't exist.
#

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$PROJECT_ROOT/config"
CONFIG_FILE="$CONFIG_DIR/audio_config.json"
SINK_NAME="voiceclone_mic"

echo "=== VoiceClone Virtual Microphone Teardown ==="
echo ""

# Check if config exists
if [[ ! -f "$CONFIG_FILE" ]]; then
    echo "WARNING: Configuration file not found: $CONFIG_FILE"
    echo "Attempting to remove any existing '$SINK_NAME' sink..."
else
    echo "Reading configuration from $CONFIG_FILE"
    SINK_NAME=$(jq -r '.sink_name' "$CONFIG_FILE" 2>/dev/null || echo "$SINK_NAME")
    LOOPBACK_INDEX=$(jq -r '.loopback_index' "$CONFIG_FILE" 2>/dev/null || echo "")
    echo "✓ Sink name: $SINK_NAME"
fi

# Check if sink exists
if ! pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "✓ Sink '$SINK_NAME' not found (already removed)"
else
    echo "Found sink '$SINK_NAME'"
    
    # Get sink index
    SINK_INDEX=$(pactl list sinks short | grep "$SINK_NAME" | awk '{print $1}')
    echo "✓ Sink index: $SINK_INDEX"
fi

# Check monitor source
MONITOR_SOURCE="${SINK_NAME}.monitor"
if ! pactl list sources short | grep -q "$MONITOR_SOURCE"; then
    echo "✓ Monitor source '$MONITOR_SOURCE' not found"
else
    echo "✓ Monitor source found: $MONITOR_SOURCE"
fi

# Unload loopback module if we have the index
if [[ -n "$LOOPBACK_INDEX" ]]; then
    echo ""
    echo "Unloading loopback module (index: $LOOPBACK_INDEX)..."
    if pactl unload-module "$LOOPBACK_INDEX" 2>/dev/null; then
        echo "✓ Loopback module unloaded"
    else
        echo "WARNING: Failed to unload loopback module (may already be removed)"
    fi
else
    # Try to find and unload any loopback modules using our sink
    echo ""
    echo "Searching for loopback modules using '$SINK_NAME'..."
    
    # Get list of loaded modules
    MODULES=$(pactl list modules short | awk '{print $1}')
    for MODULE_INDEX in $MODULES; do
        MODULE_ARGS=$(pactl list modules | grep -A 5 "Molecule #${MODULE_INDEX}" | grep "Argument:" | sed 's/Argument: //' || true)
        if echo "$MODULE_ARGS" | grep -q "$MONITOR_SOURCE"; then
            echo "Found loopback module (index: $MODULE_INDEX)"
            if pactl unload-module "$MODULE_INDEX" 2>/dev/null; then
                echo "✓ Loopback module unloaded"
            else
                echo "WARNING: Failed to unload module $MODULE_INDEX"
            fi
        fi
    done
fi

# Remove the null sink
if [[ -n "$SINK_INDEX" ]] && pactl list sinks short | grep -q "$SINK_NAME"; then
    echo ""
    echo "Removing null sink '$SINK_NAME'..."
    if pactl unload-module "$SINK_INDEX" 2>/dev/null; then
        echo "✓ Null sink removed"
    else
        echo "WARNING: Failed to unload sink module (may already be removed)"
    fi
else
    echo ""
    echo "✓ Null sink already removed"
fi

# Verify removal
echo ""
echo "=== Verification ==="
if pactl list sinks short | grep -q "$SINK_NAME"; then
    echo "WARNING: Sink '$SINK_NAME' still exists"
    echo "You may need to manually remove it:"
    echo "  pactl unload-module \$(pactl list sinks short | grep '$SINK_NAME' | awk '{print \$1}')"
else
    echo "✓ Sink '$SINK_NAME' removed"
fi

# Clean up config
if [[ -f "$CONFIG_FILE" ]]; then
    echo ""
    echo "Removing configuration file..."
    rm "$CONFIG_FILE"
    echo "✓ Configuration removed"
fi

echo ""
echo "=== Teardown Complete ==="
echo ""
echo "Virtual microphone has been removed."
echo "Run ./scripts/setup.sh to recreate it."
echo ""
