"""Quick import-chain smoke test for local mode. Delete after use."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from src.tts_voice_clone import VoiceCloner
from src.tts_config import TTSConfig

cfg = TTSConfig(sample_rate=22050)
cloner = VoiceCloner(mode="local", config=cfg)
print("VoiceCloner import OK, mode:", cloner.mode)

# Confirm the model class is importable
from qwen_tts.inference.qwen3_tts_model import Qwen3TTSModel
print("Qwen3TTSModel import OK:", Qwen3TTSModel)
