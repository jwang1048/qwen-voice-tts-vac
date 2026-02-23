#!/usr/bin/env python3
"""
cleanup.py - Comprehensive cleanup utilities for virtual microphone

This module provides robust cleanup mechanisms including:
- Automatic cleanup on exit/exception
- Orphaned device detection
- Force cleanup capabilities
- State verification after cleanup
"""

import os
import sys
import signal
import subprocess
import atexit
import time
from typing import List, Dict, Optional, Callable
from contextlib import contextmanager
from pathlib import Path

try:
    from src.virtual_mic import VirtualMicrophone, Platform, AudioStrategy
except ImportError:
    from virtual_mic import VirtualMicrophone, Platform, AudioStrategy


class CleanupError(Exception):
    """Exception raised when cleanup fails"""
    pass


class VirtualMicCleanup:
    """
    Comprehensive cleanup manager for virtual microphone.
    
    Features:
    - Automatic cleanup on exit
    - Orphaned device detection
    - Force cleanup with retries
    - State verification
    - Signal handlers
    """
    
    def __init__(self, vm: Optional[VirtualMicrophone] = None):
        """
        Initialize cleanup manager.
        
        Args:
            vm: VirtualMicrophone instance (creates new if None)
        """
        self.vm = vm or VirtualMicrophone()
        self.cleanup_hooks: List[Callable] = []
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup signal handlers for cleanup"""
        # Register cleanup on exit
        atexit.register(self.cleanup_all)
        
        # Handle common signals
        signals = [signal.SIGTERM, signal.SIGINT]
        for sig in signals:
            try:
                signal.signal(sig, self._signal_handler)
            except (OSError, ValueError):
                # Signal not available on this platform
                pass
    
    def _signal_handler(self, signum, frame):
        """Handle signals that trigger cleanup"""
        print(f"\nReceived signal {signum}, performing cleanup...")
        try:
            self.cleanup_all()
        except Exception as e:
            print(f"Cleanup error: {e}")
        finally:
            sys.exit(0)
    
    def register_hook(self, hook: Callable):
        """
        Register a cleanup hook to be called during cleanup.
        
        Args:
            hook: Callable to execute during cleanup
        """
        self.cleanup_hooks.append(hook)
    
    def cleanup_all(self) -> bool:
        """
        Perform comprehensive cleanup of all resources.
        
        Returns:
            True if cleanup successful, False otherwise
        """
        print("\n" + "="*60)
        print("Virtual Microphone Cleanup")
        print("="*60)
        
        success = True
        
        try:
            # Run custom hooks
            for hook in self.cleanup_hooks:
                try:
                    print(f"Running cleanup hook: {hook.__name__}")
                    hook()
                except Exception as e:
                    print(f"  ⚠ Hook failed: {e}")
            
            # Cleanup virtual microphone
            if self.vm._device_created:
                print("\nCleaning up virtual microphone...")
                if not self.vm.teardown():
                    print("  ⚠ Virtual microphone teardown reported issues")
                    success = False
            
            # Cleanup orphaned devices
            orphans = self.detect_orphaned_devices()
            if orphans:
                print(f"\nFound {len(orphans)} orphaned device(s)")
                self.cleanup_orphaned_devices(orphans)
            
            # Verify cleanup state
            if not self.verify_cleanup():
                print("  ⚠ Cleanup verification failed")
                success = False
            else:
                print("\n✓ Cleanup completed successfully")
            
            return success
        
        except Exception as e:
            print(f"\n✗ Cleanup failed: {e}")
            return False
    
    def force_cleanup(self, max_retries: int = 3) -> bool:
        """
        Force cleanup with retries.
        
        Args:
            max_retries: Maximum number of retry attempts
            
        Returns:
            True if cleanup successful, False otherwise
        """
        print("\n" + "="*60)
        print("Forcing Virtual Microphone Cleanup")
        print("="*60)
        
        for attempt in range(1, max_retries + 1):
            print(f"\nAttempt {attempt}/{max_retries}...")
            
            try:
                # Force teardown
                if self.vm._device_created:
                    self.vm.teardown()
                
                # Clean up orphans
                orphans = self.detect_orphaned_devices()
                if orphans:
                    self.cleanup_orphaned_devices(orphans, force=True)
                
                # Verify
                if self.verify_cleanup():
                    print(f"\n✓ Force cleanup succeeded on attempt {attempt}")
                    return True
                
            except Exception as e:
                print(f"  ✗ Attempt {attempt} failed: {e}")
                
                if attempt < max_retries:
                    wait_time = attempt * 2
                    print(f"  Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
        
        print(f"\n✗ Force cleanup failed after {max_retries} attempts")
        return False
    
    def detect_orphaned_devices(self) -> List[Dict[str, any]]:
        """
        Detect orphaned virtual microphone devices.
        
        Returns:
            List of orphaned device information
        """
        orphans = []
        
        if self.vm.platform == Platform.LINUX:
            orphans = self._detect_linux_orphans()
        
        elif self.vm.platform == Platform.WINDOWS:
            # Windows VB-Cable is driver-based, no orphans
            pass
        
        return orphans
    
    def _detect_linux_orphans(self) -> List[Dict[str, any]]:
        """Detect orphaned PulseAudio/PipeWire devices"""
        orphans = []
        
        try:
            # Check for orphaned PulseAudio sinks
            result = subprocess.run(
                ['pactl', 'list', 'sinks', 'short'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                known_sinks = []
                
                # Check if we have a config file with known sink
                config_path = Path.home() / '.voiceclone' / 'audio_config.json'
                if config_path.exists():
                    import json
                    try:
                        with open(config_path) as f:
                            config = json.load(f)
                            known_sinks.append(config.get('sink_name', ''))
                    except Exception:
                        pass
                
                # Look for voiceclone sinks that aren't in config
                for line in result.stdout.split('\n'):
                    if 'voiceclone' in line.lower():
                        parts = line.split()
                        if len(parts) >= 2:
                            sink_name = parts[1]
                            
                            # Check if orphaned (not in config)
                            if sink_name not in known_sinks:
                                orphans.append({
                                    'type': 'pulseaudio_sink',
                                    'index': parts[0],
                                    'name': sink_name,
                                    'description': 'Orphaned VoiceClone sink'
                                })
        
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            print(f"  ⚠ Could not check for orphans: {e}")
        
        return orphans
    
    def cleanup_orphaned_devices(self, orphans: List[Dict[str, any]], force: bool = False):
        """
        Clean up orphaned devices.
        
        Args:
            orphans: List of orphan device information
            force: Force removal even if risky
        """
        if not orphans:
            return
        
        print(f"\nCleaning up {len(orphans)} orphaned device(s)...")
        
        for orphan in orphans:
            try:
                if orphan['type'] == 'pulseaudio_sink':
                    self._cleanup_pulseaudio_sink(orphan, force)
            
            except Exception as e:
                print(f"  ⚠ Failed to clean up orphan: {e}")
    
    def _cleanup_pulseaudio_sink(self, orphan: Dict[str, any], force: bool):
        """Clean up a PulseAudio sink"""
        sink_index = orphan['index']
        sink_name = orphan['name']
        
        print(f"  Cleaning up sink: {sink_name} (index: {sink_index})")
        
        if not force:
            # Safety check: confirm it's a voiceclone sink
            if 'voiceclone' not in sink_name.lower():
                print(f"  ⚠ Skipping non-voiceclone sink: {sink_name}")
                return
        
        # Unload module
        try:
            result = subprocess.run(
                ['pactl', 'unload-module', sink_index],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                print(f"  ✓ Unloaded module: {sink_index}")
            else:
                print(f"  ⚠ Unload failed: {result.stderr}")
        
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            print(f"  ✗ Failed to unload: {e}")
    
    def verify_cleanup(self) -> bool:
        """
        Verify that cleanup was successful.
        
        Returns:
            True if cleanup verified, False otherwise
        """
        print("\nVerifying cleanup state...")
        
        verified = True
        
        try:
            # Check virtual mic state
            if self.vm._device_created:
                print("  ✗ Virtual microphone still marked as created")
                verified = False
            else:
                print("  ✓ Virtual microphone marked as not created")
            
            # Check for orphaned devices
            orphans = self.detect_orphaned_devices()
            if orphans:
                print(f"  ⚠ Found {len(orphans)} remaining orphaned device(s)")
                for orphan in orphans:
                    print(f"    - {orphan['name']}")
                # Don't fail verification, just warn
            else:
                print("  ✓ No orphaned devices found")
            
            # Check config state
            config_path = self.vm.config_path
            if config_path.exists():
                print("  ⚠ Config file still exists (expected)")
            else:
                print("  ✓ Config file removed")
            
            return verified
        
        except Exception as e:
            print(f"  ✗ Verification failed: {e}")
            return False
    
    def print_cleanup_report(self):
        """Print a detailed cleanup report"""
        print("\n" + "="*60)
        print("Virtual Microphone Cleanup Report")
        print("="*60)
        
        print(f"\nPlatform: {self.vm.platform.value}")
        print(f"Strategy: {self.vm.strategy.value}")
        
        # Device state
        if self.vm._device_created:
            print("\nDevice State: CREATED")
        else:
            print("\nDevice State: NOT CREATED")
        
        # Orphaned devices
        orphans = self.detect_orphaned_devices()
        if orphans:
            print(f"\nOrphaned Devices: {len(orphans)}")
            for orphan in orphans:
                print(f"  - {orphan['type']}: {orphan['name']}")
        else:
            print("\nOrphaned Devices: None")
        
        # Config state
        if self.vm.config_path.exists():
            print(f"\nConfig File: {self.vm.config_path}")
            try:
                config = self.vm.load_config()
                print(f"  Sink: {config.sink_name}")
                print(f"  Status: {config.status}")
            except Exception:
                print("  (Unable to load config)")
        else:
            print("\nConfig File: None")


@contextmanager
def virtual_mic_context(
    config_path: Optional[str] = None,
    cleanup_on_error: bool = True
):
    """
    Context manager for virtual microphone with automatic cleanup.
    
    Args:
        config_path: Path to config file
        cleanup_on_error: Whether to cleanup even on error
        
    Yields:
        VirtualMicrophone instance
        
    Example:
        with virtual_mic_context() as vm:
            vm.create()
            # Use virtual microphone
        # Automatically cleaned up on exit
    """
    vm = None
    cleanup = VirtualMicCleanup()
    
    try:
        # Create virtual microphone
        vm = VirtualMicrophone(config_path=config_path)
        cleanup.vm = vm
        
        yield vm
    
    except Exception as e:
        if cleanup_on_error:
            print(f"\nError occurred: {e}")
            print("Performing cleanup...")
            cleanup.cleanup_all()
        raise
    
    finally:
        if cleanup_on_error:
            cleanup.cleanup_all()


def main():
    """Command-line interface"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Cleanup utilities for virtual microphone"
    )
    parser.add_argument(
        'action',
        choices=['cleanup', 'force-cleanup', 'detect-orphans', 'verify', 'report'],
        help="Action to perform"
    )
    parser.add_argument(
        '--retries',
        type=int,
        default=3,
        help="Max retries for force cleanup"
    )
    
    args = parser.parse_args()
    
    # Create cleanup manager
    cleanup = VirtualMicCleanup()
    
    if args.action == 'cleanup':
        success = cleanup.cleanup_all()
        sys.exit(0 if success else 1)
    
    elif args.action == 'force-cleanup':
        success = cleanup.force_cleanup(max_retries=args.retries)
        sys.exit(0 if success else 1)
    
    elif args.action == 'detect-orphans':
        orphans = cleanup.detect_orphaned_devices()
        if orphans:
            print(f"\nFound {len(orphans)} orphaned device(s):")
            for orphan in orphans:
                print(f"  - {orphan['type']}: {orphan['name']}")
        else:
            print("\nNo orphaned devices found")
        sys.exit(0)
    
    elif args.action == 'verify':
        success = cleanup.verify_cleanup()
        sys.exit(0 if success else 1)
    
    elif args.action == 'report':
        cleanup.print_cleanup_report()


if __name__ == '__main__':
    main()
