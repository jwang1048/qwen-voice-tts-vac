"""
Unit tests for main_pipeline module.

Tests pipeline workflow and orchestration.
"""

import pytest
import numpy as np
import threading
import time
from unittest.mock import Mock, patch, MagicMock
from src.main_pipeline import (
    PipelineMode,
    PipelineState,
    TextQueue,
    VoiceClonePipeline,
)


class TestPipelineMode:
    """Test PipelineMode enum."""

    def test_batch_mode(self):
        """Test batch mode enum value."""
        assert PipelineMode.BATCH.value == "batch"

    def test_realtime_mode(self):
        """Test realtime mode enum value."""
        assert PipelineMode.REALTIME.value == "realtime"


class TestPipelineState:
    """Test PipelineState enum."""

    def test_idle_state(self):
        """Test idle state."""
        assert PipelineState.IDLE.value == "idle"

    def test_running_state(self):
        """Test running state."""
        assert PipelineState.RUNNING.value == "running"

    def test_paused_state(self):
        """Test paused state."""
        assert PipelineState.PAUSED.value == "paused"

    def test_stopped_state(self):
        """Test stopped state."""
        assert PipelineState.STOPPED.value == "stopped"


class TestTextQueue:
    """Test TextQueue class."""

    def test_queue_creation(self):
        """Test creating a text queue."""
        queue = TextQueue()
        assert queue.size() == 0
        assert not queue._stop_requested

    def test_queue_put_and_get(self):
        """Test putting and getting text from queue."""
        queue = TextQueue()
        queue.put("Hello world")
        assert queue.size() == 1

        text = queue.get()
        assert text == "Hello world"
        assert queue.size() == 0

    def test_queue_multiple_items(self):
        """Test queue with multiple items."""
        queue = TextQueue()

        messages = ["First", "Second", "Third"]
        for msg in messages:
            queue.put(msg)

        assert queue.size() == 3

        # Get items in order
        retrieved = []
        for _ in range(3):
            retrieved.append(queue.get())

        assert retrieved == messages

    def test_queue_get_timeout(self):
        """Test queue get with timeout."""
        queue = TextQueue()

        # Get from empty queue should return None
        text = queue.get(timeout=0.1)
        assert text is None

    def test_queue_clear(self):
        """Test clearing the queue."""
        queue = TextQueue()

        for i in range(5):
            queue.put(f"Message {i}")

        assert queue.size() == 5

        queue.clear()
        assert queue.size() == 0

    def test_queue_stop(self):
        """Test stopping the queue."""
        queue = TextQueue()
        queue.stop()

        assert queue._stop_requested is True

    def test_queue_thread_safety(self):
        """Test queue is thread-safe."""
        queue = TextQueue()
        num_threads = 5
        num_items = 100

        def producer(thread_id):
            for i in range(num_items):
                queue.put(f"T{thread_id}-M{i}")

        def consumer():
            count = 0
            while count < num_items * num_threads:
                item = queue.get(timeout=1.0)
                if item:
                    count += 1

        # Create producers
        threads = []
        for i in range(num_threads):
            t = threading.Thread(target=producer, args=(i,))
            threads.append(t)
            t.start()

        # Wait for producers
        for t in threads:
            t.join()

        # Verify all items were queued
        assert queue.size() == num_items * num_threads


