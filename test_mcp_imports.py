"""Quick smoke test for MCP server imports and basic functionality."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent, CallToolResult
print("1. MCP SDK imports OK")

from src.tts_voice_clone import VoiceCloner
from src.tts_config import TTSConfig, SynthesisResult
from src.audio_utils import send_numpy_to_mic, VirtualMicConfig
print("2. VoiceClone imports OK")

import json
config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config', 'pipeline_config.json')
with open(config_path) as f:
    config = json.load(f)
profiles = config.get('voice_profiles', [])
print(f"3. Loaded {len(profiles)} profiles")

# Test mock synthesis
cloner = VoiceCloner(mode='mock', config=TTSConfig())
cloner.load_model()
result = cloner.synthesize(text="Test")
if isinstance(result, SynthesisResult):
    audio, sr = result.audio, result.sample_rate
else:
    audio, sr = result
print(f"4. Mock synthesis OK: {len(audio)} samples at {sr} Hz ({len(audio)/sr:.2f}s)")

print("\nAll checks passed - MCP server ready to start")
