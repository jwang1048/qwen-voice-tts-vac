"""Full MCP protocol test using sseclient-py for proper SSE parsing."""
import asyncio
import json
import threading
import time
import requests
import httpx


BASE_URL = "http://127.0.0.1:8765"


def test_mcp():
    # Use requests + threading to handle SSE properly
    # 1. Open SSE connection in a thread, collect events
    received_events = []
    stop_reading = threading.Event()
    endpoint_url = [None]
    
    def sse_reader():
        resp = requests.get(f"{BASE_URL}/sse", stream=True, timeout=30)
        for line in resp.iter_lines(decode_unicode=True):
            if stop_reading.is_set():
                break
            if line:
                print(f"  [SSE] {line}")
                if line.startswith("data:") and "messages" in line:
                    endpoint_url[0] = line[5:].strip()
                if line.startswith("data:") and not "messages" in line:
                    try:
                        data = json.loads(line[5:].strip())
                        received_events.append(data)
                    except json.JSONDecodeError:
                        pass
    
    reader_thread = threading.Thread(target=sse_reader, daemon=True)
    reader_thread.start()
    
    # Wait for endpoint URL
    for _ in range(50):
        if endpoint_url[0]:
            break
        time.sleep(0.1)
    
    assert endpoint_url[0], "Failed to get SSE endpoint URL"
    post_url = f"{BASE_URL}{endpoint_url[0]}"
    print(f"Endpoint: {post_url}")
    
    # 2. Initialize
    print("\n" + "=" * 60)
    print("STEP 1: Initialize MCP session")
    print("=" * 60)
    r = requests.post(post_url, json={
        "jsonrpc": "2.0", "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1.0.0"}
        }
    })
    print(f"POST status: {r.status_code}")
    time.sleep(1)
    
    # Send initialized notification
    requests.post(post_url, json={
        "jsonrpc": "2.0",
        "method": "notifications/initialized"
    })
    time.sleep(0.5)
    
    if received_events:
        print(f"Received events: {json.dumps(received_events[-1], indent=2)[:500]}")
    
    # 3. Call list_profiles
    print("\n" + "=" * 60)
    print("STEP 2: Call list_profiles")
    print("=" * 60)
    r = requests.post(post_url, json={
        "jsonrpc": "2.0", "id": 2,
        "method": "tools/call",
        "params": {"name": "list_profiles", "arguments": {}}
    })
    print(f"POST status: {r.status_code}")
    time.sleep(2)
    
    # Find the list_profiles result
    for evt in received_events:
        if isinstance(evt, dict) and evt.get("id") == 2:
            contents = evt.get("result", {}).get("content", [])
            for c in contents:
                print(c.get("text", ""))
    
    # 4. Call generate_wav
    print("\n" + "=" * 60)
    print("STEP 3: Call generate_wav (mock mode)")
    print("=" * 60)
    r = requests.post(post_url, json={
        "jsonrpc": "2.0", "id": 3,
        "method": "tools/call",
        "params": {
            "name": "generate_wav",
            "arguments": {
                "text": "Hello from MCP!",
                "output": "mcp_test_output.wav",
                "profile": "test_mock",
                "mode": "mock"
            }
        }
    })
    print(f"POST status: {r.status_code}")
    time.sleep(2)
    
    for evt in received_events:
        if isinstance(evt, dict) and evt.get("id") == 3:
            contents = evt.get("result", {}).get("content", [])
            for c in contents:
                print(c.get("text", ""))
    
    # 5. Call speak (routes to VB-Cable)
    print("\n" + "=" * 60)
    print("STEP 4: Call speak (routes to VB-Cable)")
    print("=" * 60)
    r = requests.post(post_url, json={
        "jsonrpc": "2.0", "id": 4,
        "method": "tools/call",
        "params": {
            "name": "speak",
            "arguments": {
                "text": "Testing voice output through VB-Cable!",
                "profile": "test_mock",
                "mode": "mock"
            }
        }
    })
    print(f"POST status: {r.status_code}")
    time.sleep(2)
    
    for evt in received_events:
        if isinstance(evt, dict) and evt.get("id") == 4:
            contents = evt.get("result", {}).get("content", [])
            for c in contents:
                print(c.get("text", ""))
    
    stop_reading.set()
    
    print("\n" + "=" * 60)
    print("ALL STEPS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    test_mcp()
