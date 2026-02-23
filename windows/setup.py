#!/usr/bin/env python3
"""
setup.py - Verify VB-Cable installation and detect audio devices

This script checks for VB-Cable presence, validates Windows audio APIs,
and provides a comprehensive status report.
"""

import sys
import platform
from typing import List, Dict, Optional

# Try to import sounddevice for WASAPI support
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    print("[ERROR] sounddevice not installed. Run: pip install sounddevice")
    sys.exit(1)

# ANSI color codes for Windows console
class Colors:
    """ANSI color codes"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def enable_colors() -> bool:
    """Enable ANSI colors on Windows console if available"""
    if platform.system() == 'Windows':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
            return True
        except:
            return False
    return True

def ok(msg: str):
    """Print OK message"""
    print(f"{Colors.GREEN}[OK]{Colors.RESET} {msg}")

def error(msg: str):
    """Print error message"""
    print(f"{Colors.RED}[ERROR]{Colors.RESET} {msg}")

def warning(msg: str):
    """Print warning message"""
    print(f"{Colors.YELLOW}[WARNING]{Colors.RESET} {msg}")

def info(msg: str):
    """Print info message"""
    print(f"{Colors.BLUE}[INFO]{Colors.RESET} {msg}")

def header(msg: str):
    """Print section header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== {msg} ==={Colors.RESET}")

def list_audio_devices() -> Dict[str, List]:
    """List all audio devices on the system"""
    devices = sd.query_devices()
    input_devices = []
    output_devices = []
    vb_cable_devices = []

    for i, dev in enumerate(devices):
        device_info = {
            'index': i,
            'name': dev['name'],
            'hostapi': sd.query_hostapis(dev['hostapi'])['name'],
            'max_input_channels': dev['max_input_channels'],
            'max_output_channels': dev['max_output_channels'],
            'default_sample_rate': dev['default_sample_rate']
        }

        # Check for VB-Cable
        if 'CABLE' in dev['name'].upper() and 'VB-AUDIO' in dev['name'].upper():
            vb_cable_devices.append(device_info)

        if dev['max_input_channels'] > 0:
            input_devices.append(device_info)
        if dev['max_output_channels'] > 0:
            output_devices.append(device_info)

    return {
        'input': input_devices,
        'output': output_devices,
        'vb_cable': vb_cable_devices,
        'host_apis': [api['name'] for api in sd.query_hostapis()]
    }

def verify_vb_cable(devices: Dict) -> bool:
    """Verify VB-Cable is installed and properly configured"""
    vb_cable = devices['vb_cable']

    if not vb_cable:
        return False

    # We need both CABLE Input (output device) and CABLE Output (input device)
    has_input = any('INPUT' in dev['name'].upper() for dev in vb_cable)
    has_output = any('OUTPUT' in dev['name'].upper() for dev in vb_cable)

    return has_input and has_output

def print_device_list(devices: List, title: str):
    """Pretty print a list of devices"""
    print(f"\n{title}:")
    print("-" * 80)
    if not devices:
        print("  (none)")
        return

    for dev in devices:
        index = f"[{dev['index']}]"
        name = dev['name'][:50]
        api = f"({dev['hostapi']})"
        channels = f"In:{dev['max_input_channels']} Out:{dev['max_output_channels']}"
        rate = f"{dev['default_sample_rate']}Hz"
        print(f"  {index:<5} {name:<50} {api:<20} {channels:<10} {rate}")

def check_windows_version() -> Dict[str, str]:
    """Check Windows version and compatibility"""
    version = platform.version()
    release = platform.release()
    system = platform.system()

    return {
        'system': system,
        'version': version,
        'release': release,
        'python_version': sys.version.split()[0]
    }

def main():
    """Main setup verification routine"""
    enable_colors()

    header("VoiceClone Windows Setup Check")

    # Check OS
    os_info = check_windows_version()
    if os_info['system'] != 'Windows':
        warning(f"This script is for Windows, but you're running {os_info['system']}")
    else:
        ok(f"Windows {os_info['release']} detected")
        info(f"Version: {os_info['version']}")
    info(f"Python {os_info['python_version']}")

    # List audio host APIs
    header("Audio Host APIs Available")
    try:
        devices_info = list_audio_devices()
        for api in devices_info['host_apis']:
            if 'WASAPI' in api.upper():
                ok(f"{api} - Recommended for Windows")
            elif 'ASIO' in api.upper():
                info(f"{api} - Low latency, pro audio")
            else:
                info(f"{api}")
    except Exception as e:
        error(f"Failed to query audio APIs: {e}")
        return 1

    # Check for VB-Cable
    header("VB-Cable Detection")
    vb_cable_verified = verify_vb_cable(devices_info)

    if vb_cable_verified:
        ok("VB-Cable is installed and properly configured")
        print("\nVB-Cable Devices:")
        for dev in devices_info['vb_cable']:
            device_type = "→ Output (for sending audio)" if dev['max_output_channels'] > 0 else "← Input (for receiving audio)"
            print(f"  [{dev['index']}] {dev['name']}")
            print(f"          {device_type}")
    else:
        error("VB-Cable not found or not properly installed")
        info("Please install VB-Cable from: https://vb-audio.com/Cable/")
        info("See windows/VB_CABLE_SETUP.md for detailed instructions")
        info("\nAvailable Audio Outputs (send audio to one of these):")
        for dev in devices_info['output'][:5]:  # Show first 5
            print(f"  [{dev['index']}] {dev['name']}")

    # List all devices
    header("All Available Devices")
    print_device_list(devices_info['output'], "Output Devices (Speakers, Headphones, CABLE Output)")
    print_device_list(devices_info['input'], "Input Devices (Microphones, CABLE Input)")

    # Final recommendations
    header("Setup Summary")
    if vb_cable_verified:
        ok("Setup looks good! VB-Cable is ready to use")
        info("\nRecommended workflow:")
        info("  1. Route your TTS audio to 'CABLE Input (VB-Audio Virtual Cable)'")
        info("  2. Select 'CABLE Output (VB-Audio Virtual Cable)' in Discord as microphone")
        info("  3. Test with: python windows/route_audio.py --test")
        return 0
    else:
        error("VB-Cable not detected. Please install it to continue.")
        info("\nTo complete setup:")
        info("  1. Download VB-Cable from https://vb-audio.com/Cable/")
        info("  2. Run the installer as Administrator")
        info("  3. Restart your computer")
        info("  4. Run this script again to verify")
        return 1

if __name__ == '__main__':
    sys.exit(main())
