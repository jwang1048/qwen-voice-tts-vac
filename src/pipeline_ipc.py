#!/usr/bin/env python3
"""
pipeline_ipc.py - Inter-Process Communication for VoiceClone pipeline

Provides Unix socket-based IPC for communicating with a running pipeline
instance (e.g., sending text synthesis requests from CLI to daemon).
"""

import os
import sys
import socket
import json
import threading
import time
from typing import Optional, Callable, Dict, Any
from pathlib import Path

# Import TTS exceptions if available
try:
    from src.tts_exceptions import IPCError
    TTS_EXCEPTIONS_AVAILABLE = True
except ImportError:
    TTS_EXCEPTIONS_AVAILABLE = False
    IPCError = Exception


class IPCRequest:
    """IPC request message."""
    
    def __init__(self, request_type: str, data: Dict[str, Any] = None):
        """
        Initialize IPC request.
        
        Args:
            request_type: Type of request (speak, status, switch_voice, etc.)
            data: Request-specific data
        """
        self.request_type = request_type
        self.data = data or {}
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'request_type': self.request_type,
            'data': self.data,
            'timestamp': self.timestamp
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IPCRequest':
        """Create from dictionary."""
        request = cls(data['request_type'], data.get('data', {}))
        request.timestamp = data.get('timestamp', time.time())
        return request
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_json(cls, json_str: str) -> 'IPCRequest':
        """Create from JSON string."""
        return cls.from_dict(json.loads(json_str))


class IPCResponse:
    """IPC response message."""
    
    def __init__(self, success: bool, data: Dict[str, Any] = None, error: str = None):
        """
        Initialize IPC response.
        
        Args:
            success: Whether the request was successful
            data: Response-specific data
            error: Error message if unsuccessful
        """
        self.success = success
        self.data = data or {}
        self.error = error
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'success': self.success,
            'data': self.data,
            'error': self.error,
            'timestamp': self.timestamp
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IPCResponse':
        """Create from dictionary."""
        response = cls(
            data['success'],
            data.get('data', {}),
            data.get('error')
        )
        response.timestamp = data.get('timestamp', time.time())
        return response
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_json(cls, json_str: str) -> 'IPCResponse':
        """Create from JSON string."""
        return cls.from_dict(json.loads(json_str))


class IPCServer:
    """IPC server for receiving requests from CLI."""
    
    def __init__(self, socket_path: str, request_handler: Callable[[IPCRequest], IPCResponse]):
        """
        Initialize IPC server.
        
        Args:
            socket_path: Path to Unix socket file
            request_handler: Callback function to handle requests
        """
        self.socket_path = socket_path
        self.request_handler = request_handler
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.server_thread: Optional[threading.Thread] = None
    
    def start(self) -> bool:
        """
        Start IPC server in background thread.
        
        Returns:
            True if successful, False otherwise
        """
        if self.running:
            print("IPC server already running")
            return False
        
        try:
            # Remove existing socket file if it exists
            if os.path.exists(self.socket_path):
                os.unlink(self.socket_path)
            
            # Create Unix socket
            self.server_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.server_socket.bind(self.socket_path)
            self.server_socket.listen(5)
            self.server_socket.settimeout(1.0)  # Non-blocking with timeout
            
            self.running = True
            
            # Start server thread
            self.server_thread = threading.Thread(target=self._server_loop, daemon=True)
            self.server_thread.start()
            
            print(f"IPC server started on {self.socket_path}")
            return True
            
        except Exception as e:
            print(f"Failed to start IPC server: {e}")
            if TTS_EXCEPTIONS_AVAILABLE:
                raise IPCError(f"Failed to start IPC server", socket_path=self.socket_path, operation="bind") from e
            else:
                raise Exception(f"Failed to start IPC server: {e}") from e
    
    def stop(self):
        """Stop IPC server."""
        if not self.running:
            return
        
        self.running = False
        
        # Close server socket
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception as e:
                print(f"Error closing server socket: {e}")
        
        # Wait for server thread
        if self.server_thread and self.server_thread.is_alive():
            self.server_thread.join(timeout=2)
        
        # Remove socket file
        try:
            if os.path.exists(self.socket_path):
                os.unlink(self.socket_path)
        except Exception as e:
            print(f"Error removing socket file: {e}")
        
        print("IPC server stopped")
    
    def _server_loop(self):
        """Server thread main loop."""
        while self.running:
            try:
                # Accept connection (with timeout)
                try:
                    client_socket, _ = self.server_socket.accept()
                except socket.timeout:
                    continue
                
                # Handle request in separate thread
                threading.Thread(
                    target=self._handle_client,
                    args=(client_socket,),
                    daemon=True
                ).start()
                
            except Exception as e:
                if self.running:
                    print(f"Error in server loop: {e}")
    
    def _handle_client(self, client_socket: socket.socket):
        """Handle client connection."""
        try:
            # Receive request
            data = client_socket.recv(4096)
            if not data:
                return
            
            # Parse request
            request = IPCRequest.from_json(data.decode('utf-8'))
            
            # Handle request
            response = self.request_handler(request)
            
            # Send response
            client_socket.sendall(response.to_json().encode('utf-8'))
            
        except Exception as e:
            print(f"Error handling client: {e}")
            try:
                error_response = IPCResponse(success=False, error=str(e))
                client_socket.sendall(error_response.to_json().encode('utf-8'))
            except:
                pass
        finally:
            try:
                client_socket.close()
            except:
                pass