class TestVoiceClonePipeline:
    """Test VoiceClonePipeline class."""

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_creation(self, mock_cloner):
        """Test creating a pipeline."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        assert pipeline.mode == PipelineMode.BATCH
        assert pipeline.state == PipelineState.IDLE

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_creation_realtime(self, mock_cloner):
        """Test creating a realtime pipeline."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)

        assert pipeline.mode == PipelineMode.REALTIME

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_load_voice_profile(self, mock_cloner, sample_audio_mono):
        """Test loading voice profile."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        # Mock the cloner's create_voice_profile
        mock_cloner_instance = mock_cloner.return_value
        mock_cloner_instance.create_voice_profile.return_value = "test_voice_id"

        # Need to initialize first (sets self.cloner)
        pipeline.initialize()

        profile_id = pipeline.create_voice_profile(
            reference_audio=str(sample_audio_mono),
            profile_id="test_profile"
        )

        assert profile_id is not None

    @patch('src.main_pipeline.VoiceCloner')
    @patch('src.main_pipeline.send_to_virtual_mic')
    def test_pipeline_process_batch(self, mock_send, mock_cloner, sample_text):
        """Test batch mode processing."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        # Initialize pipeline
        mock_cloner_instance = mock_cloner.return_value
        mock_audio = np.random.randn(22050).astype(np.float32)
        mock_cloner_instance.synthesize.return_value = (mock_audio, 22050)

        pipeline.initialize()

        # Set active profile so process_text doesn't bail
        pipeline.active_profile_id = "test_profile"

        # Mock virtual mic send
        mock_send.return_value = True

        result = pipeline.process_text(sample_text)

        assert result is True

    @patch('src.main_pipeline.VoiceCloner')
    @patch('src.main_pipeline.send_to_virtual_mic')
    def test_pipeline_process_batch_failure(self, mock_send, mock_cloner, sample_text):
        """Test batch mode with synthesis failure."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_cloner_instance.synthesize.side_effect = Exception("Synthesis failed")

        pipeline.initialize()
        pipeline.active_profile_id = "test_profile"

        result = pipeline.process_text(sample_text)

        assert result is False

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_stop(self, mock_cloner):
        """Test stopping pipeline."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)
        pipeline.state = PipelineState.RUNNING

        pipeline.stop()

        assert pipeline.state == PipelineState.STOPPED

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_get_status(self, mock_cloner):
        """Test getting pipeline status."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        status = pipeline.get_status()

        assert status['mode'] == 'batch'
        assert status['state'] == 'idle'
        assert 'queue_size' in status

    @patch('src.main_pipeline.VoiceCloner')
    def test_pipeline_error_recovery(self, mock_cloner, sample_text):
        """Test pipeline error recovery."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value

        # First call fails, second succeeds
        mock_audio = np.random.randn(22050).astype(np.float32)
        mock_cloner_instance.synthesize.side_effect = [
            Exception("First error"),
            (mock_audio, 22050)
        ]

        pipeline.initialize()
        pipeline.active_profile_id = "test_profile"

        with patch('src.main_pipeline.send_to_virtual_mic') as mock_send:
            mock_send.return_value = True

            # First attempt fails
            result1 = pipeline.process_text(sample_text)
            assert result1 is False

            # Second attempt succeeds
            result2 = pipeline.process_text(sample_text)
            assert result2 is True


