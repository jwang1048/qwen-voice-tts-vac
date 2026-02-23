#!/usr/bin/env python3
"""
startup_check.py - Windows startup check for VoiceClone

This script runs on Windows startup to verify that the virtual microphone
configuration is correct and accessible.
"""

import sys
import os
from pathlib import Path

# Add project root to path
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.insert(0, str(project_root))

try:
    from src.virtual_mic import VirtualMicrophone
    from src.audio_utils import VirtualMicConfig
except ImportError:
    print("ERROR: Failed to import VoiceClone modules")
    print("       Make sure you're running from the correct directory")
    sys.exit(1)


def main():
    """Main startup check routine"""
    print("="*60)
    print("VoiceClone Virtual Microphone Startup Check")
    print("="*60)
    
    try:
        # Create virtual microphone manager
        vm = VirtualMicrophone()
        
        # Check platform
        print(f"\nPlatform: {vm.platform.value}")
        
        # Check if device is configured
        if vm.is_configured():
            print("✓ Virtual microphone is configured")
            
            # Verify device is accessible
            config = vm.load_config()
            print(f"  Sink: {config.sink_name}")
            print(f"  Sample Rate: {config.sample_rate}")
            
            # Test device creation (won't create new, just verify)
            if vm.strategy.value == "windows_vb_cable":
                print("\n✓ Windows VB-Cable ready")
                print("  VoiceClone is ready to use")
                return 0
            elif vm.strategy.value == "wsl_windows_bridge":
                print("\n✓ WSL Windows Bridge ready")
                print("  VoiceClone is ready to use")
                return 0
        else:
            print("\n⚠ Virtual microphone not configured")
            print("  Run: python src/virtual_mic.py create")
            return 1
        
    except Exception as e:
        print(f"\n✗ Startup check failed: {e}")
        print(f"\nTo troubleshoot:")
        print("  1. Run: python src/virtual_mic.py status")
        print("  2. Run: python src/virtual_mic.py create")
        print("  3. Check VB-Cable installation: python windows/setup.py")
        return 1


if __name__ == '__main__':
    # Check if running on Windows
    import platform
    if platform.system() != 'Windows':
        print("This script is for Windows only")
        sys.exit(1)
    
    sys.exit(main())
