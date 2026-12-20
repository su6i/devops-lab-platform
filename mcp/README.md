# devops-lab-platform MCP Server

Read-safe stdio JSON-RPC 2.0 Model Context Protocol (MCP) server for inspecting and operating the `devops.lab` infrastructure repository with AI assistants.

## Exposed Tools

| Tool | Description | Safety |
| --- | --- | --- |
| `list_inventory` | Parses `inventories/<env>/hosts.ini` (`lab` or `vagrant`) into structured groups, children, and hosts | Read-only, env allowlist |
| `list_playbooks` | Lists `playbooks/*.yml` with parsed play names, target hosts, and tags | Read-only |
| `list_runbooks` | Lists operational Markdown runbooks under `docs/runbooks/` | Read-only |
| `read_runbook` | Reads a single runbook from `docs/runbooks/` | Read-only, strict path-traversal rejection |
| `check_service_health` | Runs TCP reachability probes against allowlisted lab service ports | Read-only, no SSRF hosts, bounded timeout |
| `plan_ansible_run` | Validates playbook, env, and tags and returns a dry-run `ansible-playbook` command | Never executes commands; defaults to `--check --diff` |

## Setup

### Local Verification

```bash
uv run --directory <REPO_PATH>/mcp pytest -q
uv run --directory <REPO_PATH>/mcp ruff check .
```

### Claude Code

Add to your MCP configuration (`mcpServers`):

```json
{
  "mcpServers": {
    "devops-lab": {
      "command": "uv",
      "args": ["run", "--directory", "<REPO_PATH>/mcp", "python", "server.py"]
    }
  }
}
```

### Antigravity CLI

Register the server in your Antigravity MCP config JSON using the same stdio command:

```json
{
  "mcpServers": {
    "devops-lab": {
      "command": "uv",
      "args": ["run", "--directory", "<REPO_PATH>/mcp", "python", "server.py"]
    }
  }
}
```

### Generic MCP Clients

Start the server over standard input/output using:

```bash
uv run --directory <REPO_PATH>/mcp python server.py
```

The server speaks newline-delimited JSON-RPC 2.0 and supports `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`.
