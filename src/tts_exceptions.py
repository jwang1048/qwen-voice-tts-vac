#!/usr/bin/env python3
"""
tts_exceptions.py - Custom exception hierarchy for TTS operations

Provides structured exception handling for TTS-related errors
including API errors, network issues, model loading failures, etc.
"""


class TTSError(Exception):
    """Base exception for all TTS-related errors."""

    # Flag to control whether details are included in string representation
    _include_details_in_str = False

    def __init__(self, message: str, details: dict = None):
        """
        Initialize TTS error.

        Args:
            message: Error message
            details: Additional error details (optional)
        """
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def __str__(self) -> str:
        """String representation of error."""
        if self._include_details_in_str and self.details:
            return f"{self.message} - Details: {self.details}"
        return self.message
    
    def to_dict(self) -> dict:
        """Convert exception to dictionary."""
        return {
            'type': self.__class__.__name__,
            'message': self.message,
            'details': self.details
        }


class APIError(TTSError):
    """Exception for API-related errors (cloud API, service failures)."""
    
    def __init__(self, message: str, status_code: int = None, response: str = None):
        """
        Initialize API error.
        
        Args:
            message: Error message
            status_code: HTTP status code (if applicable)
            response: Response body (if applicable)
        """
        details = {}
        if status_code is not None:
            details['status_code'] = status_code
        if response:
            details['response'] = response
        
        super().__init__(message, details)
        self.status_code = status_code
        self.response = response


class NetworkError(TTSError):
    """Exception for network-related errors (connection failures, timeouts)."""

    def __init__(self, message: str, url: str = None, timeout: float = None, endpoint: str = None):
        """
        Initialize network error.

        Args:
            message: Error message
            url: URL that failed (if applicable)
            timeout: Timeout value (if applicable)
            endpoint: Endpoint that failed (if applicable)
        """
        details = {}
        if url:
            details['url'] = url
        if timeout:
            details['timeout'] = timeout
        if endpoint:
            details['endpoint'] = endpoint

        super().__init__(message, details)
        self.url = url
        self.timeout = timeout
        self.endpoint = endpoint


class ModelLoadError(TTSError):
    """Exception for model loading errors."""
    
    def __init__(self, message: str, model_name: str = None, device: str = None):
        """
        Initialize model load error.
        
        Args:
            message: Error message
            model_name: Name of model that failed to load
            device: Device that failed
        """
        details = {}
        if model_name:
            details['model_name'] = model_name
        if device:
            details['device'] = device
        
        super().__init__(message, details)
        self.model_name = model_name
        self.device = device


class VoiceProfileError(TTSError):
    """Exception for voice profile creation/management errors."""
    
    def __init__(self, message: str, profile_id: str = None, audio_file: str = None):
        """
        Initialize voice profile error.
        
        Args:
            message: Error message
            profile_id: Profile ID (if applicable)
            audio_file: Reference audio file (if applicable)
        """
        details = {}
        if profile_id:
            details['profile_id'] = profile_id
        if audio_file:
            details['audio_file'] = audio_file
        
        super().__init__(message, details)
        self.profile_id = profile_id
        self.audio_file = audio_file


class SynthesisError(TTSError):
    """Exception for speech synthesis errors."""

    def __init__(self, message: str, text: str = None, language: str = None):
        """
        Initialize synthesis error.

        Args:
            message: Error message
            text: Text that failed to synthesize
            language: Language being used
        """
        details = {}
        if text:
            details['text_preview'] = text[:100] + ('...' if len(text) > 100 else '')
        if language:
            details['language'] = language

        super().__init__(message, details)
        self.text = text
        self.language = language


class TimeoutError(TTSError):
    """Exception for operation timeouts."""

    def __init__(self, message: str, operation: str = None, timeout: float = None, timeout_seconds: float = None):
        """
        Initialize timeout error.

        Args:
            message: Error message
            operation: Operation that timed out
            timeout: Timeout duration in seconds (legacy)
            timeout_seconds: Timeout duration in seconds
        """
        details = {}
        if operation:
            details['operation'] = operation
        if timeout_seconds:
            details['timeout_seconds'] = timeout_seconds
        elif timeout:
            details['timeout'] = timeout

        super().__init__(message, details)
        self.operation = operation
        self.timeout = timeout_seconds if timeout_seconds is not None else timeout


class RetryExhaustedError(TTSError):
    """Exception when retry attempts are exhausted."""
    
    def __init__(self, message: str, attempts: int = None, last_error: Exception = None):
        """
        Initialize retry exhausted error.
        
        Args:
            message: Error message
            attempts: Number of retry attempts
            last_error: Last error that caused retry to stop
        """
        details = {}
        if attempts:
            details['attempts'] = attempts
        if last_error:
            details['last_error'] = str(last_error)
        
        super().__init__(message, details)
        self.attempts = attempts
        self.last_error = last_error


class AudioOutputError(TTSError):
    """Exception for audio output errors (virtual mic, playback failures)."""
    
    def __init__(self, message: str, device: str = None, sample_rate: int = None):
        """
        Initialize audio output error.
        
        Args:
            message: Error message
            device: Output device name
            sample_rate: Sample rate that failed
        """
        details = {}
        if device:
            details['device'] = device
        if sample_rate:
            details['sample_rate'] = sample_rate
        
        super().__init__(message, details)
        self.device = device
        self.sample_rate = sample_rate


class IPCError(TTSError):
    """Exception for IPC communication errors."""

    def __init__(self, message: str, socket_path: str = None, operation: str = None):
        """
        Initialize IPC error.

        Args:
            message: Error message
            socket_path: Socket path (if applicable)
            operation: Operation that failed (connect, send, receive)
        """
        details = {}
        if socket_path:
            details['socket_path'] = socket_path
        if operation:
            details['operation'] = operation

        super().__init__(message, details)
        self.socket_path = socket_path
        self.operation = operation


class AudioBufferError(TTSError):
    """Exception for audio buffer errors."""

    def __init__(self, message: str, buffer_size: int = None, operation: str = None):
        """
        Initialize audio buffer error.

        Args:
            message: Error message
            buffer_size: Buffer size (if applicable)
            operation: Operation that failed (write, read, peek)
        """
        details = {}
        if buffer_size:
            details['buffer_size'] = buffer_size
        if operation:
            details['operation'] = operation

        super().__init__(message, details)
        self.buffer_size = buffer_size
        self.operation = operation