class IPCClient:
    """IPC client for sending requests to server."""
    
    def __init__(self, socket_path: str, timeout: float = 5.0):
        """
        Initialize IPC client.
        
        Args:
            socket_path: Path to Unix socket file
            timeout: Connection timeout in seconds
        """
        self.socket_path = socket_path
        self.timeout = timeout
    
    def send_request(self, request: IPCRequest) -> IPCResponse:
        """
        Send request to IPC server and wait for response.
        
        Args:
            request: IPC request to send
            
        Returns:
            IPC response from server
        """
        client_socket = None
        try:
            # Create socket
            client_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client_socket.settimeout(self.timeout)
            
            # Connect to server
            client_socket.connect(self.socket_path)
            
            # Send request
            client_socket.sendall(request.to_json().encode('utf-8'))
            
            # Receive response
            data = client_socket.recv(4096)
            if not data:
                raise Exception("No response from server")
            
            # Parse response
            response = IPCResponse.from_json(data.decode('utf-8'))
            return response
            
        except Exception as e:
            if TTS_EXCEPTIONS_AVAILABLE:
                raise IPCError(
                    f"Failed to send IPC request: {e}",
                    socket_path=self.socket_path,
                    operation="send"
                ) from e
            else:
                raise Exception(f"Failed to send IPC request: {e}") from e
        finally:
            if client_socket:
                try:
                    client_socket.close()
                except:
                    pass
    
    def speak(self, text: str, language: str = "English") -> IPCResponse:
        """
        Send speak request to pipeline.
        
        Args:
            text: Text to synthesize
            language: Language for synthesis
            
        Returns:
            IPC response
        """
        request = IPCRequest('speak', {'text': text, 'language': language})
        return self.send_request(request)
    
    def status(self) -> IPCResponse:
        """
        Request pipeline status.
        
        Returns:
            IPC response with status data
        """
        request = IPCRequest('status', {})
        return self.send_request(request)
    
    def switch_voice(self, profile_id: str) -> IPCResponse:
        """
        Request voice profile switch.
        
        Args:
            profile_id: Voice profile ID to switch to
            
        Returns:
            IPC response
        """
        request = IPCRequest('switch_voice', {'profile_id': profile_id})
        return self.send_request(request)


def get_default_socket_path() -> str:
    """Get default IPC socket path."""
    # Use temp directory for socket
    tmp_dir = Path("/tmp")
    return str(tmp_dir / "voiceclone_ipc.sock")


def send_ipc_request(socket_path: str, request_type: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Convenience function to send IPC request.
    
    Args:
        socket_path: Path to Unix socket
        request_type: Type of request
        data: Request data
        
    Returns:
        Response data dictionary
    """
    client = IPCClient(socket_path)
    request = IPCRequest(request_type, data)
    response = client.send_request(request)
    
    if not response.success:
        raise Exception(f"IPC request failed: {response.error}")
    
    return response.data
