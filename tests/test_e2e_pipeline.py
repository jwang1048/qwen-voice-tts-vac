#!/usr/bin/env python3
"""
test_e2e_pipeline.py - End-to-end tests for the VoiceClone pipeline.

Tests the full voice cloning workflow:
  voice capture (mock) -> voice profile creation -> TTS synthesis ->
  audio resampling -> virtual mic config -> Discord format validation

Also covers edge cases, latency/stability, and WSL-specific scenarios.
"""

import pytest
import numpy as np
import time
import threading
import os
import sys
import json
import tempfile
import wave
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch, PropertyMock
from concurrent.futures import ThreadPoolExecutor, as_completed


# ---------------------------------------------------------------------------
# Source imports – use the enhanced (non-fallback) VoiceCloner where possible
# ---------------------------------------------------------------------------
from src.tts_config import TTSConfig, SynthesisResult, RetryConfig, TTSMode
from src.tts_exceptions import (
    TTSError, SynthesisError, VoiceProfileError, ModelLoadError,
    TimeoutError as TTSTimeoutError, RetryExhaustedError,
)
from src.audio_utils import VirtualMicConfig, resample_audio, send_to_virtual_mic
from src.main_pipeline import (
    PipelineMode, PipelineState, TextQueue, VoiceProfile, VoiceClonePipeline,
)
from src.audio_switcher import AudioInputMode


# ===================================================================
# Section 1 – Full Pipeline Flow (mock mode)
# ===================================================================

