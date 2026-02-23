# WSL Audio Architecture Design

## Overview

WSL2 does not have native audio support. This document outlines a dual-path architecture to enable virtual microphone functionality on WSL.

## Problem Statement

- WSL2 has no native PulseAudio/PipeWire support
- Linux shell scripts assume audio servers are available
- Need to route TTS audio from WSL to Windows audio system
- Must maintain compatibility with native Linux and Windows

## Architecture: Dual-Path Design

### Path A: Windows Python Bridge (Primary, Recommended)

```
┌─────────────────┐
│   WSL2 Python  │ ← VoiceClone runs here
│   (TTS Model)   │
└────────┬────────┘
         │
         │ 1. Generate TTS audio
         │ 2. Save to shared file
         │    (\\wsl$\Ubuntu\home\user\temp.wav)
         │
         ▼
┌─────────────────────────────────────────────┐
│         Shared Filesystem                │
│      (/mnt/c/Users/fromt/voiceclone)     │
└────────┬────────────────────────────────┘
         │
         │ 3. Windows Python reads file
         │ 4. Routes to VB-Cable
         ▼
┌─────────────────┐
│ Windows Python │ ← windows/route_audio.py
│   (sounddevice)│
└────────┬────────┘
         │
         │ 5. Send to VB-Cable Input
         ▼
┌─────────────────┐
│   VB-Cable      │ ← Virtual audio device
│  (Windows OS)   │
└────────┬────────┘
         │
         │ 6. Audio appears as virtual mic
         ▼
┌─────────────────┐
│   Discord       │ ← Selects "CABLE Output"
│  (Windows OS)   │
└─────────────────┘
```

**Advantages:**
- ✅ Uses mature Windows VB-Cable implementation
- ✅ No need for PulseAudio on WSL
- ✅ Simple and reliable
- ✅ Already tested and working

**Disadvantages:**
- ⚠️ Requires file I/O (latency ~10-50ms)
- ⚠️ Needs Windows Python dependencies

**Implementation:**
```python
# src/virtual_mic.py - WSL path
def send_audio_wsl(audio_data, sample_rate):
    # Save to temp file in shared mount
    temp_file = '/mnt/c/Users/fromt/voiceclone/temp_tts.wav'
    save_wav(audio_data, sample_rate, temp_file)
    
    # Call Windows Python script via wsl.exe
    subprocess.run([
        'cmd.exe', '/c',
        'python', 'windows/route_audio.py', temp_file
    ])
```

### Path B: PulseAudio TCP Bridge (Secondary, Advanced)

```
┌─────────────────┐
│   WSL2 Python  │
│   (TTS Model)   │
└────────┬────────┘
         │
         │ 1. Generate TTS audio
         │ 2. Send via pacat to TCP
         ▼
┌─────────────────┐
│ WSL2 PulseAudio│ ← pulseaudio daemon in WSL
│  (TCP Client)   │
└────────┬────────┘
         │
         │ 3. Stream over TCP (port 4713)
         ▼
┌─────────────────────────────────────────────┐
│      Network Layer (localhost)            │
└────────┬────────────────────────────────┘
         │
         │ 4. Receive from TCP
         ▼
┌─────────────────┐
│Windows PulseAudio│ ← PulseAudio for Windows
│  (TCP Server)   │   (or audio bridge)
└────────┬────────┘
         │
         │ 5. Route to VB-Cable or VB-Audio VoiceMeeter
         ▼
┌─────────────────┐
│   VB-Cable      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Discord       │
└─────────────────┘
```

**Advantages:**
- ✅ True streaming (no file I/O)
- ✅ Lower latency (~5-20ms)
- ✅ Can use Linux scripts directly

**Disadvantages:**
- ⚠️ Requires PulseAudio on WSL (complex setup)
- ⚠️ Requires PulseAudio on Windows or bridge
- ⚠️ More complex configuration
- ⚠️ Network stack adds complexity

**Implementation:**
```bash
# Setup PulseAudio on WSL
# /etc/pulse/default.pa
load-module module-native-protocol-tcp auth-ip-acl=127.0.0.1
load-module module-null-sink sink_name=voiceclone_mic

# On Windows, install PulseAudio or use bridge
# Then configure to accept TCP connections
```

## Recommended Default Path

**Use Path A (Windows Python Bridge) as default** because:
1. Simpler to set up
2. Already implemented in windows/route_audio.py
3. No additional WSL dependencies
4. Reliable and well-tested

**Path B is available for advanced users** who need lower latency or want pure Linux stack.

## Platform Detection Logic

