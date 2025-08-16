#!/usr/bin/env python3
"""
Simple JSON-RPC 2.0 Server Implementation
Based on the documentation from simple-is-better.org
"""

import json
import socket
import threading
from typing import Any, Dict, List, Union, Callable

class JsonRpc20Server:
    """Simple JSON-RPC 2.0 server implementation"""
    
    # Standard error codes
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    
    def __init__(self, host='127.0.0.1', port=31415):
        self.host = host
        self.port = port
        self.methods = {}
        self.running = False
        
        # Register built-in methods
        self.register_function(self._list_methods, "rpc.listMethods")
        self.register_function(self._method_help, "rpc.methodHelp")
        
    def register_function(self, func: Callable, name: str = None):
        """Register a function to be callable via RPC"""
        if name is None:
            name = func.__name__
        self.methods[name] = func
        print(f"Registered method: {name}")
        
    def _list_methods(self) -> List[str]:
        """List all available RPC methods"""
        return list(self.methods.keys())
    
    def _method_help(self, method_name: str) -> str:
        """Get help/docstring for a method"""
        if method_name in self.methods:
            func = self.methods[method_name]
            return func.__doc__ or "No documentation available"
        return f"Method '{method_name}' not found"
    
    def _create_error_response(self, code: int, message: str, 
                              data: Any = None, id_val: Any = None) -> Dict:
        """Create a JSON-RPC 2.0 error response"""
        error = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return {
            "jsonrpc": "2.0",
            "error": error,
            "id": id_val
        }
    
    def _create_success_response(self, result: Any, id_val: Any) -> Dict:
        """Create a JSON-RPC 2.0 success response"""
        return {
            "jsonrpc": "2.0",
            "result": result,
            "id": id_val
        }
    
    def _handle_single_request(self, request: Dict) -> Union[Dict, None]:
        """Handle a single JSON-RPC request"""
        
        # Validate request structure
        if not isinstance(request, dict):
            return self._create_error_response(
                self.INVALID_REQUEST, 
                "Invalid Request",
                "Request must be an object",
                None
            )
        
        # Check JSON-RPC version
        if request.get("jsonrpc") != "2.0":
            return self._create_error_response(
                self.INVALID_REQUEST,
                "Invalid Request", 
                "JSON-RPC version must be 2.0",
                request.get("id")
            )
        
        # Get request components
        method = request.get("method")
        params = request.get("params", [])
        req_id = request.get("id")
        
        # Check if it's a notification (no id means notification)
        is_notification = "id" not in request
        
        # Validate method
        if not method or not isinstance(method, str):
            if not is_notification:
                return self._create_error_response(
                    self.INVALID_REQUEST,
                    "Invalid Request",
                    "Method must be a string",
                    req_id
                )
            return None
        
        # Check if method exists
        if method not in self.methods:
            if not is_notification:
                return self._create_error_response(
                    self.METHOD_NOT_FOUND,
                    "Method not found",
                    f"The method '{method}' is not available",
                    req_id
                )
            return None
        
        # Execute method
        try:
            func = self.methods[method]
            
            # Handle positional parameters (list)
            if isinstance(params, list):
                result = func(*params)
            # Handle named parameters (dict)
            elif isinstance(params, dict):
                result = func(**params)
            # No parameters
            elif params == [] or params is None:
                result = func()
            else:
                if not is_notification:
                    return self._create_error_response(
                        self.INVALID_PARAMS,
                        "Invalid params",
                        "Parameters must be an array or object",
                        req_id
                    )
                return None
            
            # Return response for non-notifications
            if not is_notification:
                return self._create_success_response(result, req_id)
            
        except TypeError as e:
            # Wrong number/type of parameters
            if not is_notification:
                return self._create_error_response(
                    self.INVALID_PARAMS,
                    "Invalid params",
                    str(e),
                    req_id
                )
        except Exception as e:
            # Internal error
            if not is_notification:
                return self._create_error_response(
                    self.INTERNAL_ERROR,
                    "Internal error",
                    str(e),
                    req_id
                )
        
        return None  # Notifications return nothing
    
    def _handle_request(self, request_str: str) -> str:
        """Handle incoming JSON-RPC request string"""
        
        # Parse JSON
        try:
            request = json.loads(request_str)
        except json.JSONDecodeError as e:
            error_response = self._create_error_response(
                self.PARSE_ERROR,
                "Parse error",
                str(e),
                None
            )
            return json.dumps(error_response)
        
        # Handle batch requests
        if isinstance(request, list):
            if len(request) == 0:
                error_response = self._create_error_response(
                    self.INVALID_REQUEST,
                    "Invalid Request",
                    "Batch cannot be empty",
                    None
                )
                return json.dumps(error_response)
            
            responses = []
            for req in request:
                response = self._handle_single_request(req)
                if response is not None:
                    responses.append(response)
            
            # Return nothing if all were notifications
            if len(responses) == 0:
                return ""
            
            return json.dumps(responses)
        
        # Handle single request
        else:
            response = self._handle_single_request(request)
            if response is not None:
                return json.dumps(response)
            return ""  # Notification
    
    def _handle_client(self, client_socket: socket.socket, address):
        """Handle a client connection"""
        print(f"Client connected: {address}")
        
        try:
            while True:
                # Receive data
                data = client_socket.recv(4096).decode('utf-8')
                if not data:
                    break
                
                print(f"Request from {address}: {data}")
                
                # Process request
                response = self._handle_request(data)
                
                # Send response (if any)
                if response:
                    print(f"Response to {address}: {response}")
                    client_socket.send(response.encode('utf-8'))
                    
        except Exception as e:
            print(f"Error handling client {address}: {e}")
        finally:
            client_socket.close()
            print(f"Client disconnected: {address}")
    
    def serve(self):
        """Start the JSON-RPC server"""
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((self.host, self.port))
        server_socket.listen(5)
        
        print(f"JSON-RPC 2.0 Server listening on {self.host}:{self.port}")
        self.running = True
        
        try:
            while self.running:
                client_socket, address = server_socket.accept()
                # Handle each client in a separate thread
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, address)
                )
                client_thread.start()
        except KeyboardInterrupt:
            print("\nShutting down server...")
        finally:
            server_socket.close()


