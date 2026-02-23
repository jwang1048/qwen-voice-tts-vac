#!/usr/bin/env python3
"""
status.py - Check VB-Cable status and list Windows audio devices

This script provides detailed information about audio devices, VB-Cable status,
and helps diagnose audio routing issues.
"""

import sys
import platform
from typing import Dict, List, Optional
from datetime import datetime

# Try to import required libraries
try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    print("[ERROR] sounddevice not installed. Run: pip install sounddevice")
    sys.exit(1)

# ANSI color codes
class Colors:
    """ANSI color codes for console output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'

def enable_colors() -> bool:
    """Enable ANSI colors on Windows console"""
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
    """Print success message"""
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
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{msg:^60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 60}{Colors.RESET}")

def section(msg: str):
    """Print subsection header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{msg}{Colors.RESET}")
    print(f"{Colors.DIM}{'-' * 60}{Colors.RESET}")

def get_system_info() -> Dict:
    """Get system information"""
    return {
        'os': platform.system(),
        'os_version': platform.version(),
        'os_release': platform.release(),
        'python_version': sys.version.split()[0],
        'python_full': sys.version,
        'architecture': platform.machine(),
        'processor': platform.processor()
    }

def check_vb_cable(devices: List[Dict]) -> Dict:
    """
    Check VB-Cable installation status.

    Returns:
        Dict with status information
    """
    cable_input = None
    cable_output = None

    for dev in devices:
        name = dev['name'].upper()
        if 'CABLE' in name and 'VB-AUDIO' in name:
            if 'INPUT' in name and dev['max_output_channels'] > 0:
                cable_input = dev
            elif 'OUTPUT' in name and dev['max_input_channels'] > 0:
                cable_output = dev

    return {
        'installed': cable_input is not None and cable_output is not None,
        'cable_input': cable_input,
        'cable_output': cable_output,
        'any_detected': cable_input is not None or cable_output is not None
    }

def list_devices(devices: List[Dict], device_type: str):
    """
    List audio devices by type.

    Args:
        devices: List of device dictionaries
        device_type: 'input' or 'output'
    """
    filtered_devices = [d for d in devices
                       if (device_type == 'input' and d['max_input_channels'] > 0) or
                          (device_type == 'output' and d['max_output_channels'] > 0)]

    if not filtered_devices:
        print(f"  {Colors.DIM}No {device_type} devices found{Colors.RESET}")
        return

    print(f"\n{Colors.BOLD}Available {device_type.capitalize()} Devices:{Colors.RESET}")
    print(f"{Colors.DIM}{'Index':<6} {'Name':<50} {'API':<15} {'Channels':<10} {'Rate':<10}{Colors.RESET}")
    print(f"{Colors.DIM}{'-' * 90}{Colors.RESET}")

    for dev in filtered_devices:
        index = f"[{dev['index']}]"
        name = dev['name'][:48]
        api = dev['hostapi'][:13]
        channels = f"In:{dev['max_input_channels']} Out:{dev['max_output_channels']}"
        rate = f"{int(dev['default_sample_rate'])}Hz"

        # Highlight VB-Cable devices
        if 'CABLE' in dev['name'].upper() and 'VB-AUDIO' in dev['name'].upper():
            index = f"{Colors.GREEN}{index}{Colors.RESET}"
            name = f"{Colors.GREEN}{name}{Colors.RESET}"

        print(f"  {index:<6} {name:<50} {api:<15} {channels:<10} {rate:<10}")

def test_audio_device(device_index: int, device_type: str) -> bool:
    """
    Test if an audio device is accessible.

    Args:
        device_index: Device index to test
        device_type: 'input' or 'output'

    Returns:
        True if test passed, False otherwise
    """
    try:
        if device_type == 'output':
            sd.OutputStream(device=device_index).close()
        else:
            sd.InputStream(device=device_index).close()
        return True
    except Exception as e:
        return False

def print_audio_api_info():
    """Print audio host API information"""
    section("Audio Host APIs")

    host_apis = sd.query_hostapis()
    for api in host_apis:
        api_name = api['name']
        is_wasapi = 'WASAPI' in api_name.upper()

        if is_wasapi:
            print(f"  {Colors.GREEN}✓{Colors.RESET} {Colors.BOLD}{api_name}{Colors.RESET} - {Colors.GREEN}Recommended for Windows{Colors.RESET}")
        else:
            print(f"  • {api_name}")

