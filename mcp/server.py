"""Stdio JSON-RPC 2.0 MCP server for safe devops-lab-pki operations."""

from __future__ import annotations

import json
import re
import shlex
import socket
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

import yaml

SERVER_NAME = "devops-lab-mcp"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2024-11-05"

REPO_ROOT = Path(__file__).resolve().parent.parent
ALLOWED_ENVS = frozenset({"lab", "vagrant"})

_RUNBOOK_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.md$")
_PLAYBOOK_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.yml$")
_TAGS_RE = re.compile(r"^[A-Za-z0-9_-]+(,[A-Za-z0-9_-]+)*$")

# Read-only TCP probe targets derived from docs/ARCHITECTURE.md.
DEFAULT_SERVICES: dict[str, tuple[str, int]] = {
    "dns": ("10.2.1.20", 53),
    "ntp": ("10.2.1.20", 123),
    "pki": ("10.2.1.21", 443),
    "harbor": ("10.2.1.22", 443),
    "gitlab": ("10.2.1.23", 443),
    "prometheus": ("10.2.1.33", 443),
    "grafana": ("10.2.1.33", 443),
    "app-dev": ("10.2.1.33", 443),
}

MAX_TIMEOUT_S = 10.0
MIN_TIMEOUT_S = 0.1


def _validate_env(env: str) -> str:
    if not isinstance(env, str) or env not in ALLOWED_ENVS:
        allowed = ", ".join(sorted(ALLOWED_ENVS))
        raise ValueError(f"Unsupported environment {env!r}; allowed values: {allowed}.")
    return env


def _validate_safe_filename(name: str, pattern: re.Pattern[str], label: str) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError(f"{label} must be a non-empty string.")
    if ".." in name or "/" in name or "\\" in name or "\x00" in name:
        raise ValueError(f"Invalid {label} {name!r}: path traversal characters are forbidden.")
    if not pattern.fullmatch(name):
        raise ValueError(f"Invalid {label} {name!r}.")
    return name


