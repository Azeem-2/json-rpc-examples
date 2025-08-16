#!/usr/bin/env python3
"""
JSON-RPC 2.0 over HTTP Transport
Simple implementation showing how JSON-RPC works over HTTP
"""

import json
import http.server
import http.client
import urllib.parse
from typing import Any, Dict, List, Union

# ============= HTTP SERVER IMPLEMENTATION =============

class JsonRpcHttpHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler for JSON-RPC"""
    
    def do_POST(self):
        """Handle POST requests containing JSON-RPC calls"""
        
        # Only accept requests to /jsonrpc endpoint
        if self.path != '/jsonrpc':
            self.send_error(404, "Not Found")
            return
            
        # Check Content-Type
        content_type = self.headers.get('Content-Type', '')
        if not content_type.startswith('application/json'):
            self.send_error(400, "Content-Type must be application/json")
            return
            
        # Read request body
        content_length = int(self.headers.get('Content-Length', 0))
        request_body = self.rfile.read(content_length).decode('utf-8')
        
        # Process JSON-RPC request
        response_body = self.server.jsonrpc_server.process_request(request_body)
        
        # Send response
        if response_body:  # Not a notification
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(response_body)))
            self.end_headers()
            self.wfile.write(response_body.encode('utf-8'))
        else:  # Notification - return 204 No Content
            self.send_response(204)
            self.end_headers()
            
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[HTTP] {self.address_string()} - {format % args}")


class JsonRpcHttpServer:
    """HTTP Server for JSON-RPC"""
    
    def __init__(self, host='127.0.0.1', port=8080):
        self.host = host
        self.port = port
        self.methods = {}
        
    def register_function(self, func, name=None):
        """Register a function to be callable via RPC"""
        if name is None:
            name = func.__name__
        self.methods[name] = func
        print(f"[Server] Registered method: {name}")
        
    def process_request(self, request_str: str) -> str:
        """Process JSON-RPC request and return response"""
        try:
            request = json.loads(request_str)
        except json.JSONDecodeError:
            error_response = {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32700,
                    "message": "Parse error"
                },
                "id": None
            }
            return json.dumps(error_response)
            
        # Handle batch requests
        if isinstance(request, list):
            responses = []
            for req in request:
                resp = self._handle_single_request(req)
                if resp:
                    responses.append(resp)
            return json.dumps(responses) if responses else ""
        else:
            response = self._handle_single_request(request)
            return json.dumps(response) if response else ""
            
    def _handle_single_request(self, request: Dict) -> Union[Dict, None]:
        """Handle a single JSON-RPC request"""
        
        # Validate request
        if not isinstance(request, dict):
            return None
            
        if request.get("jsonrpc") != "2.0":
            return {
                "jsonrpc": "2.0",
                "error": {
                    "code": -32600,
                    "message": "Invalid Request"
                },
                "id": request.get("id")
            }
            
        method = request.get("method")
        params = request.get("params", [])
        req_id = request.get("id")
        
        # Check if notification
        is_notification = "id" not in request
        
        # Check method exists
        if method not in self.methods:
            if not is_notification:
                return {
                    "jsonrpc": "2.0",
                    "error": {
                        "code": -32601,
                        "message": "Method not found"
                    },
                    "id": req_id
                }
            return None
            
        # Execute method
        try:
            func = self.methods[method]
            if isinstance(params, list):
                result = func(*params)
            elif isinstance(params, dict):
                result = func(**params)
            else:
                result = func()
                
            if not is_notification:
                return {
                    "jsonrpc": "2.0",
                    "result": result,
                    "id": req_id
                }
        except Exception as e:
            if not is_notification:
                return {
                    "jsonrpc": "2.0",
                    "error": {
                        "code": -32603,
                        "message": "Internal error",
                        "data": str(e)
                    },
                    "id": req_id
                }
                
        return None
        
    def serve(self):
        """Start the HTTP server"""
        # Create HTTP server
        server_address = (self.host, self.port)
        httpd = http.server.HTTPServer(server_address, JsonRpcHttpHandler)
        httpd.jsonrpc_server = self  # Attach JSON-RPC server to HTTP server
        
        print(f"[Server] JSON-RPC HTTP Server listening on http://{self.host}:{self.port}/jsonrpc")
        print("[Server] Press Ctrl+C to stop")
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[Server] Shutting down...")
            httpd.shutdown()


# ============= HTTP CLIENT IMPLEMENTATION =============

class JsonRpcHttpClient:
    """HTTP Client for JSON-RPC"""
    
    def __init__(self, url):
        """Initialize client with server URL"""
        parsed = urllib.parse.urlparse(url)
        self.host = parsed.hostname
        self.port = parsed.port or 80
        self.path = parsed.path or '/jsonrpc'
        self._id_counter = 0
        
    def call(self, method: str, params: Union[List, Dict, None] = None) -> Any:
        """Call a remote method"""
        
        # Build request
        self._id_counter += 1
        request = {
            "jsonrpc": "2.0",
            "method": method,
            "id": self._id_counter
        }
        
        if params is not None:
            request["params"] = params
            
        # Send HTTP request
        conn = http.client.HTTPConnection(self.host, self.port)
        
        try:
            request_body = json.dumps(request)
            headers = {
                'Content-Type': 'application/json',
                'Content-Length': str(len(request_body))
            }
            
            print(f"[Client] Sending: {request_body}")
            conn.request("POST", self.path, request_body, headers)
            
            # Get response
            response = conn.getresponse()
            response_body = response.read().decode('utf-8')
            
            if response.status != 200:
                raise Exception(f"HTTP {response.status}: {response.reason}")
                
            print(f"[Client] Received: {response_body}")
            
            # Parse JSON-RPC response
            result = json.loads(response_body)
            
            if "error" in result:
                error = result["error"]
                raise Exception(f"RPC Error {error['code']}: {error['message']}")
                
            return result.get("result")
            
        finally:
            conn.close()
            
    def notify(self, method: str, params: Union[List, Dict, None] = None):
        """Send a notification (no response expected)"""
        
        # Build notification (no id)
        notification = {
            "jsonrpc": "2.0",
            "method": method
        }
        
        if params is not None:
            notification["params"] = params
            
        # Send HTTP request
        conn = http.client.HTTPConnection(self.host, self.port)
        
        try:
            request_body = json.dumps(notification)
            headers = {
                'Content-Type': 'application/json',
                'Content-Length': str(len(request_body))
            }
            
            print(f"[Client] Sending notification: {request_body}")
            conn.request("POST", self.path, request_body, headers)
            
            # For notifications, we expect 204 No Content
            response = conn.getresponse()
            response.read()  # Consume response body if any
            
            if response.status not in (200, 204):
                raise Exception(f"HTTP {response.status}: {response.reason}")
                
            print("[Client] Notification sent")
            
        finally:
            conn.close()
            
    def batch(self, requests: List[Dict]) -> List[Dict]:
        """Send a batch of requests"""
        
        # Add JSON-RPC version and IDs
        for req in requests:
            req["jsonrpc"] = "2.0"
            if "id" not in req and "method" in req:
                self._id_counter += 1
                req["id"] = self._id_counter
                
        # Send HTTP request
        conn = http.client.HTTPConnection(self.host, self.port)
        
        try:
            request_body = json.dumps(requests)
            headers = {
                'Content-Type': 'application/json',
                'Content-Length': str(len(request_body))
            }
            
            print(f"[Client] Sending batch: {request_body}")
            conn.request("POST", self.path, request_body, headers)
            
            # Get response
            response = conn.getresponse()
            response_body = response.read().decode('utf-8')
            
            if response.status == 204:  # All were notifications
                return []
                
            if response.status != 200:
                raise Exception(f"HTTP {response.status}: {response.reason}")
                
            print(f"[Client] Received batch response: {response_body}")
            
            return json.loads(response_body)
            
        finally:
            conn.close()


# ============= EXAMPLE USAGE =============

if __name__ == "__main__":
    import threading
    import time
    
    # Start server in a thread
    def run_server():
        server = JsonRpcHttpServer('127.0.0.1', 8080)
        
        # Register example methods
        server.register_function(lambda x: x, "echo")
        server.register_function(lambda a, b: a + b, "add")
        server.register_function(lambda a, b: a - b, "subtract")
        
        def get_info():
            return {
                "server": "JSON-RPC HTTP Example",
                "version": "2.0",
                "transport": "HTTP"
            }
        server.register_function(get_info)
        
        server.serve()
    
    # Start server thread
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    time.sleep(1)  # Give server time to start
    
    # Client examples
    print("\n" + "="*60)
    print("JSON-RPC over HTTP Examples")
    print("="*60 + "\n")
    
    client = JsonRpcHttpClient('http://127.0.0.1:8080/jsonrpc')
    
    try:
        # Example 1: Simple call
        print("Example 1: Echo")
        result = client.call("echo", ["Hello HTTP!"])
        print(f"Result: {result}\n")
        
        # Example 2: Math operations
        print("Example 2: Math")
        result = client.call("add", [10, 20])
        print(f"10 + 20 = {result}\n")
        
        # Example 3: Get server info
        print("Example 3: Server Info")
        result = client.call("get_info")
        print(f"Info: {result}\n")
        
        # Example 4: Notification
        print("Example 4: Notification")
        client.notify("log", ["Test notification"])
        print()
        
        # Example 5: Batch request
        print("Example 5: Batch")
        batch = [
            {"method": "echo", "params": ["First"]},
            {"method": "add", "params": [1, 2]},
            {"method": "subtract", "params": [10, 3]}
        ]
        results = client.batch(batch)
        print(f"Batch results: {results}\n")
        
    except Exception as e:
        print(f"Error: {e}")
    
    print("Press Ctrl+C to exit...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nExiting...")
