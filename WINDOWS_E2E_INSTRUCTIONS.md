# Windows E2E Testing Instructions for User

## Blocker Identified

**Issue**: Windows binary execution is blocked from WSL2 (Exec format error)
**Impact**: Cannot execute Windows Python scripts or create Windows virtual environment from within WSL

## Solution: User Must Run Commands from Native Windows PowerShell

Since you want to perform E2E testing on Windows, you need to open a **native Windows PowerShell** or **Command Prompt** session and run the commands directly. Do NOT run these from WSL2.

---

## Step-by-Step Instructions (Run from Native Windows PowerShell)

### Step 1: Create Windows Virtual Environment

Open **Windows PowerShell** (not WSL) as follows:
- Press `Win + R`, type `powershell`, press Enter
- OR right-click Start menu → Windows PowerShell

Then run:

```powershell
# Navigate to project directory
cd C:\Users\fromt\Documents\projects\voiceclone

# Create Windows virtual environment
python -m venv venv_windows

# Activate the virtual environment
.\venv_windows\Scripts\Activate.ps1

# If you get a permission error, run this first:
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# Install the package in editable mode
pip install -e .
```

**Verification**: You should see `(venv_windows)` in your PowerShell prompt.

---

### Step 2: Verify VB-Cable Installation

```powershell
# Check if VB-Cable is installed
Get-PnpDevice | Where-Object {$_.FriendlyName -like '*VB-Audio*'}
```

**Expected Output**: Should show "VB-Audio Virtual Cable" device

**If Missing**: Download and install from https://vb-audio.com/Cable/
- Run the installer as Administrator
- Restart your computer

---

### Step 3: Test Windows Audio Infrastructure

```powershell
# Check virtual microphone status (from Windows venv)
python src/virtual_mic.py status
```

**Expected Output**:
```
Platform: windows
Strategy: windows_vbcable
✓ Windows VB-Cable is accessible
Virtual Microphone Status:
============================================================
platform: windows
strategy: windows_vbcable
device_created: True/False
configured: True/False
```

---

### Step 4: Create Virtual Microphone

```powershell
# Create virtual microphone
python src/virtual_mic.py create

# Verify status
python windows\status.py
# OR
python src/virtual_mic.py status
```

**Expected Output**: "Virtual Microphone: ACTIVE" or "READY"

---

### Step 5: Verify Dependencies

```powershell
# List installed packages
pip list
```

**Check for these packages**:
- sounddevice
- soundfile
- numpy
- requests
- httpx
- dashscope
- scipy
- pydub

**If missing**: Install individually:
```powershell
pip install sounddevice soundfile numpy requests httpx dashscope scipy pydub
```

---

### Step 6: Test Voice Recording

```powershell
# Record 15 seconds of voice
python src\record_voice.py --duration 15 --output test_voice.wav
```

**Follow prompts**:
- Speak clearly into your microphone
- Countdown: 3... 2... 1...
- Recording: 🎙️ RECORDING... (15s)
- ✓ Recording complete!

**Verification**:
```powershell
# Check file was created
dir test_voice.wav
# Play to test quality
start test_voice.wav
```

---

### Step 7: Create Voice Clone Profile

**First, create a transcript file with exactly what you said:**

Open Notepad and save as `transcript.txt`:
```
Hello, this is my voice sample for voice cloning. I am speaking clearly and naturally to ensure good results. This sample will be used to create my AI voice clone.
```

**Then create the voice profile**:

```powershell
# Local mode (requires GPU for speed, more private)
python src\tts_voice_clone.py --mode local --create-profile test_voice.wav --ref-text "Hello, this is my voice sample for voice cloning. I am speaking clearly and naturally to ensure good results. This sample will be used to create my AI voice clone."

# OR Cloud mode (faster, requires API key)
python src\tts_voice_clone.py --mode cloud --create-profile test_voice.wav
```

**Test the clone**:
```powershell
python src\tts_voice_clone.py --mode local --synthesize "This is a test of my cloned voice." --output test_output.wav

# Play to verify
start test_output.wav
```

---

### Step 8: Configure Discord