def list_inventory(env: str = "lab", repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Parse inventories/<env>/hosts.ini into structured groups, children, and hosts."""
    safe_env = _validate_env(env)
    inventory_path = repo_root / "inventories" / safe_env / "hosts.ini"
    if not inventory_path.is_file():
        raise FileNotFoundError(f"Inventory file not found: inventories/{safe_env}/hosts.ini")

    groups: dict[str, list[dict[str, Any]]] = {}
    children: dict[str, list[str]] = {}
    hosts: dict[str, dict[str, Any]] = {}

    current_section: str | None = None
    is_children_section = False

    for raw_line in inventory_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            header = line[1:-1].strip()
            if header.endswith(":children"):
                current_section = header[: -len(":children")]
                is_children_section = True
                children.setdefault(current_section, [])
            else:
                current_section = header
                is_children_section = False
                groups.setdefault(current_section, [])
            continue
        if current_section is None:
            continue
        if is_children_section:
            children[current_section].append(line)
            continue

        tokens = line.split()
        host_name = tokens[0]
        host_vars: dict[str, str] = {}
        for token in tokens[1:]:
            if "=" in token:
                key, value = token.split("=", 1)
                host_vars[key] = value
        ip_addr = host_vars.get("ansible_host")
        entry = {"name": host_name, "ip": ip_addr, "vars": host_vars}
        groups[current_section].append(entry)

        host_record = hosts.setdefault(
            host_name, {"ip": ip_addr, "vars": host_vars, "groups": []}
        )
        if current_section not in host_record["groups"]:
            host_record["groups"].append(current_section)

    return {
        "env": safe_env,
        "inventory_file": f"inventories/{safe_env}/hosts.ini",
        "groups": groups,
        "children": children,
        "hosts": hosts,
    }


def list_playbooks(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """List playbooks/*.yml with parsed play names, target hosts, and tags."""
    playbooks_dir = repo_root / "playbooks"
    if not playbooks_dir.is_dir():
        return {"playbooks": []}

    results: list[dict[str, Any]] = []
    for path in sorted(playbooks_dir.glob("*.yml")):
        plays_summary: list[dict[str, Any]] = []
        tags_set: set[str] = set()

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            for item in data:
                if not isinstance(item, dict):
                    continue
                raw_tags = item.get("tags", [])
                if isinstance(raw_tags, str):
                    play_tags = [raw_tags]
                elif isinstance(raw_tags, list):
                    play_tags = [str(tag) for tag in raw_tags]
                else:
                    play_tags = []
                tags_set.update(play_tags)
                plays_summary.append(
                    {
                        "name": item.get("name", ""),
                        "hosts": item.get("hosts", ""),
                        "tags": play_tags,
                    }
                )

        results.append(
            {
                "name": path.name,
                "path": f"playbooks/{path.name}",
                "plays": plays_summary,
                "tags": sorted(tags_set),
            }
        )

    return {"playbooks": results}


def list_runbooks(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """List Markdown operational runbooks under docs/runbooks/."""
    runbooks_dir = repo_root / "docs" / "runbooks"
    if not runbooks_dir.is_dir():
        return {"runbooks": []}

    items: list[dict[str, str]] = []
    for path in sorted(runbooks_dir.glob("*.md")):
        title = path.stem
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                title = stripped[2:].strip()
                break
        items.append(
            {
                "name": path.name,
                "path": f"docs/runbooks/{path.name}",
                "title": title,
            }
        )

    return {"runbooks": items}


def read_runbook(name: str, repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """Read a runbook under docs/runbooks/ with strict path-traversal rejection."""
    safe_name = _validate_safe_filename(name, _RUNBOOK_NAME_RE, "runbook name")
    runbooks_dir = (repo_root / "docs" / "runbooks").resolve()
    target = (runbooks_dir / safe_name).resolve()
    if target.parent != runbooks_dir:
        raise ValueError(f"Invalid runbook name {name!r}: escapes docs/runbooks/.")
    if not target.is_file():
        raise FileNotFoundError(f"Runbook not found: docs/runbooks/{safe_name}")

    return {
        "name": safe_name,
        "path": f"docs/runbooks/{safe_name}",
        "content": target.read_text(encoding="utf-8"),
    }


def check_service_health(
    services: list[str] | None = None,
    timeout_s: float = 2.0,
) -> dict[str, Any]:
    """Run safe read-only TCP reachability probes against allowlisted lab services."""
    if not isinstance(timeout_s, (int, float)) or isinstance(timeout_s, bool):
        raise ValueError("timeout_s must be a number.")
    if timeout_s < MIN_TIMEOUT_S or timeout_s > MAX_TIMEOUT_S:
        raise ValueError(f"timeout_s must be between {MIN_TIMEOUT_S} and {MAX_TIMEOUT_S}.")

    if services is None:
        selected = list(DEFAULT_SERVICES.keys())
    else:
        if not isinstance(services, list) or not all(isinstance(s, str) for s in services):
            raise ValueError("services must be a list of service name strings.")
        unknown = [s for s in services if s not in DEFAULT_SERVICES]
        if unknown:
            allowed = ", ".join(sorted(DEFAULT_SERVICES))
            raise ValueError(
                f"Unknown service(s): {', '.join(unknown)}. Allowed: {allowed}."
            )
        selected = services

    results: dict[str, dict[str, Any]] = {}
    all_reachable = True

    for svc in selected:
        host, port = DEFAULT_SERVICES[svc]
        start = time.monotonic()
        try:
            with socket.create_connection((host, port), timeout=float(timeout_s)):
                latency_ms = round((time.monotonic() - start) * 1000.0, 2)
                results[svc] = {
                    "host": host,
                    "port": port,
                    "reachable": True,
                    "latency_ms": latency_ms,
                    "error": None,
                }
        except OSError as exc:
            all_reachable = False
            results[svc] = {
                "host": host,
                "port": port,
                "reachable": False,
                "latency_ms": None,
                "error": str(exc),
            }

    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "timeout_s": float(timeout_s),
        "all_reachable": all_reachable,
        "services": results,
    }


def plan_ansible_run(
    playbook: str,
    env: str = "lab",
    tags: str | None = None,
    check_mode: bool = True,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Validate inputs and return a copy-pasteable ansible-playbook command (never executes)."""
    safe_playbook = _validate_safe_filename(playbook, _PLAYBOOK_NAME_RE, "playbook name")
    safe_env = _validate_env(env)
    if not isinstance(check_mode, bool):
        raise ValueError("check_mode must be a boolean.")

    playbook_dir = (repo_root / "playbooks").resolve()
    playbook_path = (playbook_dir / safe_playbook).resolve()
    if playbook_path.parent != playbook_dir or not playbook_path.is_file():
        raise FileNotFoundError(f"Playbook not found: playbooks/{safe_playbook}")

    inventory_path = repo_root / "inventories" / safe_env / "hosts.ini"
    if not inventory_path.is_file():
        raise FileNotFoundError(f"Inventory file not found: inventories/{safe_env}/hosts.ini")

    safe_tags: str | None = None
    if tags is not None:
        if not isinstance(tags, str) or not _TAGS_RE.fullmatch(tags):
            raise ValueError(
                f"Invalid tags {tags!r}: expected comma-separated alphanumeric/underscore/hyphen."
            )
        safe_tags = tags

    argv = [
        "ansible-playbook",
        "-i",
        f"inventories/{safe_env}/hosts.ini",
        f"playbooks/{safe_playbook}",
    ]
    if safe_tags is not None:
        argv.extend(["--tags", safe_tags])
    if check_mode:
        argv.extend(["--check", "--diff"])

    return {
        "playbook": safe_playbook,
        "env": safe_env,
        "tags": safe_tags,
        "check_mode": check_mode,
        "argv": argv,
        "command": shlex.join(argv),
        "executed": False,
    }


ToolHandler = Callable[..., dict[str, Any]]

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "list_inventory",
        "description": "Parse inventories/<env>/hosts.ini and return groups, children, and hosts.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "env": {
                    "type": "string",
                    "enum": sorted(ALLOWED_ENVS),
                    "default": "lab",
                    "description": "Target inventory environment.",
                }
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "list_playbooks",
        "description": "List playbooks/*.yml with parsed play names, target hosts, and tags.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "list_runbooks",
        "description": "List operational Markdown runbooks under docs/runbooks/.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "read_runbook",
        "description": "Read a specific Markdown runbook from docs/runbooks/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Runbook filename (e.g., cert-rotation.md).",
                }
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "check_service_health",
        "description": "Run read-only TCP reachability probes against allowlisted lab services.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "services": {
                    "type": "array",
                    "items": {"type": "string", "enum": sorted(DEFAULT_SERVICES)},
                    "description": "Subset of lab services to probe; omit to probe all.",
                },
                "timeout_s": {
                    "type": "number",
                    "default": 2.0,
                    "minimum": MIN_TIMEOUT_S,
                    "maximum": MAX_TIMEOUT_S,
                    "description": "Per-service TCP connect timeout in seconds.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "plan_ansible_run",
        "description": "Validate arguments and build a dry-run ansible-playbook command.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "playbook": {
                    "type": "string",
                    "description": "Playbook filename under playbooks/ (e.g., site.yml).",
                },
                "env": {
                    "type": "string",
                    "enum": sorted(ALLOWED_ENVS),
                    "default": "lab",
                    "description": "Target inventory environment.",
                },
                "tags": {
                    "type": "string",
                    "description": "Optional comma-separated Ansible tags.",
                },
                "check_mode": {
                    "type": "boolean",
                    "default": True,
                    "description": "Include --check --diff dry-run flags (recommended default).",
                },
            },
            "required": ["playbook"],
            "additionalProperties": False,
        },
    },
]

TOOL_HANDLERS: dict[str, ToolHandler] = {
    "list_inventory": list_inventory,
    "list_playbooks": list_playbooks,
    "list_runbooks": list_runbooks,
    "read_runbook": read_runbook,
    "check_service_health": check_service_health,
    "plan_ansible_run": plan_ansible_run,
}


def _jsonrpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


def _jsonrpc_result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result,
    }


def handle_request(request: dict[str, Any]) -> dict[str, Any] | None:
    """Handle a single decoded JSON-RPC 2.0 request or notification."""
    if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
        return _jsonrpc_error(None, -32600, "Invalid JSON-RPC request.")

    method = request.get("method")
    request_id = request.get("id")
    params = request.get("params") or {}

    if not isinstance(method, str):
        return _jsonrpc_error(request_id, -32600, "Request method must be a string.")

    # Notifications have no id and expect no response.
    if method == "notifications/initialized":
        return None
    if request_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            request_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(request_id, {})

    if method == "tools/list":
        return _jsonrpc_result(request_id, {"tools": TOOL_DEFINITIONS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return _jsonrpc_error(request_id, -32602, "params must be an object.")
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not isinstance(tool_name, str) or tool_name not in TOOL_HANDLERS:
            return _jsonrpc_error(request_id, -32602, f"Unknown tool: {tool_name!r}.")
        if not isinstance(arguments, dict):
            return _jsonrpc_error(request_id, -32602, "Tool arguments must be an object.")
        try:
            output = TOOL_HANDLERS[tool_name](**arguments)
        except (TypeError, ValueError, FileNotFoundError) as exc:
            return _jsonrpc_result(
                request_id,
                {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            )
        return _jsonrpc_result(
            request_id,
            {
                "content": [{"type": "text", "text": json.dumps(output, indent=2)}],
                "isError": False,
            },
        )

    return _jsonrpc_error(request_id, -32601, f"Method not found: {method!r}.")


def run_stdio(stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout) -> None:
    """Process newline-delimited JSON-RPC 2.0 messages over stdio."""
    for raw_line in stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            response = _jsonrpc_error(None, -32700, f"Parse error: {exc.msg}")
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
            continue

        response = handle_request(message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()


if __name__ == "__main__":
    run_stdio()
