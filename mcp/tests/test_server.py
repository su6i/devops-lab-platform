"""Unit tests for the devops-lab-pki stdio MCP server."""

from __future__ import annotations

import io
import json
from unittest.mock import MagicMock, patch

import pytest

import server


def _call_tool(name: str, arguments: dict | None = None, req_id: int = 1) -> tuple[bool, dict]:
    response = server.handle_request(
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        }
    )
    assert response is not None
    result = response["result"]
    payload = json.loads(result["content"][0]["text"])
    return result["isError"], payload


def test_initialize_and_notifications() -> None:
    init_resp = server.handle_request(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
    )
    assert init_resp is not None
    assert init_resp["result"]["serverInfo"]["name"] == "devops-lab-mcp"
    assert "tools" in init_resp["result"]["capabilities"]

    notif_resp = server.handle_request(
        {"jsonrpc": "2.0", "method": "notifications/initialized"}
    )
    assert notif_resp is None

    ping_resp = server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping_resp == {"jsonrpc": "2.0", "id": 2, "result": {}}


def test_tools_list_exposes_all_tools() -> None:
    response = server.handle_request({"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
    assert response is not None
    names = {tool["name"] for tool in response["result"]["tools"]}
    assert names == {
        "list_inventory",
        "list_playbooks",
        "list_runbooks",
        "read_runbook",
        "check_service_health",
        "plan_ansible_run",
    }


def test_unknown_method_and_parse_error() -> None:
    unknown = server.handle_request({"jsonrpc": "2.0", "id": 99, "method": "nope/missing"})
    assert unknown is not None
    assert unknown["error"]["code"] == -32601

    stdin = io.StringIO("{not valid json\n")
    stdout = io.StringIO()
    server.run_stdio(stdin=stdin, stdout=stdout)
    err_resp = json.loads(stdout.getvalue().strip())
    assert err_resp["error"]["code"] == -32700


def test_list_inventory_lab_and_vagrant() -> None:
    is_err, lab = _call_tool("list_inventory", {"env": "lab"})
    assert not is_err
    assert lab["env"] == "lab"
    assert lab["hosts"]["infra"]["ip"] == "10.2.1.20"
    assert lab["hosts"]["harbor"]["ip"] == "10.2.1.22"
    assert "swarm_managers" in lab["groups"]
    assert "swarm_managers" in lab["children"]["swarm"]

    is_err, vagrant = _call_tool("list_inventory", {"env": "vagrant"})
    assert not is_err
    assert vagrant["env"] == "vagrant"
    assert vagrant["hosts"]["infra"]["ip"] == "192.168.56.20"


def test_list_inventory_rejects_invalid_env() -> None:
    is_err, payload = _call_tool("list_inventory", {"env": "../lab"})
    assert is_err
    assert "Unsupported environment" in payload["error"]


def test_list_playbooks() -> None:
    is_err, payload = _call_tool("list_playbooks")
    assert not is_err
    by_name = {pb["name"]: pb for pb in payload["playbooks"]}
    assert "site.yml" in by_name
    assert "common" in by_name["site.yml"]["tags"]
    assert "monitoring" in by_name["site.yml"]["tags"]
    assert "deploy-app.yml" in by_name


def test_list_and_read_runbooks() -> None:
    is_err, listed = _call_tool("list_runbooks")
    assert not is_err
    names = {rb["name"] for rb in listed["runbooks"]}
    assert "cert-rotation.md" in names
    assert "backup-restore.md" in names
    assert "troubleshooting.md" in names
    assert "ecdsa-sk-ssh-setup.md" in names

    is_err, content = _call_tool("read_runbook", {"name": "cert-rotation.md"})
    assert not is_err
    assert content["name"] == "cert-rotation.md"
    assert len(content["content"]) > 20


@pytest.mark.parametrize(
    "bad_name",
    [
        "../README.md",
        "../../etc/passwd",
        "sub/cert-rotation.md",
        "sub\\cert-rotation.md",
        "cert-rotation.txt",
        "",
        "cert-rotation.md\x00.txt",
    ],
)
def test_read_runbook_rejects_path_traversal(bad_name: str) -> None:
    is_err, payload = _call_tool("read_runbook", {"name": bad_name})
    assert is_err
    assert "error" in payload


def test_check_service_health_reachable_and_unreachable() -> None:
    mock_conn = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    mock_conn.__exit__.return_value = False

    with patch("server.socket.create_connection", return_value=mock_conn):
        is_err, payload = _call_tool(
            "check_service_health", {"services": ["dns", "harbor"], "timeout_s": 1.0}
        )
    assert not is_err
    assert payload["all_reachable"] is True
    assert payload["services"]["dns"]["reachable"] is True
    assert payload["services"]["harbor"]["port"] == 443

    with patch("server.socket.create_connection", side_effect=OSError("timed out")):
        is_err, payload = _call_tool(
            "check_service_health", {"services": ["gitlab"], "timeout_s": 0.5}
        )
    assert not is_err
    assert payload["all_reachable"] is False
    assert payload["services"]["gitlab"]["reachable"] is False
    assert "timed out" in payload["services"]["gitlab"]["error"]


def test_check_service_health_validation() -> None:
    is_err, payload = _call_tool("check_service_health", {"services": ["evil-host"]})
    assert is_err
    assert "Unknown service" in payload["error"]

    is_err, payload = _call_tool("check_service_health", {"timeout_s": 99.0})
    assert is_err
    assert "timeout_s" in payload["error"]


def test_plan_ansible_run_defaults_and_options() -> None:
    is_err, plan = _call_tool("plan_ansible_run", {"playbook": "site.yml"})
    assert not is_err
    assert plan["executed"] is False
    assert plan["check_mode"] is True
    assert (
        plan["command"]
        == "ansible-playbook -i inventories/lab/hosts.ini playbooks/site.yml --check --diff"
    )

    is_err, tagged = _call_tool(
        "plan_ansible_run",
        {
            "playbook": "site.yml",
            "env": "vagrant",
            "tags": "common,dns,ntp",
            "check_mode": False,
        },
    )
    assert not is_err
    expected = (
        "ansible-playbook -i inventories/vagrant/hosts.ini "
        "playbooks/site.yml --tags common,dns,ntp"
    )
    assert tagged["command"] == expected


@pytest.mark.parametrize(
    "bad_tags",
    [
        "common; rm -rf /",
        "$(whoami)",
        "`id`",
        "common && id",
        "common|cat",
        "common dns",
    ],
)
def test_plan_ansible_run_rejects_shell_injection(bad_tags: str) -> None:
    is_err, payload = _call_tool(
        "plan_ansible_run", {"playbook": "site.yml", "tags": bad_tags}
    )
    assert is_err
    assert "Invalid tags" in payload["error"]


def test_plan_ansible_run_rejects_bad_playbook() -> None:
    is_err, payload = _call_tool("plan_ansible_run", {"playbook": "../site.yml"})
    assert is_err
    assert "path traversal" in payload["error"]

    is_err, payload = _call_tool("plan_ansible_run", {"playbook": "missing.yml"})
    assert is_err
    assert "not found" in payload["error"]


def test_stdio_end_to_end() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout = io.StringIO()
    server.run_stdio(stdin=stdin, stdout=stdout)
    lines = [json.loads(line) for line in stdout.getvalue().splitlines()]
    assert len(lines) == 2
    assert lines[0]["id"] == 1
    assert lines[1]["id"] == 2
