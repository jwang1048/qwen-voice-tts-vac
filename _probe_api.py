"""Probe script - inspect the real qwen_tts API. Delete after use."""
import inspect
from qwen_tts.inference.qwen3_tts_model import Qwen3TTSModel

print("=== from_pretrained ===")
print(inspect.signature(Qwen3TTSModel.from_pretrained))
print()
print("=== create_voice_clone_prompt ===")
print(inspect.signature(Qwen3TTSModel.create_voice_clone_prompt))
print()
print("=== generate_voice_clone ===")
print(inspect.signature(Qwen3TTSModel.generate_voice_clone))
print()
print("=== generate_custom_voice (if exists) ===")
if hasattr(Qwen3TTSModel, "generate_custom_voice"):
    print(inspect.signature(Qwen3TTSModel.generate_custom_voice))
else:
    print("  (not present)")
