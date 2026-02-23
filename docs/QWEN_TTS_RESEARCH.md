# Qwen TTS API Research

## Overview
Qwen TTS (Text-to-Speech) is Alibaba's voice synthesis technology. It can be accessed through multiple methods:

## Access Methods

### 1. DashScope Cloud API (Recommended for Production)
- **Package**: `dashscope`
- **Documentation**: https://help.aliyun.com/zh/dashscope/
- **Usage**: REST API with authentication via API key
- **Advantages**:
  - No local GPU required
  - Always up-to-date models
  - Scalable and reliable
- **Requirements**:
  - `DASHSCOPE_API_KEY` environment variable
  - Internet connection

### 2. Hugging Face Transformers (Local Inference)
- **Packages**: `transformers`, `torch`, `accelerate`, `sentencepiece`
- **Model**: Qwen models on Hugging Face Hub
- **Advantages**:
  - Free (no API costs)
  - Privacy (data stays local)
  - Can run offline
- **Requirements**:
  - GPU recommended (can run on CPU but slow)
  - Significant disk space for model weights
  - `transformers>=4.30.0`

### 3. Mock Mode (Development/Testing)
- No external dependencies
- Generates synthetic audio for testing
- Included in the implementation

## Model Information

### Qwen Audio/TTS Models on Hugging Face
- Repository: https://huggingface.co/Qwen
- Note: Qwen is primarily a language model. TTS capabilities may require:
  - Qwen-Audio (multimodal model)
  - Or use Qwen through DashScope TTS service

## DashScope TTS API Details

### Endpoint
```
POST https://dashscope.aliyuncs.com/api/v1/services/audio/tts/generation
```

### Request Format
```json
{
  "model": "qwen-tts",
  "input": {
    "text": "Hello, this is a test."
  },
  "parameters": {
    "sample_rate": 22050,
    "format": "wav",
    "voice": "default"
  }
}
```

### Response Format
```json
{
  "output": {
    "audio": "base64_encoded_audio_data"
  },
  "usage": {
    "audio_seconds": 3.5
  }
}
```

### Voice Cloning with DashScope
The DashScope API supports voice cloning through:
- Uploading reference audio samples
- Creating a voice profile/ID
- Using that voice ID in synthesis requests

## Recommended Implementation Approach

### Primary: DashScope API
- Use for production deployments
- Best quality and performance
- Easy to integrate

### Secondary: Local Hugging Face Model
- Use for offline development
- Privacy-focused applications
- When internet connectivity is limited

### Tertiary: Mock Mode
- Use for testing and CI/CD
- No dependencies required
- Development without API keys

## Audio Format Requirements

### Discord Voice Output
- **Sample Rate**: 48000 Hz (Discord standard)
- **Channels**: Mono
- **Bit Depth**: 16-bit PCM
- **Format**: WAV or Opus encoded

### Input Requirements
- **Reference Audio**: 22050 Hz or 48000 Hz recommended
- **Duration**: 10-60 seconds of reference audio
- **Format**: WAV, MP3, or FLAC
- **Clean**: Minimal background noise

## Error Scenarios

### Network Errors
- Connection timeouts
- API rate limiting
- Authentication failures

### Audio Errors
- Invalid audio format
- Corrupted audio files
- Sample rate mismatches

### Model Errors
- Model loading failures
- GPU memory overflow
- Invalid input parameters

## Retry Strategy

- **Exponential Backoff**: Base delay with exponential multiplier
- **Max Retries**: 3-5 attempts
- **Timeout**: 30-60 seconds per request
- **Rate Limit Handling**: Respect 429 Too Many Requests responses

## Current Implementation Status

✓ VoiceCloner class with multiple modes
✓ Mock mode for testing (no dependencies)
✓ DashScope cloud integration (requires dashscope package)
✓ Retry logic with exponential backoff
✓ Streaming support
✓ Audio output formatting (WAV, BytesIO, AudioStream)

## Next Steps

1. Update dependencies to correct packages
2. Create unit tests for all modes
3. Document audio format conversions
4. Add integration tests with real API (optional)
5. Test full pipeline: reference → TTS → virtual mic
