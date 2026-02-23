#!/usr/bin/env python3
"""
main_pipeline.py - Main pipeline for VoiceClone application

This module provides the core pipeline that connects:
Text Input → Qwen TTS (with cloned voice) → Virtual Microphone Output

Supports two modes:
1. Batch mode - Type text, press enter, it speaks
2. Real-time/queue mode - Continuous text input with playback queue
"""

import os
import sys
import time
import queue
import threading
import json
import argparse
from typing import Optional, Dict, Any
from enum import Enum

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.tts_voice_clone import VoiceCloner
from src.audio_utils import VirtualMicConfig, send_to_virtual_mic

# New virtual microphone manager
try:
    from src.virtual_mic import (
        VirtualMicrophone,
        VirtualMicError,
        Platform,
        AudioStrategy,
        PlatformDetection
    )
    VIRTUAL_MIC_AVAILABLE = True
except ImportError:
    from virtual_mic import (
        VirtualMicrophone,
        VirtualMicError,
        Platform,
        AudioStrategy,
        PlatformDetection
    )
    VIRTUAL_MIC_AVAILABLE = False

# Audio switcher for mic mode control
try:
    from src.audio_switcher import AudioSwitcher, AudioInputMode
    AUDIO_SWITCHER_AVAILABLE = True
except ImportError:
    AUDIO_SWITCHER_AVAILABLE = False


class PipelineMode(Enum):
    """Pipeline operating modes."""
    BATCH = "batch"
    REALTIME = "realtime"


class PipelineState(Enum):
    """Pipeline states."""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"


class TextQueue:
    """Thread-safe queue for real-time text input."""

    def __init__(self):
        self.queue = queue.Queue()
        self.lock = threading.Lock()
        self._stop_requested = False

    def put(self, text: str):
        """Add text to the queue."""
        with self.lock:
            self.queue.put(text)

    def get(self, timeout: float = None) -> Optional[str]:
        """Get text from the queue."""
        try:
            return self.queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def size(self) -> int:
        """Get current queue size."""
        return self.queue.qsize()

    def clear(self):
        """Clear all items from the queue."""
        with self.lock:
            while not self.queue.empty():
                try:
                    self.queue.get_nowait()
                except queue.Empty:
                    break

    def stop(self):
        """Signal to stop processing."""
        self._stop_requested = True

    def is_stopped(self) -> bool:
        """Check if stop was requested."""
        return self._stop_requested