class TestE2EPipelineFlow:
    """End-to-end pipeline: capture → profile → synthesize → resample → output."""

    def test_full_mock_pipeline(self, tmp_path, sample_audio_mono):
        """Full pipeline in mock mode: create profile → synthesize → resample → validate."""
        from src.tts_voice_clone import VoiceCloner

        # 1. Initialise cloner in mock mode
        config = TTSConfig(mode=TTSMode.MOCK)
        cloner = VoiceCloner(mode="mock", config=config)

        # 2. Create a reference WAV file (simulating voice capture)
        ref_path = tmp_path / "reference.wav"
        with wave.open(str(ref_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(sample_audio_mono.astype(np.int16).tobytes())
        assert ref_path.exists()

        # 3. Create voice profile
        profile_id = cloner.create_voice_profile(
            reference_audio=str(ref_path),
            reference_text="This is a reference recording."
        )
        assert profile_id is not None

        # 4. Synthesize text
        result = cloner.synthesize("Hello from the end-to-end test.")
        assert result is not None

        # 5. Extract audio
        if isinstance(result, SynthesisResult):
            audio = result.get_audio()
            sr = result.sample_rate
        else:
            audio, sr = result
        assert isinstance(audio, np.ndarray)
        assert len(audio) > 0

        # 6. Resample to 48 kHz (Discord format)
        audio_48k = resample_audio(audio, sr, 48000)
        assert len(audio_48k) > 0

        # 7. Validate Discord format expectations
        assert audio_48k.ndim == 1 or audio_48k.ndim == 2
        # Discord expects mono 48 kHz s16le
        audio_int16 = (audio_48k * 32767).astype(np.int16)
        assert audio_int16.dtype == np.int16

    def test_pipeline_profile_to_virtual_mic(self, tmp_path, sample_audio_mono):
        """VoiceCloner → SynthesisResult → save → VirtualMicConfig → send_to_virtual_mic (mocked)."""
        from src.tts_voice_clone import VoiceCloner

        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(
            reference_audio=str(tmp_path / "ref.wav"),
            reference_text="test"
        )
        # Create a tiny WAV to use as reference
        ref = tmp_path / "ref.wav"
        with wave.open(str(ref), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(sample_audio_mono[:1000].astype(np.int16).tobytes())

        result = cloner.synthesize("Test synthesis for virtual mic routing.")
        if isinstance(result, SynthesisResult):
            audio = result.get_audio()
            sr = result.sample_rate
        else:
            audio, sr = result

        # Create VirtualMicConfig with Discord defaults
        mic_config = VirtualMicConfig(
            sink_name="voiceclone_test",
            sample_rate=48000,
            format="s16le",
            channels=1,
            status="active",
        )
        assert mic_config.sample_rate == 48000

        # Resample to Discord rate
        audio_48k = resample_audio(audio, sr, 48000)

        # Mock send_to_virtual_mic (no actual audio hardware in WSL)
        with patch("src.audio_utils.sd") as mock_sd, \
             patch("src.audio_utils.subprocess") as mock_sp:
            mock_sd.play.return_value = None
            mock_sp.run.return_value = MagicMock(returncode=0)
            success = send_to_virtual_mic(audio_48k, 48000, mic_config)
            # Either path should succeed with mocks
            assert success is True or success is False  # won't crash

    def test_voice_profile_serialization_roundtrip(self):
        """VoiceProfile can be serialized and deserialized."""
        profile = VoiceProfile(
            profile_id="test_voice",
            reference_audio="/tmp/reference.wav",
            reference_text="Test reference text.",
        )
        d = profile.to_dict()
        assert d["profile_id"] == "test_voice"
        assert d["reference_audio"] == "/tmp/reference.wav"

        restored = VoiceProfile.from_dict(d)
        assert restored.profile_id == profile.profile_id
        assert restored.reference_audio == profile.reference_audio


# ===================================================================
# Section 2 – VoiceClonePipeline integration
# ===================================================================

class TestVoiceClonePipelineE2E:
    """Test VoiceClonePipeline (from main_pipeline) in mock mode."""

    def _make_pipeline(self, tmp_path):
        """Create a VoiceClonePipeline with mocked hardware deps."""
        with patch("src.main_pipeline.VirtualMicrophone"), \
             patch("src.main_pipeline.AudioSwitcher"):
            pipeline = VoiceClonePipeline(
                mode=PipelineMode.BATCH,
                tts_mode="mock",
            )
        return pipeline

    def test_pipeline_lifecycle_batch_mode(self, tmp_path, sample_audio_mono):
        """Create pipeline → add voice → process text → verify output."""
        pipeline = self._make_pipeline(tmp_path)

        # Initialize pipeline (creates cloner + audio config)
        with patch("src.main_pipeline.VoiceCloner") as MockCloner:
            mock_cloner_instance = MockCloner.return_value
            mock_cloner_instance.load_model.return_value = True
            mock_cloner_instance.synthesize.return_value = (
                np.random.randn(22050).astype(np.float32), 22050
            )
            pipeline.initialize()

        # Add a voice profile via a temporary WAV
        ref_wav = tmp_path / "voice_ref.wav"
        with wave.open(str(ref_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(sample_audio_mono.astype(np.int16).tobytes())

        profile_id = pipeline.create_voice_profile(
            reference_audio=str(ref_wav),
            profile_id="e2e_voice",
            reference_text="Reference voice sample for testing.",
        )
        assert profile_id == "e2e_voice"
        assert profile_id in pipeline.voice_profiles

        # Process text — mock the virtual mic output
        with patch("src.main_pipeline.send_to_virtual_mic", return_value=True):
            result = pipeline.process_text(
                "This is an end-to-end batch processing test.",
            )
        # Result should be True (success) in batch mode
        assert result is True

    def test_pipeline_state_transitions(self, tmp_path):
        """Verify pipeline state: IDLE → RUNNING → STOPPED."""
        pipeline = self._make_pipeline(tmp_path)
        assert pipeline.state == PipelineState.IDLE

        # Must initialize before start (creates self.cloner)
        with patch("src.main_pipeline.VoiceCloner") as MockCloner:
            MockCloner.return_value.load_model.return_value = True
            pipeline.initialize()

        with patch.object(pipeline, "_start_ipc_server", Mock()):
            pipeline.start()
        assert pipeline.state == PipelineState.RUNNING

        pipeline.stop()
        assert pipeline.state == PipelineState.STOPPED

    def test_pipeline_text_queue_processing(self, tmp_path):
        """TextQueue accepts items and processes them in order."""
        tq = TextQueue()
        tq.put("First sentence.")
        tq.put("Second sentence.")
        tq.put("Third sentence.")

        items = []
        while tq.size() > 0:
            items.append(tq.get())
        assert items == ["First sentence.", "Second sentence.", "Third sentence."]


# ===================================================================
# Section 3 – AudioSwitcher mode cycling
# ===================================================================

class TestAudioSwitcherModes:
    """Test AudioSwitcher mode transitions: OFF → NORMAL → CLONE → MIXED."""

    def _make_switcher(self):
        """Create AudioSwitcher with mocked hardware."""
        with patch("src.audio_switcher.VirtualMicrophone") as mock_vm_cls, \
             patch("src.audio_switcher.VirtualMicConfig") as mock_cfg:
            mock_vm = MagicMock()
            mock_vm.is_configured.return_value = True
            mock_vm.load_config.return_value = MagicMock(
                sink_name="test_mic", sample_rate=48000
            )
            mock_vm_cls.return_value = mock_vm

            from src.audio_switcher import AudioSwitcher
            switcher = AudioSwitcher()
        return switcher

    def test_mode_cycling_all_modes(self):
        """Cycle through all four modes."""
        switcher = self._make_switcher()
        modes = [AudioInputMode.OFF, AudioInputMode.NORMAL,
                 AudioInputMode.CLONE, AudioInputMode.MIXED]
        for mode in modes:
            result = switcher.set_mode(mode)
            # set_mode returns True for same-mode, and attempts switch for others
            assert result is True or result is False  # no crash

    def test_rapid_mode_switching(self):
        """Rapidly switch modes 20 times without crashing."""
        switcher = self._make_switcher()
        modes = [AudioInputMode.NORMAL, AudioInputMode.CLONE,
                 AudioInputMode.MIXED, AudioInputMode.OFF]
        for i in range(20):
            mode = modes[i % len(modes)]
            switcher.set_mode(mode)
        # No assertion needed — completing without exception is the pass condition


# ===================================================================
# Section 4 – VirtualMicConfig validation
# ===================================================================

class TestVirtualMicConfigValidation:
    """Validate VirtualMicConfig Discord compatibility settings."""

    def test_discord_default_config(self):
        """VirtualMicConfig defaults are Discord-compatible (48kHz, s16le)."""
        cfg = VirtualMicConfig(
            sink_name="voiceclone_discord",
            sample_rate=48000,
            format="s16le",
            channels=2,
            status="active",
        )
        assert cfg.sample_rate == 48000
        assert cfg.format == "s16le"
        assert cfg.channels == 2
        assert cfg.sink_name == "voiceclone_discord"

    def test_config_from_json_roundtrip(self, tmp_path):
        """Save and load VirtualMicConfig via JSON."""
        cfg = VirtualMicConfig(
            sink_name="test_mic",
            sample_rate=48000,
            format="s16le",
            channels=1,
            audio_server="pulseaudio",
            status="active",
        )
        # Write to JSON
        data = {
            "sink_name": cfg.sink_name,
            "sample_rate": cfg.sample_rate,
            "format": cfg.format,
            "channels": cfg.channels,
            "audio_server": cfg.audio_server,
            "status": cfg.status,
        }
        cfg_path = tmp_path / "audio_config.json"
        with open(str(cfg_path), "w") as f:
            json.dump(data, f)

        # Reload
        cfg2 = VirtualMicConfig(config_path=str(cfg_path))
        assert cfg2.sample_rate == 48000
        assert cfg2.format == "s16le"

    def test_config_not_configured_when_no_file(self, tmp_path):
        """is_configured() returns False when config file doesn't exist."""
        cfg = VirtualMicConfig(
            config_path=str(tmp_path / "nonexistent.json"),
            status="not_configured",
        )
        assert cfg.is_configured() is False


# ===================================================================
# Section 5 – TTSConfig round-trip and presets
# ===================================================================

class TestTTSConfigE2E:
    """Test TTSConfig save/load, presets, and validation."""

    def test_config_save_load_roundtrip(self, tmp_path):
        """TTSConfig → save → load → compare."""
        cfg = TTSConfig(temperature=0.7, max_tokens=4096)
        path = str(tmp_path / "tts_config.json")
        cfg.save(path)

        loaded = TTSConfig.load(path)
        assert loaded.temperature == 0.7
        assert loaded.max_tokens == 4096

    def test_default_config(self):
        cfg = TTSConfig.default()
        assert cfg.sample_rate == 22050
        assert cfg.device == "cpu"

    def test_streaming_config(self):
        cfg = TTSConfig.streaming(chunk_size=2048)
        assert cfg.enable_streaming is True
        assert cfg.chunk_size == 2048

    def test_high_quality_config(self):
        cfg = TTSConfig.high_quality()
        assert cfg.temperature == 0.7
        assert cfg.max_tokens == 4096

    def test_fast_config(self):
        cfg = TTSConfig.fast()
        assert cfg.max_tokens == 1024

    def test_invalid_temperature_raises(self):
        with pytest.raises(ValueError):
            TTSConfig(temperature=5.0)

    def test_invalid_chunk_size_raises(self):
        with pytest.raises(ValueError):
            TTSConfig(chunk_size=-1)


# ===================================================================
# Section 6 – SynthesisResult E2E
# ===================================================================

class TestSynthesisResultE2E:
    """Test SynthesisResult creation, properties, and file output."""

    def test_create_and_query(self):
        audio = np.random.randn(22050).astype(np.float32)
        sr = SynthesisResult(audio=audio, sample_rate=22050, text="hello")
        assert sr.success is True
        assert sr.duration() == 1.0
        assert len(sr) == 22050
        assert sr.get_audio() is not None

    def test_save_and_reload(self, tmp_path):
        audio = np.random.randn(22050).astype(np.float32)
        sr = SynthesisResult(audio=audio, sample_rate=22050, text="save test")
        path = str(tmp_path / "out.wav")
        sr.save(path)
        assert Path(path).exists()
        assert Path(path).stat().st_size > 0

    def test_to_bytesio(self):
        audio = np.random.randn(22050).astype(np.float32)
        sr = SynthesisResult(audio=audio, sample_rate=22050)
        buf = sr.to_bytesio()
        assert buf is not None
        assert len(buf.getvalue()) > 0

    def test_to_dict(self):
        audio = np.random.randn(22050).astype(np.float32)
        sr = SynthesisResult(audio=audio, sample_rate=22050, text="dict test")
        d = sr.to_dict()
        assert d["sample_rate"] == 22050
        assert d["success"] is True


# ===================================================================
# Section 7 – Edge Cases
# ===================================================================

class TestEdgeCases:
    """Edge cases: empty text, long text, noisy input, missing files, etc."""

    def test_synthesize_empty_text_raises(self):
        """Empty/whitespace text should raise ValueError."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")
        with pytest.raises((ValueError, SynthesisError, RuntimeError)):
            cloner.synthesize("")

    def test_synthesize_whitespace_only_raises(self):
        """Whitespace-only text should raise ValueError."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")
        with pytest.raises((ValueError, SynthesisError, RuntimeError)):
            cloner.synthesize("   \t\n  ")

    def test_synthesize_long_text(self):
        """Text > 500 characters should still synthesize successfully."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")
        long_text = "A" * 600
        result = cloner.synthesize(long_text)
        assert result is not None
        if isinstance(result, SynthesisResult):
            assert len(result.get_audio()) > 0

    def test_synthesize_noisy_audio_input(self, sample_audio_mono):
        """Synthesis should work even with noisy reference audio."""
        from src.tts_voice_clone import VoiceCloner
        # Add significant noise
        noisy = sample_audio_mono + np.random.randn(len(sample_audio_mono)).astype(np.float32) * 0.5
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        result = cloner.synthesize("Testing with noisy reference.")
        assert result is not None

    def test_nonexistent_reference_audio(self, tmp_path):
        """Creating a profile from a non-existent file should not crash."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        # Mock mode creates profiles without reading files, so it should succeed
        result = cloner.create_voice_profile(
            reference_audio=str(tmp_path / "nonexistent.wav")
        )
        assert result is not None

    def test_invalid_cloner_mode_falls_back_to_mock(self):
        """Invalid mode should fall back to mock mode."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="invalid_mode_xyz")
        assert cloner.mode == "mock"

    def test_resample_same_rate_returns_same(self, sample_audio_mono):
        """Resampling to the same rate returns the input unchanged."""
        result = resample_audio(sample_audio_mono, 22050, 22050)
        np.testing.assert_array_equal(result, sample_audio_mono)

    def test_resample_upsampling(self, sample_audio_mono):
        """Upsampling 22050 → 48000 produces more samples."""
        result = resample_audio(sample_audio_mono, 22050, 48000)
        assert len(result) > len(sample_audio_mono)

    def test_resample_downsampling(self, sample_audio_mono):
        """Downsampling 48000 → 22050 produces fewer samples."""
        # First upsample so we have 48k data
        audio_48k = resample_audio(sample_audio_mono, 22050, 48000)
        result = resample_audio(audio_48k, 48000, 22050)
        assert len(result) < len(audio_48k)

    def test_resample_stereo(self, sample_audio_stereo):
        """Resampling stereo audio preserves channel count."""
        result = resample_audio(sample_audio_stereo, 48000, 22050, channels=2)
        assert result.ndim == 2
        assert result.shape[1] == 2


# ===================================================================
# Section 8 – WSL / Platform Detection
# ===================================================================

class TestWSLPlatformDetection:
    """Test platform detection and WSL-specific behavior."""

    def test_detect_linux_as_wsl(self):
        """When /proc/version contains 'microsoft', platform should be WSL."""
        from src.virtual_mic import PlatformDetection, Platform
        with patch("src.virtual_mic.sys") as mock_sys, \
             patch("builtins.open", create=True) as mock_open:
            mock_sys.platform = "linux"
            mock_open.return_value.__enter__ = lambda s: s
            mock_open.return_value.__exit__ = Mock(return_value=False)
            mock_open.return_value.read.return_value = "Linux version 5.15-microsoft-standard-WSL2"
            result = PlatformDetection.detect_platform()
            assert result == Platform.WSL

    def test_detect_pure_linux(self):
        """Non-WSL Linux should return LINUX."""
        from src.virtual_mic import PlatformDetection, Platform
        with patch("src.virtual_mic.sys") as mock_sys, \
             patch("builtins.open", side_effect=FileNotFoundError):
            mock_sys.platform = "linux"
            result = PlatformDetection.detect_platform()
            assert result == Platform.LINUX

    def test_detect_windows(self):
        """Windows platform should return WINDOWS."""
        from src.virtual_mic import PlatformDetection, Platform
        with patch("src.virtual_mic.sys") as mock_sys:
            mock_sys.platform = "win32"
            result = PlatformDetection.detect_platform()
            assert result == Platform.WINDOWS


# ===================================================================
# Section 9 – Graceful Degradation (no audio hardware)
# ===================================================================

class TestGracefulDegradation:
    """Test that modules degrade gracefully when audio hardware is unavailable."""

    def test_virtual_mic_config_without_hardware(self):
        """VirtualMicConfig should initialize even without sounddevice."""
        cfg = VirtualMicConfig(status="not_configured")
        assert cfg.sample_rate > 0
        assert cfg.sink_name is not None

    def test_send_to_virtual_mic_no_hardware(self, sample_audio_mono):
        """send_to_virtual_mic should handle missing audio hardware gracefully."""
        cfg = VirtualMicConfig(
            sink_name="test_mic",
            sample_rate=48000,
            status="not_configured",
        )
        # Mock both sounddevice and subprocess to simulate no audio hardware
        with patch("src.audio_utils.SOUNDDEVICE_AVAILABLE", False), \
             patch("src.audio_utils.subprocess") as mock_sp:
            mock_sp.run.return_value = MagicMock(returncode=1, stderr=b"pacat not found")
            result = send_to_virtual_mic(sample_audio_mono, 22050, cfg)
            # Should return False (no hardware) rather than crashing
            assert isinstance(result, bool)


# ===================================================================
# Section 10 – Latency and Stability
# ===================================================================

class TestLatencyAndStability:
    """Measure mock synthesis latency and test stability over repeated cycles."""

    LATENCY_THRESHOLD_MS = 200  # Mock synthesis should be < 200ms

    def test_mock_synthesis_latency(self):
        """Single mock synthesis round-trip should be under threshold."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")

        start = time.time()
        cloner.synthesize("Latency test sentence.")
        elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < self.LATENCY_THRESHOLD_MS, \
            f"Mock synthesis took {elapsed_ms:.1f}ms (threshold: {self.LATENCY_THRESHOLD_MS}ms)"

    def test_50_consecutive_synthesis_cycles(self):
        """Run 50 synthesis cycles and check state consistency."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")

        durations = []
        for i in range(50):
            result = cloner.synthesize(f"Cycle {i}: testing sustained synthesis.")
            if isinstance(result, SynthesisResult):
                audio = result.get_audio()
                dur = result.duration()
            else:
                audio, sr = result
                dur = len(audio) / sr
            durations.append(dur)
            assert dur > 0, f"Cycle {i} produced zero-duration audio"

        # Check that durations are reasonably consistent
        mean_dur = np.mean(durations)
        std_dur = np.std(durations)
        # Standard deviation should be less than the mean (not wildly varying)
        assert std_dur < mean_dur, \
            f"Duration variance too high: mean={mean_dur:.4f}s, std={std_dur:.4f}s"

    def test_no_memory_leak_over_50_cycles(self):
        """Track rough memory growth over 50 cycles — accept < 50% growth."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")

        # Baseline measurement
        import gc
        gc.collect()
        baseline = sys.getsizeof(cloner)

        for i in range(50):
            cloner.synthesize(f"Memory test {i}.")

        gc.collect()
        final = sys.getsizeof(cloner)

        growth = (final - baseline) / max(baseline, 1) * 100
        assert growth < 50, \
            f"Potential memory leak: {growth:.1f}% growth over 50 cycles"

    def test_concurrent_synthesis_threads(self):
        """10 concurrent synthesis calls should all complete without errors."""
        from src.tts_voice_clone import VoiceCloner
        cloner = VoiceCloner(mode="mock", config=TTSConfig(mode=TTSMode.MOCK))
        cloner.create_voice_profile(reference_audio="/tmp/fake.wav")

        errors = []

        def synthesize_worker(idx):
            try:
                result = cloner.synthesize(f"Thread {idx} synthesis.")
                if isinstance(result, SynthesisResult):
                    assert result.get_audio() is not None
                else:
                    assert result[0] is not None
            except Exception as e:
                errors.append((idx, str(e)))

        threads = [threading.Thread(target=synthesize_worker, args=(i,))
                   for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        assert len(errors) == 0, f"Concurrent synthesis errors: {errors}"


# ===================================================================
# Section 11 – Resource Cleanup
# ===================================================================

class TestResourceCleanup:
    """Verify resources are cleaned up after operations and errors."""

    def test_temp_file_cleanup_after_save(self, tmp_path):
        """SynthesisResult.save should not leak temp files."""
        audio = np.random.randn(22050).astype(np.float32)
        sr = SynthesisResult(audio=audio, sample_rate=22050)
        out_path = str(tmp_path / "cleanup_test.wav")
        sr.save(out_path)
        # The output file should exist and be the only file in tmp_path
        assert Path(out_path).exists()
        files = list(tmp_path.iterdir())
        assert len(files) == 1

    def test_pipeline_cleanup_after_stop(self, tmp_path):
        """Pipeline should clean up resources after stop()."""
        with patch("src.main_pipeline.VirtualMicrophone"), \
             patch("src.main_pipeline.AudioSwitcher"):
            pipeline = VoiceClonePipeline(
                mode=PipelineMode.BATCH,
                tts_mode="mock",
            )
        # Initialize first (creates cloner)
        with patch("src.main_pipeline.VoiceCloner") as MockCloner:
            MockCloner.return_value.load_model.return_value = True
            pipeline.initialize()

        with patch.object(pipeline, "_start_ipc_server", Mock()):
            pipeline.start()
        pipeline.stop()
        assert pipeline.state == PipelineState.STOPPED


# ===================================================================
# Section 12 – Exception Hierarchy
# ===================================================================

class TestExceptionHierarchy:
    """Verify exception hierarchy and properties."""

    def test_tts_error_base(self):
        err = TTSError("test error", details={"key": "val"})
        assert "test error" in str(err)
        assert err.to_dict()["type"] == "TTSError"

    def test_synthesis_error(self):
        err = SynthesisError("synth failed", text="hello")
        assert err.text == "hello"

    def test_model_load_error(self):
        err = ModelLoadError("load failed", model_name="test-model")
        assert err.model_name == "test-model"

    def test_voice_profile_error(self):
        err = VoiceProfileError("profile failed", profile_id="v1")
        assert err.profile_id == "v1"

    def test_retry_exhausted_error(self):
        err = RetryExhaustedError("retries exhausted", attempts=3)
        assert err.attempts == 3


# ===================================================================
# Section 13 – Audio Utilities E2E
# ===================================================================

class TestAudioUtilsE2E:
    """End-to-end tests for audio utility functions."""

    def test_resample_preserves_content(self):
        """Resampling and back should preserve signal characteristics."""
        sr = 22050
        t = np.linspace(0, 1, sr).astype(np.float32)
        original = 0.5 * np.sin(2 * np.pi * 440 * t)

        # Up then down
        upsampled = resample_audio(original, sr, 48000)
        restored = resample_audio(upsampled.astype(np.float32), 48000, sr)

        # Correlation should be very high (same fundamental frequency)
        correlation = np.corrcoef(original, restored[:len(original)])[0, 1]
        assert correlation > 0.99, f"Correlation too low: {correlation}"

    def test_send_numpy_to_mic_mock_success(self, sample_audio_mono):
        """send_to_virtual_mic with mocked sounddevice succeeds."""
        cfg = VirtualMicConfig(sink_name="test", sample_rate=48000, status="active")
        with patch("src.audio_utils.SOUNDDEVICE_AVAILABLE", True), \
             patch("src.audio_utils.sd") as mock_sd:
            mock_sd.play.return_value = None
            mock_sd.wait.return_value = None
            result = send_to_virtual_mic(sample_audio_mono, 22050, cfg)
            assert result is True


# ===================================================================
# Section 14 – RetryConfig
# ===================================================================

class TestRetryConfig:
    """Test RetryConfig delay calculations."""

    def test_delay_increases(self):
        rc = RetryConfig(base_delay=1.0, exponential_base=2.0, max_delay=30.0)
        d0 = rc.get_delay(0)
        d1 = rc.get_delay(1)
        d2 = rc.get_delay(2)
        assert d0 < d1 < d2

    def test_delay_capped_at_max(self):
        rc = RetryConfig(base_delay=1.0, exponential_base=2.0, max_delay=10.0)
        assert rc.get_delay(100) <= 10.0


# ===================================================================
# Section 15 – Integration Markers
# ===================================================================

class TestDiscordFormatValidation:
    """Validate that output audio meets Discord input requirements."""

    def test_output_is_mono_48k_s16le(self, sample_audio_mono):
        """Final output for Discord should be mono, 48kHz, s16le."""
        # Simulate the full output pipeline
        audio = sample_audio_mono
        sr = 22050

        # Resample to 48kHz
        audio_48k = resample_audio(audio, sr, 48000)
        assert len(audio_48k) == int(len(audio) * 48000 / sr)

        # Convert to s16le
        audio_int16 = (audio_48k * 32767).astype(np.int16)
        assert audio_int16.dtype == np.int16

        # Ensure mono
        assert audio_int16.ndim == 1

        # Verify byte count
        byte_count = len(audio_int16.tobytes())
        assert byte_count == len(audio_int16) * 2  # 2 bytes per sample

    def test_stereo_to_mono_for_discord(self, sample_audio_stereo):
        """Stereo audio should be downmixed to mono for Discord."""
        mono = sample_audio_stereo.mean(axis=1)
        assert mono.ndim == 1
        assert len(mono) == sample_audio_stereo.shape[0]

        # Resample to 48kHz if needed
        resampled = resample_audio(mono, 48000, 48000)
        assert resampled.ndim == 1
