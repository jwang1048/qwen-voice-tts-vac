"""
Audio Buffer and Streaming Utilities

Provides utilities for handling audio data as streams and buffers,
supporting both synchronous and streaming TTS output.
"""

import numpy as np
import io
from typing import Generator, Optional, Union, Tuple

# Import from same package
try:
    from .tts_exceptions import AudioBufferError
except ImportError:
    # For backwards compatibility with direct imports
    AudioBufferError = Exception


class AudioBuffer:
    """
    Thread-safe audio buffer for streaming TTS output.

    Supports chunk-based audio generation and retrieval.
    """

    def __init__(
        self,
        sample_rate: int = 22050,
        chunk_size: int = 1024,
        max_buffer_size: Optional[int] = None
    ):
        """
        Initialize audio buffer.

        Args:
            sample_rate: Audio sample rate in Hz
            chunk_size: Size of audio chunks in samples
            max_buffer_size: Maximum buffer size in samples (None = unlimited)
        """
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.max_buffer_size = max_buffer_size

        self._buffer: np.ndarray = np.array([], dtype=np.float32)
        self._write_pos = 0
        self._read_pos = 0
        self._complete = False

    def write(self, audio: np.ndarray) -> int:
        """
        Write audio data to buffer.

        Args:
            audio: Audio samples to write

        Returns:
            Number of samples written

        Raises:
            AudioBufferError: If buffer is full
        """
        samples = len(audio)

        # Check max buffer size
        if self.max_buffer_size:
            current_size = len(self._buffer)
            if current_size + samples > self.max_buffer_size:
                raise AudioBufferError(
                    f"Buffer full: {current_size + samples} > {self.max_buffer_size}",
                    buffer_size=self.max_buffer_size
                )

        # Append to buffer
        self._buffer = np.concatenate([self._buffer, audio])
        self._write_pos += samples

        return samples

    def read(self, num_samples: Optional[int] = None) -> np.ndarray:
        """
        Read audio data from buffer.

        Args:
            num_samples: Number of samples to read (None = read all available)

        Returns:
            Audio samples as numpy array

        Raises:
            AudioBufferError: If buffer is empty and not complete
        """
        available = len(self._buffer)

        if available == 0:
            if self._complete:
                return np.array([], dtype=np.float32)
            raise AudioBufferError("Buffer is empty and stream not complete")

        # Determine how much to read
        to_read = num_samples if num_samples else available
        to_read = min(to_read, available)

        # Extract samples
        result = self._buffer[:to_read].copy()
        self._buffer = self._buffer[to_read:]
        self._read_pos += to_read

        return result

    def read_chunk(self) -> Optional[np.ndarray]:
        """
        Read one chunk of audio data.

        Returns:
            Chunk of audio samples, or None if no data available

        Raises:
            AudioBufferError: If stream is complete and buffer is empty
        """
        if len(self._buffer) == 0:
            if self._complete:
                return None
            return None

        # Read up to chunk_size
        return self.read(min(self.chunk_size, len(self._buffer)))

    def peek(self, num_samples: int) -> np.ndarray:
        """
        Peek at audio data without removing from buffer.

        Args:
            num_samples: Number of samples to peek

        Returns:
            Audio samples
        """
        available = len(self._buffer)
        return self._buffer[:min(num_samples, available)].copy()

    def mark_complete(self):
        """Mark the stream as complete (no more data will be written)."""
        self._complete = True

    def is_complete(self) -> bool:
        """Check if stream is complete."""
        return self._complete and len(self._buffer) == 0

    def is_empty(self) -> bool:
        """Check if buffer is empty."""
        return len(self._buffer) == 0

    def available(self) -> int:
        """Get number of samples available to read."""
        return len(self._buffer)

    def duration(self) -> float:
        """Get available audio duration in seconds."""
        return self.available() / self.sample_rate

    def clear(self):
        """Clear the buffer."""
        self._buffer = np.array([], dtype=np.float32)
        self._write_pos = 0
        self._read_pos = 0

    def __len__(self) -> int:
        """Get buffer size in samples."""
        return len(self._buffer)


