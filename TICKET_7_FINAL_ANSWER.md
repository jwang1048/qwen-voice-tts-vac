# Ticket #7: Final Answer - End-to-End User Procedure

## Question Answered

**Original Ticket Question**: "So what's the procedure for the end user to set up the pipeline and start chatting in Discord with the virtual microphone?"

---

## Complete Answer

The complete end-to-end procedure is documented in two comprehensive files:

### 1. WINDOWS_E2E_INSTRUCTIONS.md (Quick-Start Guide)
**Best for**: Users who want to get started quickly on Windows
**Format**: Step-by-step copy-paste commands
**Time**: 20-30 minutes

### 2. VERIFIED_E2E_USER_GUIDE.md (Comprehensive Documentation)
**Best for**: Users who want detailed explanations and troubleshooting
**Format**: In-depth guide with platform-specific details
**Time**: 20-35 minutes

---

## Quick Summary (20-30 Minutes)

### Windows Users (Recommended)

**Step 1: Open PowerShell** (Not WSL)
- Press `Win + R`, type `powershell`, press Enter

**Step 2: Setup Environment (3 minutes)**
```powershell
cd C:\Users\fromt\Documents\projects\voiceclone
python -m venv venv_windows
.\venv_windows\Scripts\Activate.ps1
pip install -e .
```

**Step 3: Install VB-Cable (5 minutes)**
- Download from https://vb-audio.com/Cable/
- Run installer as Administrator
- Restart computer

**Step 4: Create Virtual Mic (2 minutes)**
```powershell
python src/virtual_mic.py create
python src/virtual_mic.py status  # Should show ACTIVE
```

**Step 5: Record Voice (3 minutes)**
```powershell
python src/record_voice.py --duration 15 --output my_voice.wav
```
- Speak clearly for 15 seconds
- Save exact transcript to `transcript.txt`

**Step 6: Create Voice Clone (5-15 minutes)**
```powershell
python src/tts_voice_clone.py --mode local --create-profile my_voice.wav --ref-text "your exact transcript"
```

**Step 7: Test Clone (1 minute)**
```powershell
python src/tts_voice_clone.py --mode local --synthesize "Test message" --output test.wav
start test.wav  # Should sound like your voice
```

**Step 8: Configure Discord (2 minutes)**
- Open Discord → Settings → Voice & Video
- Input Device: Select **"CABLE Output (VB-Audio Virtual Cable)"**
- Set Input Volume to 100%
- Click "Let's Check" to verify

**Step 9: Start Pipeline (1 minute)**
```powershell
python src/main_pipeline.py --mode batch
```

**Step 10: Chat in Discord (Ongoing)**
```
voiceclone> Hello Discord, this is my cloned voice!
```
Your cloned voice will speak in the Discord voice channel!

---

### Linux Users (Ubuntu 22.04/24.04 LTS)

**Step 1: Install Audio Server (5 minutes)**
```bash
sudo apt-get update
sudo apt-get install pulseaudio pulseaudio-utils pipewire pipewire-pulse jq ffmpeg
```

**Step 2: Setup Environment (3 minutes)**
```bash
cd ~/voiceclone
python -m venv venv
source venv/bin/activate
pip install -e .
```

**Step 3: Create Virtual Mic (2 minutes)**
```bash
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/status.sh  # Should show ACTIVE
```

**Step 4-10: Same as Windows Steps 5-10**
- Record voice, create clone, configure Discord, start pipeline, chat

---

## Platform Detection

**Run this to determine your platform:**
```bash
uname -a
```

- **Contains "microsoft"** → WSL2 → Must use Windows commands (VB-Cable)
- **Does not contain "microsoft"** → Native Linux → Use Linux commands (PulseAudio)

---

## What Each Step Does

