# TAP - HTTP API Testing CLI

[![PyPI Version](https://badge.fury.io/py/tap-cli.svg)](https://badge.fury.io/py/tap-cli)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Versions](https://img.shields.io/pypi/pyversions/tap-cli.svg)](https://pypi.org/project/tap-cli/)
[![Code Quality](https://img.shields.io/badge/code%20quality-black-000000.svg)](https://github.com/psf/black)

> A developer-friendly CLI tool for sending HTTP requests and testing APIs with beautiful output.

## Why TAP?

TAP (Terminal API Partner) solves the daily pain of testing APIs. Whether you're debugging a REST endpoint, testing a webhook, or iterating on a new feature, TAP gives you beautiful, readable output right in your terminal — no more squinting at raw JSON or juggling between tools.

## Features

- **7 HTTP Methods**: GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS
- **Rich Output**: Syntax-highlighted JSON, colored status codes, formatted headers
- **Request Collections**: Load and run multiple requests from YAML files
- **Token Management**: Securely save and reuse authentication tokens
- **Request History**: Track your recent API calls with timestamps and response times
- **Environment Variables**: Substitute variables in collection files
- **File Support**: Load request bodies from files with `@file` syntax
- **Configurable Timeout**: Set custom timeouts per request

## Quick Start

### Installation

```bash
pip install tap-cli
```

### Send a GET Request

```bash
tap get https://jsonplaceholder.typicode.com/posts/1
```

### Send a POST Request

```bash
tap post https://api.example.com/users name="John" email="john@example.com"
```

### Save and Reuse Tokens

```bash
# Save a token
tap token-save github ghp_xxxxxxxxxxxx

# Use it in requests
tap get https://api.github.com/user -t github
```

### Load a Collection

```bash
tap load my_collection.yaml
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        User Interface                        │
│                      (Click + Rich)                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     Request Engine                          │
│                  (requests + timeout)                       │
└─────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
     ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
     │  History    │   │   Tokens    │   │ Collections │
     │  (JSON)     │   │   (JSON)    │   │   (YAML)    │
     └─────────────┘   └─────────────┘   └─────────────┘
```

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### From PyPI

```bash
pip install tap-cli
```

### From Source

```bash
git clone https://github.com/xuzhentao915/tap.git
cd tap
pip install -e .
```

## Usage Examples

### Basic HTTP Methods

```bash
# GET request
tap get https://api.example.com/users

# POST with JSON body
tap post https://api.example.com/users data='{"name": "John"}'

# PUT to update resource
tap put https://api.example.com/users/1 data='{"name": "Jane"}'

# PATCH for partial update
tap patch https://api.example.com/users/1 data='{"name": "Janet"}'

# DELETE resource
tap delete https://api.example.com/users/1

# HEAD - headers only
tap head https://api.example.com

# OPTIONS - allowed methods
tap options https://api.example.com
```

### Authentication

```bash
# Using Bearer token
tap get https://api.example.com/protected -t your-token-here

# Using custom headers
tap get https://api.example.com -H "Authorization: Bearer token"

# Save token for reuse
tap token-save myapp ghp_xxxxxxxxxxxx

# List saved tokens
tap tokens

# Delete a token
tap token-delete myapp
```

### Working with Collections

Create a `collection.yaml` file:

```yaml
requests:
  - name: Get users
    method: GET
    url: https://api.example.com/users

  - name: Create user
    method: POST
    url: https://api.example.com/users
    headers:
      Content-Type: application/json
    body:
      name: "John"
      email: "john@example.com"
```

Run the collection:

```bash
tap load collection.yaml
```

### Using Environment Variables

Create an `env.yaml` file:

```yaml
base_url: https://api.example.com
api_version: v2
auth_token: your-token-here
```

Reference variables in your collection with `{{variable_name}}`:

```yaml
requests:
  - name: Get users
    method: GET
    url: "{{base_url}}/{{api_version}}/users"
    headers:
      Authorization: "Bearer {{auth_token}}"
```

Run with environment:

```bash
tap load collection.yaml --env env.yaml
```

### Request History

```bash
# View recent requests
tap history

# Show last 20 entries
tap history --limit 20
```

## Command Reference

| Command | Description |
|---------|-------------|
| `tap get <url>` | Send GET request |
| `tap post <url>` | Send POST request |
| `tap put <url>` | Send PUT request |
| `tap patch <url>` | Send PATCH request |
| `tap delete <url>` | Send DELETE request |
| `tap head <url>` | Send HEAD request |
| `tap options <url>` | Send OPTIONS request |
| `tap load <file>` | Load collection from YAML |
| `tap history` | Show request history |
| `tap token-save <name> <token>` | Save auth token |
| `tap token-delete <name>` | Delete saved token |
| `tap tokens` | List saved tokens |

### Global Options

| Option | Description |
|--------|-------------|
| `-t, --token` | Auth token (Bearer) |
| `-H, --header` | Additional headers |
| `--timeout` | Request timeout (default: 30s) |
| `--no-history` | Don't record to history |

## Configuration

TAP stores its data in `~/.tap/`:

- `history.json` - Request history (last 100 entries)
- `tokens.json` - Saved authentication tokens

## Output Examples

### Successful Response

```
┌──────────────────────────────────────────┐
│ HTTP 200 OK (245.67ms)                   │
└──────────────────────────────────────────┘

Body:
 1│ {
 2│   "id": 1,
 3│   "name": "John Doe",
 4│   "email": "john@example.com"
 5│ }
```

### Error Response

```
┌──────────────────────────────────────────┐
│ HTTP 404 Not Found (123.45ms)            │
└──────────────────────────────────────────┘

Body:
 1│ {
 2│   "error": "User not found",
 3│   "code": 404
 4│ }
```

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/xuzhentao915/tap.git
cd tap

# Install in development mode
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/

# Lint
ruff check src/
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Click](https://click.palletsprojects.com/) - CLI framework
- [Rich](https://rich.readthedocs.io/) - Rich output library
- [Requests](https://requests.readthedocs.io/) - HTTP library
