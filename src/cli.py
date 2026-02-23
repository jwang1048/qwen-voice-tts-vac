#!/usr/bin/env python3
"""
cli.py - Command-line interface for VoiceClone

Provides CLI commands to control the voice clone pipeline:
- start: Start the pipeline in batch or real-time mode
- stop: Stop the running pipeline
- status: Show current pipeline status
- speak: Process text through the pipeline
- create-profile: Create a new voice profile
- switch-voice: Switch active voice profile
- list-voices: List available voice profiles
"""

import os
import sys
import json
import argparse
import signal
from typing import Optional
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.main_pipeline import VoiceClonePipeline, PipelineMode


class VoiceCloneCLI:
    """Command-line interface for VoiceClone."""

    def __init__(self, config_dir: Optional[str] = None):
        """
        Initialize CLI.

        Args:
            config_dir: Directory for configuration files
        """
        # Determine config directory
        if config_dir is None:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            self.config_dir = os.path.dirname(script_dir)
        else:
            self.config_dir = config_dir

        # Pipeline instance
        self.pipeline: Optional[VoiceClonePipeline] = None

        # PID file for tracking running instance
        self.pid_file = os.path.join(self.config_dir, '.voiceclone.pid')

        # State file for CLI communication
        self.state_file = os.path.join(self.config_dir, '.voiceclone.state')

    def _read_state(self) -> dict:
        """Read pipeline state from file."""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def _write_state(self, state: dict):
        """Write pipeline state to file."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not write state: {e}")

    def _read_pid(self) -> Optional[int]:
        """Read PID from file."""
        try:
            if os.path.exists(self.pid_file):
                with open(self.pid_file, 'r') as f:
                    return int(f.read().strip())
        except Exception:
            pass
        return None

    def _write_pid(self, pid: int):
        """Write PID to file."""
        try:
            with open(self.pid_file, 'w') as f:
                f.write(str(pid))
        except Exception as e:
            print(f"Warning: Could not write PID: {e}")

    def _clear_pid(self):
        """Clear PID file."""
        try:
            if os.path.exists(self.pid_file):
                os.remove(self.pid_file)
        except Exception:
            pass

    def _cleanup_on_exit(self):
        """Clean up on exit (stop pipeline, remove PID, etc.)."""
        print("Cleaning up...")
        
        # Stop pipeline if running
        from src.main_pipeline import PipelineState
        if self.pipeline and self.pipeline.state == PipelineState.RUNNING:
            try:
                self.pipeline.stop()
            except Exception as e:
                print(f"Error stopping pipeline: {e}")
        
        # Clear PID file
        self._clear_pid()
        
        # Clear state file
        try:
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
        except Exception as e:
            print(f"Error removing state file: {e}")
        
        print("Cleanup complete")

    def _is_running(self) -> bool:
        """Check if pipeline is running."""
        pid = self._read_pid()
        if pid is None:
            return False

        try:
            # Check if process exists
            os.kill(pid, 0)
            return True
        except OSError:
            # Process doesn't exist
            self._clear_pid()
            return False

    def _load_pipeline_config(self) -> dict:
        """Load pipeline configuration."""
        config_file = os.path.join(self.config_dir, 'config', 'pipeline_config.json')
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def cmd_start(self, args):
        """Start the pipeline."""
        if self._is_running():
            print("Pipeline is already running")
            print(f"PID: {self._read_pid()}")
            print("Use 'stop' command to stop it first")
            return 1

        print("Starting VoiceClone pipeline...")

        # Create pipeline
        self.pipeline = VoiceClonePipeline(
            mode=PipelineMode(args.mode),
            tts_mode=args.tts_mode,
            config_path=os.path.join(self.config_dir, 'config', 'pipeline_config.json')
        )

        # Initialize pipeline
        if not self.pipeline.initialize():
            print("Failed to initialize pipeline")
            return 1

        # Start pipeline
        if not self.pipeline.start():
            print("Failed to start pipeline")
            return 1

        # Write PID
        self._write_pid(os.getpid())

        # Write initial state
        self._write_state({
            'pid': os.getpid(),
            'mode': args.mode,
            'tts_mode': args.tts_mode,
            'started_at': None  # Will be updated in interactive mode
        })

        # If not interactive, just report success and exit
        if not args.interactive:
            status = self.pipeline.get_status()
            print(f"\nPipeline started successfully")
            print(f"  Mode: {status['mode']}")
            print(f"  State: {status['state']}")
            print(f"  TTS Mode: {status['tts_mode']}")
            print(f"  Active profile: {status['active_profile'] or 'None'}")
            print(f"\nAvailable voices: {len(status['available_profiles'])}")
            if status['available_profiles']:
                for voice in status['available_profiles']:
                    marker = " [ACTIVE]" if voice == status['active_profile'] else ""
                    print(f"  - {voice}{marker}")

            print(f"\nUse 'voiceclone.py speak <text>' to process text")
            print(f"Use 'voiceclone.py status' to check status")
            print(f"Use 'voiceclone.py stop' to stop the pipeline")

            # Keep running in background (daemon mode) with signal handling
            print(f"\nPipeline running in background (PID: {os.getpid()})")
            print("Press Ctrl+C to stop the pipeline")
            
            # Set up signal handlers
            import signal
            def signal_handler(signum, frame):
                print(f"\nReceived signal {signum}, stopping pipeline...")
                self._cleanup_on_exit()
                sys.exit(0)
            
            signal.signal(signal.SIGINT, signal_handler)
            signal.signal(signal.SIGTERM, signal_handler)
            
            # Keep process alive
            try:
                import time
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\nReceived interrupt, stopping...")
                self._cleanup_on_exit()
                return 0

        # Run interactive mode
        print("\nStarting interactive mode...")
        self.pipeline.run_interactive()

        # Clean up on exit
        self._clear_pid()
        self._write_state({})

        return 0

    def cmd_stop(self, args):
        """Stop the pipeline."""
        pid = self._read_pid()

        if pid is None:
            print("Pipeline is not running")
            return 0

        if not self._is_running():
            print("Pipeline is not running (stale PID file)")
            self._clear_pid()
            return 0

        print(f"Stopping pipeline (PID: {pid})...")

        try:
            # Send SIGTERM
            os.kill(pid, signal.SIGTERM)

            # Wait for process to terminate
            import time
            for _ in range(10):
                time.sleep(0.5)
                if not self._is_running():
                    break

            # If still running, force kill
            if self._is_running():
                print("Process did not stop gracefully, forcing...")
                os.kill(pid, signal.SIGKILL)
                time.sleep(1)

            print("Pipeline stopped successfully")
            self._clear_pid()
            self._write_state({})
            return 0

        except Exception as e:
            print(f"Error stopping pipeline: {e}")
            return 1

    def cmd_status(self, args):
        """Show pipeline status."""
        state = self._read_state()
        pid = self._read_pid()

        print("VoiceClone Pipeline Status")
        print("="*50)

        if pid and self._is_running():
            print(f"Status: RUNNING")
            print(f"PID: {pid}")
        else:
            print(f"Status: NOT RUNNING")

        if state:
            print(f"Mode: {state.get('mode', 'Unknown')}")
            print(f"TTS Mode: {state.get('tts_mode', 'Unknown')}")

        # Load pipeline config for voice profiles
        config = self._load_pipeline_config()
        profiles = config.get('voice_profiles', [])
        active_profile = config.get('active_profile_id')

        print(f"\nVoice Profiles: {len(profiles)}")
        if profiles:
            for profile in profiles:
                profile_id = profile.get('profile_id', 'Unknown')
                marker = " [ACTIVE]" if profile_id == active_profile else ""
                print(f"  - {profile_id}{marker}")
        else:
            print("  (No profiles available)")

        print("="*50)
        return 0

    def cmd_speak(self, args):
        """Process text through the pipeline via IPC."""
        try:
            from src.pipeline_ipc import IPCClient, get_default_socket_path
        except ImportError:
            from pipeline_ipc import IPCClient, get_default_socket_path
        
        # Use default socket path
        socket_path = get_default_socket_path()
        
        # Create IPC client
        try:
            client = IPCClient(socket_path)
        except Exception as e:
            print(f"Error: Failed to create IPC client: {e}")
            print("Make sure the pipeline is running in daemon mode")
            return 1
        
        # Send speak request
        text = ' '.join(args.text)
        language = getattr(args, 'language', 'English')
        
        try:
            response = client.speak(text, language)
            
            if response.success:
                print(f"✓ Text sent to pipeline: {text[:100]}{'...' if len(text) > 100 else ''}")
                if 'data' in response and response['data']:
                    print(f"  Details: {response.data}")
                return 0
            else:
                print(f"Error: {response.error}")
                return 1
                
        except Exception as e:
            print(f"Error: Failed to send request to pipeline: {e}")
            print("Make sure the pipeline is running in daemon mode")
            print("Use: voiceclone.py start --mode batch")
            return 1

    def cmd_create_profile(self, args):
        """Create a new voice profile."""
        # Load existing config
        config = self._load_pipeline_config()

        # Create pipeline instance
        pipeline = VoiceClonePipeline(
            mode=PipelineMode.BATCH,
            tts_mode=args.tts_mode,
            config_path=os.path.join(self.config_dir, 'config', 'pipeline_config.json')
        )

        if not pipeline.initialize():
            print("Failed to initialize pipeline")
            return 1

        # Create voice profile
        profile_id = args.profile_id or None
        pipeline.create_voice_profile(
            reference_audio=args.audio_file,
            profile_id=profile_id,
            reference_text=args.ref_text
        )

        print(f"Voice profile created successfully")
        print(f"Use 'voiceclone.py list-voices' to see all profiles")
        return 0

    def cmd_switch_voice(self, args):
        """Switch active voice profile."""
        config = self._load_pipeline_config()

        # Find profile
        profile = None
        for p in config.get('voice_profiles', []):
            if p.get('profile_id') == args.profile_id:
                profile = p
                break

        if not profile:
            print(f"Error: Voice profile not found: {args.profile_id}")
            print(f"Use 'voiceclone.py list-voices' to see available profiles")
            return 1

        # Update config
        config['active_profile_id'] = args.profile_id

        # Save config
        config_file = os.path.join(self.config_dir, 'config', 'pipeline_config.json')
        try:
            os.makedirs(os.path.dirname(config_file), exist_ok=True)
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)

            print(f"Active voice profile switched to: {args.profile_id}")

            # Restart pipeline if running
            if self._is_running():
                print("\nNote: Pipeline is running. Restart to apply changes:")
                print("  voiceclone.py stop")
                print("  voiceclone.py start")

            return 0
        except Exception as e:
            print(f"Error saving config: {e}")
            return 1

    def cmd_list_voices(self, args):
        """List available voice profiles."""
        config = self._load_pipeline_config()
        profiles = config.get('voice_profiles', [])
        active_profile = config.get('active_profile_id')

        print("Available Voice Profiles")
        print("="*50)

        if profiles:
            for profile in profiles:
                profile_id = profile.get('profile_id', 'Unknown')
                audio_file = profile.get('reference_audio', 'Unknown')
                created_at = profile.get('created_at', 0)

                marker = " [ACTIVE]" if profile_id == active_profile else ""

                print(f"\n  {profile_id}{marker}")
                print(f"    Audio: {audio_file}")
                if created_at:
                    from datetime import datetime
                    created_date = datetime.fromtimestamp(created_at)
                    print(f"    Created: {created_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("\n  (No voice profiles available)")
            print("  Create one with: voiceclone.py create-profile")

        print("\n" + "="*50)
        return 0


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="VoiceClone CLI - Virtual Microphone for TTS Output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start pipeline in batch mode
  voiceclone.py start --mode batch

  # Start pipeline in real-time mode
  voiceclone.py start --mode realtime --interactive

  # Check status
  voiceclone.py status

  # Process text
  voiceclone.py speak "Hello, this is a test"

  # Create voice profile
  voiceclone.py create-profile voice_sample.wav \\
    --ref-text "Hello, this is my voice sample."

  # Switch voice
  voiceclone.py switch-voice voice_1234567890

  # List voices
  voiceclone.py list-voices

  # Stop pipeline
  voiceclone.py stop
        """
    )

    # Global arguments
    parser.add_argument(
        '--config-dir',
        type=str,
        help='Configuration directory (default: project root)'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # start command
    start_parser = subparsers.add_parser('start', help='Start the pipeline')
    start_parser.add_argument(
        '--mode',
        type=str,
        choices=['batch', 'realtime'],
        default='batch',
        help='Pipeline mode (default: batch)'
    )
    start_parser.add_argument(
        '--tts-mode',
        type=str,
        choices=['auto', 'local', 'cloud', 'mock'],
        default='auto',
        help='TTS implementation mode (default: auto)'
    )
    start_parser.add_argument(
        '-i', '--interactive',
        action='store_true',
        help='Run in interactive mode'
    )
    start_parser.set_defaults(func='cmd_start')

    # stop command
    subparsers.add_parser('stop', help='Stop the pipeline').set_defaults(func='cmd_stop')

    # status command
    subparsers.add_parser('status', help='Show pipeline status').set_defaults(func='cmd_status')

    # speak command
    speak_parser = subparsers.add_parser('speak', help='Process text through pipeline')
    speak_parser.add_argument(
        'text',
        nargs='+',
        help='Text to synthesize'
    )
    speak_parser.add_argument(
        '--language',
        type=str,
        default='English',
        help='Language for synthesis (default: English)'
    )
    speak_parser.set_defaults(func='cmd_speak')

    # create-profile command
    profile_parser = subparsers.add_parser('create-profile', help='Create voice profile')
    profile_parser.add_argument(
        'audio_file',
        help='Path to reference audio file'
    )
    profile_parser.add_argument(
        '--ref-text',
        type=str,
        required=True,
        help='Reference audio transcript (required)'
    )
    profile_parser.add_argument(
        '--profile-id',
        type=str,
        help='Profile ID (auto-generated if not provided)'
    )
    profile_parser.add_argument(
        '--tts-mode',
        type=str,
        choices=['auto', 'local', 'cloud', 'mock'],
        default='auto',
        help='TTS implementation mode (default: auto)'
    )
    profile_parser.set_defaults(func='cmd_create_profile')

    # switch-voice command
    switch_parser = subparsers.add_parser('switch-voice', help='Switch active voice profile')
    switch_parser.add_argument(
        'profile_id',
        help='Profile ID to switch to'
    )
    switch_parser.set_defaults(func='cmd_switch_voice')

    # list-voices command
    subparsers.add_parser('list-voices', help='List available voice profiles').set_defaults(func='cmd_list_voices')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Create CLI instance
    cli = VoiceCloneCLI(config_dir=args.config_dir)

    # Execute command
    func_name = args.func
    func = getattr(cli, func_name, None)

    if func is None:
        print(f"Unknown command: {args.command}")
        return 1

    return func(args)


if __name__ == '__main__':
    sys.exit(main())