**From Discord (running natively on Windows):**

1. Open Discord
2. Click **Settings** (gear icon, bottom-left)
3. Navigate to **Voice & Video**
4. Under **Input Device**, select: **"CABLE Output (VB-Audio Virtual Cable)"**
5. Set **Input Volume** to **100%**
6. Click **"Let's Check"** to verify microphone detection
7. You should see the green microphone indicator light up

---

### Step 9: Run E2E Pipeline Test

**From PowerShell (with venv activated):**

```powershell
# Start the main pipeline in batch mode
python src\main_pipeline.py --mode batch
```

**You'll enter interactive mode**:
```
BATCH MODE - Type text and press Enter
============================================================
Commands:
  <text>       - Type text to synthesize
  :quit        - Exit batch mode
  :status      - Show pipeline status
  :voices      - List available voices
  :switch <id> - Switch voice profile
  :mic <mode>  - Switch mic mode (normal/clone/mixed/off)
============================================================

voiceclone> Hello Discord, this is my cloned voice!
```

**Type a test message** and press Enter:
```
voiceclone> Hello Discord, this is my cloned voice speaking to you!
```

**Expected Result**:
- ✓ Text processed and sent to virtual microphone
- ✓ Audio plays through VB-Cable
- ✓ If you're in a Discord voice channel, your cloned voice speaks

---

### Step 10: Verify End-to-End in Discord

1. **Join a Discord voice channel** while pipeline is running
2. **Type your message** in the PowerShell prompt:
   ```
   voiceclone> Hey everyone! This is my AI cloned voice in Discord!
   ```
3. **Your cloned voice should speak** in the Discord channel
4. **Friends in the channel should hear** your cloned voice clearly

---

## Troubleshooting Common Windows Issues

### Issue: "Activate.ps1 cannot be loaded because running scripts is disabled"
**Solution**:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Issue: VB-Cable not found
**Solution**:
1. Reinstall VB-Cable as Administrator
2. Restart computer
3. Check Device Manager → Sound, video and game controllers

### Issue: "No module named 'sounddevice'"
**Solution**:
```powershell
pip install sounddevice
```

### Issue: Virtual mic doesn't appear in Discord
**Solution**:
1. Restart Discord (Settings → Log Out → Log In)
2. Verify virtual mic status: `python src/virtual_mic.py status`
3. Check Windows Sound Settings → ensure "CABLE Input" and "CABLE Output" appear

### Issue: High latency (delay)
**Solution**:
1. Use cloud mode instead of local mode (faster inference)
2. Ensure you have good internet connection
3. For local mode, use GPU acceleration if available

---

## Success Indicators

✅ Windows virtual environment created and activated
✅ VB-Cable driver installed and detected
✅ Virtual microphone created and ACTIVE
✅ All Python dependencies installed
✅ Voice sample recorded successfully
✅ Voice clone profile created
✅ Test synthesis sounds like your voice
✅ Discord detects virtual microphone
✅ Text messages are synthesized and routed to Discord
✅ Friends hear your cloned voice in Discord

---

## Quick Reference Commands

```powershell
# Activate environment
.\venv_windows\Scripts\Activate.ps1

# Check virtual mic status
python src/virtual_mic.py status

# Record voice
python src/record_voice.py --duration 15 --output my_voice.wav

# Create voice clone
python src/tts_voice_clone.py --mode local --create-profile my_voice.wav --ref-text "your transcript"

# Test synthesis
python src/tts_voice_clone.py --mode local --synthesize "Test message" --output test.wav

# Start pipeline
python src/main_pipeline.py --mode batch
```

---

## Important Notes

1. **Always activate the venv** before running any commands: `.\venv_windows\Scripts\Activate.ps1`
2. **Run from Windows PowerShell, NOT WSL** - audio only works natively on Windows
3. **Keep the pipeline running** while chatting in Discord
4. **Switch mic modes** with `:mic clone` (virtual) or `:mic normal` (physical microphone)

**Total Setup Time**: 20-30 minutes
**Ongoing Usage**: Type messages in PowerShell → cloned voice speaks in Discord
