#!/usr/bin/env python3
"""
VoiceClone CLI - Main entry point

Usage:
    python voiceclone.py start --mode batch
    python voiceclone.py speak "Hello world"
    python voiceclone.py status
"""

import sys
import os

# Add src directory to path
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from src.cli import main

if __name__ == '__main__':
    sys.exit(main())
