# VB-Cable Installation Guide for Windows

This guide explains how to install and configure VB-Cable, a virtual audio device that allows applications to route audio as a microphone input.

## What is VB-Cable?

VB-Cable is a free virtual audio cable for Windows that creates:
- **CABLE Input**: A virtual microphone device that applications can select
- **CABLE Output**: A virtual speaker that you can send audio to

Any audio sent to "CABLE Output" becomes available through "CABLE Input" as a microphone signal.

## Installation Steps

### 1. Download VB-Cable

1. Visit the official VB-Audio website: https://vb-audio.com/Cable/
2. Click the "Download VB-CABLE" button
3. Save the installer (VBCable_Setup.exe or VBCable_Setup_x64.exe)

### 2. Install VB-Cable

1. Run the installer as Administrator
   - Right-click the installer
   - Select "Run as administrator"
2. Follow the installation prompts
3. Restart your computer when prompted

**Note**: Installation requires Administrator privileges because it installs a system-wide audio driver.

### 3. Verify Installation

After restarting, verify VB-Cable is installed:

#### Method A: Windows Sound Settings
1. Press `Win + I` to open Settings
2. Go to **System** → **Sound**
3. Under "Output", you should see **"CABLE Input (VB-Audio Virtual Cable)"**
4. Under "Input", you should see **"CABLE Output (VB-Audio Virtual Cable)"**

#### Method B: Device Manager
1. Press `Win + X` and select **Device Manager**
2. Expand **"Sound, video and game controllers"**
3. You should see **"VB-Audio Cable"** listed

#### Method C: Using Python Script

Run the included status script to verify:
```bash
python windows/status.py
```

This will list all available audio devices and verify VB-Cable is present.

## Troubleshooting

### VB-Cable not appearing after installation

1. **Restart your computer** - VB-Cable requires a restart to install the driver
2. **Check Device Manager** - Look for yellow exclamation marks indicating driver issues
3. **Reinstall as Administrator** - Uninstall and reinstall with admin privileges
4. **Check Windows Audio Service**:
   ```cmd
   sc query audiosrv
   ```
   If not running, start it:
   ```cmd
   net start audiosrv
   ```

### Can't see CABLE Input/Output in applications

1. **Restart the application** - Some apps need to restart to detect new devices
2. **Check Privacy Settings** (Windows 10/11):
   - Go to **Settings** → **Privacy** → **Microphone**
   - Ensure "Allow apps to access your microphone" is enabled
3. **Set as Default Device**:
   - Go to **Sound Settings**
   - Select CABLE Input as your default recording device

### Audio is too quiet or too loud

1. **Open Windows Volume Mixer**:
   - Right-click the speaker icon in the taskbar
   - Select "Open Volume Mixer"
   - Adjust volume levels for CABLE Input/Output
2. **Check Application Volume** - Ensure the sending app has sufficient volume

### No sound comes through

1. **Verify routing** - Ensure audio is being sent to CABLE Output, not your speakers
2. **Test with known-good source** - Try playing a system sound through CABLE Output
3. **Check for conflicts** - Other virtual audio devices (Voicemeeter, etc.) may interfere

## Multiple Virtual Cables

If you need more than one virtual cable, consider:
- **VB-Audio VoiceMeeter** (free) - Virtual mixer with multiple I/O
- **VB-Audio VoiceMeeter Banana** (donation) - Enhanced mixer with more I/O
- **Virtual Audio Cable** (paid, commercial) - Up to 256 cables

## Compatibility

- **Windows 10**: Fully supported
- **Windows 11**: Fully supported
- **Windows 8.1**: Supported
- **Windows 7**: Supported (legacy version)
- **WSL2**: VB-Cable is a Windows driver; WSL2 can route audio to it via Windows APIs

## Security Notes

- VB-Cable creates a system-wide virtual microphone
- Any application can access CABLE Input as a microphone
- Use only when needed and disable in privacy settings when not in use
- The driver code is signed and verified (no known security issues)

## Uninstallation

To remove VB-Cable:

1. Go to **Control Panel** → **Programs and Features**
2. Find **"VB-CABLE"**
3. Right-click and select **Uninstall**
4. Restart your computer

## Additional Resources

- [Official VB-Audio Website](https://vb-audio.com/)
- [VB-Audio Documentation](https://vb-audio.com/Cable/)
- [VB-Audio Forums](https://vb-audio.com/Forum/)

## Next Steps

After installing VB-Cable:
1. Run `python windows/setup.bat` to verify installation
2. Run `python windows/status.py` to check device status
3. Run `python windows/route_audio.py test.wav` to test audio routing
4. Configure Discord to use "CABLE Input" as microphone
