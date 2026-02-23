#!/bin/bash
# setup_test_env.sh - Install and setup test environment

set -e

echo "========================================"
echo "VoiceClone Test Environment Setup"
echo "========================================"
echo ""

# Detect environment
echo "Detecting environment..."
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    if grep -q Microsoft /proc/version; then
        ENVIRONMENT="WSL"
    else
        ENVIRONMENT="native_linux"
    fi
else
    ENVIRONMENT="other"
fi

echo "Environment: $ENVIRONMENT"
echo ""

# Install Python dependencies
echo "Installing Python dependencies..."
echo "----------------------------------------"

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 not found. Please install Python 3 and pip."
    exit 1
fi

echo "Installing base dependencies (numpy, sounddevice)..."
pip3 install --upgrade pip
pip3 install numpy sounddevice

# Optional dependencies
echo ""
echo "Optional dependencies:"
echo "----------------------------------------"

# Check if user wants to install qwen-tts
read -p "Install qwen-tts for local voice cloning? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Installing qwen-tts..."
    pip3 install -U qwen-tts
    echo "✓ qwen-tts installed"
else
    echo "Skipped qwen-tts (will use mock mode)"
fi

# Check if user wants to install dashscope
read -p "Install dashscope for cloud API? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Installing dashscope..."
    pip3 install dashscope
    echo "✓ dashscope installed"

    # Prompt for API key
    echo ""
    echo "Note: To use DashScope, you'll need an API key."
    echo "Get your API key from: https://www.alibabacloud.com/help/model-studio/get-api-key"
    read -p "Enter your DashScope API key (or press Enter to skip): " DASHSCOPE_KEY

    if [[ -n "$DASHSCOPE_KEY" ]]; then
        echo "export DASHSCOPE_API_KEY=\"$DASHSCOPE_KEY\"" >> ~/.bashrc
        echo "✓ API key saved to ~/.bashrc"
        echo "Run 'source ~/.bashrc' to activate"
    fi
else
    echo "Skipped dashscope (will use mock mode)"
fi

# Install audio utilities (Linux only)
echo ""
echo "System dependencies:"
echo "----------------------------------------"

if [[ "$ENVIRONMENT" == "native_linux" ]]; then
    echo "Detected native Linux - installing audio utilities..."

    # Detect package manager
    if command -v apt-get &> /dev/null; then
        PKG_MANAGER="apt-get"
    elif command -v dnf &> /dev/null; then
        PKG_MANAGER="dnf"
    elif command -v pacman &> /dev/null; then
        PKG_MANAGER="pacman"
    else
        echo "Warning: Unknown package manager. Please install manually:"
        echo "  - pulseaudio-utils (for pactl, pacmd)"
        echo "  - pipewire-pulse (if using PipeWire)"
        echo "  - jq (for JSON parsing)"
        echo "  - ffmpeg (for audio conversion)"
        PKG_MANAGER="none"
    fi

    # Install packages
    if [[ "$PKG_MANAGER" != "none" ]]; then
        read -p "Install system audio utilities? (requires sudo) (y/n) " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            echo "Installing audio utilities..."

            case $PKG_MANAGER in
                apt-get)
                    sudo apt-get update
                    sudo apt-get install -y pulseaudio pulseaudio-utils pipewire pipewire-pulse jq ffmpeg
                    ;;
                dnf)
                    sudo dnf install -y pulseaudio pulseaudio-utils pipewire pipewire-pulseaudio jq ffmpeg
                    ;;
                pacman)
                    sudo pacman -S --noconfirm pulseaudio pulseaudio-utils pipewire pipewire-pulse jq ffmpeg
                    ;;
            esac

            echo "✓ System utilities installed"
        else
            echo "Skipped system utilities (manual installation required)"
        fi
    fi

elif [[ "$ENVIRONMENT" == "WSL" ]]; then
    echo "WSL detected - skipping audio utilities"
    echo "Note: Virtual microphone functionality requires native Linux"
    echo "Testing will use mock mode for audio routing"
fi

# Create test data directory
echo ""
echo "Creating test directories..."
mkdir -p tests/audio_samples
echo "✓ Created tests/audio_samples directory"

# Create placeholder for voice sample
echo ""
echo "Voice sample preparation:"
echo "----------------------------------------"
echo "To run the full integration test, you'll need a voice sample."
echo ""
echo "Options:"
echo "  1. Record a new sample (recommended):"
echo "     python3 src/record_voice.py --duration 15 --output tests/audio_samples/my_voice.wav"
echo ""
echo "  2. Use an existing WAV file:"
echo "     Copy your voice sample to tests/audio_samples/voice_sample.wav"
echo ""
echo "  3. Skip and use mock audio (for testing only):"
echo "     The integration test will create mock audio automatically"

# Test Python imports
echo ""
echo "Testing Python environment..."
echo "----------------------------------------"

python3 -c "
import sys
try:
    import numpy
    print('✓ numpy imported successfully')
except ImportError as e:
    print('✗ numpy import failed:', e)
    sys.exit(1)

try:
    import sounddevice
    print('✓ sounddevice imported successfully')
except ImportError as e:
    print('✗ sounddevice import failed:', e)
    print('  Note: sounddevice is optional, will use fallback')
"

echo ""
echo "========================================"
echo "Setup complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo "  1. (Optional) Record voice sample:"
echo "     python3 src/record_voice.py --duration 15"
echo ""
echo "  2. Run integration tests:"
echo "     python3 src/integration_test.py --mode mock --verbose"
echo ""
echo "  3. View test report:"
echo "     cat integration_test_report.json"
echo ""
echo "For Discord testing (native Linux only):"
echo "  1. Run: ./scripts/setup.sh"
echo "  2. Open Discord and select 'VoiceClone Virtual Microphone'"
echo "  3. Test with: ./scripts/route_audio.sh <audio_file>"
echo ""
