#!/bin/bash
#
# route_audio.sh - Route audio file/stream to virtual microphone
#
# This script routes audio content to the VoiceClone virtual microphone
# so it can be picked up by Discord and other applications.
#

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$PROJECT_ROOT/config"
CONFIG_FILE="$CONFIG_DIR/audio_config.json"
SINK_NAME="voiceclone_mic"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=== VoiceClone Audio Router ==="
echo ""

# Check arguments
if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <audio_file> [--loop]"
    echo ""
    echo "Arguments:"
    echo "  audio_file    Path to audio file (WAV, MP3, OGG, FLAC, etc.)"
    echo "  --loop        Loop the audio continuously (Ctrl+C to stop)"
    echo ""
    echo "Examples:"
    echo "  $0 /path/to/audio.wav"
    echo "  $0 /path/to/background.mp3 --loop"
    echo ""
    echo "Supported formats: WAV, MP3, OGG, FLAC, and any format supported by ffmpeg"
    exit 1
fi

AUDIO_FILE="$1"
LOOP_MODE=false
if [[ "$2" == "--loop" ]]; then
    LOOP_MODE=true
fi

# Check if file exists
if [[ ! -f "$AUDIO_FILE" ]]; then
    echo -e "${RED}ERROR: Audio file not found: $AUDIO_FILE${NC}"
    exit 1
fi

# Check config and get settings
if [[ -f "$CONFIG_FILE" ]]; then
    SINK_NAME=$(jq -r '.sink_name' "$CONFIG_FILE" 2>/dev/null || echo "$SINK_NAME")
    SAMPLE_RATE=$(jq -r '.sample_rate' "$CONFIG_FILE" 2>/dev/null || echo "48000")
    FORMAT=$(jq -r '.format' "$CONFIG_FILE" 2>/dev/null || echo "s16le")
else
    SAMPLE_RATE="48000"
    FORMAT="s16le"
fi

# Check if sink exists
if ! pactl list sinks short | grep -q "$SINK_NAME"; then
    echo -e "${RED}ERROR: Virtual microphone sink '$SINK_NAME' not found${NC}"
    echo ""
    echo "Please run: ./scripts/setup.sh"
    exit 1
fi

echo -e "${GREEN}✓ Virtual microphone found: $SINK_NAME${NC}"
echo -e "${GREEN}✓ Audio file: $AUDIO_FILE${NC}"
echo ""

# Check audio file properties
echo "Analyzing audio file..."
if command -v ffprobe &> /dev/null; then
    FILE_SAMPLE_RATE=$(ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate -of default=noprint_wrappers=1:nokey=1 "$AUDIO_FILE" 2>/dev/null || echo "")
    FILE_CHANNELS=$(ffprobe -v error -select_streams a:0 -show_entries stream=channels -of default=noprint_wrappers=1:nokey=1 "$AUDIO_FILE" 2>/dev/null || echo "")
    FILE_FORMAT=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of default=noprint_wrappers=1:nokey=1 "$AUDIO_FILE" 2>/dev/null || echo "")
    
    echo "  File format: ${FILE_FORMAT:-unknown}"
    echo "  Sample rate: ${FILE_SAMPLE_RATE:-unknown} Hz"
    echo "  Channels: ${FILE_CHANNELS:-unknown}"
    echo "  Sink sample rate: $SAMPLE_RATE Hz"
    echo ""
    
    # Check if sample rate conversion is needed
    if [[ -n "$FILE_SAMPLE_RATE" ]] && [[ "$FILE_SAMPLE_RATE" != "$SAMPLE_RATE" ]]; then
        echo -e "${YELLOW}⚠ Sample rate mismatch detected${NC}"
        echo "  Will convert from $FILE_SAMPLE_RATE Hz to $SAMPLE_RATE Hz"
        echo ""
    fi
else
    echo "  (ffprobe not available, skipping analysis)"
    echo ""
fi

# Route audio using ffmpeg with pacat for maximum compatibility
echo -e "${GREEN}Routing audio to virtual microphone...${NC}"
echo ""

if [[ "$LOOP_MODE" == true ]]; then
    echo -e "${YELLOW}Loop mode enabled. Press Ctrl+C to stop.${NC}"
    echo ""
fi

# Build ffmpeg command for audio routing
# We pipe to pacat which sends to the sink
FFMPEG_CMD="ffmpeg -i \"$AUDIO_FILE\" -f s16le -ar $SAMPLE_RATE -ac 2 -loglevel warning -"
PACAT_CMD="pacat -p --device=\"$SINK_NAME\""

if [[ "$LOOP_MODE" == true ]]; then
    # Loop mode: use ffmpeg's stream_loop
    FFMPEG_CMD="ffmpeg -stream_loop -1 -i \"$AUDIO_FILE\" -f s16le -ar $SAMPLE_RATE -ac 2 -loglevel warning -"
fi

# Execute the pipeline
echo "Command: $FFMPEG_CMD | $PACAT_CMD"
echo ""

# Run the command
eval "$FFMPEG_CMD" | $PACAT_CMD

echo ""
echo -e "${GREEN}Audio routing completed${NC}"
