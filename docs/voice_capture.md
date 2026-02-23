# Voice Capture Module

The `voice_capture.py` module provides functionality to record voice reference samples for voice cloning applications. It captures audio from the microphone and saves it as a WAV file with configurable settings.

## Features

- **Optimized for Voice Cloning**: Defaults to 16kHz mono format, which is preferred for most TTS voice cloning models
- **Configurable Parameters**: Adjustable duration, sample rate, channels, and output file
- **Quality Checks**: Built-in audio level monitoring to ensure good recording quality
- **Device Detection**: Lists available input devices and checks microphone availability
- **WAV Output**: Saves audio as standard WAV files (16-bit, compatible with all audio tools)
- **Audio Preprocessing**: Built-in noise reduction, normalization, and format conversion
  - Spectral subtraction for background noise removal
  - RMS normalization for consistent audio levels
  - Resampling support for different sample rates
  - Channel conversion (mono/stereo)
  - Bit depth conversion

## Installation

### Prerequisites

1. **Python 3.7+**
2. **PortAudio**: Required by sounddevice library
   - Ubuntu/Debian: `sudo apt-get install libportaudio2`
   - macOS: `brew install portaudio`
   - Windows: No additional installation needed

### Install Dependencies

```bash
pip install sounddevice numpy scipy
```

Or use the project's requirements:

```bash
cd voiceclone
pip install -r requirements.txt
```

## Audio Preprocessing

The voice capture module includes comprehensive audio preprocessing to improve the quality of reference audio for voice cloning.

### Noise Reduction

Uses spectral subtraction to reduce background noise:

```python
from voice_capture import reduce_noise_spectral_subtraction
import numpy as np

# Apply noise reduction to audio
denoised_audio = reduce_noise_spectral_subtraction(
    audio, 
    sample_rate=16000,
    noise_frames=5,      # Frames to use for noise profile
    alpha=2.0,           # Over-subtraction factor
    beta=0.01            # Spectral floor factor
)
```

**Parameters:**
- `noise_frames`: Number of initial frames to estimate noise spectrum (default: 5)
- `alpha`: Over-subtraction factor, higher = more aggressive (default: 2.0)
- `beta`: Spectral floor to prevent artifacts (default: 0.01)

### Normalization

Normalizes audio to target RMS level:

```python
from voice_capture import normalize_audio

# Normalize audio to target RMS level
normalized_audio = normalize_audio(
    audio,
    target_rms=0.2,         # Target RMS level (default: 0.2 for voice)
    max_amplitude=0.95      # Prevent clipping (default: 0.95)
)
```

### Format Conversion

**Resampling:**
```python
from voice_capture import resample_audio

# Resample audio from 44.1kHz to 16kHz
resampled = resample_audio(audio, 44100, 16000)
```

**Channel Conversion:**
```python
from voice_capture import convert_channels

# Convert mono to stereo
stereo = convert_channels(audio, 1, 2)

# Convert stereo to mono
mono = convert_channels(audio, 2, 1)
```

**Bit Depth Conversion:**
```python
from voice_capture import convert_bit_depth

# Convert to 16-bit
audio_16bit = convert_bit_depth(audio, 32, 16)
```

### Full Preprocessing Pipeline

Apply all preprocessing steps at once:

```python
from voice_capture import preprocess_audio

# Apply full preprocessing pipeline
processed_audio, final_rate, final_channels = preprocess_audio(
    audio,
    sample_rate=16000,
    apply_noise_reduction=True,    # Enable noise reduction
    apply_normalization=True,       # Enable normalization
    target_sample_rate=16000,       # Target sample rate (None to keep current)
    target_channels=1,              # Target channels (None to keep current)
    verbose=True                    # Print progress
)
```

### Using Preprocessing with Voice Capture

Preprocessing is integrated into the main `capture_voice_reference` function:

```python
from voice_capture import capture_voice_reference

# Record with default preprocessing (noise reduction + normalization)
success = capture_voice_reference(
    duration=10.0,
    output_file="reference.wav",
    apply_preprocessing=True
)

# Record with custom preprocessing settings
success = capture_voice_reference(
    duration=10.0,
    output_file="reference.wav",
    apply_preprocessing=True,
    apply_noise_reduction=True,
    apply_normalization=True,
    target_sample_rate=16000,
    target_channels=1
)

# Disable preprocessing (record raw audio)
success = capture_voice_reference(
    duration=10.0,
    output_file="reference.wav",
    apply_preprocessing=False
)
```

**Command Line Options:**

```bash
# Record with default preprocessing
python src/voice_capture.py --duration 10

# Disable all preprocessing
python src/voice_capture.py --duration 10 --no-preprocessing

# Disable only noise reduction
python src/voice_capture.py --duration 10 --no-noise-reduction

# Disable only normalization
python src/voice_capture.py --duration 10 --no-normalization

# Resample to different rate during preprocessing
python src/voice_capture.py --duration 10 --target-rate 22050

# Convert to stereo during preprocessing
python src/voice_capture.py --duration 10 --target-channels 2
```

