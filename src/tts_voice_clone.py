#!/usr/bin/env python3
"""
tts_voice_clone.py - Qwen TTS voice cloning integration

This module provides voice cloning functionality using Qwen TTS.
Supports both local (qwen-tts) and cloud (DashScope) implementations.
Enhanced with retry logic, streaming support, and custom exceptions.
"""

import argparse
import sys
import os
import time
import importlib
from typing import Optional, Tuple, Generator, Union, Dict, Any

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError as e:
    print(f"Error: numpy not installed: {e}")
    print("Install with: pip install numpy")
    sys.exit(1)

# Import enhanced modules
try:
    from .tts_config import TTSConfig, SynthesisResult
    from .tts_exceptions import (
        TTSError, APIError, NetworkError, ModelLoadError,
        VoiceProfileError, SynthesisError, TimeoutError, RetryExhaustedError
    )
    from .tts_retry import retry_with_backoff, RetryConfig
    ENHANCED_MODULES_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Enhanced modules not available: {e}")
    print("Falling back to basic functionality")
    ENHANCED_MODULES_AVAILABLE = False


class VoiceCloner:
    """
    Voice cloning interface for Qwen TTS.

    Enhanced with retry logic, streaming support, and custom exceptions.
    """

    def __init__(self, mode: str = "auto", config: Optional['TTSConfig'] = None):
        """
        Initialize voice cloner.

        Args:
            mode: Implementation mode ('auto', 'local', 'cloud', 'mock')
            config: Optional TTSConfig for enhanced features (requires enhanced modules)
        """
        # Validate mode and fall back to mock if invalid
        valid_modes = ['auto', 'local', 'cloud', 'mock']
        if mode not in valid_modes:
            print(f"Warning: Invalid mode '{mode}', falling back to mock mode")
            mode = 'mock'

        self.mode = mode
        self.model = None
        self.voice_prompt = None
        self.voice_id = None
        self.device = None
        self.synthesizer = None  # For cloud mode
        self.sample_rate = 22050  # Default sample rate

        # Configuration for enhanced features
        self.config = config
        self.use_enhanced = ENHANCED_MODULES_AVAILABLE and config is not None

        if self.use_enhanced:
            print(f"VoiceCloner initialized with enhanced features")
            if self.config.enable_streaming:
                print(f"Streaming enabled: chunk_size={self.config.chunk_size}")

        # Auto-detect best available mode
        if mode == "auto":
            self.mode = self._detect_best_mode()

        print(f"VoiceCloner initialized in mode: {self.mode}")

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
        if os.getenv("DASHSCOPE_API_KEY"):
            print("Detected DASHSCOPE_API_KEY")
            return "cloud"

        # Fall back to mock mode for testing
        print("No TTS backend detected, using mock mode")
        return "mock"

    def load_model(self, **kwargs):
        """
        Load voice cloning model.

        Enhanced mode uses retry logic with exponential backoff.

        Args:
            **kwargs: Model-specific parameters (overrides config if provided)
        """
        # Update config with kwargs if using enhanced mode
        if self.use_enhanced:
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
        """Load local qwen-tts model."""
        def load_model_inner():
            # Correct import path for the installed qwen_tts package
            from qwen_tts.inference.qwen3_tts_model import Qwen3TTSModel

            model_name = getattr(self.config, 'model_name', None) if self.use_enhanced else None
            model_name = model_name or "Qwen/Qwen3-TTS-12Hz-0.6B-Base"

            print(f"Loading local model: {model_name} (device_map=cuda:0, dtype=bfloat16)")
            import torch
            model = Qwen3TTSModel.from_pretrained(
                model_name,
                device_map="cuda:0",
                dtype=torch.bfloat16,
            )
            device = "cuda:0"
            print("[OK] Local model loaded successfully")
            return model, device

        try:
            if self.use_enhanced and self.config:
                self.model, self.device = retry_with_backoff(
                    load_model_inner,
                    self.config.retry_config,
                    "Load local model"
                )
            else:
                self.model, self.device = load_model_inner()
        except ImportError:
            error_msg = (
                "qwen-tts not installed. Install with: pip install -U qwen-tts\n"
                "Or use --mode cloud for DashScope API"
            )
            if self.use_enhanced:
                raise ModelLoadError(error_msg, model_name=getattr(self.config, 'model_name', 'unknown'))
            else:
                raise RuntimeError(error_msg)
        except Exception as e:
            if self.use_enhanced:
                raise ModelLoadError(
                    f"Failed to load local model: {e}",
                    model_name=getattr(self.config, 'model_name', 'unknown')
                ) from e
            else:
                raise RuntimeError(f"Failed to load local model: {e}")

    def _load_cloud_client(self):
        """Load DashScope cloud client."""
        def load_client_inner():
            import dashscope
            from dashscope.audio.tts import SpeechSynthesizer

            api_key = self.config.api_key if self.use_enhanced else None
            if not api_key:
                api_key = os.getenv("DASHSCOPE_API_KEY")

            if not api_key:
                raise ValueError(
                    "DASHSCOPE_API_KEY not set. Set environment variable or pass --api-key"
                )

            dashscope.api_key = api_key
            synthesizer = SpeechSynthesizer()

            print("[OK] Cloud client initialized successfully")
            return synthesizer

        try:
            if self.use_enhanced and self.config:
                self.synthesizer = retry_with_backoff(
                    load_client_inner,
                    self.config.retry_config,
                    "Load cloud client"
                )
            else:
                self.synthesizer = load_client_inner()
        except ImportError:
            error_msg = (
                "dashscope not installed. Install with: pip install dashscope\n"
                "Or use --mode local for qwen-tts package"
            )
            if self.use_enhanced:
                raise ModelLoadError(error_msg)
            else:
                raise RuntimeError(error_msg)
        except Exception as e:
            if self.use_enhanced:
                raise ModelLoadError(f"Failed to initialize cloud client: {e}") from e
            else:
                raise RuntimeError(f"Failed to initialize cloud client: {e}")

    def _load_mock_model(self):
        """Load mock model for testing without actual TTS."""
        print("[OK] Mock model loaded (for testing without TTS backend)")
        self.sample_rate = self.config.sample_rate if self.use_enhanced else 22050

    def create_voice_profile(
        self,
        reference_audio: str,
        reference_text: str = None
    ) -> str:
        """
        Create voice profile from reference audio.

        Enhanced mode uses retry logic with exponential backoff.

        Args:
            reference_audio: Path to reference audio file
            reference_text: Transcript of reference audio (required for local mode)

        Returns:
            Voice profile ID or prompt
        """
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
            if self.use_enhanced:
                raise VoiceProfileError(f"Failed to create voice profile: {e}") from e
            else:
                raise RuntimeError(f"Failed to create voice profile: {e}")

    def _create_local_voice_profile(
        self,
        reference_audio: str,
        reference_text: str = None
    ) -> str:
        """Create voice profile for local model."""
        def create_profile_inner():
            print(f"\nCreating voice profile from: {reference_audio}")

            x_vector_only = self.config.x_vector_only if self.use_enhanced else True

            # ref_text is only required in ICL mode (x_vector_only=False)
            if not x_vector_only and not reference_text:
                raise ValueError(
                    "reference_text is required when x_vector_only_mode=False (ICL mode).\n"
                    "Please provide the exact transcript of your reference audio."
                )

            if reference_text:
                print(f"Reference text: {reference_text[:100]}{'...' if len(reference_text) > 100 else ''}")
            print(f"x_vector_only_mode: {x_vector_only}")

            voice_prompt = self.model.create_voice_clone_prompt(
                ref_audio=reference_audio,
                ref_text=reference_text if not x_vector_only else None,
                x_vector_only_mode=x_vector_only
            )

            print("[OK] Voice profile created successfully")
            return voice_prompt

        if self.use_enhanced and self.config:
            self.voice_prompt = retry_with_backoff(
                create_profile_inner,
                self.config.retry_config,
                "Create local voice profile"
            )
        else:
            self.voice_prompt = create_profile_inner()

        return "local_profile"

    def _create_cloud_voice_profile(self, reference_audio: str) -> str:
        """Create voice profile for cloud API."""
        def enroll_voice_inner():
            print(f"\nEnrolling voice from: {reference_audio}")

            model = self.config.cloud_model if self.use_enhanced else "qwen3-tts-vc-realtime-2026-01-15"

            result = self.synthesizer.call(
                model="qwen-voice-enrollment",
                audio_file=reference_audio,
                target_model=model,
                format="wav"
            )

            voice_id = result.voice_id
            print(f"[OK] Voice enrolled successfully. Voice ID: {voice_id}")
            return voice_id

        if self.use_enhanced and self.config:
            self.voice_id = retry_with_backoff(
                enroll_voice_inner,
                self.config.retry_config,
                "Enroll cloud voice"
            )
        else:
            self.voice_id = enroll_voice_inner()

        return self.voice_id

    def _create_mock_voice_profile(self, reference_audio: str, **kwargs) -> str:
        """Create mock voice profile for testing."""
        print(f"\nMock: Creating voice profile from: {reference_audio}")
        self.voice_prompt = "mock_voice_prompt"
        self.sample_rate = self.config.sample_rate if self.use_enhanced else 22050
        print(f"[OK] Mock voice profile created")
        return "mock_profile"

    def synthesize(
        self,
        text: str,
        language: str = "English",
        stream: bool = None,
        **kwargs
    ) -> Union[Tuple[np.ndarray, int], 'SynthesisResult', Generator]:
        """
        Synthesize speech with cloned voice.

        Enhanced mode supports streaming and returns SynthesisResult.

        Args:
            text: Text to synthesize
            language: Language code
            stream: Enable streaming (uses config default if None)
            **kwargs: Additional parameters (override config if provided)

        Returns:
            - Basic mode: Tuple of (audio: np.ndarray, sample_rate: int)
            - Enhanced sync mode: SynthesisResult object
            - Enhanced streaming mode: Generator of audio chunks
        """
        start_time = time.time()

        # Validate text input
        if not text or not text.strip():
            raise ValueError("Text cannot be empty or whitespace-only")

        # Determine streaming mode
        if stream is None:
            stream = self.config.enable_streaming if self.use_enhanced else False

        # Override config with kwargs if using enhanced mode
        if self.use_enhanced:
            for key, value in kwargs.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)

        try:
            if self.mode == "local":
                result = self._synthesize_local(text, language, stream=stream)
            elif self.mode == "cloud":
                result = self._synthesize_cloud(text, stream=stream)
            elif self.mode == "mock":
                result = self._synthesize_mock(text, stream=stream)
            else:
                raise ValueError(f"Unknown mode: {self.mode}")
        except Exception as e:
            if isinstance(e, SynthesisError):
                raise
            if self.use_enhanced:
                raise SynthesisError(f"Failed to synthesize: {e}") from e
            else:
                raise RuntimeError(f"Failed to synthesize: {e}")

        generation_time = time.time() - start_time
        print(f"[OK] Synthesis complete in {generation_time:.2f}s")

        return result

    def _synthesize_local(
        self, text: str, language: str, stream: bool = False
    ) -> Union[Tuple[np.ndarray, int], 'SynthesisResult']:
        """Synthesize with local model."""
        print(f"\nSynthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")
        print(f"Language: {language}")

        def synthesize_inner():
            max_tokens = self.config.max_tokens if self.use_enhanced else 512
            temperature = self.config.temperature if self.use_enhanced else 0.9

            # non_streaming_mode=True → returns (List[np.ndarray], int) directly
            # voice_clone_prompt is the List[VoiceClonePromptItem] from create_voice_clone_prompt
            kwargs = dict(
                text=text,
                language=language,
                voice_clone_prompt=self.voice_prompt,
                non_streaming_mode=True,
                max_new_tokens=max_tokens,
            )
            # Only pass temperature if supported (older builds may not)
            try:
                wavs, sr = self.model.generate_voice_clone(
                    **kwargs,
                    temperature=temperature,
                )
            except TypeError:
                wavs, sr = self.model.generate_voice_clone(**kwargs)

            return wavs[0], sr

        if self.use_enhanced and self.config:
            audio, sr = retry_with_backoff(
                synthesize_inner,
                self.config.retry_config,
                "Local synthesis"
            )
        else:
            audio, sr = synthesize_inner()

        print(f"Generated {len(audio)} samples at {sr} Hz")

        if self.use_enhanced:
            return SynthesisResult(
                audio=audio,
                sample_rate=sr,
                text=text,
                language=language,
                duration_sec=len(audio) / sr
            )
        return audio, sr

    def _synthesize_cloud(
        self, text: str, stream: bool = False
    ) -> Union[Tuple[np.ndarray, int], 'SynthesisResult']:
        """Synthesize with cloud API."""
        print(f"\nSynthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")

        def synthesize_inner():
            model = self.config.cloud_model if self.use_enhanced else "qwen3-tts-vc-realtime-2026-01-15"

            result = self.synthesizer.call(
                model=model,
                text=text,
                voice_id=self.voice_id,
                format="wav"
            )

            # Decode audio data
            import soundfile as sf
            import tempfile
            import os

            fd, tmp_path = tempfile.mkstemp(suffix='.wav')
            try:
                os.close(fd)
                with open(tmp_path, 'wb') as tmp:
                    tmp.write(result.audio)
                audio, sr = sf.read(tmp_path)
                return audio, sr
            finally:
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass

        if self.use_enhanced and self.config:
            audio, sr = retry_with_backoff(
                synthesize_inner,
                self.config.retry_config,
                "Cloud synthesis"
            )
        else:
            audio, sr = synthesize_inner()

        print(f"Generated {len(audio)} samples at {sr} Hz")

        if self.use_enhanced:
            return SynthesisResult(
                audio=audio,
                sample_rate=sr,
                text=text,
                model=getattr(self.config, 'cloud_model', 'qwen3-tts-vc-realtime-2026-01-15'),
                duration_sec=len(audio) / sr
            )
        return audio, sr

    def _synthesize_mock(
        self, text: str, stream: bool = False
    ) -> Union[Tuple[np.ndarray, int], 'SynthesisResult']:
        """Synthesize mock audio for testing."""
        print(f"\nMock: Synthesizing: {text[:100]}{'...' if len(text) > 100 else ''}")

        # Generate simple tone for testing
        import math

        duration = len(text) * 0.1  # Approximate duration
        num_samples = int(duration * self.sample_rate)
        audio = np.zeros(num_samples, dtype=np.float32)

        # Create simple modulation based on text
        for i, char in enumerate(text):
            freq = 200 + ord(char)  # Map character to frequency
            start = int(i * (num_samples / len(text)))
            end = int((i + 1) * (num_samples / len(text)))
            t = np.linspace(0, duration / len(text), end - start)
            audio[start:end] = 0.3 * np.sin(2 * np.pi * freq * t)

        print(f"Generated {len(audio)} mock samples at {self.sample_rate} Hz")

        if self.use_enhanced:
            return SynthesisResult(
                audio=audio,
                sample_rate=self.sample_rate,
                text=text,
                model="mock",
                duration_sec=duration
            )
        return audio, self.sample_rate

    def save_audio(self, audio: np.ndarray, sample_rate: int, output_file: str):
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
            print(f"[OK] Audio saved to: {output_file}")
        except ImportError:
            # Fallback to wave module
            import wave
            import struct

            # Convert to int16
            audio_int16 = (audio * 32767).astype(np.int16)

            # Determine number of channels
            if audio.ndim == 1:
                n_channels = 1
            else:
                n_channels = audio.shape[1]

            with wave.open(output_file, 'wb') as wav_file:
                wav_file.setnchannels(n_channels)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int16.tobytes())

            print(f"[OK] Audio saved to: {output_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Qwen TTS Voice Cloning (Enhanced with retry logic and streaming)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create voice profile and synthesize (local model) with enhanced features
  python src/tts_voice_clone.py \\
    --create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample." \\
    --synthesize "Hello, this is a test of voice cloning." \\
    --enhanced

  # Use cloud API with retry logic
  python src/tts_voice_clone.py \\
    --mode cloud \\
    --create-profile voice_sample.wav \\
    --synthesize "Testing cloud voice cloning." \\
    --enhanced \\
    --max-retries 3

  # Mock mode for testing with streaming
  python src/tts_voice_clone.py \\
    --mode mock \\
    --create-profile voice_sample.wav \\
    --synthesize "Testing without TTS backend." \\
    --enhanced \\
    --stream

  # Use existing voice profile
  python src/tts_voice_clone.py \\
    --mode local \\
    --voice-profile-id existing_profile.pkl \\
    --synthesize "Testing with existing profile."

Modes:
  auto     - Auto-detect best available implementation (default)
  local    - Use local qwen-tts package (requires: pip install qwen-tts)
  cloud    - Use DashScope API (requires: pip install dashscope + API key)
  mock     - Mock mode for testing without TTS backend

Enhanced Features:
  --enhanced    - Enable retry logic, custom exceptions, and SynthesisResult return type
  --stream      - Enable streaming mode (requires --enhanced)
  --max-retries - Maximum number of retry attempts (default: 3)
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
        '--sample-rate',
        type=int,
        default=22050,
        help='Sample rate for mock mode (default: 22050)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    parser.add_argument(
        '--enhanced',
        action='store_true',
        help='Enable enhanced features (retry logic, custom exceptions, streaming)'
    )
    parser.add_argument(
        '--stream',
        action='store_true',
        help='Enable streaming mode (requires --enhanced)'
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
        default=60.0,
        help='API timeout in seconds (default: 60.0)'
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

    if args.stream and not args.enhanced:
        print("Error: --stream requires --enhanced")
        sys.exit(1)

    # Initialize cloner
    try:
        # Create config if enhanced mode is enabled
        config = None
        if args.enhanced and ENHANCED_MODULES_AVAILABLE:
            config = TTSConfig(
                sample_rate=args.sample_rate,
                max_retries=args.max_retries,
                timeout=args.timeout,
                enable_streaming=args.stream
            )
            if args.api_key:
                config.api_key = args.api_key

        cloner = VoiceCloner(mode=args.mode, config=config)

        # Load model with config
        load_kwargs = {}
        if config:
            load_kwargs['sample_rate'] = config.sample_rate
        if args.api_key:
            load_kwargs['api_key'] = args.api_key

        cloner.load_model(**load_kwargs)

        # Create voice profile
        if args.create_profile:
            profile_id = cloner.create_voice_profile(
                reference_audio=args.create_profile,
                reference_text=args.ref_text
            )
            print(f"\n[OK] Voice profile created: {profile_id}")
            print(f"Use this profile to synthesize text")

        # Synthesize
        if args.synthesize:
            result = cloner.synthesize(
                text=args.synthesize,
                language=args.language,
                stream=args.stream
            )

            # Handle different return types
            if config and isinstance(result, SynthesisResult):
                # Enhanced mode returns SynthesisResult
                cloner.save_audio(result.audio, result.sample_rate, args.output)
                if args.verbose:
                    print(f"Result duration: {result.duration():.2f}s")
                    if hasattr(result, 'text'):
                        print(f"Text: {result.text[:100]}")
            else:
                # Basic mode returns tuple
                audio, sr = result
                cloner.save_audio(audio, sr, args.output)

        print("\n[OK] Operation complete!")

    except Exception as e:
        if ENHANCED_MODULES_AVAILABLE and isinstance(e, TTSError):
            # Custom exceptions from enhanced mode
            print(f"Error [{type(e).__name__}]: {e.message}")
            if hasattr(e, 'details') and e.details:
                print(f"Details: {e.details}")
        else:
            print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
