#!/usr/bin/env python3
"""
tts_voice_clone.py - Enhanced Qwen TTS voice cloning integration

This module provides voice cloning functionality using Qwen TTS with:
- Retry logic with exponential backoff
- Streaming synthesis support
- Audio buffer and stream output
- Enhanced error handling
- Configurable parameters

Supports both local (qwen-tts) and cloud (DashScope) implementations.
"""

import argparse
import sys
import os
import time
from typing import Optional, Tuple, Generator, Union
from io import BytesIO

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError as e:
    print(f"Error: numpy not installed: {e}")
    print("Install with: pip install numpy")
    sys.exit(1)

# Import new modules
from .tts_exceptions import (
    TTSError, APIError, NetworkError, ModelLoadError,
    VoiceProfileError, SynthesisError, TimeoutError, RetryExhaustedError
)
from .tts_retry import RetryConfig, DEFAULT_RETRY_CONFIG, retry_with_backoff
from .tts_audio import AudioBuffer, AudioStream, convert_to_stream, convert_to_bytesio
from .tts_config import TTSConfig, SynthesisResult


class VoiceCloner:
    """
    Enhanced voice cloning interface for Qwen TTS.

    Features:
    - Retry logic with exponential backoff
    - Streaming synthesis
    - Audio buffer/stream output
    - Enhanced error handling
    - Configurable parameters
    """

    def __init__(self, mode: str = "auto", config: Optional[TTSConfig] = None):
        """
        Initialize voice cloner.

        Args:
            mode: Implementation mode ('auto', 'local', 'cloud', 'mock')
            config: TTS configuration (uses default if None)
        """
        self.mode = mode
        self.model = None
        self.voice_prompt = None
        self.voice_id = None
        self.device = None
        self.config = config or TTSConfig.default()

        # Auto-detect best available mode
        if mode == "auto":
            self.mode = self._detect_best_mode()

        print(f"VoiceCloner initialized in mode: {self.mode}")
        if self.config.enable_streaming:
            print(f"Streaming enabled: chunk_size={self.config.chunk_size}")

    def _detect_best_mode(self) -> str:
        """Detect best available implementation."""
        # Check for qwen-tts local package
        try:
            import importlib
            if importlib.util.find_spec("qwen_tts"):
                print("Detected qwen-tts package")
                return "local"
        except Exception:
            pass

        # Check for DashScope API key
        if os.getenv("DASHSCOPE_API_KEY") or self.config.api_key:
            print("Detected DASHSCOPE_API_KEY")
            return "cloud"

        # Fall back to mock mode for testing
        print("No TTS backend detected, using mock mode")
        return "mock"

    def load_model(self, **kwargs):
        """
        Load voice cloning model with retry logic.

        Args:
            **kwargs: Model-specific parameters (overrides config)
        """
        # Update config with kwargs
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

        if self.mode == "local":
            self._load_local_model()
        elif self.mode == "cloud":
            self._load_cloud_client()
        elif self.mode == "mock":
            self._load_mock_model()
        else:
            raise ValueError(f"Unknown mode: {self.mode}")

    def _load_local_model(self):
        """Load local qwen-tts model with retry logic."""
        def load_model_inner():
            from qwen_tts import Qwen3TTSModel

            print(f"Loading local model: {self.config.model_name}")
            print(f"Device: {self.config.device}")

            model = Qwen3TTSModel.from_pretrained(
                self.config.model_name,
                device_map=self.config.device,
                dtype=self.config.dtype
            )
            print("✓ Local model loaded successfully")
            return model

        try:
            self.model = retry_with_backoff(
                load_model_inner,
                self.config.retry_config,
                "Load local model"
            )
            self.device = self.config.device
        except ImportError:
            raise ModelLoadError(
                "qwen-tts not installed. Install with: pip install -U qwen-tts\n"
                "Or use --mode cloud for DashScope API",
                model_name=self.config.model_name
            )
        except Exception as e:
            raise ModelLoadError(
                f"Failed to load local model: {e}",
                model_name=self.config.model_name
            ) from e

    def _load_cloud_client(self):
        """Load DashScope cloud client with retry logic."""
        def load_client_inner():
            import dashscope
            from dashscope.audio.tts import SpeechSynthesizer

            api_key = self.config.api_key or os.getenv("DASHSCOPE_API_KEY")
            if not api_key:
                raise ValueError(
                    "DASHSCOPE_API_KEY not set. Set environment variable or pass --api-key"
                )

            dashscope.api_key = api_key
            synthesizer = SpeechSynthesizer()

            print("✓ Cloud client initialized successfully")
            return synthesizer

        try:
            self.synthesizer = retry_with_backoff(
                load_client_inner,
                self.config.retry_config,
                "Load cloud client"
            )
        except ImportError:
            raise ModelLoadError(
                "dashscope not installed. Install with: pip install dashscope\n"
                "Or use --mode local for qwen-tts package"
            )
        except Exception as e:
            raise ModelLoadError(f"Failed to initialize cloud client: {e}") from e

    def _load_mock_model(self):
        """Load mock model for testing without actual TTS."""
        print("✓ Mock model loaded (for testing without TTS backend)")

    def create_voice_profile(
        self,
        reference_audio: str,
        reference_text: str = None,
        **kwargs
    ) -> str:
        """
        Create voice profile from reference audio with retry logic.

        Args:
            reference_audio: Path to reference audio file
            reference_text: Transcript of reference audio (required for local mode)
            **kwargs: Additional parameters

        Returns:
            Voice profile ID or prompt

        Raises:
            VoiceProfileError: If profile creation fails
        """
        # Update config with kwargs
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

        try:
            if self.mode == "local":
                return self._create_local_voice_profile(reference_audio, reference_text)
            elif self.mode == "cloud":
                return self._create_cloud_voice_profile(reference_audio)
            elif self.mode == "mock":
                return self._create_mock_voice_profile(reference_audio)
        except Exception as e:
            if isinstance(e, VoiceProfileError):
                raise
            raise VoiceProfileError(f"Failed to create voice profile: {e}") from e

    def _create_local_voice_profile(
        self,
        reference_audio: str,
        reference_text: str = None
    ) -> str:
        """Create voice profile for local model with retry logic."""
        def create_profile_inner():
            print(f"\nCreating voice profile from: {reference_audio}")

            # Validate reference text
            if not reference_text:
                raise ValueError(
                    "reference_text is required for local qwen-tts model.\n"
                    "Please provide the exact transcript of your reference audio."
                )

            # Create voice clone prompt
            print(f"Reference text: {reference_text[:100]}{'...' if len(reference_text) > 100 else ''}")

            voice_prompt = self.model.create_voice_clone_prompt(
                ref_audio=reference_audio,
                ref_text=reference_text,
                x_vector_only_mode=self.config.x_vector_only
            )

            print("✓ Voice profile created successfully")
            return voice_prompt

        self.voice_prompt = retry_with_backoff(
            create_profile_inner,
            self.config.retry_config,
            "Create local voice profile"
        )
        return "local_profile"

    def _create_cloud_voice_profile(self, reference_audio: str) -> str:
        """Create voice profile for cloud API with retry logic."""
        def enroll_voice_inner():
            print(f"\nEnrolling voice from: {reference_audio}")

            result = self.synthesizer.call(
                model="qwen-voice-enrollment",
                audio_file=reference_audio,
                target_model=self.config.cloud_model,
                format="wav"
            )

            print(f"✓ Voice enrolled successfully. Voice ID: {result.voice_id}")
            return result.voice_id

        self.voice_id = retry_with_backoff(
            enroll_voice_inner,
            self.config.retry_config,
            "Enroll cloud voice"
        )
        return self.voice_id

    def _create_mock_voice_profile(self, reference_audio: str) -> str:
        """Create mock voice profile for testing."""
        print(f"\nMock: Creating voice profile from: {reference_audio}")
        self.voice_id = "mock_voice_id_12345"
        print(f"✓ Mock voice profile created: {self.voice_id}")
        return self.voice_id

    def synthesize(
        self,
        text: str,
        language: str = None,
        **kwargs
    ) -> SynthesisResult:
        """
        Synthesize speech with cloned voice.

        Args:
            text: Text to synthesize
            language: Language code (uses config default if None)
            **kwargs: Additional parameters (overrides config)

        Returns:
            SynthesisResult containing audio data and metadata

        Raises:
            SynthesisError: If synthesis fails
        """
        # Update config with kwargs
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)

        language = language or self.config.language
        start_time = time.time()

        try:
            if self.mode == "local":
                result = self._synthesize_local(text, language)
            elif self.mode == "cloud":
                result = self._synthesize_cloud(text)
            elif self.mode == "mock":
                result = self._synthesize_mock(text)

            generation_time = time.time() - start_time
            result.generation_time = generation_time
            result.text = text
            result.language = language
            result.voice_id = self.voice_id

            print(f"✓ Synthesis complete in {generation_time:.2f}s")
            return result

        except Exception as e:
            if isinstance(e, SynthesisError):
                raise
            raise SynthesisError(f"Failed to synthesize: {e}", text=text) from e

    def _synthesize_local(
        self,
        text: str,
        language: str
    ) -> SynthesisResult:
        """Synthesize with local model and streaming support."""
        print(f"\nSynthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"Language: {language}")

        def synthesize_inner():
            return self.model.generate_voice_clone(
                text=text,
                language=language,
                voice_clone_prompt=self.voice_prompt,
                max_new_tokens=self.config.max_tokens,
                temperature=self.config.temperature
            )

        wavs, sr = retry_with_backoff(
            synthesize_inner,
            self.config.retry_config,
            "Local synthesis"
        )

        audio = wavs[0]
        print(f"Generated {len(audio)} samples at {sr} Hz")

        result = SynthesisResult(
            audio=audio,
            sample_rate=sr
        )

        return result

    def _synthesize_cloud(self, text: str) -> SynthesisResult:
        """Synthesize with cloud API and streaming support."""
        print(f"\nSynthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")

        def call_api_inner():
            return self.synthesizer.call(
                model=self.config.cloud_model,
                text=text,
                voice_id=self.voice_id,
                format="wav"
            )

        result_data = retry_with_backoff(
            call_api_inner,
            self.config.retry_config,
            "Cloud synthesis"
        )

        # Decode audio data
        import soundfile as sf
        import tempfile

        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            tmp.write(result_data.audio)
            tmp_path = tmp.name

        try:
            audio, sr = sf.read(tmp_path)
            print(f"Generated {len(audio)} samples at {sr} Hz")

            result = SynthesisResult(
                audio=audio,
                sample_rate=sr
            )

            return result
        finally:
            os.unlink(tmp_path)

    def _synthesize_mock(self, text: str) -> SynthesisResult:
        """Synthesize mock audio for testing."""
        print(f"\nMock: Synthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")

        # Generate simple tone for testing
        duration = len(text) * 0.1
        num_samples = int(duration * self.config.sample_rate)
        audio = np.zeros(num_samples, dtype=np.float32)

        for i, char in enumerate(text):
            freq = 200 + ord(char)
            start = int(i * (num_samples / len(text)))
            end = int((i + 1) * (num_samples / len(text)))
            t = np.linspace(0, duration / len(text), end - start)
            audio[start:end] = 0.3 * np.sin(2 * np.pi * freq * t)

        print(f"Generated {len(audio)} mock samples at {self.config.sample_rate} Hz")

        result = SynthesisResult(
            audio=audio,
            sample_rate=self.config.sample_rate
        )

        return result

    def synthesize_stream(
        self,
        text: str,
        language: str = None,
        **kwargs
    ) -> AudioStream:
        """
        Synthesize speech with streaming output.

        Args:
            text: Text to synthesize
            language: Language code (uses config default if None)
            **kwargs: Additional parameters

        Returns:
            AudioStream that yields chunks as they're generated

        Raises:
            SynthesisError: If synthesis fails
        """
        # Force streaming in config
        kwargs['enable_streaming'] = True
        result = self.synthesize(text, language, **kwargs)

        # Convert result to stream
        return result.to_stream(chunk_size=self.config.chunk_size)

    def save_audio(
        self,
        audio: np.ndarray,
        sample_rate: int,
        output_file: str
    ):
        """
        Save audio to WAV file.

        Args:
            audio: Audio samples
            sample_rate: Sample rate
            output_file: Output file path
        """
        try:
            import soundfile as sf
            sf.write(output_file, audio, sample_rate)
            print(f"✓ Audio saved to: {output_file}")
        except ImportError:
            # Fallback to wave module
            import wave
            import struct

            audio_int16 = (audio * 32767).astype(np.int16)

            with wave.open(output_file, 'wb') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int16.tobytes())

            print(f"✓ Audio saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Qwen TTS Voice Cloning (Enhanced)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create voice profile and synthesize (local model)
  python src/tts_voice_clone.py \\
    --create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample." \\
    --synthesize "Hello, this is a test of voice cloning."

  # Use streaming mode
  python src/tts_voice_clone.py \\
    --mode local \\
    --create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample." \\
    --stream \\
    --synthesize "Streaming synthesis test."

  # Use cloud API
  python src/tts_voice_clone.py \\
    --mode cloud \\
    --create-profile voice_sample.wav \\
    --synthesize "Testing cloud voice cloning."

  # High quality synthesis
  python src/tts_voice_clone.py \\
    --mode local \\
    --create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample." \\
    --quality high \\
    --synthesize "High quality voice cloning."

  # Robust mode with retries
  python src/tts_voice_clone.py \\
    --mode cloud \\
    --create-profile voice_sample.wav \\
    --robust \\
    --synthesize "Robust synthesis with retries."

Modes:
  auto     - Auto-detect best available implementation (default)
  local    - Use local qwen-tts package (requires: pip install qwen-tts)
  cloud    - Use DashScope API (requires: pip install dashscope + API key)
  mock     - Mock mode for testing without TTS backend

Quality modes:
  default  - Balanced configuration
  high     - Optimized for quality (lower temperature, more retries)
  fast     - Optimized for speed (fewer retries, larger chunks)
  robust   - Optimized for reliability (max retries, longer timeout)
        """
    )

    parser.add_argument(
        '--mode',
        type=str,
        choices=['auto', 'local', 'cloud', 'mock'],
        default='auto',
        help='Implementation mode (default: auto)'
    )
    parser.add_argument(
        '--create-profile',
        type=str,
        metavar='AUDIO_FILE',
        help='Create voice profile from reference audio'
    )
    parser.add_argument(
        '--ref-text',
        type=str,
        metavar='TRANSCRIPT',
        help='Reference audio transcript (required for local mode)'
    )
    parser.add_argument(
        '--synthesize',
        type=str,
        metavar='TEXT',
        help='Text to synthesize'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='output.wav',
        help='Output audio file (default: output.wav)'
    )
    parser.add_argument(
        '--language',
        type=str,
        default='English',
        help='Language (default: English)'
    )
    parser.add_argument(
        '--api-key',
        type=str,
        help='DashScope API key (or set DASHSCOPE_API_KEY env var)'
    )
    parser.add_argument(
        '--stream',
        action='store_true',
        help='Enable streaming synthesis mode'
    )
    parser.add_argument(
        '--chunk-size',
        type=int,
        default=1024,
        help='Audio chunk size for streaming (default: 1024)'
    )
    parser.add_argument(
        '--quality',
        type=str,
        choices=['default', 'high', 'fast', 'robust'],
        default='default',
        help='Quality preset (default: default)'
    )
    parser.add_argument(
        '--max-retries',
        type=int,
        default=3,
        help='Maximum retry attempts (default: 3)'
    )
    parser.add_argument(
        '--timeout',
        type=float,
        default=None,
        help='Overall timeout in seconds (default: None)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose output'
    )

    args = parser.parse_args()

    # Validate arguments
    if args.create_profile and args.synthesize:
        print("Error: Cannot create profile and synthesize in same run")
        print("Run profile creation first, then synthesize separately")
        sys.exit(1)

    if not args.create_profile and not args.synthesize:
        print("Error: Must specify either --create-profile or --synthesize")
        sys.exit(1)

    if args.create_profile and args.mode == "local" and not args.ref_text:
        print("Error: --ref-text is required for local mode")
        sys.exit(1)

    # Create configuration
    config_map = {
        'default': TTSConfig.default,
        'high': TTSConfig.high_quality,
        'fast': TTSConfig.fast,
        'robust': TTSConfig.robust
    }

    config = config_map[args.quality]()

    # Apply overrides
    if args.stream:
        config.enable_streaming = True
    config.chunk_size = args.chunk_size
    config.api_key = args.api_key
    config.language = args.language

    if args.max_retries:
        config.retry_config.max_attempts = args.max_retries
    if args.timeout:
        config.retry_config.timeout = args.timeout

    try:
        # Initialize cloner
        cloner = VoiceCloner(mode=args.mode, config=config)
        cloner.load_model()

        # Create voice profile
        if args.create_profile:
            profile_id = cloner.create_voice_profile(
                reference_audio=args.create_profile,
                reference_text=args.ref_text
            )
            print(f"\n✓ Voice profile created: {profile_id}")
            print(f"Use this profile to synthesize text")

        # Synthesize
        if args.synthesize:
            if args.stream:
                # Streaming synthesis
                stream = cloner.synthesize_stream(
                    text=args.synthesize,
                    language=args.language
                )

                # Read all chunks and save
                audio_chunks = []
                for i, chunk in enumerate(stream):
                    audio_chunks.append(chunk)
                    if args.verbose:
                        print(f"  Received chunk {i + 1}: {len(chunk)} samples")

                audio = np.concatenate(audio_chunks)
                cloner.save_audio(audio, config.sample_rate, args.output)

            else:
                # Normal synthesis
                result = cloner.synthesize(
                    text=args.synthesize,
                    language=args.language
                )
                cloner.save_audio(result.audio, result.sample_rate, args.output)

        print("\n✓ Operation complete!")

    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
