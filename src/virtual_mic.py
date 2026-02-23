#!/usr/bin/env python3
"""
virtual_mic.py - Cross-platform virtual microphone manager

This module provides programmatic control over virtual microphone creation,
management, and audio routing on Windows, WSL, and Linux platforms.
"""

import os
import sys
import json
import subprocess
import platform
import time
import tempfile
from enum import Enum
from typing import Optional, Dict, Any, Union, Tuple
from pathlib import Path
import threading
import signal

import numpy as np

# Try to import dependencies
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except (ImportError, OSError, Exception) as e:
    # PortAudio not available (common in WSL) or other import errors
    SOUNDDEVICE_AVAILABLE = False
    sd = None
    import warnings
    warnings.warn(f"sounddevice not available ({e}). Will use alternative audio routing.", stacklevel=2)

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False
    sf = None

# Local imports
try:
    from src.audio_utils import VirtualMicConfig, resample_audio
except ImportError:
    from audio_utils import VirtualMicConfig, resample_audio


class Platform(Enum):
    """Platform enumeration"""
    WINDOWS = "windows"
    LINUX = "linux"
    WSL = "wsl"
    UNKNOWN = "unknown"


class AudioStrategy(Enum):
    """Audio routing strategy enumeration"""
    WINDOWS_VB_CABLE = "windows_vb_cable"
    WSL_WINDOWS_BRIDGE = "wsl_windows_bridge"
    WSL_PULSEAUDIO_TCP = "wsl_pulseaudio_tcp"
    LINUX_PULSEAUDIO = "linux_pulseaudio"
    LINUX_PIPEWIRE = "linux_pipewire"
    LINUX_NONE = "linux_none"
    UNKNOWN = "unknown"


class VirtualMicError(Exception):
    """Base exception for virtual microphone errors"""
    pass


class AudioRoutingError(VirtualMicError):
    """Exception raised when audio routing fails"""
    pass


class DeviceCreationError(VirtualMicError):
    """Exception raised when device creation fails"""
    pass


class PlatformDetection:
    """Platform detection utilities"""
    
    @staticmethod
    def detect_platform() -> Platform:
        """
        Detect current platform.
        
        Returns:
            Platform enum value
        """
        # Check if Windows
        if sys.platform == 'win32':
            return Platform.WINDOWS
        
        # Check if WSL
        if sys.platform == 'linux':
            try:
                with open('/proc/version', 'r') as f:
                    proc_version = f.read().lower()
                    if 'microsoft' in proc_version or 'wsl' in proc_version:
                        return Platform.WSL
            except (FileNotFoundError, IOError):
                pass
            return Platform.LINUX
        
        return Platform.UNKNOWN
    
    @staticmethod
    def get_audio_strategy(platform: Optional[Platform] = None) -> AudioStrategy:
        """
        Get appropriate audio routing strategy for platform.
        
        Args:
            platform: Platform enum (auto-detect if None)
            
        Returns:
            AudioStrategy enum value
        """
        if platform is None:
            platform = PlatformDetection.detect_platform()
        
        if platform == Platform.WINDOWS:
            return AudioStrategy.WINDOWS_VB_CABLE
        
        elif platform == Platform.WSL:
            # Check if Windows VB-Cable is accessible
            if VirtualMicrophone.can_access_windows_vb_cable():
                return AudioStrategy.WSL_WINDOWS_BRIDGE
            else:
                return AudioStrategy.WSL_PULSEAUDIO_TCP
        
        elif platform == Platform.LINUX:
            # Check if PulseAudio or PipeWire is available
            if VirtualMicrophone.pulseaudio_available():
                return AudioStrategy.LINUX_PULSEAUDIO
            elif VirtualMicrophone.pipewire_available():
                return AudioStrategy.LINUX_PIPEWIRE
            else:
                return AudioStrategy.LINUX_NONE
        
        return AudioStrategy.UNKNOWN


