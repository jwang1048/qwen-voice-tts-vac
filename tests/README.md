# VoiceClone Tests

This directory contains unit and integration tests for the VoiceClone project.

## Test Structure

```
tests/
├── __init__.py           # Test package initialization
├── test_audio_utils.py   # Tests for audio utilities
├── test_cli.py          # Tests for CLI interface
├── test_main_pipeline.py # Tests for main pipeline
├── test_tts_voice_clone.py # Tests for TTS voice cloning
└── test_integration.py   # Integration tests
```

## Running Tests

Run all tests:
```bash
pytest tests/
```

Run specific test file:
```bash
pytest tests/test_audio_utils.py
```

Run with coverage:
```bash
pytest --cov=src tests/
```

Run with verbose output:
```bash
pytest -v tests/
```

## Test Requirements

Install test dependencies:
```bash
pip install -e ".[dev]"
```

## Writing Tests

1. Create a new test file with the prefix `test_`
2. Import the module you want to test
3. Write test functions with the prefix `test_`
4. Use pytest assertions

Example:
```python
import pytest
from src.audio_utils import send_to_virtual_mic

def test_send_to_virtual_mic():
    """Test sending audio to virtual microphone."""
    import numpy as np
    audio_data = np.random.randn(22050).astype(np.float32)
    result = send_to_virtual_mic(audio_data, sample_rate=22050)
    assert result is True
```
