"""Quick test for the MCP server — sends an MCP initialize request via SSE."""
import asyncio
import json
import httpx


async def test_mcp():
    base_url = "http://127.0.0.1:8765"
    
    async with httpx.AsyncClient(timeout=30) as client:
        # 1. Connect to SSE endpoint and get the session
        print("Connecting to SSE endpoint...")
        async with client.stream("GET", f"{base_url}/sse") as resp:
            print(f"SSE status: {resp.status_code}")
            
            # Read the first SSE event to get the endpoint URL
            endpoint_url = None
            async for line in resp.aiter_lines():
                print(f"SSE line: {line}")
                if line.startswith("data:"):
                    data = line[5:].strip()
                    if data.startswith("/") or "messages" in data:
                        endpoint_url = data
                        break
                if line.startswith("event:"):
                    continue
                if line == "":
                    continue
            
            print(f"Message endpoint: {endpoint_url}")
            
            if not endpoint_url:
                print("ERROR: Could not determine message endpoint from SSE stream")
                # Try posting directly to /messages/
                endpoint_url = "/messages/"
            
            # 2. Send an MCP initialize request
            init_request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {
                        "name": "test-client",
                        "version": "1.0.0"
                    }
                }
            }
            
            post_url = f"{base_url}{endpoint_url}" if endpoint_url.startswith("/") else endpoint_url
            print(f"Posting to: {post_url}")
            
            post_resp = await client.post(
                post_url,
                json=init_request,
                headers={"Content-Type": "application/json"}
            )
            print(f"POST status: {post_resp.status_code}")
            print(f"POST response: {post_resp.text[:500]}")


if __name__ == "__main__":
    asyncio.run(test_mcp())
