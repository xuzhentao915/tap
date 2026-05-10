"""Main CLI module for TAP - HTTP API Testing CLI.

This module provides a comprehensive command-line interface for:
- Sending HTTP requests (GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS)
- Managing request collections from YAML files
- Saving and reusing authentication tokens
- Viewing request history
- Testing API endpoints with various response formats
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union, Dict, List

import click
import requests
import yaml
from rich.console import Console
from rich.table import Table
from rich.syntax import Syntax
from rich.panel import Panel
from rich import box

# Type aliases for better readability
_JSON = Union[Dict[str, Any], List[Any], str, int, float, bool, None]

console = Console()


def load_history() -> list[_JSON]:
    """Load request history from disk."""
    history_file = Path.home() / ".tap" / "history.json"
    if history_file.exists():
        with open(history_file) as f:
            return json.load(f)
    return []


def save_history(history: list[_JSON]) -> None:
    """Save request history to disk."""
    history_file = Path.home() / ".tap" / "history.json"
    history_file.parent.mkdir(parents=True, exist_ok=True)
    with open(history_file, "w") as f:
        json.dump(history[-100:], f, indent=2)  # Keep last 100 entries


def get_saved_tokens() -> dict[str, str]:
    """Load saved authentication tokens."""
    token_file = Path.home() / ".tap" / "tokens.json"
    if token_file.exists():
        with open(token_file) as f:
            return json.load(f)
    return {}


def save_token(name: str, token: str) -> None:
    """Save an authentication token."""
    tokens = get_saved_tokens()
    tokens[name] = token
    token_file = Path.home() / ".tap" / "tokens.json"
    token_file.parent.mkdir(parents=True, exist_ok=True)
    with open(token_file, "w") as f:
        json.dump(tokens, f, indent=2)


def delete_token(name: str) -> None:
    """Delete a saved authentication token."""
    tokens = get_saved_tokens()
    if name in tokens:
        del tokens[name]
        token_file = Path.home() / ".tap" / "tokens.json"
        with open(token_file, "w") as f:
            json.dump(tokens, f, indent=2)


def color_status(code: int) -> str:
    """Return color code for HTTP status."""
    if code < 300:
        return "green"
    if code < 400:
        return "yellow"
    if code < 500:
        return "red"
    return "bold red"


def format_headers(headers: requests.structures.CaseInsensitiveDict) -> Table:
    """Format response headers as a Rich table."""
    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("Header", style="cyan")
    table.add_column("Value", style="white")
    for key, value in headers.items():
        table.add_row(str(key), str(value))
    return table


def format_json(data: Any, lang: str = "json") -> Syntax:
    """Format data as syntax-highlighted code."""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError:
            pass
    return Syntax(
        json.dumps(data, indent=2, ensure_ascii=False),
        lexer=lang,
        theme="monokai",
        line_numbers=True,
    )


def format_time(elapsed: float) -> str:
    """Format elapsed time in human-readable format."""
    duration = elapsed
    if duration < 1:
        return f"{duration * 1000:.2f}ms"
    if duration < 60:
        return f"{duration:.2f}s"
    return f"{duration:.1f}s"


def display_response(
    response: requests.Response,
    elapsed: float,
    show_headers: bool = False,
    show_body: bool = True,
) -> None:
    """Display formatted HTTP response."""
    # Status line
    status_color = color_status(response.status_code)
    console.print()
    console.print(
        Panel(
            f"[bold {status_color}]HTTP {response.status_code}[/] "
            f"[white]{response.reason}[/] "
            f"[dim]({format_time(elapsed)})[/]",
            box=box.ROUNDED,
            title="[bold]Response[/]",
        )
    )

    # Response headers
    if show_headers:
        console.print("\n[bold cyan]Headers:[/]")
        console.print(format_headers(response.headers))

    # Response body
    if show_body and response.content:
        console.print("\n[bold cyan]Body:[/]")
        content_type = response.headers.get("Content-Type", "")
        if "json" in content_type:
            try:
                console.print(format_json(response.json()))
            except json.JSONDecodeError:
                console.print(format_json(response.text, lang="text"))
        elif "xml" in content_type or "html" in content_type:
            console.print(format_json(response.text, lang="xml"))
        else:
            console.print(format_json(response.text, lang="text"))


def add_to_history(
    method: str,
    url: str,
    status: int,
    elapsed: float,
    request_headers: dict[str, str],
    response_size: int,
) -> None:
    """Add request to history."""
    history = load_history()
    history.append({
        "timestamp": datetime.now().isoformat(),
        "method": method,
        "url": url,
        "status": status,
        "elapsed": elapsed,
        "size": response_size,
        "request_headers": request_headers,
    })
    save_history(history)


@click.group()
@click.version_option(version="1.0.0", prog_name="tap")
def main() -> None:
    """TAP - A developer-friendly CLI for HTTP API Testing.

    Send HTTP requests, manage collections, save auth tokens,
    and test APIs with beautiful output.

    Examples:
        tap get https://api.example.com/users
        tap post https://api.example.com/users name="John" email="john@example.com"
        tap load my_collection.yaml
    """
    pass


@main.command()
@click.argument("url")
@click.option(
    "-H",
    "--header",
    "headers",
    multiple=True,
    help="Additional headers (format: 'Key: Value')",
)
@click.option("-t", "--token", "token", help="Auth token (Bearer)")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
@click.option("--history/--no-history", "use_history", default=True)
def get(
    url: str,
    headers: tuple[str, ...],
    token: Optional[str],
    timeout: int,
    use_history: bool,
) -> None:
    """Send a GET request."""
    req_headers: dict[str, str] = {}
    for h in headers:
        if ": " in h:
            key, value = h.split(": ", 1)
            req_headers[key] = value

    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    start = time.perf_counter()
    try:
        response = requests.get(url, headers=req_headers, timeout=timeout)
        elapsed = time.perf_counter() - start
        display_response(response, elapsed)

        if use_history:
            add_to_history("GET", url, response.status_code, elapsed, req_headers, len(response.content))

    except requests.exceptions.Timeout:
        console.print("[bold red]Error:[/] Request timed out")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        console.print("[bold red]Error:[/] Failed to connect")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option("-d", "--data", "data", help="Request body (JSON string or @file)")
@click.option("-f", "--form", "form", multiple=True, help="Form fields (key=value)")
@click.option(
    "-H",
    "--header",
    "headers",
    multiple=True,
    help="Additional headers (format: 'Key: Value')",
)
@click.option("-t", "--token", "token", help="Auth token (Bearer)")
@click.option("--content-type", default="application/json", help="Content-Type header")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
@click.option("--history/--no-history", "use_history", default=True)
def post(
    url: str,
    data: Optional[str],
    form: tuple[str, ...],
    headers: tuple[str, ...],
    token: Optional[str],
    content_type: str,
    timeout: int,
    use_history: bool,
) -> None:
    """Send a POST request."""
    req_headers: dict[str, str] = {"Content-Type": content_type}
    for h in headers:
        if ": " in h:
            key, value = h.split(": ", 1)
            req_headers[key] = value

    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    body: Optional[Union[str, dict[str, Any]]] = None
    if data:
        if data.startswith("@"):
            # Load from file
            file_path = Path(data[1:])
            if file_path.exists():
                body = file_path.read_text()
            else:
                console.print(f"[bold red]Error:[/] File not found: {data}")
                sys.exit(1)
        else:
            body = data
    elif form:
        body = {}
        for field in form:
            if "=" in field:
                key, value = field.split("=", 1)
                body[key] = value
        req_headers["Content-Type"] = "application/x-www-form-urlencoded"

    start = time.perf_counter()
    try:
        response = requests.post(
            url, headers=req_headers, data=body, timeout=timeout
        )
        elapsed = time.perf_counter() - start
        display_response(response, elapsed)

        if use_history:
            add_to_history("POST", url, response.status_code, elapsed, req_headers, len(response.content))

    except requests.exceptions.Timeout:
        console.print("[bold red]Error:[/] Request timed out")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        console.print("[bold red]Error:[/] Failed to connect")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option("-d", "--data", "data", help="Request body (JSON string or @file)")
@click.option(
    "-H",
    "--header",
    "headers",
    multiple=True,
    help="Additional headers (format: 'Key: Value')",
)
@click.option("-t", "--token", "token", help="Auth token (Bearer)")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
@click.option("--history/--no-history", "use_history", default=True)
def put(
    url: str,
    data: Optional[str],
    headers: tuple[str, ...],
    token: Optional[str],
    timeout: int,
    use_history: bool,
) -> None:
    """Send a PUT request."""
    req_headers: dict[str, str] = {}
    for h in headers:
        if ": " in h:
            key, value = h.split(": ", 1)
            req_headers[key] = value

    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    body: Optional[str] = None
    if data:
        if data.startswith("@"):
            file_path = Path(data[1:])
            if file_path.exists():
                body = file_path.read_text()
        else:
            body = data

    start = time.perf_counter()
    try:
        response = requests.put(url, headers=req_headers, data=body, timeout=timeout)
        elapsed = time.perf_counter() - start
        display_response(response, elapsed)

        if use_history:
            add_to_history("PUT", url, response.status_code, elapsed, req_headers, len(response.content))

    except requests.exceptions.Timeout:
        console.print("[bold red]Error:[/] Request timed out")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option("-d", "--data", "data", help="Request body (JSON string or @file)")
@click.option(
    "-H",
    "--header",
    "headers",
    multiple=True,
    help="Additional headers (format: 'Key: Value')",
)
@click.option("-t", "--token", "token", help="Auth token (Bearer)")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
@click.option("--history/--no-history", "use_history", default=True)
def patch(
    url: str,
    data: Optional[str],
    headers: tuple[str, ...],
    token: Optional[str],
    timeout: int,
    use_history: bool,
) -> None:
    """Send a PATCH request."""
    req_headers: dict[str, str] = {}
    for h in headers:
        if ": " in h:
            key, value = h.split(": ", 1)
            req_headers[key] = value

    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    body: Optional[str] = None
    if data:
        if data.startswith("@"):
            file_path = Path(data[1:])
            if file_path.exists():
                body = file_path.read_text()
        else:
            body = data

    start = time.perf_counter()
    try:
        response = requests.patch(url, headers=req_headers, data=body, timeout=timeout)
        elapsed = time.perf_counter() - start
        display_response(response, elapsed)

        if use_history:
            add_to_history("PATCH", url, response.status_code, elapsed, req_headers, len(response.content))

    except requests.exceptions.Timeout:
        console.print("[bold red]Error:[/] Request timed out")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option(
    "-H",
    "--header",
    "headers",
    multiple=True,
    help="Additional headers (format: 'Key: Value')",
)
@click.option("-t", "--token", "token", help="Auth token (Bearer)")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
@click.option("--history/--no-history", "use_history", default=True)
def delete(
    url: str,
    headers: tuple[str, ...],
    token: Optional[str],
    timeout: int,
    use_history: bool,
) -> None:
    """Send a DELETE request."""
    req_headers: dict[str, str] = {}
    for h in headers:
        if ": " in h:
            key, value = h.split(": ", 1)
            req_headers[key] = value

    if token:
        req_headers["Authorization"] = f"Bearer {token}"

    start = time.perf_counter()
    try:
        response = requests.delete(url, headers=req_headers, timeout=timeout)
        elapsed = time.perf_counter() - start
        display_response(response, elapsed)

        if use_history:
            add_to_history("DELETE", url, response.status_code, elapsed, req_headers, len(response.content))

    except requests.exceptions.Timeout:
        console.print("[bold red]Error:[/] Request timed out")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
def head(url: str, timeout: int) -> None:
    """Send a HEAD request (get headers only)."""
    start = time.perf_counter()
    try:
        response = requests.head(url, timeout=timeout)
        elapsed = time.perf_counter() - start
        console.print()
        status_color = color_status(response.status_code)
        console.print(
            Panel(
                f"[bold {status_color}]HTTP {response.status_code}[/] "
                f"[white]{response.reason}[/]",
                box=box.ROUNDED,
            )
        )
        console.print("\n[bold cyan]Headers:[/]")
        console.print(format_headers(response.headers))
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command()
@click.argument("url")
@click.option("--timeout", "timeout", default=30, help="Request timeout in seconds")
def options(url: str, timeout: int) -> None:
    """Send an OPTIONS request (get allowed methods)."""
    start = time.perf_counter()
    try:
        response = requests.options(url, timeout=timeout)
        elapsed = time.perf_counter() - start
        console.print()
        console.print(
            Panel(
                f"[bold]HTTP {response.status_code}[/] [white]{response.reason}[/]",
                box=box.ROUNDED,
            )
        )
        console.print("\n[bold cyan]Headers:[/]")
        console.print(format_headers(response.headers))
        if "Allow" in response.headers:
            console.print(f"\n[bold green]Allowed Methods:[/] {response.headers['Allow']}")
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Error:[/] {e}")
        sys.exit(1)


@main.command(name="history")
@click.option("--limit", "-n", default=10, help="Number of entries to show")
def show_history(limit: int) -> None:
    """Show request history."""
    history = load_history()

    if not history:
        console.print("[yellow]No request history yet[/]")
        return

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("#", style="dim", width=4)
    table.add_column("Method", style="cyan", width=8)
    table.add_column("URL", style="white")
    table.add_column("Status", justify="center")
    table.add_column("Time", justify="right")
    table.add_column("Size", justify="right")

    for i, entry in enumerate(reversed(history[-limit:]), 1):
        status_color = color_status(entry["status"])
        table.add_row(
            str(i),
            f"[cyan]{entry['method']}[/]",
            entry["url"][:60] + "..." if len(entry["url"]) > 60 else entry["url"],
            f"[{status_color}]{entry['status']}[/]",
            f"{entry['elapsed']:.3f}s",
            f"{entry['size']}B",
        )

    console.print(table)


@main.command()
@click.argument("name")
@click.argument("token")
def token_save(name: str, token: str) -> None:
    """Save an authentication token for reuse.

    NAME is the identifier for this token (e.g., 'github', 'jira')
    TOKEN is the actual token value
    """
    save_token(name, token)
    console.print(f"[bold green]Token saved:[/] {name}")


@main.command()
@click.argument("name")
def token_delete(name: str) -> None:
    """Delete a saved authentication token."""
    delete_token(name)
    console.print(f"[bold green]Token deleted:[/] {name}")


@main.command(name="tokens")
def list_tokens() -> None:
    """List all saved authentication tokens."""
    tokens = get_saved_tokens()

    if not tokens:
        console.print("[yellow]No saved tokens[/]")
        console.print("Use [cyan]tap token-save <name> <token>[/] to save one")
        return

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold cyan")
    table.add_column("Name", style="cyan")
    table.add_column("Token", style="white")

    for name, token_value in tokens.items():
        # Show last 4 characters only for security
        masked = "*" * (len(token_value) - 4) + token_value[-4:]
        table.add_row(name, masked)

    console.print(table)


@main.command()
@click.argument("collection_file", type=click.Path(exists=True))
@click.option("--env", "env_file", type=click.Path(), help="Environment file (.yaml)")
def load(collection_file: str, env_file: Optional[str]) -> None:
    """Load and execute requests from a collection file.

    COLLECTION_FILE is a YAML file defining requests to send.
    Optionally specify an environment file for variables.
    """
    with open(collection_file) as f:
        collection = yaml.safe_load(f)

    # Load environment variables
    env_vars: dict[str, str] = {}
    if env_file:
        with open(env_file) as f:
            env_vars = yaml.safe_load(f) or {}

    def substitute(value: str) -> str:
        """Substitute {{var}} placeholders with environment values."""
        import re
        for match in re.findall(r"\{\{(\w+)\}\}", value):
            if match in env_vars:
                value = value.replace(f"{{{{{match}}}}}", env_vars[match])
        return value

    # Process requests
    requests_to_send = collection.get("requests", [])
    if not requests_to_send:
        console.print("[yellow]No requests found in collection[/]")
        return

    for req in requests_to_send:
        method = req.get("method", "GET").upper()
        url = substitute(req["url"])
        headers = req.get("headers", {})
        body = req.get("body")

        # Substitute variables in headers and body
        headers = {k: substitute(str(v)) for k, v in headers.items()}
        if body and isinstance(body, str):
            body = substitute(body)

        console.print(f"\n[bold cyan]→ {method}[/] {url}")

        start = time.perf_counter()
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                json=body if body and isinstance(body, dict) else None,
                data=body if body and isinstance(body, str) else None,
                timeout=30,
            )
            elapsed = time.perf_counter() - start
            display_response(response, elapsed)
        except requests.exceptions.RequestException as e:
            console.print(f"[bold red]Error:[/] {e}")
            continue


if __name__ == "__main__":
    main()
