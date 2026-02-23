# VoiceClone Project Setup

This document describes how to set up the VoiceClone Python project for development and deployment.

## Project Structure

```
voiceclone/
├── pyproject.toml          # Modern Python project configuration
├── requirements.txt        # Dependencies (auto-generated from pyproject.toml)
├── .gitignore             # Git ignore patterns
├── README.md              # Main project documentation
├── SETUP.md              # This file
├── venv/                 # Python virtual environment (created after setup)
├── src/                  # Source code
│   ├── audio_utils.py    # Audio routing utilities
│   ├── cli.py            # Command-line interface
│   ├── main_pipeline.py  # Main processing pipeline
│   ├── record_voice.py   # Voice recording functionality
│   └── tts_voice_clone.py # TTS voice cloning
├── tests/                # Unit and integration tests
├── docs/                 # Documentation
├── config/              # Configuration files
└── scripts/             # Shell scripts for various tasks
```

## Prerequisites

- Python 3.8 or higher
- pip (Python package installer)
- virtualenv (recommended)

## Quick Start

### 1. Clone or navigate to the project directory

```bash
cd /mnt/c/Users/fromt/voiceclone
```

### 2. Create a virtual environment

If you don't have virtualenv installed:
```bash
pip install virtualenv
```

Create the virtual environment:
```bash
virtualenv venv
```

### 3. Activate the virtual environment

On Linux/macOS:
```bash
source venv/bin/activate
```

On Windows (Command Prompt):
```cmd
venv\Scripts\activate
```

On Windows (PowerShell):
```powershell
venv\Scripts\Activate.ps1
```

### 4. Install dependencies

Install the project in editable mode:
```bash
pip install -e .
```

This will install all dependencies defined in `pyproject.toml`.

### 5. Verify installation

```bash
pip list
```

You should see all the required packages:
- anyio
- certifi
- cffi
- charset-normalizer
- exceptiongroup
- h11
- httpcore
- httpx
- idna
- numpy
- pycparser
- pydub
- requests
- sounddevice
- soundfile
- typing_extensions
- urllib3
- voiceclone

## Development Setup

For development, you may want to install additional tools:

```bash
pip install -e ".[dev]"
```

This will install:
- pytest (testing framework)
- pytest-cov (coverage plugin)
- black (code formatter)
- flake8 (linter)
- mypy (type checker)
- isort (import sorter)

## Running Tests

```bash
pytest tests/
```

With coverage:
```bash
pytest --cov=src tests/
```

## Code Formatting

Format code with Black:
```bash
black src/
```

Sort imports:
```bash
isort src/
```

## Type Checking

```bash
mypy src/
```

## Dependency Management

### Adding new dependencies

Edit `pyproject.toml` and add the package to the `dependencies` list:

```toml
dependencies = [
    "requests>=2.31.0",
    "httpx>=0.24.0",
    "your-new-package>=1.0.0",
]
```

Then reinstall:
```bash
pip install -e .
```

### Updating requirements.txt

After modifying `pyproject.toml`, regenerate `requirements.txt`:

```bash
pip freeze > requirements.txt
```

## Deactivating the Virtual Environment

```bash
deactivate
```

## Troubleshooting

### ModuleNotFoundError

If you get `ModuleNotFoundError`, make sure:
1. You've activated the virtual environment
2. You've installed the project with `pip install -e .`

### Permission Denied

If you can't create the virtual environment, try:
```bash
python -m virtualenv venv
```

### Windows-specific Issues

On Windows, if you can't run scripts due to execution policy:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## Additional Resources

- [Python Packaging User Guide](https://packaging.python.org/)
- [Virtualenv Documentation](https://virtualenv.pypa.io/)
- [Pip Documentation](https://pip.pypa.io/)
- [pyproject.toml Documentation](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)

## License

This project is licensed under the MIT License.