# Example usage
if __name__ == "__main__":
    # Create server
    server = JsonRpc20Server('127.0.0.1', 31415)
    
    # Register some example methods
    def echo(message: str) -> str:
        """Echo back the message"""
        return message
    
    def add(a: Union[int, float], b: Union[int, float]) -> Union[int, float]:
        """Add two numbers"""
        return a + b
    
    def subtract(minuend: Union[int, float], subtrahend: Union[int, float]) -> Union[int, float]:
        """Subtract subtrahend from minuend"""
        return minuend - subtrahend
    
    def divide(dividend: Union[int, float], divisor: Union[int, float]) -> float:
        """Divide dividend by divisor"""
        if divisor == 0:
            raise ValueError("Division by zero")
        return dividend / divisor
    
    def get_user(user_id: int) -> Dict:
        """Get user information by ID"""
        # Mock database lookup
        users = {
            1: {"id": 1, "name": "Alice", "email": "alice@example.com"},
            2: {"id": 2, "name": "Bob", "email": "bob@example.com"},
        }
        if user_id in users:
            return users[user_id]
        raise ValueError(f"User {user_id} not found")
    
    def search(query: str, limit: int = 10, offset: int = 0) -> Dict:
        """Search with optional parameters"""
        return {
            "query": query,
            "limit": limit,
            "offset": offset,
            "results": [f"Result {i+1} for '{query}'" for i in range(offset, min(offset + limit, 5))]
        }
    
    # Register all methods
    server.register_function(echo)
    server.register_function(add)
    server.register_function(subtract)
    server.register_function(divide)
    server.register_function(get_user)
    server.register_function(search)
    
    # Start server
    print("Starting JSON-RPC 2.0 server...")
    print("Press Ctrl+C to stop")
    server.serve()
