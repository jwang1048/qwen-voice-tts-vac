#!/usr/bin/env python3
"""
persist.py - Device persistence manager for virtual microphone

This module provides automatic device creation on startup and ensures
the virtual microphone is available after system reboots.
"""

import os
import sys
import platform
import subprocess
import json
from pathlib import Path
from typing import Optional, Dict, Any


class PersistenceManager:
    """Manages virtual microphone persistence across reboots"""
    
    def __init__(self, project_root: Optional[str] = None):
        """
        Initialize persistence manager.
        
        Args:
            project_root: Path to voiceclone project root
        """
        if project_root is None:
            # Auto-detect project root
            script_dir = Path(__file__).parent
            project_root = script_dir.parent
        
        self.project_root = Path(project_root)
        self.config_dir = self.project_root / 'config'
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.system = platform.system()
        self.is_wsl = self._is_wsl()
        
        print(f"PersistenceManager initialized")
        print(f"  System: {self.system}")
        print(f"  WSL: {self.is_wsl}")
    
    @staticmethod
    def _is_wsl() -> bool:
        """Check if running under WSL"""
        if platform.system() != 'Linux':
            return False
        
        try:
            with open('/proc/version', 'r') as f:
                proc_version = f.read().lower()
                return 'microsoft' in proc_version or 'wsl' in proc_version
        except (FileNotFoundError, IOError):
            return False
    
    def setup_persistence(self) -> bool:
        """
        Set up automatic device creation on startup.
        
        Returns:
            True if successful, False otherwise
        """
        print("\n" + "="*60)
        print("Setting Up Device Persistence")
        print("="*60)
        
        if self.system == 'Windows':
            return self._setup_windows_persistence()
        
        elif self.system == 'Linux':
            if self.is_wsl:
                return self._setup_wsl_persistence()
            else:
                return self._setup_linux_persistence()
        
        else:
            print(f"✗ Unsupported system: {self.system}")
            return False
    
    def _setup_windows_persistence(self) -> bool:
        """Set up Windows startup task"""
        print("\n[Windows] Setting up startup task...")
        
        # Windows: VB-Cable is driver-based, always available
        # Just need to add a startup script that verifies the config
        
        print("✓ VB-Cable is driver-based, no persistence needed")
        
        # Optional: Create Windows startup script
        startup_script = self.project_root / 'windows' / 'startup_check.py'
        if startup_script.exists():
            print(f"✓ Startup script available: {startup_script}")
        
        print("\nTo add to Windows startup:")
        print("  1. Press Win+R, type 'shell:startup'")
        print("  2. Create a shortcut to:")
        print(f"     python {self.project_root}\\windows\\startup_check.py")
        
        return True
    
    def _setup_wsl_persistence(self) -> bool:
        """Set up WSL persistence"""
        print("\n[WSL] Setting up persistence...")
        
        # WSL: Use Windows-side persistence
        # Add Windows task scheduler or startup script
        
        print("✓ WSL persistence handled by Windows side")
        
        # Create WSL wrapper script for Windows
        wsl_wrapper = self.project_root / 'windows' / 'wsl_startup.bat'
        
        # Check if already exists
        if wsl_wrapper.exists():
            print(f"✓ WSL startup wrapper already exists")
        else:
            print(f"ℹ Create Windows startup task to verify WSL config")
        
        return True
    
    def _setup_linux_persistence(self) -> bool:
        """Set up Linux systemd user service"""
        print("\n[Linux] Setting up systemd user service...")
        
        # Check if systemd is available
        try:
            result = subprocess.run(
                ['systemctl', '--user', '--version'],
                capture_output=True,
                timeout=2
            )
            if result.returncode != 0:
                print("✗ systemd user services not available")
                return False
        except (FileNotFoundError, subprocess.TimeoutExpired):
            print("✗ systemd not found")
            return False
        
        # Create systemd service directory
        systemd_dir = Path.home() / '.config' / 'systemd' / 'user'
        systemd_dir.mkdir(parents=True, exist_ok=True)
        
        # Service file path
        service_file = systemd_dir / 'voiceclone-mic.service'
        
        # Create service file content
        service_content = f"""[Unit]
Description=VoiceClone Virtual Microphone
After=pulseaudio.service pipewire.service sound.target
Wants=pulseaudio.service

[Service]
Type=oneshot
ExecStart={sys.executable} {self.project_root / 'src' / 'virtual_mic.py'} create
ExecStop={sys.executable} {self.project_root / 'src' / 'virtual_mic.py'} teardown
RemainAfterExit=yes
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
"""
        
        # Write service file
        with open(service_file, 'w') as f:
            f.write(service_content)
        
        print(f"✓ Service file created: {service_file}")
        
        # Reload systemd
        try:
            subprocess.run(
                ['systemctl', '--user', 'daemon-reload'],
                check=True,
                capture_output=True
            )
            print("✓ systemd daemon reloaded")
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to reload systemd: {e}")
            return False
        
        # Enable service
        try:
            subprocess.run(
                ['systemctl', '--user', 'enable', 'voiceclone-mic.service'],
                check=True,
                capture_output=True
            )
            print("✓ Service enabled")
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to enable service: {e}")
            return False
        
        print("\n✓ Device persistence set up successfully")
        print("  The virtual microphone will be created automatically on login")
        
        return True
    
    def remove_persistence(self) -> bool:
        """
        Remove automatic device creation from startup.
        
        Returns:
            True if successful, False otherwise
        """
        print("\n" + "="*60)
        print("Removing Device Persistence")
        print("="*60)
        
        if self.system == 'Windows':
            return self._remove_windows_persistence()
        
        elif self.system == 'Linux':
            if self.is_wsl:
                return self._remove_wsl_persistence()
            else:
                return self._remove_linux_persistence()
        
        else:
            print(f"✗ Unsupported system: {self.system}")
            return False
    
    def _remove_windows_persistence(self) -> bool:
        """Remove Windows startup task"""
        print("\n[Windows] Removing startup task...")
        
        print("ℹ To remove Windows startup shortcut:")
        print("  1. Press Win+R, type 'shell:startup'")
        print("  2. Delete the VoiceClone shortcut")
        
        return True
    
    def _remove_wsl_persistence(self) -> bool:
        """Remove WSL persistence"""
        print("\n[WSL] Removing persistence...")
        
        print("ℹ To remove WSL persistence:")
        print("  1. Open Windows Task Scheduler")
        print("  2. Find and remove VoiceClone task")
        
        return True
    
    def _remove_linux_persistence(self) -> bool:
        """Remove Linux systemd user service"""
        print("\n[Linux] Removing systemd user service...")
        
        service_file = Path.home() / '.config' / 'systemd' / 'user' / 'voiceclone-mic.service'
        
        # Stop and disable service
        try:
            subprocess.run(
                ['systemctl', '--user', 'stop', 'voiceclone-mic.service'],
                capture_output=True
            )
            print("✓ Service stopped")
        except (FileNotFoundError, subprocess.CalledProcessError):
            print("⚠ Service was not running")
        
        try:
            subprocess.run(
                ['systemctl', '--user', 'disable', 'voiceclone-mic.service'],
                capture_output=True
            )
            print("✓ Service disabled")
        except (FileNotFoundError, subprocess.CalledProcessError):
            print("⚠ Service was not enabled")
        
        # Remove service file
        if service_file.exists():
            service_file.unlink()
            print(f"✓ Service file removed")
        else:
            print("⚠ Service file not found")
        
        # Reload systemd
        try:
            subprocess.run(
                ['systemctl', '--user', 'daemon-reload'],
                capture_output=True
            )
            print("✓ systemd daemon reloaded")
        except (FileNotFoundError, subprocess.CalledProcessError) as e:
            print(f"✗ Failed to reload systemd: {e}")
            return False
        
        print("\n✓ Device persistence removed")
        
        return True
    
    def check_status(self) -> Dict[str, Any]:
        """
        Check persistence status.
        
        Returns:
            Dictionary with persistence status
        """
        status = {
            "system": self.system,
            "is_wsl": self.is_wsl,
            "persistence_enabled": False,
            "persistence_method": None,
            "details": {}
        }
        
        if self.system == 'Windows':
            status["persistence_method"] = "VB-Cable Driver"
            status["persistence_enabled"] = True
            status["details"]["driver_based"] = True
        
        elif self.system == 'Linux':
            if self.is_wsl:
                status["persistence_method"] = "Windows Startup Task"
                status["details"]["wsl_bridge"] = True
            else:
                # Check systemd service
                service_file = Path.home() / '.config' / 'systemd' / 'user' / 'voiceclone-mic.service'
                
                if service_file.exists():
                    # Check if enabled
                    try:
                        result = subprocess.run(
                            ['systemctl', '--user', 'is-enabled', 'voiceclone-mic.service'],
                            capture_output=True,
                            text=True
                        )
                        is_enabled = result.returncode == 0 and 'enabled' in result.stdout.lower()
                        
                        status["persistence_method"] = "systemd user service"
                        status["persistence_enabled"] = is_enabled
                        status["details"]["service_file"] = str(service_file)
                        status["details"]["enabled"] = is_enabled
                    
                    except (FileNotFoundError, subprocess.CalledProcessError):
                        status["details"]["systemd_check_failed"] = True
                else:
                    status["persistence_method"] = "systemd user service"
                    status["persistence_enabled"] = False
                    status["details"]["service_file"] = "not found"
        
        return status
    
    def create_startup_script(self) -> Path:
        """
        Create a standalone startup script.
        
        Returns:
            Path to created script
        """
        script_path = self.project_root / 'scripts' / 'startup_virtual_mic.sh'
        scripts_dir = self.project_root / 'scripts'
        scripts_dir.mkdir(parents=True, exist_ok=True)
        
        script_content = f"""#!/bin/bash
# VoiceClone Virtual Microphone Startup Script
# This script ensures the virtual microphone is available on startup

PROJECT_ROOT="{self.project_root}"
VIRT_MIC_SCRIPT="$PROJECT_ROOT/src/virtual_mic.py"

# Check if virtual mic is configured
if python3 "$VIRT_MIC_SCRIPT" status | grep -q "device_created.*true"; then
    echo "[OK] Virtual microphone already created"
    exit 0
fi

# Create virtual microphone
echo "[INFO] Creating virtual microphone..."
python3 "$VIRT_MIC_SCRIPT" create

if [ $? -eq 0 ]; then
    echo "[OK] Virtual microphone created successfully"
else
    echo "[ERROR] Failed to create virtual microphone"
    exit 1
fi
"""
        
        with open(script_path, 'w') as f:
            f.write(script_content)
        
        # Make executable
        script_path.chmod(0o755)
        
        print(f"✓ Startup script created: {script_path}")
        
        return script_path


def main():
    """Command-line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Device persistence manager for virtual microphone"
    )
    parser.add_argument(
        'action',
        choices=['setup', 'remove', 'status', 'create-script'],
        help="Action to perform"
    )
    
    args = parser.parse_args()
    
    # Create persistence manager
    pm = PersistenceManager()
    
    if args.action == 'setup':
        success = pm.setup_persistence()
        sys.exit(0 if success else 1)
    
    elif args.action == 'remove':
        success = pm.remove_persistence()
        sys.exit(0 if success else 1)
    
    elif args.action == 'status':
        status = pm.check_status()
        print("\nPersistence Status:")
        print("="*60)
        for key, value in status.items():
            print(f"{key}: {value}")
    
    elif args.action == 'create-script':
        script_path = pm.create_startup_script()
        print(f"\nStandalone startup script created: {script_path}")


if __name__ == '__main__':
    main()