## Quick Start

### Command Line Interface

```bash
# Record 10-second reference sample (recommended)
python src/voice_capture.py --duration 10

# Record with custom output file
python src/voice_capture.py --duration 15 --output my_voice.wav

# List available input devices
python src/voice_capture.py --list-devices

# Record at different sample rate (e.g., 48kHz)
python src/voice_capture.py --duration 10 --rate 48000
```

### Python API

```python
from voice_capture import capture_voice_reference

# Record with default settings (10s, 16kHz, mono)
success = capture_voice_reference(
    duration=10.0,
    output_file="reference.wav"
)

# Record with custom settings
success = capture_voice_reference(
    duration=15.0,
    sample_rate=16000,
    channels=1,
    output_file="my_reference.wav",
    verbose=True
)

# Check microphone availability
from voice_capture import check_microphone, list_input_devices

if check_microphone():
    print("Microphone is available")
    devices = list_input_devices()
    for dev in devices:
        print(f"Device: {dev['name']}")
```

## Configuration Options

### Duration
- **Recommended**: 5-15 seconds
- **Minimum**: 1 second
- **Maximum**: No strict limit, but 60+ seconds may be unwieldy

### Sample Rate
- **Default**: 16000 Hz (16kHz) - Preferred for most TTS models
- **Options**: 16000, 22050, 44100, 48000 Hz
- **Trade-off**: Higher sample rates = better quality but larger files

### Channels
- **Default**: 1 (mono)
- **Options**: 1 (mono), 2 (stereo)
- **Recommendation**: Mono is sufficient for voice cloning and uses half the space

## Best Practices

### Recording Environment
1. **Quiet Location**: Minimal background noise
2. **Consistent Position**: Same distance from microphone each time
3. **Avoid Echoes**: Carpeted rooms are better than hard surfaces
4. **No Background Music**: Clear voice isolation is crucial

### Speaking Style
1. **Natural Speech**: Talk normally, don't exaggerate
2. **Clear Pronunciation**: Speak clearly but naturally
3. **Consistent Volume**: Maintain steady volume throughout
4. **Varied Content**: Include different phonemes and emotions

### Content Suggestions
- Self-introduction
- Reading a short passage
- Describing your day
- Counting numbers (1-10)
- Reading alphabet

## Output Format

The module saves audio as WAV files with the following specifications:
- **Bit Depth**: 16-bit (PCM)
- **Sample Rate**: Configurable (default: 16000 Hz)
- **Channels**: Configurable (default: 1 for mono)
- **Format**: WAV (uncompressed)

## API Reference

### `capture_voice_reference(duration, sample_rate, channels, output_file, apply_preprocessing, apply_noise_reduction, apply_normalization, target_sample_rate, target_channels, verbose)`

Record voice reference sample for voice cloning with optional preprocessing.

**Parameters:**
- `duration` (float): Recording duration in seconds (default: 10.0)
- `sample_rate` (int): Sample rate in Hz (default: 16000)
- `channels` (int): Number of channels (1=mono, 2=stereo, default: 1)
- `output_file` (str): Output WAV file path (default: "reference_audio.wav")
- `apply_preprocessing` (bool): Apply audio preprocessing (default: True)
- `apply_noise_reduction` (bool): Apply noise reduction (default: True)
- `apply_normalization` (bool): Apply normalization (default: True)
- `target_sample_rate` (int): Target sample rate after preprocessing (default: None)
- `target_channels` (int): Target channels after preprocessing (default: None)
- `verbose` (bool): Print detailed information (default: True)

**Returns:**
- `bool`: True if successful, False otherwise

**Raises:**
- `RuntimeError`: If sounddevice is not available
- `ValueError`: If duration is invalid
- `IOError`: If microphone access fails

### `preprocess_audio(audio, sample_rate, apply_noise_reduction, apply_normalization, target_sample_rate, target_channels, verbose)`

Apply audio preprocessing pipeline.

**Parameters:**
- `audio` (np.ndarray): Input audio array (float32, range [-1, 1])
- `sample_rate` (int): Current sample rate in Hz
- `apply_noise_reduction` (bool): Whether to apply noise reduction (default: True)
- `apply_normalization` (bool): Whether to apply normalization (default: True)
- `target_sample_rate` (int): Target sample rate (default: None)
- `target_channels` (int): Target channels (default: None)
- `verbose` (bool): Print preprocessing information (default: False)

**Returns:**
- `tuple`: (processed_audio, final_sample_rate, final_channels)

### `reduce_noise_spectral_subtraction(audio, sample_rate, noise_frames, alpha, beta)`

Reduce background noise using spectral subtraction method.

**Parameters:**
- `audio` (np.ndarray): Input audio array (float32, range [-1, 1])
- `sample_rate` (int): Sample rate in Hz
- `noise_frames` (int): Number of initial frames for noise profile (default: 5)
- `alpha` (float): Over-subtraction factor (default: 2.0)
- `beta` (float): Spectral floor factor (default: 0.01)

**Returns:**
- `np.ndarray`: Denoised audio array