```python
# src/platform.py
import os
import sys
import subprocess

class Platform(Enum):
    WINDOWS = "windows"
    LINUX = "linux"
    WSL = "wsl"
    UNKNOWN = "unknown"

def detect_platform() -> Platform:
    """Detect current platform"""
    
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
        except:
            pass
        return Platform.LINUX
    
    return Platform.UNKNOWN

def get_audio_strategy(platform: Platform) -> AudioStrategy:
    """Get appropriate audio routing strategy for platform"""
    
    if platform == Platform.WINDOWS:
        return AudioStrategy.WINDOWS_VB_CABLE
    elif platform == Platform.WSL:
        # Check if Windows VB-Cable is accessible
        if can_access_windows_vb_cable():
            return AudioStrategy.WSL_WINDOWS_BRIDGE
        else:
            return AudioStrategy.WSL_PULSEAUDIO_TCP
    elif platform == Platform.LINUX:
        # Check if PulseAudio or PipeWire is available
        if pulseaudio_available():
            return AudioStrategy.LINUX_PULSEAUDIO
        elif pipewire_available():
            return AudioStrategy.LINUX_PIPEWIRE
        else:
            return AudioStrategy.LINUX_NONE
    
    return AudioStrategy.UNKNOWN

class AudioStrategy(Enum):
    WINDOWS_VB_CABLE = "windows_vb_cable"
    WSL_WINDOWS_BRIDGE = "wsl_windows_bridge"
    WSL_PULSEAUDIO_TCP = "wsl_pulseaudio_tcp"
    LINUX_PULSEAUDIO = "linux_pulseaudio"
    LINUX_PIPEWIRE = "linux_pipewire"
    LINUX_NONE = "linux_none"
    UNKNOWN = "unknown"
```

## Implementation Plan

### Step 1: Create Platform Detection Module

**File:** `src/platform.py`
- Platform detection functions
- Audio strategy selection
- Platform-specific utilities

### Step 2: Implement WSL Windows Bridge

**File:** `src/virtual_mic.py`
- WSL path: File-based bridge to Windows
- Fallback detection
- Error handling

### Step 3: Add Optional PulseAudio TCP Support

**File:** `docs/WSL_PULSEAUDIO_SETUP.md`
- Setup guide for advanced users
- Configuration examples
- Troubleshooting

## Error Handling and Fallbacks

### WSL Fallback Strategy

```python
def send_audio_wsl(audio_data, sample_rate):
    """Send audio from WSL, with fallbacks"""
    
    try:
        # Try Path A: Windows Python Bridge
        return send_audio_wsl_bridge(audio_data, sample_rate)
    
    except WindowsBridgeError as e:
        print(f"Windows bridge failed: {e}")
        print("Trying PulseAudio TCP fallback...")
        
        try:
            # Try Path B: PulseAudio TCP
            return send_audio_pulseaudio_tcp(audio_data, sample_rate)
        
        except PulseAudioError as e2:
            print(f"PulseAudio TCP failed: {e2}")
            print("\nNo audio routing path available!")
            print("\nTo fix this:")
            print("  1. Ensure VB-Cable is installed on Windows")
            print("  2. Run: python windows/setup.py (from Windows)")
            print("  3. Or set up PulseAudio TCP (see docs/WSL_PULSEAUDIO_SETUP.md)")
            
            raise AudioRoutingError("No available audio routing path on WSL")
```

## Performance Considerations

### Path A: Windows Bridge
- **Latency:** 10-50ms (file I/O + process spawn)
- **CPU Overhead:** Low (handled by Windows)
- **Memory:** Medium (temp file + subprocess)
- **Setup Complexity:** Low

### Path B: PulseAudio TCP
- **Latency:** 5-20ms (network stream)
- **CPU Overhead:** Medium (pulseaudio daemon)
- **Memory:** High (pulseaudio daemon)
- **Setup Complexity:** High

## Security Considerations

### Path A: Windows Bridge
- ✅ Uses existing Windows security model
- ✅ No network connections
- ✅ File permissions controlled by Windows
- ⚠️ Requires Windows Python execution from WSL

### Path B: PulseAudio TCP
- ⚠️ Network communication (localhost only)
- ⚠️ Requires careful firewall configuration
- ⚠️ Auth configuration needed
- ⚠️ More attack surface

## Testing Strategy

### Unit Tests
- Platform detection (WSL/Linux/Windows)
- Strategy selection logic
- Fallback path selection

### Integration Tests
- WSL → Windows Python → VB-Cable
- WSL → PulseAudio TCP → VB-Cable
- Fallback path activation

### Manual Tests
- Discord integration from WSL
- Latency measurements
- Stability under load

## Migration Path

### For Existing Users (Native Linux)
- No changes required
- Continue using PulseAudio scripts

### For Existing Users (Windows)
- No changes required
- Continue using VB-Cable

### For New WSL Users
- Default: Windows Python Bridge (Path A)
- Optional: PulseAudio TCP (Path B)
- Clear documentation and setup guides

## Documentation Requirements

1. **Quick Start:** WSL setup in 5 minutes (Path A)
2. **Advanced Guide:** PulseAudio TCP setup (Path B)
3. **Troubleshooting:** Common WSL audio issues
4. **Comparison:** Performance comparison of paths
5. **Migration:** Moving from native Linux to WSL

## Success Criteria

1. ✅ WSL users can route audio to Discord
2. ✅ Default path (Windows Bridge) works reliably
3. ✅ Fallback path (PulseAudio TCP) is documented
4. ✅ Clear error messages when paths fail
5. ✅ Platform detection is accurate
6. ✅ Performance is acceptable (<100ms latency)
7. ✅ Setup is straightforward (<10 minutes)