class VoiceProfile:
    """Voice profile management."""

    def __init__(self, profile_id: str, reference_audio: str, reference_text: str = None):
        self.profile_id = profile_id
        self.reference_audio = reference_audio
        self.reference_text = reference_text
        self.created_at = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Convert profile to dictionary for serialization."""
        return {
            "profile_id": self.profile_id,
            "reference_audio": self.reference_audio,
            "reference_text": self.reference_text,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VoiceProfile':
        """Create profile from dictionary."""
        return cls(
            profile_id=data["profile_id"],
            reference_audio=data["reference_audio"],
            reference_text=data.get("reference_text")
        )


class VoiceClonePipeline:
    """
    Main pipeline for voice cloning application.

    Integrates TTS synthesis with virtual microphone output.
    """

    def __init__(
        self,
        mode: PipelineMode = PipelineMode.BATCH,
        tts_mode: str = "auto",
        config_path: Optional[str] = None,
        enable_ipc: bool = True,
        auto_create_mic: bool = False
    ):
        """
        Initialize voice clone pipeline.

        Args:
            mode: Pipeline operating mode (batch or realtime)
            tts_mode: TTS implementation mode (auto, local, cloud, mock)
            config_path: Path to virtual microphone config
            enable_ipc: Whether to enable IPC server for external commands
            auto_create_mic: Whether to automatically create virtual microphone
        """
        self.mode = mode
        self.state = PipelineState.IDLE
        self.tts_mode = tts_mode
        self.enable_ipc = enable_ipc
        self.auto_create_mic = auto_create_mic

        # Initialize components
        self.cloner: Optional[VoiceCloner] = None
        self.audio_config: Optional[VirtualMicConfig] = None
        self.text_queue = TextQueue()

        # Voice profiles
        self.voice_profiles: Dict[str, VoiceProfile] = {}
        self.active_profile_id: Optional[str] = None

        # Configuration storage
        self.config_path = config_path or self._get_default_config_path()
        self._load_config()

        # Threading
        self.worker_thread: Optional[threading.Thread] = None

        # IPC components
        self.ipc_server = None
        self.ipc_enabled = enable_ipc

        # New virtual microphone manager
        self.virtual_mic: Optional[VirtualMicrophone] = None
        self.platform: Optional[Platform] = None
        self.audio_strategy: Optional[AudioStrategy] = None
        self._init_virtual_mic()

        # Audio switcher for mic mode control
        self.audio_switcher: Optional[AudioSwitcher] = None
        self._init_audio_switcher()

        print(f"VoiceClonePipeline initialized")
        print(f"  Mode: {self.mode.value}")
        print(f"  TTS Mode: {self.tts_mode}")
        print(f"  IPC: {'enabled' if self.ipc_enabled else 'disabled'}")
        print(f"  Platform: {self.platform.value if self.platform else 'unknown'}")
        print(f"  Audio Strategy: {self.audio_strategy.value if self.audio_strategy else 'unknown'}")

    def _get_default_config_path(self) -> str:
        """Get default configuration file path."""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        return os.path.join(project_root, 'config', 'pipeline_config.json')

    def _init_virtual_mic(self):
        """Initialize virtual microphone manager with platform detection."""
        if not VIRTUAL_MIC_AVAILABLE:
            print("Warning: Virtual microphone module not available")
            print("  Falling back to legacy audio_utils")
            self.platform = Platform.UNKNOWN
            self.audio_strategy = AudioStrategy.UNKNOWN
            return

        try:
            # Detect platform
            self.platform = PlatformDetection.detect_platform()
            self.audio_strategy = PlatformDetection.get_audio_strategy(self.platform)

            # Create virtual microphone manager
            self.virtual_mic = VirtualMicrophone(
                platform=self.platform,
                config_path=None  # Will use default config path
            )

            print("\nVirtual Microphone Manager Initialized:")
            print(f"  Platform: {self.platform.value}")
            print(f"  Audio Strategy: {self.audio_strategy.value}")

            # Print platform-specific guidance
            if self.platform == Platform.WSL:
                if self.audio_strategy == AudioStrategy.WSL_WINDOWS_BRIDGE:
                    print("  Using WSL → Windows Python Bridge (recommended)")
                else:
                    print("  Using WSL → PulseAudio TCP Bridge (advanced)")

            elif self.platform == Platform.WINDOWS:
                print("  Using Windows VB-Cable (WASAPI)")

            elif self.platform == Platform.LINUX:
                if self.audio_strategy == AudioStrategy.LINUX_PULSEAUDIO:
                    print("  Using Linux PulseAudio")
                elif self.audio_strategy == AudioStrategy.LINUX_PIPEWIRE:
                    print("  Using Linux PipeWire")

        except Exception as e:
            print(f"Warning: Failed to initialize virtual microphone manager: {e}")
            print("  Falling back to legacy audio_utils")
            self.platform = Platform.UNKNOWN
            self.audio_strategy = AudioStrategy.UNKNOWN
            self.virtual_mic = None

    def _init_audio_switcher(self):
        """Initialize audio switcher for mic mode control."""
        if not AUDIO_SWITCHER_AVAILABLE:
            print("Warning: Audio switcher module not available")
            print("  Mic switching commands will be disabled")
            return

        try:
            # Create audio switcher with Discord-compatible settings
            self.audio_switcher = AudioSwitcher(
                mode=AudioInputMode.OFF,  # Start in OFF mode
                config_path=None,  # Will use default config path
                sample_rate=48000,  # Discord's sample rate
                channels=1  # Mono (use 2 for stereo)
            )

            print("\nAudio Switcher Initialized:")
            print(f"  Mode: {self.audio_switcher.get_mode().value}")
            print(f"  Sample Rate: {self.audio_switcher.sample_rate} Hz")
            print(f"  Channels: {self.audio_switcher.channels}")

        except Exception as e:
            print(f"Warning: Failed to initialize audio switcher: {e}")
            self.audio_switcher = None

    def _load_config(self):
        """Load pipeline configuration from file."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)

                    # Load voice profiles
                    if 'voice_profiles' in config:
                        for profile_data in config['voice_profiles']:
                            profile = VoiceProfile.from_dict(profile_data)
                            self.voice_profiles[profile.profile_id] = profile

                    # Set active profile
                    self.active_profile_id = config.get('active_profile_id')

                    print(f"Loaded configuration from {self.config_path}")
                    if self.voice_profiles:
                        print(f"  Found {len(self.voice_profiles)} voice profile(s)")
                    if self.active_profile_id:
                        print(f"  Active profile: {self.active_profile_id}")
        except Exception as e:
            print(f"Warning: Could not load config: {e}")

    def _save_config(self):
        """Save pipeline configuration to file."""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)

            config = {
                'voice_profiles': [profile.to_dict() for profile in self.voice_profiles.values()],
                'active_profile_id': self.active_profile_id
            }

            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)

            print(f"Configuration saved to {self.config_path}")
        except Exception as e:
            print(f"Warning: Could not save config: {e}")

    def initialize(self) -> bool:
        """
        Initialize all pipeline components.

        Returns:
            True if successful, False otherwise
        """
        print("\n" + "="*60)
        print("Initializing VoiceClone Pipeline")
        print("="*60)

        try:
            # Initialize TTS cloner
            print("\n[1/3] Initializing TTS cloner...")
            self.cloner = VoiceCloner(mode=self.tts_mode)
            self.cloner.load_model()

            # Initialize audio config
            print("\n[2/3] Initializing audio configuration...")
            self.audio_config = VirtualMicConfig()

            if not self.audio_config.is_configured():
                print("Warning: Virtual microphone not configured")
                print("  Run './scripts/setup.sh' to set up the virtual microphone")
                print("  Pipeline will continue but audio output may not work")

            # Load active voice profile
            print("\n[3/3] Loading voice profile...")
            if self.active_profile_id and self.active_profile_id in self.voice_profiles:
                self._load_voice_profile(self.active_profile_id)
            else:
                print("No active voice profile loaded")
                print("  Use 'load_voice_profile()' or 'create_voice_profile()' first")

            print("\n[OK] Pipeline initialized successfully")
            print("="*60 + "\n")
            return True

        except Exception as e:
            print(f"\n[FAIL] Initialization failed: {e}")
            import traceback
            traceback.print_exc()
            return False

    def create_voice_profile(
        self,
        reference_audio: str,
        profile_id: Optional[str] = None,
        reference_text: str = None
    ) -> str:
        """
        Create a new voice profile from reference audio.

        Args:
            reference_audio: Path to reference audio file
            profile_id: Optional profile ID (auto-generated if not provided)
            reference_text: Reference audio transcript (required for local mode)

        Returns:
            Profile ID
        """
        if not self.cloner:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")

        print("\n" + "="*60)
        print("Creating Voice Profile")
        print("="*60)

        # Auto-generate profile ID if not provided
        if profile_id is None:
            profile_id = f"voice_{int(time.time())}"
            print(f"Auto-generated profile ID: {profile_id}")

        # Create voice profile using TTS cloner
        voice_id = self.cloner.create_voice_profile(
            reference_audio=reference_audio,
            reference_text=reference_text
        )

        # Store profile
        profile = VoiceProfile(
            profile_id=profile_id,
            reference_audio=reference_audio,
            reference_text=reference_text
        )
        self.voice_profiles[profile_id] = profile

        # Set as active if no active profile
        if self.active_profile_id is None:
            self.active_profile_id = profile_id
            print(f"Set as active voice profile")

        # Save configuration
        self._save_config()

        print(f"\n[OK] Voice profile created: {profile_id}")
        print("="*60 + "\n")

        return profile_id

    def _load_voice_profile(self, profile_id: str) -> bool:
        """
        Load an existing voice profile.

        Args:
            profile_id: Profile ID to load

        Returns:
            True if successful, False otherwise
        """
        if profile_id not in self.voice_profiles:
            print(f"Error: Voice profile not found: {profile_id}")
            return False

        profile = self.voice_profiles[profile_id]
        self.active_profile_id = profile_id

        # Re-create voice prompt in TTS cloner
        try:
            self.cloner.create_voice_profile(
                reference_audio=profile.reference_audio,
                reference_text=profile.reference_text
            )

            print(f"[OK] Voice profile loaded: {profile_id}")
            self._save_config()
            return True
        except Exception as e:
            print(f"Error loading voice profile: {e}")
            return False

    def switch_voice(self, profile_id: str) -> bool:
        """
        Switch to a different voice profile.

        Args:
            profile_id: Profile ID to switch to

        Returns:
            True if successful, False otherwise
        """
        if profile_id not in self.voice_profiles:
            print(f"Error: Voice profile not found: {profile_id}")
            print(f"Available profiles: {list(self.voice_profiles.keys())}")
            return False

        print(f"Switching voice profile to: {profile_id}")
        return self._load_voice_profile(profile_id)

    def list_voices(self) -> list:
        """List all available voice profiles."""
        return list(self.voice_profiles.keys())

    def process_text(self, text: str, language: str = "English") -> bool:
        """
        Process text through the pipeline.

        Args:
            text: Text to synthesize
            language: Language for synthesis

        Returns:
            True if successful, False otherwise
        """
        if not self.cloner:
            print("Error: Pipeline not initialized")
            return False

        if not text or not text.strip():
            return False

        if not self.active_profile_id:
            print("Error: No active voice profile")
            print("  Use 'create_voice_profile()' or 'switch_voice()' first")
            return False

        try:
            print(f"\nProcessing: {text[:100]}{'...' if len(text) > 100 else ''}")

            # Synthesize audio
            audio, sample_rate = self.cloner.synthesize(
                text=text,
                language=language
            )

            # Send to virtual microphone
            if self.audio_config:
                success = send_to_virtual_mic(
                    audio=audio,
                    sample_rate=sample_rate,
                    config=self.audio_config,
                    verbose=True
                )

                if success:
                    print("[OK] Text processed and sent to virtual microphone")
                else:
                    print("Error: Failed to send audio to virtual microphone")

                return success
            else:
                print("Error: No audio configuration, cannot output audio")
                return False

        except Exception as e:
            print(f"Error processing text: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _realtime_worker(self):
        """Worker thread for real-time mode."""
        print("\nReal-time worker thread started")

        while not self.text_queue.is_stopped() and self.state == PipelineState.RUNNING:
            # Get text from queue (with timeout to allow checking stop condition)
            text = self.text_queue.get(timeout=0.5)

            if text:
                queue_size = self.text_queue.size()
                if queue_size > 0:
                    print(f"[Queue: {queue_size} pending] ", end='')

                self.process_text(text)

        print("Real-time worker thread stopped")

    def start(self) -> bool:
        """
        Start the pipeline.

        Returns:
            True if successful, False otherwise
        """
        if self.state != PipelineState.IDLE:
            print(f"Pipeline is not idle (current state: {self.state.value})")
            return False

        if not self.cloner:
            print("Error: Pipeline not initialized. Call initialize() first.")
            return False

        print(f"\nStarting pipeline in {self.mode.value} mode...")
        self.state = PipelineState.RUNNING

        # Start IPC server
        self._start_ipc_server()

        if self.mode == PipelineMode.REALTIME:
            # Start worker thread for real-time mode
            self.worker_thread = threading.Thread(
                target=self._realtime_worker,
                daemon=True
            )
            self.worker_thread.start()
            print("[OK] Real-time worker thread started")

        print("[OK] Pipeline started")
        return True

    def stop(self) -> bool:
        """
        Stop the pipeline.

        Returns:
            True if successful, False otherwise
        """
        if self.state != PipelineState.RUNNING:
            print("Pipeline is not running")
            return False

        print("\nStopping pipeline...")

        self.state = PipelineState.STOPPED

        if self.mode == PipelineMode.REALTIME:
            # Signal worker thread to stop
            self.text_queue.stop()
            self.text_queue.clear()

            # Wait for worker thread to finish
            if self.worker_thread and self.worker_thread.is_alive():
                self.worker_thread.join(timeout=5)
                if self.worker_thread.is_alive():
                    print("Warning: Worker thread did not stop gracefully")

        # Stop IPC server
        self._stop_ipc_server()

        print("[OK] Pipeline stopped")
        return True

    def get_status(self) -> Dict[str, Any]:
        """
        Get current pipeline status.

        Returns:
            Dictionary with status information
        """
        return {
            "state": self.state.value,
            "mode": self.mode.value,
            "tts_mode": self.tts_mode,
            "active_profile": self.active_profile_id,
            "available_profiles": list(self.voice_profiles.keys()),
            "queue_size": self.text_queue.size() if self.mode == PipelineMode.REALTIME else 0,
            "audio_configured": self.audio_config.is_configured() if self.audio_config else False
        }

    def _handle_ipc_request(self, request):
        """
        Handle IPC request from client.
        
        Args:
            request: IPCRequest object
            
        Returns:
            IPCResponse object
        """
        try:
            from src.pipeline_ipc import IPCResponse
        except ImportError:
            from pipeline_ipc import IPCResponse
        
        request_type = request.request_type
        data = request.data
        
        try:
            if request_type == 'speak':
                # Handle speak request
                text = data.get('text', '')
                language = data.get('language', 'English')
                
                success = self.process_text(text, language=language)
                
                if success:
                    return IPCResponse(success=True, data={'message': 'Text processed'})
                else:
                    return IPCResponse(
                        success=False,
                        error='Failed to process text or send audio'
                    )
            
            elif request_type == 'status':
                # Handle status request
                status_data = self.get_status()
                return IPCResponse(success=True, data=status_data)
            
            elif request_type == 'switch_voice':
                # Handle voice switch request
                profile_id = data.get('profile_id', '')
                success = self.switch_voice(profile_id)
                
                if success:
                    return IPCResponse(success=True, data={'message': f'Switched to {profile_id}'})
                else:
                    return IPCResponse(
                        success=False,
                        error=f'Failed to switch to voice profile {profile_id}'
                    )
            
            else:
                return IPCResponse(success=False, error=f'Unknown request type: {request_type}')
        
        except Exception as e:
            return IPCResponse(success=False, error=f'Error handling request: {e}')

    def _start_ipc_server(self):
        """Start IPC server if enabled."""
        if not self.ipc_enabled:
            return
        
        try:
            try:
                from src.pipeline_ipc import IPCServer, get_default_socket_path
            except ImportError:
                from pipeline_ipc import IPCServer, get_default_socket_path
            
            socket_path = get_default_socket_path()
            
            self.ipc_server = IPCServer(
                socket_path=socket_path,
                request_handler=self._handle_ipc_request
            )
            
            if self.ipc_server.start():
                print(f"[OK] IPC server started on {socket_path}")
        except Exception as e:
            print(f"Warning: Failed to start IPC server: {e}")
            print("CLI commands will not work. Use interactive mode instead.")

    def _stop_ipc_server(self):
        """Stop IPC server."""
        if self.ipc_server:
            try:
                self.ipc_server.stop()
            except Exception as e:
                print(f"Warning: Error stopping IPC server: {e}")

    def run_interactive(self):
        """Run the pipeline in interactive mode."""
        if self.mode == PipelineMode.BATCH:
            self._run_batch_mode()
        else:
            self._run_realtime_mode()

    def _run_batch_mode(self):
        """Run batch mode interactive loop."""
        print("\n" + "="*60)
        print("BATCH MODE - Type text and press Enter")
        print("="*60)
        print("Commands:")
        print("  <text>       - Type text to synthesize")
        print("  :quit        - Exit batch mode")
        print("  :status      - Show pipeline status")
        print("  :voices      - List available voices")
        print("  :switch <id> - Switch voice profile")
        print("  :mic <mode>  - Switch mic mode (normal/clone/mixed/off)")
        print("  :discord config - Show Discord setup instructions")
        print("="*60 + "\n")

        try:
            while self.state == PipelineState.RUNNING:
                try:
                    text = input("voiceclone> ")

                    if not text:
                        continue

                    # Handle commands
                    if text.startswith(':'):
                        if self._handle_command(text[1:].strip()):
                            continue
                        elif text.lower() == ':quit':
                            print("Exiting batch mode...")
                            break
                        else:
                            continue

                    # Process text
                    self.process_text(text)

                except EOFError:
                    print("\nEOF received, exiting...")
                    break
                except KeyboardInterrupt:
                    print("\nInterrupted, exiting...")
                    break

        finally:
            self.stop()

    def _run_realtime_mode(self):
        """Run real-time mode interactive loop."""
        print("\n" + "="*60)
        print("REAL-TIME MODE - Continuous text input with queue")
        print("="*60)
        print("Commands:")
        print("  <text>       - Type text to add to queue")
        print("  :clear       - Clear the queue")
        print("  :quit        - Exit real-time mode")
        print("  :status      - Show pipeline status")
        print("  :voices      - List available voices")
        print("  :switch <id> - Switch voice profile")
        print("  :mic <mode>  - Switch mic mode (normal/clone/mixed/off)")
        print("  :discord config - Show Discord setup instructions")
        print("="*60 + "\n")

        try:
            # Start worker thread if not already running
            if not self.worker_thread or not self.worker_thread.is_alive():
                self.text_queue = TextQueue()  # Reset queue
                self.worker_thread = threading.Thread(
                    target=self._realtime_worker,
                    daemon=True
                )
                self.worker_thread.start()

            while self.state == PipelineState.RUNNING:
                try:
                    text = input("voiceclone> ")

                    if not text:
                        continue

                    # Handle commands
                    if text.startswith(':'):
                        if text.lower() == ':quit':
                            print("Exiting real-time mode...")
                            break
                        elif text.lower() == ':clear':
                            self.text_queue.clear()
                            print("Queue cleared")
                            continue
                        elif self._handle_command(text[1:].strip()):
                            continue

                    # Add text to queue
                    self.text_queue.put(text)
                    queue_size = self.text_queue.size()
                    print(f"Added to queue ({queue_size} pending)")

                except EOFError:
                    print("\nEOF received, exiting...")
                    break
                except KeyboardInterrupt:
                    print("\nInterrupted, exiting...")
                    break

        finally:
            self.stop()

    def _handle_command(self, command: str) -> bool:
        """
        Handle interactive commands.

        Args:
            command: Command string (without leading ':')

        Returns:
            True if command was handled, False otherwise
        """
        parts = command.split()
        if not parts:
            return False

        cmd = parts[0].lower()

        if cmd == 'status':
            status = self.get_status()
            print("\nPipeline Status:")
            for key, value in status.items():
                print(f"  {key}: {value}")
            print()
            return True

        elif cmd == 'voices':
            voices = self.list_voices()
            print("\nAvailable Voices:")
            if voices:
                for voice_id in voices:
                    marker = " [ACTIVE]" if voice_id == self.active_profile_id else ""
                    print(f"  - {voice_id}{marker}")
            else:
                print("  No voice profiles available")
            print()
            return True

        elif cmd == 'switch' and len(parts) > 1:
            profile_id = parts[1]
            self.switch_voice(profile_id)
            return True

        # Audio switcher commands
        elif cmd == 'mic' and len(parts) > 1:
            if not AUDIO_SWITCHER_AVAILABLE or not self.audio_switcher:
                print("Error: Audio switcher not available")
                return True

            mode_str = parts[1].lower()
            mode_map = {
                'normal': AudioInputMode.NORMAL,
                'clone': AudioInputMode.CLONE,
                'mixed': AudioInputMode.MIXED,
                'off': AudioInputMode.OFF
            }

            if mode_str in mode_map:
                success = self.audio_switcher.set_mode(mode_map[mode_str])
                if success:
                    print(f"[OK] Switched to {mode_str} microphone mode")
                else:
                    print(f"[FAIL] Failed to switch to {mode_str} mode")
            else:
                print(f"Invalid mode: {mode_str}")
                print("Valid modes: normal, clone, mixed, off")
            return True

        elif cmd == 'discord' and len(parts) > 1 and parts[1].lower() == 'config':
            self._show_discord_setup()
            return True

        return False

    def _show_discord_setup(self):
        """Display Discord setup instructions."""
        print("\n" + "="*60)
        print("Discord Setup Instructions")
        print("="*60)

        print("\n📋 Platform-Specific Setup:")
        print("-" * 60)

        # Display setup based on current platform
        if hasattr(self, 'platform') and self.platform:
            if self.platform.value == 'windows':
                print("\n[Windows]")
                print("1. Install VB-Cable: https://vb-audio.com/Cable/")
                print("2. Open Discord → Settings → Voice & Video")
                print("3. Select 'CABLE Output (VB-Audio Virtual Cable)' as Input")
                print("4. Test: python src/virtual_mic.py test")

            elif self.platform.value == 'wsl':
                print("\n[WSL]")
                print("1. Ensure Windows interop is enabled")
                print("2. Install VB-Cable on Windows host")
                print("3. Open Discord → Settings → Voice & Video")
                print("4. Select 'CABLE Output' as Input")
                print("5. Test: python src/virtual_mic.py test")

            elif self.platform.value == 'linux':
                print("\n[Linux]")
                print("1. Install PulseAudio: sudo apt-get install pulseaudio")
                print("2. Create virtual mic: python src/virtual_mic.py create")
                print("3. Open Discord → Settings → Voice & Video")
                print("4. Select 'VoiceClone Virtual Microphone' as Input")
                print("5. Test: python src/virtual_mic.py test")

        print("\n🎛️  Audio Switching Commands:")
        print("-" * 60)
        print("  :mic normal  - Use normal physical microphone")
        print("  :mic clone   - Use cloned voice (virtual mic)")
        print("  :mic mixed   - Mix both inputs")
        print("  :mic off     - Disable microphone input")

        print("\n📊 Audio Specifications:")
        print("-" * 60)
        print("  Sample Rate: 48 kHz (Discord requirement)")
        print("  Format: 16-bit PCM")
        print("  Channels: Mono (1) or Stereo (2)")
        print("  Latency: < 150ms (target)")

        print("\n📖 Full Documentation:")
        print("-" * 60)
        print("  See docs/DISCORD_SETUP.md for detailed instructions")

        print("\n" + "="*60 + "\n")


def main():
    """Main entry point for testing the pipeline."""
    parser = argparse.ArgumentParser(
        description="VoiceClone Pipeline - Text to Virtual Microphone",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run in batch mode (default)
  python src/main_pipeline.py --mode batch

  # Run in real-time mode
  python src/main_pipeline.py --mode realtime

  # Run with specific TTS backend
  python src/main_pipeline.py --mode batch --tts-mode cloud

  # Create a voice profile first
  python src/main_pipeline.py --create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample."
        """
    )

    parser.add_argument(
        '--mode',
        type=str,
        choices=['batch', 'realtime'],
        default='batch',
        help='Pipeline mode (default: batch)'
    )
    parser.add_argument(
        '--tts-mode',
        type=str,
        choices=['auto', 'local', 'cloud', 'mock'],
        default='auto',
        help='TTS implementation mode (default: auto)'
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
        '--interactive',
        action='store_true',
        help='Run in interactive mode after initialization'
    )

    args = parser.parse_args()

    # Create pipeline
    pipeline = VoiceClonePipeline(
        mode=PipelineMode(args.mode),
        tts_mode=args.tts_mode
    )

    # Initialize pipeline
    if not pipeline.initialize():
        print("Failed to initialize pipeline")
        sys.exit(1)

    # Create voice profile if requested
    if args.create_profile:
        pipeline.create_voice_profile(
            reference_audio=args.create_profile,
            reference_text=args.ref_text
        )

    # Start pipeline
    if not pipeline.start():
        print("Failed to start pipeline")
        sys.exit(1)

    # Run interactive or exit
    if args.interactive:
        pipeline.run_interactive()
    else:
        print("\nPipeline started successfully")
        print("Use CLI commands to interact with the pipeline")
        print("  python voiceclone.py status")
        print("  python voiceclone.py speak \"Hello world\"")


if __name__ == '__main__':
    main()
