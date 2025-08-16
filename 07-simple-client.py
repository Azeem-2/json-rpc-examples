#!/usr/bin/env python3
"""
Simple JSON-RPC 2.0 Client Implementation
Based on the documentation from simple-is-better.org
"""

import json
import socket
from typing import Any, Dict, List, Union
import uuid

class JsonRpc20Client:
    """Simple JSON-RPC 2.0 client implementation"""
    
    def __init__(self, host='127.0.0.1', port=31415):
        self.host = host
        self.port = port
        self.socket = None
        self._id_counter = 0
        
    def connect(self):
        """Connect to the JSON-RPC server"""
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))
        print(f"Connected to JSON-RPC server at {self.host}:{self.port}")
        
    def disconnect(self):
        """Disconnect from the server"""
        if self.socket:
            self.socket.close()
            self.socket = None
            print("Disconnected from server")
            
    def _get_next_id(self) -> Union[int, str]:
        """Generate a unique request ID"""
        self._id_counter += 1
        return self._id_counter
        
    def _send_request(self, request: Union[Dict, List]) -> Union[Dict, List, None]:
        """Send a request and receive response"""
        if not self.socket:
            raise ConnectionError("Not connected to server")
            
        # Convert request to JSON
        request_str = json.dumps(request)
        print(f"Sending: {request_str}")
        
        # Send request
        self.socket.send(request_str.encode('utf-8'))
        
        # Receive response
        response_str = self.socket.recv(4096).decode('utf-8')
        
        if not response_str:
            return None  # Notification or empty response
            
        print(f"Received: {response_str}")
        
        # Parse response
        try:
            return json.loads(response_str)
        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON response: {e}")
            
    def call(self, method: str, params: Union[List, Dict, None] = None) -> Any:
        """
        Call a remote method (standard request with response)
        
        Args:
            method: The method name to call
            params: Parameters (list for positional, dict for named)
            
        Returns:
            The result from the server
            
        Raises:
            Exception: If the server returns an error
        """
        # Build request
        request = {
            "jsonrpc": "2.0",
            "method": method,
            "id": self._get_next_id()
        }
        
        if params is not None:
            request["params"] = params
            
        # Send and receive
        response = self._send_request(request)
        
        if response is None:
            raise Exception("No response received")
            
        # Check for error
        if "error" in response:
            error = response["error"]
            raise Exception(f"RPC Error {error['code']}: {error['message']}" + 
                          (f" - {error.get('data', '')}" if 'data' in error else ""))
            
        # Return result
        return response.get("result")
        
    def notify(self, method: str, params: Union[List, Dict, None] = None):
        """
        Send a notification (no response expected)
        
        Args:
            method: The method name to call
            params: Parameters (list for positional, dict for named)
        """
        # Build notification (no id field)
        notification = {
            "jsonrpc": "2.0",
            "method": method
        }
        
        if params is not None:
            notification["params"] = params
            
        # Send notification
        self._send_request(notification)
        
    def batch(self, requests: List[Dict]) -> List[Dict]:
        """
        Send a batch of requests
        
        Args:
            requests: List of request dictionaries
            
        Returns:
            List of responses (excluding notifications)
        """
        # Add JSON-RPC version to each request
        for req in requests:
            if "jsonrpc" not in req:
                req["jsonrpc"] = "2.0"
            # Add ID if not a notification and not present
            if "id" not in req and req.get("method"):
                req["id"] = self._get_next_id()
                
        # Send batch
        responses = self._send_request(requests)
        
        if responses is None:
            return []  # All were notifications
            
        return responses if isinstance(responses, list) else [responses]
        
    def __getattr__(self, name: str):
        """
        Allow calling methods directly as attributes
        e.g., client.echo("hello") instead of client.call("echo", ["hello"])
        """
        def method(*args, **kwargs):
            # Use positional params if args provided, named params if kwargs
            if args and kwargs:
                raise ValueError("Cannot mix positional and named parameters")
            elif args:
                return self.call(name, list(args))
            elif kwargs:
                return self.call(name, kwargs)
            else:
                return self.call(name)
        return method


# Example usage and tests
if __name__ == "__main__":
    # Create client
    client = JsonRpc20Client('127.0.0.1', 31415)
    
    try:
        # Connect to server
        client.connect()
        
        print("\n" + "="*60)
        print("JSON-RPC 2.0 Client Examples")
        print("="*60 + "\n")
        
        # 1. Simple method call with positional parameters
        print("1. Echo with positional parameters:")
        result = client.call("echo", ["Hello, JSON-RPC!"])
        print(f"   Result: {result}\n")
        
        # 2. Math operations with positional parameters
        print("2. Math operations:")
        result = client.call("add", [5, 3])
        print(f"   5 + 3 = {result}")
        
        result = client.call("subtract", [10, 4])
        print(f"   10 - 4 = {result}")
        
        result = client.call("divide", [15, 3])
        print(f"   15 / 3 = {result}\n")
        
        # 3. Named parameters
        print("3. Subtract with named parameters:")
        result = client.call("subtract", {"minuend": 100, "subtrahend": 30})
        print(f"   100 - 30 = {result}\n")
        
        # 4. Method without parameters
        print("4. List available methods:")
        methods = client.call("rpc.listMethods")
        print(f"   Available methods: {methods}\n")
        
        # 5. Get method help
        print("5. Get method help:")
        help_text = client.call("rpc.methodHelp", ["echo"])
        print(f"   Help for 'echo': {help_text}\n")
        
        # 6. Error handling - division by zero
        print("6. Error handling (division by zero):")
        try:
            result = client.call("divide", [10, 0])
        except Exception as e:
            print(f"   Expected error: {e}\n")
            
        # 7. Error handling - method not found
        print("7. Error handling (method not found):")
        try:
            result = client.call("nonexistent_method", [])
        except Exception as e:
            print(f"   Expected error: {e}\n")
            
        # 8. Using the attribute syntax
        print("8. Using attribute syntax:")
        result = client.echo("Testing attribute syntax")
        print(f"   client.echo('Testing...') = {result}")
        
        result = client.add(100, 200)
        print(f"   client.add(100, 200) = {result}\n")
        
        # 9. Optional parameters with defaults
        print("9. Search with optional parameters:")
        result = client.search(query="python")
        print(f"   Search 'python' with defaults: {result}")
        
        result = client.search(query="json", limit=3, offset=1)
        print(f"   Search 'json' with limit=3, offset=1: {result}\n")
        
        # 10. Get user information
        print("10. Get user information:")
        result = client.get_user(1)
        print(f"    User 1: {result}")
        
        try:
            result = client.get_user(999)
        except Exception as e:
            print(f"    User 999: {e}\n")
            
        # 11. Batch requests
        print("11. Batch requests:")
        batch_requests = [
            {"method": "echo", "params": ["First"], "id": "b1"},
            {"method": "add", "params": [2, 3], "id": "b2"},
            {"method": "notify", "params": ["This is a notification"]},  # No id
            {"method": "subtract", "params": {"minuend": 10, "subtrahend": 5}, "id": "b3"}
        ]
        
        responses = client.batch(batch_requests)
        print(f"    Batch responses: {json.dumps(responses, indent=2)}\n")
        
        # 12. Send a notification (no response expected)
        print("12. Sending notification (no response expected):")
        client.notify("log_event", {"event": "client_test", "timestamp": "2024-01-15"})
        print("    Notification sent\n")
        
    except ConnectionError as e:
        print(f"Connection error: {e}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Disconnect
        client.disconnect()
        
    print("="*60)
    print("Client examples completed")
    print("="*60)