def print_recommendations(vb_status: Dict, devices: List[Dict]):
    """Print recommendations based on current status"""
    section("Recommendations")

    if vb_status['installed']:
        ok("VB-Cable is properly installed and ready to use")
        info("\nYour setup is ready! Here's how to use it:")
        print(f"  1. Route TTS audio to: {Colors.BOLD}{vb_status['cable_input']['name']}{Colors.RESET}")
        print(f"  2. In Discord, select: {Colors.BOLD}{vb_status['cable_output']['name']}{Colors.RESET} as microphone")
        print(f"  3. Test with: {Colors.BOLD}python windows/route_audio.py --test{Colors.RESET}")

    elif vb_status['any_detected']:
        warning("VB-Cable is partially installed")
        info("\nOne of the VB-Cable devices is missing:")
        if vb_status['cable_input']:
            print(f"  ✓ Found: {vb_status['cable_input']['name']}")
        else:
            print(f"  ✗ Missing: CABLE Input (for sending audio)")
        if vb_status['cable_output']:
            print(f"  ✓ Found: {vb_status['cable_output']['name']}")
        else:
            print(f"  ✗ Missing: CABLE Output (for receiving audio)")
        info("\nTry reinstalling VB-Cable or restarting your computer")

    else:
        error("VB-Cable is not installed")
        info("\nTo get started:")
        print("  1. Download VB-Cable: https://vb-audio.com/Cable/")
        print("  2. Run the installer as Administrator")
        print("  3. Restart your computer")
        print("  4. Run this script again to verify")
        info("\nAlternatively, you can use any available output device:")

        # Show first available output device
        output_devices = [d for d in devices if d['max_output_channels'] > 0]
        if output_devices:
            print(f"  • Route to: {output_devices[0]['name']}")
            print(f"    This may not work as a virtual microphone in Discord")

def main():
    """Main status check routine"""
    enable_colors()

    # Print header
    header("VoiceClone Audio Status - Windows")

    # System info
    section("System Information")
    sys_info = get_system_info()
    print(f"  OS: {sys_info['os']} {sys_info['os_release']} ({sys_info['os_version']})")
    print(f"  Python: {sys_info['python_version']}")
    print(f"  Architecture: {sys_info['architecture']}")
    print(f"  Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Audio API info
    print_audio_api_info()

    # List all devices
    devices = [{'index': i, **dev, 'hostapi': sd.query_hostapis(dev['hostapi'])['name']}
               for i, dev in enumerate(sd.query_devices())]

    list_devices(devices, 'output')
    list_devices(devices, 'input')

    # Check VB-Cable status
    section("VB-Cable Status")
    vb_status = check_vb_cable(devices)

    if vb_status['installed']:
        ok("VB-Cable detected and fully operational")
        print(f"\n  CABLE Input (send audio here):")
        print(f"    Index: {Colors.BOLD}[{vb_status['cable_input']['index']}]{Colors.RESET}")
        print(f"    Name: {vb_status['cable_input']['name']}")
        print(f"    Sample Rate: {vb_status['cable_input']['default_sample_rate']}Hz")

        print(f"\n  CABLE Output (select as microphone):")
        print(f"    Index: {Colors.BOLD}[{vb_status['cable_output']['index']}]{Colors.RESET}")
        print(f"    Name: {vb_status['cable_output']['name']}")
        print(f"    Sample Rate: {vb_status['cable_output']['default_sample_rate']}Hz")

    elif vb_status['any_detected']:
        warning("VB-Cable partially detected")
        if vb_status['cable_input']:
            print(f"  ✓ CABLE Input found at index [{vb_status['cable_input']['index']}]")
        if vb_status['cable_output']:
            print(f"  ✓ CABLE Output found at index [{vb_status['cable_output']['index']}]")

    else:
        error("VB-Cable not found")

    # Print recommendations
    print_recommendations(vb_status, devices)

    # Quick commands reference
    section("Quick Commands")
    print(f"  Check setup:      {Colors.BOLD}python windows/setup.py{Colors.RESET}")
    print(f"  Test audio:       {Colors.BOLD}python windows/route_audio.py --test{Colors.RESET}")
    print(f"  List devices:    {Colors.BOLD}python windows/route_audio.py --list{Colors.RESET}")
    print(f"  Play file:        {Colors.BOLD}python windows/route_audio.py file.wav{Colors.RESET}")
    print(f"  Loop file:        {Colors.BOLD}python windows/route_audio.py file.wav --loop{Colors.RESET}")

    print()
    return 0 if vb_status['installed'] else 1


if __name__ == '__main__':
    sys.exit(main())