class AudioStream:
    """
    Streaming audio generator for TTS output.

    Yields audio chunks as they are generated.
    """

    def __init__(
        self,
        audio_generator: Generator[np.ndarray, None, None],
        sample_rate: int = 22050,
        chunk_size: int = 1024
    ):
        """
        Initialize audio stream.

        Args:
            audio_generator: Generator yielding audio chunks
            sample_rate: Audio sample rate in Hz
            chunk_size: Output chunk size in samples
        """
        self.audio_generator = audio_generator
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self._buffer = np.array([], dtype=np.float32)
        self._generator_complete = False

    def __iter__(self):
        """Iterate over audio chunks."""
        return self

    def __next__(self) -> np.ndarray:
        """
        Get next audio chunk.

        Returns:
            Audio chunk of size chunk_size (or smaller for last chunk)

        Raises:
            StopIteration: When stream is complete
        """
        while len(self._buffer) < self.chunk_size:
            try:
                # Get next chunk from generator
                chunk = next(self.audio_generator)
                self._buffer = np.concatenate([self._buffer, chunk])
            except StopIteration:
                # Generator complete
                self._generator_complete = True
                break

        # Check if we have data to return
        if len(self._buffer) == 0:
            raise StopIteration

        # Return chunk (may be smaller for last chunk)
        chunk_size = min(self.chunk_size, len(self._buffer))
        result = self._buffer[:chunk_size].copy()
        self._buffer = self._buffer[chunk_size:]

        return result

    def read_all(self) -> np.ndarray:
        """
        Read all remaining audio from stream.

        Returns:
            Complete audio as numpy array
        """
        # Read all from generator
        if not self._generator_complete:
            for chunk in self.audio_generator:
                self._buffer = np.concatenate([self._buffer, chunk])

        # Return remaining buffer
        result = self._buffer.copy()
        self._buffer = np.array([], dtype=np.float32)
        return result

    def to_bytesio(self) -> io.BytesIO:
        """
        Convert stream to BytesIO buffer.

        Returns:
            BytesIO object containing WAV format audio
        """
        import soundfile as sf

        # Read all audio
        audio = self.read_all()

        # Write to BytesIO
        buffer = io.BytesIO()
        sf.write(buffer, audio, self.sample_rate, format='WAV')
        buffer.seek(0)

        return buffer


def convert_to_stream(
    audio: np.ndarray,
    sample_rate: int,
    chunk_size: int = 1024
) -> AudioStream:
    """
    Convert numpy array to audio stream.

    Args:
        audio: Audio samples
        sample_rate: Audio sample rate in Hz
        chunk_size: Output chunk size in samples

    Returns:
        AudioStream object
    """
    def audio_generator():
        """Yield audio in chunks."""
        for i in range(0, len(audio), chunk_size):
            yield audio[i:i + chunk_size]

    return AudioStream(audio_generator(), sample_rate, chunk_size)


def convert_to_bytesio(
    audio: np.ndarray,
    sample_rate: int,
    format: str = 'WAV'
) -> io.BytesIO:
    """
    Convert numpy array to BytesIO buffer.

    Args:
        audio: Audio samples
        sample_rate: Audio sample rate in Hz
        format: Audio format (WAV, FLAC, etc.)

    Returns:
        BytesIO object containing audio data
    """
    try:
        import soundfile as sf

        buffer = io.BytesIO()
        sf.write(buffer, audio, sample_rate, format=format)
        buffer.seek(0)

        return buffer

    except ImportError:
        # Fallback to wave module for WAV
        if format.upper() != 'WAV':
            raise AudioBufferError(
                f"Format '{format}' requires soundfile library"
            )

        import wave
        import struct

        # Convert to int16
        audio_int16 = (audio * 32767).astype(np.int16)

        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())

        buffer.seek(0)
        return buffer


def split_audio_chunks(
    audio: np.ndarray,
    chunk_duration: float,
    sample_rate: int
) -> Generator[np.ndarray, None, None]:
    """
    Split audio into chunks by duration.

    Args:
        audio: Audio samples
        chunk_duration: Chunk duration in seconds
        sample_rate: Audio sample rate in Hz

    Yields:
        Audio chunks
    """
    chunk_size = int(chunk_duration * sample_rate)

    for i in range(0, len(audio), chunk_size):
        yield audio[i:i + chunk_size]


def merge_audio_chunks(
    chunks: Generator[np.ndarray, None, None]
) -> np.ndarray:
    """
    Merge audio chunks into single array.

    Args:
        chunks: Generator yielding audio chunks

    Returns:
        Merged audio array
    """
    result = []
    for chunk in chunks:
        result.append(chunk)

    if not result:
        return np.array([], dtype=np.float32)

    return np.concatenate(result)