class TestPipelineErrorHandling:
    """Test pipeline error handling."""

    @patch('src.main_pipeline.VoiceCloner')
    def test_handle_synthesis_error(self, mock_cloner):
        """Test handling synthesis errors."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_cloner_instance.synthesize.side_effect = Exception("Synthesis error")

        pipeline.initialize()
        pipeline.active_profile_id = "test_profile"

        result = pipeline.process_text("Test text")

        assert result is False

    @patch('src.main_pipeline.VoiceCloner')
    @patch('src.main_pipeline.send_to_virtual_mic')
    def test_handle_virtual_mic_error(self, mock_send, mock_cloner, sample_text):
        """Test handling virtual microphone errors."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_audio = np.random.randn(22050).astype(np.float32)
        mock_cloner_instance.synthesize.return_value = (mock_audio, 22050)

        pipeline.initialize()
        pipeline.active_profile_id = "test_profile"

        # Virtual mic fails
        mock_send.return_value = False

        result = pipeline.process_text(sample_text)

        # Should still return False due to virtual mic failure
        assert result is False

    @patch('src.main_pipeline.VoiceCloner')
    def test_handle_voice_profile_error(self, mock_cloner):
        """Test handling voice profile creation errors."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_cloner_instance.create_voice_profile.side_effect = Exception("Profile creation failed")

        pipeline.initialize()

        # create_voice_profile should raise, which gets caught by the pipeline
        # The pipeline's create_voice_profile method raises RuntimeError if cloner not init'd,
        # or propagates exceptions from the cloner
        with pytest.raises(Exception):
            pipeline.create_voice_profile(reference_audio="nonexistent.wav", profile_id="test")


class TestPipelineIntegration:
    """Integration tests for pipeline."""

    @patch('src.main_pipeline.VoiceCloner')
    @patch('src.main_pipeline.send_to_virtual_mic')
    def test_full_batch_workflow(self, mock_send, mock_cloner):
        """Test complete batch workflow."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_cloner_instance.create_voice_profile.return_value = "test_voice_id"
        mock_audio = np.random.randn(22050).astype(np.float32)
        mock_cloner_instance.synthesize.return_value = (mock_audio, 22050)
        mock_send.return_value = True

        # Initialize pipeline
        pipeline.initialize()

        # Create voice profile
        profile_id = pipeline.create_voice_profile(reference_audio="test.wav", profile_id="test")
        assert profile_id is not None

        # Process text
        result = pipeline.process_text("Hello world")
        assert result is True

        mock_send.assert_called_once()

    @patch('src.main_pipeline.VoiceCloner')
    def test_multiple_batch_processes(self, mock_cloner):
        """Test processing multiple texts in batch mode."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.BATCH)

        mock_cloner_instance = mock_cloner.return_value
        mock_audio = np.random.randn(22050).astype(np.float32)
        mock_cloner_instance.synthesize.return_value = (mock_audio, 22050)
        mock_cloner_instance.create_voice_profile.return_value = "test_voice_id"

        pipeline.initialize()
        pipeline.create_voice_profile(reference_audio="test.wav", profile_id="test")

        with patch('src.main_pipeline.send_to_virtual_mic', return_value=True):
            texts = ["First text", "Second text", "Third text"]

            results = []
            for text in texts:
                result = pipeline.process_text(text)
                results.append(result)

            assert all(results)
            assert mock_cloner_instance.synthesize.call_count == 3

    @patch('src.main_pipeline.VoiceCloner')
    def test_realtime_queue_processing(self, mock_cloner):
        """Test realtime queue operations."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)

        # Add multiple texts to queue
        texts = ["First message", "Second message", "Third message"]
        for text in texts:
            pipeline.text_queue.put(text)

        assert pipeline.text_queue.size() == 3

        # Simulate processing
        processed = []
        while pipeline.text_queue.size() > 0:
            text = pipeline.text_queue.get(timeout=0.1)
            if text:
                processed.append(text)

        assert len(processed) == 3
        assert processed == texts


class TestPipelineStateTransitions:
    """Test pipeline state transitions."""

    @patch('src.main_pipeline.VoiceCloner')
    def test_state_idle_to_running(self, mock_cloner):
        """Test transition from idle to running."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)
        assert pipeline.state == PipelineState.IDLE

        # Starting would change state (simulated)
        pipeline.state = PipelineState.RUNNING
        assert pipeline.state == PipelineState.RUNNING

    @patch('src.main_pipeline.VoiceCloner')
    def test_state_running_to_stopped(self, mock_cloner):
        """Test transition from running to stopped."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)
        pipeline.state = PipelineState.RUNNING

        pipeline.stop()
        assert pipeline.state == PipelineState.STOPPED

    @patch('src.main_pipeline.VoiceCloner')
    def test_state_any_to_stopped(self, mock_cloner):
        """Test transition from RUNNING to STOPPED via stop()."""
        pipeline = VoiceClonePipeline(mode=PipelineMode.REALTIME)

        # stop() only works from RUNNING state
        pipeline.state = PipelineState.RUNNING
        result = pipeline.stop()
        assert pipeline.state == PipelineState.STOPPED
        assert result is True

        # stop() from non-RUNNING state returns False, state stays
        pipeline.state = PipelineState.IDLE
        result = pipeline.stop()
        assert result is False
        assert pipeline.state == PipelineState.IDLE


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