### `normalize_audio(audio, target_rms, max_amplitude)`

Normalize audio to target RMS level while preventing clipping.

**Parameters:**
- `audio` (np.ndarray): Input audio array (float32, range [-1, 1])
- `target_rms` (float): Target RMS level (default: 0.2)
- `max_amplitude` (float): Maximum allowed amplitude (default: 0.95)

**Returns:**
- `np.ndarray`: Normalized audio array

### `resample_audio(audio, orig_sample_rate, target_sample_rate)`

Resample audio to a different sample rate.

**Parameters:**
- `audio` (np.ndarray): Input audio array
- `orig_sample_rate` (int): Original sample rate in Hz
- `target_sample_rate` (int): Target sample rate in Hz

**Returns:**
- `np.ndarray`: Resampled audio array

### `convert_channels(audio, current_channels, target_channels)`

Convert audio between mono and stereo.

**Parameters:**
- `audio` (np.ndarray): Input audio array
- `current_channels` (int): Current number of channels (1 or 2)
- `target_channels` (int): Target number of channels (1 or 2)

**Returns:**
- `np.ndarray`: Audio array with target number of channels

### `convert_bit_depth(audio, current_bit_depth, target_bit_depth)`

Convert audio between different bit depths.

**Parameters:**
- `audio` (np.ndarray): Input audio array (float32, range [-1, 1])
- `current_bit_depth` (int): Current bit depth (default: 32)
- `target_bit_depth` (int): Target bit depth (default: 16)

**Returns:**
- `np.ndarray`: Audio array converted to target bit depth

### `list_input_devices()`

List all available input devices.

**Returns:**
- `list`: List of dictionaries containing device information:
  - `index`: Device index
  - `name`: Device name
  - `max_channels`: Maximum number of channels
  - `sample_rates`: Default sample rate

### `check_microphone()`

Check if a microphone is available and accessible.

**Returns:**
- `bool`: True if microphone is available, False otherwise

## Troubleshooting

### "PortAudio library not found"
- Install PortAudio system library
- Ubuntu/Debian: `sudo apt-get install libportaudio2`
- macOS: `brew install portaudio`

### "No input devices found"
- Check microphone is connected
- Check microphone is enabled in system settings
- Verify microphone permissions

### "Audio level is very low"
- Speak closer to microphone
- Check microphone volume settings
- Ensure microphone is not muted

### "Audio may be clipped"
- Speak further from microphone
- Reduce microphone gain
- Check for sudden loud sounds

## Examples

### Example 1: Basic Recording
```python
from voice_capture import capture_voice_reference

# Record 10-second sample
capture_voice_reference(duration=10.0)
```

### Example 2: Multiple Samples
```python
from voice_capture import capture_voice_reference

# Record multiple samples for better cloning
samples = [
    "sample1_introduction.wav",
    "sample2_reading.wav",
    "sample3_numbers.wav"
]

for sample in samples:
    print(f"Recording {sample}...")
    capture_voice_reference(duration=10.0, output_file=sample)
```

### Example 3: Custom Quality Settings
```python
from voice_capture import capture_voice_reference

# High quality recording (48kHz)
capture_voice_reference(
    duration=15.0,
    sample_rate=48000,
    output_file="high_quality.wav"
)
```

### Example 4: Error Handling
```python
from voice_capture import capture_voice_reference, check_microphone

if not check_microphone():
    print("Error: No microphone available")
else:
    try:
        success = capture_voice_reference(duration=10.0)
        if success:
            print("Recording successful!")
        else:
            print("Recording failed")
    except Exception as e:
        print(f"Error: {e}")
```

## Integration with Voice Cloning

The captured reference audio can be used with voice cloning systems:

```python
from voice_capture import capture_voice_reference

# Capture reference audio
reference_file = "my_voice_reference.wav"
capture_voice_reference(duration=10.0, output_file=reference_file)

# Use with TTS voice cloning (example)
# from tts_system import VoiceCloner
# cloner = VoiceCloner()
# cloner.load_reference(reference_file)
# cloner.generate("Hello, this is my cloned voice")
```

## File Structure

```
voiceclone/
├── src/
│   └── voice_capture.py      # Main module
├── tests/
│   └── test_voice_capture.py # Test suite
└── docs/
    └── voice_capture.md      # This file
```

## Testing

Run the test suite:

```bash
python tests/test_voice_capture.py
```

The test suite includes:
- Microphone availability check
- Device listing
- Short recording tests
- Configurable duration tests
- Default parameter tests
- Noise reduction tests
- Normalization tests
- Resampling tests
- Channel conversion tests
- Full preprocessing pipeline tests

## Version History

- **0.2.0**: Audio preprocessing update
  - Added spectral subtraction noise reduction
  - Added RMS normalization
  - Added resampling support
  - Added channel conversion
  - Added bit depth conversion
  - Added full preprocessing pipeline
  - Integrated preprocessing into capture workflow

- **0.1.0**: Initial release
  - Basic recording functionality
  - WAV output support
  - Device detection
  - Quality checks
