# VoiceClone MCP Server

A high-performance, real-time voice cloning pipeline integrated as an MCP (Model Context Protocol) server. Designed for autonomous agents (like Hermes) to synthesize high-fidelity speech and route it directly to a virtual microphone for use in applications like Discord.

## ?? Features

- **Sub-Second TTFA**: Powered by `faster-qwen3-tts` with CUDA graph optimization.
- **Streaming Architecture**: Producer-consumer threading prevents audio stuttering.
- **Dynamic Volume (AGC)**: Real-time automatic gain control with fast attack and slow release for consistent loudness.
- **Multi-Profile Support**: Hot-swappable voice profiles managed via a simple directory structure.
- **MCP Integration**: Exposes `speak` and `list_profiles` tools for seamless agent interaction.

## ?? Prerequisites

1. **Conda Environment**: Use the `ai` environment with Python 3.10+.
2. **CUDA Hardware**: NVIDIA GPU with 8GB+ VRAM recommended.
3. **VB-Cable**: [Download and install VB-Cable](https://vb-audio.com/Cable/) to route audio to your microphone input.

## ?? Installation

```bash
# Activate your environment
conda activate ai

# Install dependencies
pip install -r requirements.txt
```

## ?? Usage

### 1. Interactive CLI
For direct testing and manual interaction:
```bash
python interactive_tts.py
```
- Type `/profile <name>` to switch voices.
- Type any text to speak it instantly.

### 2. MCP Server (For Agents)
To integrate with an agent like Hermes, add the following to your `mcp.json` configuration:

```json
{
  "mcpServers": {
    "voice_clone": {
      "command": "conda",
      "args": [
        "run",
        "--no-capture-output",
        "-n",
        "ai",
        "python",
        "mcp_server.py"
      ]
    }
  }
}
```

## ?? Voice Profiles

Profiles are stored in the `profiles/` directory. Each profile is a subfolder containing:
- `my_voice_sample.wav`: A 5-15 second clear audio clip of the target voice.
- `my_voice_sample.txt`: A transcript of the audio clip.

## ?? Technical Architecture

- **Engine**: `FasterQwen3TTS` (12Hz 0.6B Base model).
- **Audio Stack**: `sounddevice` for low-latency output, `scipy` for polyphase resampling.
- **Normalization**: Exponential Moving Average (EMA) based RMS tracking with asymmetric attack/release.
