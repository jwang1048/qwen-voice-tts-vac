# VoiceClone Documentation

Welcome to the VoiceClone documentation. This directory contains detailed documentation for the project.

## Documentation Structure

```
docs/
├── README.md             # This file
├── installation.md       # Installation guide
├── usage.md             # Usage guide
├── api.md               # API documentation
└── architecture.md       # Architecture overview
```

## Quick Links

- [Installation](installation.md) - How to install VoiceClone
- [Usage](usage.md) - How to use VoiceClone
- [API Reference](api.md) - Complete API documentation
- [Architecture](architecture.md) - System architecture and design

## Overview

VoiceClone is a virtual microphone tool that clones the user's voice using the Qwen TTS model and outputs it as a virtual audio device usable in Discord and other applications.

### Key Features

- **Voice Cloning**: Clone voices using advanced TTS models
- **Virtual Audio Device**: Creates a virtual microphone input
- **Easy Integration**: Works with Discord, Zoom, and other applications
- **Python API**: Comprehensive Python interface for developers
- **Command Line**: Easy-to-use CLI for quick operations

### System Requirements

- Python 3.8+
- Supported operating system (Linux, Windows, macOS)
- Audio subsystem (PulseAudio, WASAPI, CoreAudio)

### Getting Started

For a quick start guide, see the [main README.md](../README.md) file.

For detailed installation instructions, see [Installation Guide](installation.md).

## Building Documentation

If you want to build the HTML documentation locally:

```bash
pip install -e ".[docs]"
cd docs
make html
```

The built documentation will be in `docs/_build/html/`.

## Contributing

Contributions to the documentation are welcome! Please follow these guidelines:

1. Use clear, concise language
2. Include code examples where helpful
3. Follow the existing documentation structure
4. Test any code examples before including them

## License

This documentation is part of the VoiceClone project and is licensed under the MIT License.