class VirtualMicrophone:
    """
    Cross-platform virtual microphone manager.
    
    Provides programmatic interface for:
    - Platform detection
    - Virtual device creation
    - Audio routing
    - Device management and cleanup
    """
    
    def __init__(
        self,
        platform: Optional[Platform] = None,
        config_path: Optional[str] = None
    ):
        """
        Initialize virtual microphone manager.
        
        Args:
            platform: Platform enum (auto-detect if None)
            config_path: Path to config file
        """
        self.platform = platform or PlatformDetection.detect_platform()
        self.strategy = PlatformDetection.get_audio_strategy(self.platform)
        
        # Set up config paths
        if config_path is None:
            # Default to config/audio_config.json
            script_dir = Path(__file__).parent
            project_root = script_dir.parent
            config_dir = project_root / 'config'
            config_dir.mkdir(parents=True, exist_ok=True)
            config_path = config_dir / 'audio_config.json'
        
        self.config_path = Path(config_path)
        self.config: Optional[VirtualMicConfig] = None
        
        # Device state
        self._device_created = False
        self._device_lock = threading.Lock()
        
        # Setup signal handlers for cleanup
        signal.signal(signal.SIGTERM, self._cleanup_handler)
        signal.signal(signal.SIGINT, self._cleanup_handler)
        
        print(f"VirtualMicrophone initialized")
        print(f"  Platform: {self.platform.value}")
        print(f"  Strategy: {self.strategy.value}")
    
    @staticmethod
    def pulseaudio_available() -> bool:
        """Check if PulseAudio is available"""
        try:
            result = subprocess.run(
                ['pactl', '--version'],
                capture_output=True,
                timeout=2
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    @staticmethod
    def pipewire_available() -> bool:
        """Check if PipeWire is running"""
        try:
            result = subprocess.run(
                ['pgrep', '-x', 'pipewire'],
                capture_output=True,
                timeout=2
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    @staticmethod
    def can_access_windows_vb_cable() -> bool:
        """Check if Windows VB-Cable is accessible from WSL"""
        if platform.system() != 'Linux':
            return False
        
        try:
            # Check if we can access Windows Python
            # Try full path first, then just cmd.exe
            cmd_paths = [
                '/mnt/c/Windows/System32/cmd.exe',
                '/mnt/c/Windows/SysWOW64/cmd.exe',
                'cmd.exe'
            ]
            
            for cmd_path in cmd_paths:
                try:
                    result = subprocess.run(
                        [cmd_path, '/c', 'python', '--version'],
                        capture_output=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        # Check if route_audio.py exists
                        windows_script = Path('/mnt/c/Users/fromt/Documents/projects/voiceclone/windows/route_audio.py')
                        if not windows_script.exists():
                            # Try alternate path
                            windows_script = Path('/mnt/c/Users/fromt/voiceclone/windows/route_audio.py')
                        return windows_script.exists()
                except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
                    continue
            
            return False
        
        except (FileNotFoundError, subprocess.TimeoutExpired, OSError, Exception):
            return False
    
    def load_config(self) -> VirtualMicConfig:
        """
        Load configuration from file.
        
        Returns:
            VirtualMicConfig instance
        """
        self.config = VirtualMicConfig(str(self.config_path))
        return self.config
    
    def save_config(self, config: Dict[str, Any]):
        """
        Save configuration to file.
        
        Args:
            config: Configuration dictionary
        """
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"Configuration saved to {self.config_path}")
    
    def is_configured(self) -> bool:
        """Check if virtual microphone is configured"""
        if not self.config_path.exists():
            return False
        
        try:
            config = self.load_config()
            return config.is_configured()
        except Exception:
            return False
    
    def create(self) -> bool:
        """
        Create virtual microphone device.
        
        Returns:
            True if successful, False otherwise
            
        Raises:
            DeviceCreationError: If creation fails
        """
        print("\n" + "="*60)
        print("Creating Virtual Microphone")
        print("="*60)
        
        if self._device_created:
            print("Virtual microphone already created")
            return True
        
        try:
            success = False
            
            if self.strategy == AudioStrategy.WINDOWS_VB_CABLE:
                success = self._create_windows_vb_cable()
            
            elif self.strategy == AudioStrategy.WSL_WINDOWS_BRIDGE:
                # WSL path: Windows VB-Cable is managed on Windows side
                # Just verify accessibility
                success = self._verify_wsl_windows_bridge()
            
            elif self.strategy == AudioStrategy.LINUX_PULSEAUDIO:
                success = self._create_linux_pulseaudio()

            elif self.strategy == AudioStrategy.LINUX_PIPEWIRE:
                success = self._create_linux_pipewire()

            elif self.strategy == AudioStrategy.WSL_PULSEAUDIO_TCP:
                success = self._create_wsl_pulseaudio_tcp()

            elif self.strategy == AudioStrategy.LINUX_NONE:
                success = self._create_linux_none()

            else:
                raise DeviceCreationError(f"Unsupported strategy: {self.strategy}")
            
            if success:
                self._device_created = True
                print("\n[OK] Virtual microphone created successfully")
                return True
            else:
                raise DeviceCreationError("Failed to create virtual microphone")
        
        except Exception as e:
            print(f"\n[FAIL] Device creation failed: {e}")
            raise DeviceCreationError(f"Failed to create device: {e}")
    
    def _create_windows_vb_cable(self) -> bool:
        """Create/verify Windows VB-Cable device"""
        print("\n[Windows/WSL Bridge] Verifying VB-Cable...")
        
        if not SOUNDDEVICE_AVAILABLE:
            print("ERROR: sounddevice not installed")
            print("  Run: pip install sounddevice")
            return False
        
        # Check for VB-Cable devices
        devices = sd.query_devices()
        vb_cable_found = False
        
        for dev in devices:
            if 'CABLE' in dev['name'].upper() and 'VB-AUDIO' in dev['name'].upper():
                vb_cable_found = True
                print(f"  [OK] Found: {dev['name']}")
        
        if not vb_cable_found:
            print("  [FAIL] VB-Cable not found")
            print("\n  Please install VB-Cable:")
            print("    1. Download from https://vb-audio.com/Cable/")
            print("    2. Run installer as Administrator")
            print("    3. Restart your computer")
            return False
        
        # Save configuration
        config = {
            "sink_name": "CABLE Input",
            "sample_rate": 48000,
            "format": "float32",
            "channels": 2,
            "audio_server": "WASAPI",
            "platform": "windows",
            "strategy": self.strategy.value,
            "status": "active"
        }
        self.save_config(config)
        
        print("  [OK] VB-Cable verified and ready")
        return True
    
    def _verify_wsl_windows_bridge(self) -> bool:
        """Verify WSL → Windows bridge is available"""
        print("\n[WSL Windows Bridge] Verifying accessibility...")
        
        if not self.can_access_windows_vb_cable():
            print("  [FAIL] Cannot access Windows VB-Cable")
            print("\n  To set up WSL audio:")
            print("    1. Install VB-Cable on Windows")
            print("    2. Install Python on Windows: pip install sounddevice soundfile numpy")
            print("    3. Ensure route_audio.py is accessible")
            return False
        
        print("  [OK] Windows VB-Cable is accessible")
        
        # Save configuration
        config = {
            "sink_name": "CABLE Input",
            "sample_rate": 48000,
            "format": "float32",
            "channels": 2,
            "audio_server": "WASAPI",
            "platform": "wsl",
            "strategy": self.strategy.value,
            "status": "active"
        }
        self.save_config(config)
        
        return True
    
    def _create_linux_pulseaudio(self) -> bool:
        """Create Linux PulseAudio null sink"""
        print("\n[Linux PulseAudio] Creating null sink...")
        
        if not self.pulseaudio_available():
            print("  [FAIL] PulseAudio not available")
            print("\n  Please install PulseAudio:")
            print("    Ubuntu/Debian: sudo apt-get install pulseaudio pulseaudio-utils")
            print("    Fedora: sudo dnf install pulseaudio pulseaudio-utils")
            return False
        
        SINK_NAME = "voiceclone_mic"
        SAMPLE_RATE = 48000
        FORMAT = "s16le"
        CHANNELS = 2
        
        # Check if sink already exists
        result = subprocess.run(
            ['pactl', 'list', 'sinks', 'short'],
            capture_output=True,
            text=True
        )
        
        if SINK_NAME in result.stdout:
            print(f"  [OK] Sink '{SINK_NAME}' already exists")
        else:
            # Create null sink
            print(f"  Creating null sink '{SINK_NAME}'...")
            cmd = [
                'pactl', 'load-module', 'module-null-sink',
                f'sink_name={SINK_NAME}',
                f'sink_properties=device.description=VoiceClone\\ Virtual\\ Microphone',
                f'rate={SAMPLE_RATE}',
                f'format={FORMAT}',
                f'channels={CHANNELS}'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                print(f"  [FAIL] Failed to create sink: {result.stderr}")
                return False
            
            print("  [OK] Null sink created")
        
        # Load loopback module
        MONITOR_SOURCE = f"{SINK_NAME}.monitor"
        result = subprocess.run(
            ['pactl', 'load-module', 'module-loopback',
             f'source={MONITOR_SOURCE}',
             'sink=auto_null',
             'latency_msec=1'],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            loopback_index = result.stdout.strip()
            print(f"  [OK] Loopback module loaded (index: {loopback_index})")
        else:
            print("  ⚠ Loopback module may already be loaded")
            loopback_index = None
        
        # Save configuration
        config = {
            "sink_name": SINK_NAME,
            "monitor_source": MONITOR_SOURCE,
            "loopback_index": loopback_index,
            "sample_rate": SAMPLE_RATE,
            "format": FORMAT,
            "channels": CHANNELS,
            "audio_server": "pulseaudio",
            "platform": "linux",
            "strategy": self.strategy.value,
            "status": "active"
        }
        self.save_config(config)
        
        return True
    
    def _create_linux_pipewire(self) -> bool:
        """Create Linux PipeWire null sink (via PulseAudio compat)"""
        print("\n[Linux PipeWire] Creating null sink...")
        
        if not self.pipewire_available():
            print("  [FAIL] PipeWire not available")
            print("\n  Please install PipeWire:")
            print("    Ubuntu 22.04+: sudo apt-get install pipewire pipewire-pulse")
            print("    Fedora: sudo dnf install pipewire pipewire-pulseaudio")
            return False
        
        # PipeWire uses PulseAudio compatibility layer
        # Use same approach as PulseAudio
        return self._create_linux_pulseaudio()

    def _create_wsl_pulseaudio_tcp(self) -> bool:
        """
        Create WSL PulseAudio TCP bridge configuration.

        This strategy is for WSL environments where Windows interop is unavailable.
        It sets up PulseAudio with TCP support so Windows can access the virtual mic.

        Note: This is an advanced configuration requiring manual setup.
        """
        print("\\n[WSL PulseAudio TCP] Configuring TCP bridge...")
        print("  NOTE: This is an advanced configuration requiring manual setup.")

        # Check if PulseAudio is available
        if not self.pulseaudio_available():
            print("  [FAIL] PulseAudio not available")
            print("\\n  This configuration requires PulseAudio.")
            print("  Installation requires sudo access.")
            print("\\n  To install PulseAudio on WSL:")
            print("    sudo apt-get update")
            print("    sudo apt-get install pulseaudio pulseaudio-utils")
            print("    echo 'load-module module-native-protocol-tcp' | sudo tee -a /etc/pulse/default.pa")
            print("    pulseaudio --start")
            return False

        # For WSL, we can use the standard PulseAudio null sink
        # The TCP bridge needs to be configured separately
        print("  [OK] PulseAudio is available")
        print("\\n  For full WSL→Windows audio bridging, you need to:")
        print("  1. Configure PulseAudio to listen on TCP")
        print("  2. Set up Windows PulseAudio client")
        print("  3. Create virtual sink (see docs/WSL_AUDIO_SETUP.md)")

        # Create basic null sink (limited functionality without Windows bridge)
        SINK_NAME = "voiceclone_mic"
        SAMPLE_RATE = 48000
        FORMAT = "s16le"
        CHANNELS = 2

        # Check if sink already exists
        try:
            result = subprocess.run(
                ['pactl', 'list', 'sinks', 'short'],
                capture_output=True,
                text=True,
                timeout=5
            )

            if SINK_NAME in result.stdout:
                print(f"  [OK] Sink '{SINK_NAME}' already exists")
            else:
                print("\\n  ⚠  Null sink not created (requires proper PulseAudio setup)")
                print("  See WSL_AUDIO_SETUP.md for detailed instructions")
                return False
        except (FileNotFoundError, subprocess.TimeoutExpired, Exception) as e:
            print(f"  [FAIL] Cannot check for existing sink: {e}")
            return False

        # Save configuration
        config = {
            "sink_name": SINK_NAME,
            "sample_rate": SAMPLE_RATE,
            "format": FORMAT,
            "channels": CHANNELS,
            "audio_server": "pulseaudio",
            "platform": "wsl",
            "strategy": self.strategy.value,
            "status": "limited",
            "note": "TCP bridge not configured - WSL-only mode"
        }
        self.save_config(config)

        print("\\n  ⚠  Limited configuration saved")
        print("  Audio output will only work within WSL")
        print("  For Windows/Discord access, complete TCP bridge setup")

        return True

    def _create_linux_none(self) -> bool:
        """
        Handle Linux environment with no audio server.

        This provides a configuration stub but cannot create a working virtual mic.
        """
        print("\\n[Linux No Audio Server] Creating stub configuration...")

        print("  [FAIL] No audio server available")
        print("\\n  Your Linux environment does not have PulseAudio or PipeWire.")
        print("  Please install an audio server to use virtual microphone features.")
        print("\\n  Recommended installations:")
        print("    Ubuntu/Debian: sudo apt-get install pulseaudio pulseaudio-utils")
        print("    Fedora: sudo dnf install pulseaudio pulseaudio-utils")
        print("    Ubuntu 22.04+: sudo apt-get install pipewire pipewire-pulse")

        # Save stub configuration
        config = {
            "sink_name": "voiceclone_mic",
            "sample_rate": 48000,
            "format": "s16le",
            "channels": 2,
            "audio_server": "none",
            "platform": "linux",
            "strategy": self.strategy.value,
            "status": "not_configured",
            "error": "No audio server available"
        }
        self.save_config(config)

        return False

    
    def teardown(self) -> bool:
        """
        Remove virtual microphone device.
        
        Returns:
            True if successful, False otherwise
        """
        print("\n" + "="*60)
        print("Removing Virtual Microphone")
        print("="*60)
        
        try:
            success = False
            
            if self.strategy in [AudioStrategy.LINUX_PULSEAUDIO, AudioStrategy.LINUX_PIPEWIRE,
                                  AudioStrategy.WSL_PULSEAUDIO_TCP]:
                success = self._teardown_linux_pulseaudio()

            elif self.strategy == AudioStrategy.WINDOWS_VB_CABLE:
                # Windows: VB-Cable is persistent, just clear config
                print("\\n[Windows] VB-Cable device is persistent (driver-based)")
                success = True

            elif self.strategy == AudioStrategy.WSL_WINDOWS_BRIDGE:
                # WSL: Just clear config
                print("\\n[WSL] Windows VB-Cable is persistent")
                success = True

            elif self.strategy == AudioStrategy.LINUX_NONE:
                # Linux with no audio server: just clear config
                print("\\n[Linux] No audio server to clean up")
                success = True
            
            if success:
                self._device_created = False
                
                # Remove config file
                if self.config_path.exists():
                    self.config_path.unlink()
                    print(f"\n[OK] Configuration removed")
                
                print("\n[OK] Virtual microphone removed successfully")
                return True
            else:
                print("\n[FAIL] Failed to remove virtual microphone")
                return False
        
        except Exception as e:
            print(f"\n[FAIL] Teardown failed: {e}")
            return False
    
    def _teardown_linux_pulseaudio(self) -> bool:
        """Remove Linux PulseAudio null sink"""
        print("\n[Linux PulseAudio] Removing null sink...")
        
        if not self.pulseaudio_available():
            print("  [FAIL] PulseAudio not available")
            return False
        
        # Load config to get sink name
        config = self.load_config()
        SINK_NAME = config.sink_name
        
        # Get sink index
        result = subprocess.run(
            ['pactl', 'list', 'sinks', 'short'],
            capture_output=True,
            text=True
        )
        
        sink_line = None
        for line in result.stdout.split('\n'):
            if SINK_NAME in line:
                sink_line = line
                break
        
        if not sink_line:
            print(f"  [OK] Sink '{SINK_NAME}' not found (already removed)")
            return True
        
        sink_index = sink_line.split()[0]
        print(f"  Unloading sink module (index: {sink_index})...")
        
        # Unload sink module
        result = subprocess.run(
            ['pactl', 'unload-module', sink_index],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("  [OK] Sink module unloaded")
        else:
            print("  ⚠ Sink module may already be unloaded")
        
        return True
    
    def send_audio(
        self,
        audio: Union[np.ndarray, str],
        sample_rate: int = 22050,
        verbose: bool = False
    ) -> bool:
        """
        Send audio to virtual microphone.
        
        Args:
            audio: Audio data (numpy array) or file path
            sample_rate: Sample rate of audio data
            verbose: Print detailed information
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            AudioRoutingError: If routing fails
        """
        if not self._device_created and not self.is_configured():
            raise AudioRoutingError(
                "Virtual microphone not created. Call create() first."
            )
        
        try:
            success = False
            
            if self.strategy == AudioStrategy.WINDOWS_VB_CABLE:
                success = self._send_audio_windows(audio, sample_rate, verbose)

            elif self.strategy == AudioStrategy.WSL_WINDOWS_BRIDGE:
                success = self._send_audio_wsl_bridge(audio, sample_rate, verbose)

            elif self.strategy in [AudioStrategy.LINUX_PULSEAUDIO, AudioStrategy.LINUX_PIPEWIRE,
                                  AudioStrategy.WSL_PULSEAUDIO_TCP]:
                success = self._send_audio_linux(audio, sample_rate, verbose)

            elif self.strategy == AudioStrategy.LINUX_NONE:
                raise AudioRoutingError(
                    "No audio server available. Cannot send audio."
                )

            return success
        
        except Exception as e:
            raise AudioRoutingError(f"Failed to send audio: {e}")
    
    def _send_audio_windows(
        self,
        audio: Union[np.ndarray, str],
        sample_rate: int,
        verbose: bool
    ) -> bool:
        """Send audio using Windows sounddevice"""
        if not SOUNDDEVICE_AVAILABLE:
            raise AudioRoutingError("sounddevice not available")
        
        config = self.load_config()
        device_name = config.sink_name
        
        # Find device
        devices = sd.query_devices()
        device_index = None
        target_sample_rate = config.sample_rate
        
        for i, dev in enumerate(devices):
            if device_name in dev['name'] and dev['max_output_channels'] > 0:
                device_index = i
                if verbose:
                    print(f"Found device: {dev['name']} (index: {i})")
                break
        
        if device_index is None:
            raise AudioRoutingError(f"Device not found: {device_name}")
        
        # Process audio
        if isinstance(audio, str):
            # Load file
            if not SOUNDFILE_AVAILABLE:
                raise AudioRoutingError("soundfile not available")
            audio_data, sr = sf.read(audio)
            sample_rate = sr
            if verbose:
                print(f"Loaded file: {audio}")
        else:
            audio_data = audio
        
        # Resample if needed
        if sample_rate != target_sample_rate:
            if verbose:
                print(f"Resampling from {sample_rate}Hz to {target_sample_rate}Hz")
            audio_data = resample_audio(audio_data, sample_rate, target_sample_rate)
        
        # Ensure stereo
        if audio_data.ndim == 1:
            audio_data = np.column_stack((audio_data, audio_data))
        
        # Play
        sd.play(audio_data, samplerate=target_sample_rate, device=device_index)
        sd.wait()
        
        if verbose:
            print("[OK] Audio sent to VB-Cable")
        
        return True
    
    def _send_audio_wsl_bridge(
        self,
        audio: Union[np.ndarray, str],
        sample_rate: int,
        verbose: bool
    ) -> bool:
        """Send audio from WSL via Windows Python bridge"""
        if verbose:
            print("[WSL Bridge] Sending audio via Windows Python...")
        
        # Save to temp file
        if isinstance(audio, str):
            temp_file = audio
        else:
            # Save numpy array to WAV file
            if not SOUNDFILE_AVAILABLE:
                raise AudioRoutingError("soundfile not available")
            
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                temp_file = f.name
                sf.write(temp_file, audio, sample_rate)
            
            if verbose:
                print(f"Saved audio to temp file: {temp_file}")
        
        try:
            # Call Windows Python script
            result = subprocess.run([
                'cmd.exe', '/c',
                'python', 'windows/route_audio.py', temp_file
            ], capture_output=True, text=True, cwd='/mnt/c/Users/fromt/voiceclone')
            
            if result.returncode == 0:
                if verbose:
                    print("[OK] Audio routed via Windows Python bridge")
                return True
            else:
                print(f"[FAIL] Windows Python failed: {result.stderr}")
                return False
        
        finally:
            # Clean up temp file
            if isinstance(audio, np.ndarray) and os.path.exists(temp_file):
                os.unlink(temp_file)
    
    def _send_audio_linux(
        self,
        audio: Union[np.ndarray, str],
        sample_rate: int,
        verbose: bool
    ) -> bool:
        """Send audio using Linux PulseAudio/PipeWire"""
        if not self.pulseaudio_available():
            raise AudioRoutingError("PulseAudio not available")
        
        config = self.load_config()
        sink_name = config.sink_name
        target_sample_rate = config.sample_rate
        
        # If file path, use pacat directly
        if isinstance(audio, str):
            cmd = [
                'pacat', '-p',
                f'--device={sink_name}',
                '--file-format=s16le',
                f'--rate={target_sample_rate}',
                '--channels=2',
                audio
            ]
            
            if verbose:
                print(f"Routing file: {audio}")
                print(f"Command: {' '.join(cmd)}")
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                if verbose:
                    print("[OK] File routed successfully")
                return True
            else:
                print(f"[FAIL] pacat failed: {result.stderr}")
                return False
        
        # If numpy array, convert to WAV and route
        else:
            if not SOUNDFILE_AVAILABLE:
                raise AudioRoutingError("soundfile not available")
            
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                temp_file = f.name
                sf.write(temp_file, audio, sample_rate)
            
            if verbose:
                print(f"Saved audio to temp file: {temp_file}")
            
            try:
                return self._send_audio_linux(temp_file, target_sample_rate, verbose)
            finally:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
    
    def status(self) -> Dict[str, Any]:
        """
        Get status of virtual microphone.
        
        Returns:
            Dictionary with status information
        """
        status = {
            "platform": self.platform.value,
            "strategy": self.strategy.value,
            "device_created": self._device_created,
            "configured": self.is_configured(),
            "audio_servers": {
                "pulseaudio": self.pulseaudio_available(),
                "pipewire": self.pipewire_available(),
                "sounddevice": SOUNDDEVICE_AVAILABLE,
                "soundfile": SOUNDFILE_AVAILABLE
            }
        }
        
        if self.is_configured():
            config = self.load_config()
            status["config"] = {
                "sink_name": config.sink_name,
                "sample_rate": config.sample_rate,
                "status": config.status
            }
        
        return status
    
    def _cleanup_handler(self, signum, frame):
        """Handle cleanup on signal"""
        print(f"\nReceived signal {signum}, cleaning up...")
        if self._device_created:
            self.teardown()
        sys.exit(0)
    
    def __enter__(self):
        """Context manager entry"""
        self.create()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.teardown()
        return False


def main():
    """Command-line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Cross-platform virtual microphone manager"
    )
    parser.add_argument(
        'action',
        choices=['create', 'teardown', 'status', 'test'],
        help="Action to perform"
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help="Enable verbose output"
    )
    parser.add_argument(
        '--test-file',
        help="Audio file to test with (for 'test' action)"
    )
    
    args = parser.parse_args()
    
    # Create virtual mic manager
    vm = VirtualMicrophone()
    
    if args.action == 'create':
        success = vm.create()
        sys.exit(0 if success else 1)
    
    elif args.action == 'teardown':
        success = vm.teardown()
        sys.exit(0 if success else 1)
    
    elif args.action == 'status':
        status = vm.status()
        print("\nVirtual Microphone Status:")
        print("="*60)
        for key, value in status.items():
            print(f"{key}: {value}")
    
    elif args.action == 'test':
        # Create device if needed
        if not vm._device_created:
            vm.create()
        
        # Test with audio
        if args.test_file:
            success = vm.send_audio(args.test_file, verbose=args.verbose)
        else:
            # Generate test tone
            import numpy as np
            sample_rate = vm.load_config().sample_rate
            duration = 2.0
            t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
            audio = np.sin(2 * np.pi * 440 * t) * 0.3
            
            success = vm.send_audio(audio, sample_rate, verbose=args.verbose)
        
        sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