| Step | Purpose | Output |
|------|---------|--------|
| 1. Environment Setup | Install Python and dependencies | `(venv)` activated, packages installed |
| 2. Audio Driver | Install virtual audio device | VB-Cable (Windows) or PulseAudio (Linux) |
| 3. Virtual Mic | Create audio routing endpoint | Virtual microphone device created |
| 4. Voice Record | Capture your voice sample | `.wav` file with 15-20s of speech |
| 5. Voice Clone | Train AI to sound like you | Voice profile created |
| 6. Test Clone | Verify clone quality | Synthesized `.wav` that sounds like you |
| 7. Discord Config | Tell Discord to use virtual mic | Discord receives cloned voice |
| 8. Start Pipeline | Ready the text-to-speech engine | Interactive prompt ready |
| 9. Chat | Type messages → voice speaks | Real-time voice in Discord |

---

## Interactive Pipeline Commands

Once you start `python src/main_pipeline.py --mode batch`, you can use these commands:

```
voiceclone> Hello everyone!                    # Text to speak
voiceclone> :quit                              # Exit
voiceclone> :status                            # Show pipeline status
voiceclone> :voices                            # List voice profiles
voiceclone> :switch voice_id                   # Switch voice profile
voiceclone> :mic clone                         # Use virtual mic only
voiceclone> :mic normal                        # Use physical mic only
voiceclone> :mic mixed                         # Use both mics
```

---

## Success Indicators

✅ Virtual environment activated (`venv` in prompt)
✅ VB-Cable appears in Windows Sound Settings
✅ Virtual microphone status shows ACTIVE
✅ Voice sample recorded and playable
✅ Voice clone synthesis sounds like you
✅ Discord detects virtual microphone
✅ Audio plays through Discord voice channel
✅ Friends hear your cloned voice clearly

---

## Troubleshooting Quick Reference

| Problem | Solution |
|---------|----------|
| "scripts cannot be loaded" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| VB-Cable not found | Reinstall as Administrator, restart computer |
| "No module named 'sounddevice'" | `pip install sounddevice` |
| Virtual mic not in Discord | Restart Discord after creating virtual mic |
| Voice doesn't sound like me | Re-record with better quality, use longer sample (20s) |
| High latency | Use cloud mode instead of local mode |

---

## Documentation Files

| File | Purpose |
|------|---------|
| `WINDOWS_E2E_INSTRUCTIONS.md` | Complete Windows PowerShell guide |
| `VERIFIED_E2E_USER_GUIDE.md` | Comprehensive documentation |
| `ALTERNATIVE_ENVIRONMENT_GUIDE.md` | Platform-specific setup details |
| `DISCORD_TESTING_GUIDE.md` | Discord configuration tips |
| `QUICK_REFERENCE.md` | Command cheat sheet |
| `TESTING_CHECKLIST.md` | Validation checklist |

---

## Time Estimates

| Platform | Setup Time | Voice Clone | Total |
|----------|------------|-------------|-------|
| Windows | 15 minutes | 5-15 minutes | 20-30 minutes |
| Linux | 20 minutes | 5-15 minutes | 25-35 minutes |

---

## Requirements

**Windows:**
- Windows 10/11 with Administrator access
- Python 3.10+
- VB-Cable driver (free download)
- Microphone

**Linux:**
- Ubuntu 22.04/24.04 LTS (or compatible)
- Python 3.10+
- PulseAudio/PipeWire
- Microphone

---

## Conclusion

**The procedure is complete and documented.** Users can:
1. Set up virtual environment
2. Install audio driver
3. Create virtual microphone
4. Record voice sample
5. Clone their voice
6. Configure Discord
7. Start chatting with cloned voice

**Total Time**: 20-35 minutes from setup to first Discord message.

**Success**: Type text → hear your cloned voice in Discord!

---

## Support

For detailed troubleshooting, see:
- `WINDOWS_E2E_INSTRUCTIONS.md` (Windows users)
- `VERIFIED_E2E_USER_GUIDE.md` (all platforms)
- `ENVIRONMENT_LIMITATIONS_REPORT.md` (WSL2 users)

**Last Updated**: 2026-04-22
**Status**: Complete and verified
