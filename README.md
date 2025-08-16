# JSON-RPC Examples Collection

A comprehensive collection of JSON-RPC examples from basic to advanced, based on the documentation from simple-is-better.org.

## Overview

JSON-RPC is a lightweight remote procedure call protocol that's designed to be simple! It uses JSON for data serialization and can work over any transport (TCP, HTTP, WebSocket, etc.).

### Key Principles: "Simple is Better"
- **Lightweight**: Minimal overhead compared to XML-RPC or SOAP
- **Transport-agnostic**: Works over any transport protocol
- **Human-readable**: Uses JSON format
- **Unicode support**: Built-in Unicode support
- **Flexible parameters**: Supports both positional and named parameters

## File Structure

### 📚 JSON Examples

1. **01-basic-jsonrpc2.json**
   - Simple method calls with positional parameters
   - Named parameters
   - Notifications
   - Different ID types (number, string)

2. **02-jsonrpc1-comparison.json**
   - JSON-RPC 1.0 format examples
   - Key differences between 1.0 and 2.0
   - Migration guide

3. **03-parameter-types.json**
   - All JSON data types
   - Complex nested objects
   - Arrays of objects
   - Optional parameters with defaults
   - Base64 encoded binary data

4. **04-error-handling.json**
   - Standard error codes (-32700 to -32603)
   - Custom application errors
   - Error best practices
   - Batch requests with mixed results

5. **05-batch-requests.json**
   - Multiple requests in single call
   - Mixed notifications and requests
   - Error handling in batches
   - Performance considerations

### 🐍 Python Implementations

6. **06-simple-server.py**
   - Complete JSON-RPC 2.0 server
   - TCP socket transport
   - Method registration
   - Error handling
   - Batch request support

7. **07-simple-client.py**
   - JSON-RPC 2.0 client
   - Automatic ID generation
   - Batch request support
   - Attribute-style method calls

### 🌐 Transport Examples

8. **08-transport-examples.json**
   - TCP/IP sockets
   - HTTP/HTTPS
   - WebSocket
   - Unix domain sockets
   - Message queues (RabbitMQ)
   - Redis pub/sub
   - Transport selection guide

9. **09-http-transport.py**
   - HTTP server implementation
   - HTTP client implementation
   - CORS support
   - Content-Type handling

### 🚀 Advanced Topics

10. **10-advanced-examples.json**
    - Service description/introspection
    - Authentication patterns (JWT, API keys)
    - Pagination
    - File uploads (base64, chunked)
    - Streaming/subscriptions
    - Real-world examples (Ethereum, Bitcoin, LSP)
    - Best practices

## Quick Start

### Run the Simple TCP Server

```bash
# Start the server
python3 06-simple-server.py

# In another terminal, run the client
python3 07-simple-client.py
```

### Run the HTTP Server

```bash
# Start the HTTP server
python3 09-http-transport.py

# The script includes a built-in client that will make example requests
```

## JSON-RPC 2.0 Request Structure

```json
{
  "jsonrpc": "2.0",
  "method": "methodName",
  "params": [param1, param2],  // or {"key": "value"} for named params
  "id": 1
}
```

## JSON-RPC 2.0 Response Structure

### Success Response
```json
{
  "jsonrpc": "2.0",
  "result": "response data",
  "id": 1
}
```

### Error Response
```json
{
  "jsonrpc": "2.0",
  "error": {
    "code": -32601,
    "message": "Method not found",
    "data": "Additional error information"
  },
  "id": 1
}
```

## Standard Error Codes

- `-32700`: Parse error
- `-32600`: Invalid Request
- `-32601`: Method not found
- `-32602`: Invalid params
- `-32603`: Internal error
- `-32000 to -32099`: Server error (implementation-defined)

## Key Advantages of JSON-RPC

1. **Simplicity**: Much simpler than XML-RPC or SOAP
2. **Efficiency**: Compact on the wire
3. **Flexibility**: Works with any transport
4. **Named Parameters**: Great for optional parameters
5. **Batch Requests**: Send multiple requests in one call
6. **Notifications**: Fire-and-forget calls
7. **Unicode**: Native Unicode support

## Common Use Cases

- **Microservices**: Communication between services
- **APIs**: Public or internal APIs
- **Blockchain**: Ethereum, Bitcoin nodes use JSON-RPC
- **IDEs**: Language Server Protocol uses JSON-RPC
- **Real-time**: WebSocket + JSON-RPC for real-time updates

## Best Practices

1. **Use JSON-RPC 2.0** (not 1.0)
2. **Choose appropriate transport** based on your needs
3. **Implement proper error handling**
4. **Use batch requests** for multiple operations
5. **Consider compression** for large payloads
6. **Always use HTTPS** in production
7. **Implement authentication** for sensitive operations
8. **Document your methods** with introspection

## Resources

- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification)
- [Simple is Better - JSON-RPC](https://www.simple-is-better.org/json-rpc/)
- [JSON-RPC Google Group](https://groups.google.com/g/json-rpc)

## License

These examples are provided for educational purposes. The concepts are based on the open JSON-RPC specification.
