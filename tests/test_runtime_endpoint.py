"""One local Kev runtime for the whole machine: fixed loopback port, bearer key, `endpoint` discovery, loopback-only
CORS, and a CLI that does not import the model stack. No weights; the runtime is tests/fixtures/consumer_runtime_stub.py."""

import json
import os
import socket
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from test_consumer_sessions import _install_runtime_stub, _machine_registry, _project_config

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def runtime_root(tmp_path, monkeypatch):
    """The managed-runtime metadata (slot, owner, key) in a private directory instead of the checkout's .local."""
    from kev import consumer

    root = tmp_path / "consumer-runtime"
    monkeypatch.setattr(consumer, "RUNTIME_ROOT", root)
    monkeypatch.setattr(consumer, "SLOT_LOCK", root / "slot.lock")
    monkeypatch.setattr(consumer, "OWNER_FILE", root / "owner.json")
    monkeypatch.setattr(consumer, "KEY_FILE", root / "api-key")
    return root


def _free_port():
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    return port


def _open(consumer, capsys, config, registry):
    assert consumer.main(["open", "--config", str(config), "--registry", str(registry)]) == 0
    return json.loads(capsys.readouterr().out)


def test_default_port_is_8009_and_override_is_validated(monkeypatch):
    from kev import consumer

    monkeypatch.delenv("KEV_RUNTIME_PORT", raising=False)
    assert consumer._runtime_port() == 8009
    monkeypatch.setenv("KEV_RUNTIME_PORT", "0")
    assert consumer._runtime_port() == 0
    for bad in ("http", "-1", "70000"):
        monkeypatch.setenv("KEV_RUNTIME_PORT", bad)
        with pytest.raises(consumer.ConsumerError) as caught:
            consumer._runtime_port()
        assert caught.value.category == "invalid_input"


def test_api_key_is_private_stable_and_refused_when_exposed(runtime_root):
    from kev import consumer

    first = consumer._api_key()
    key_file = runtime_root / "api-key"
    assert stat.S_IMODE(key_file.stat().st_mode) == 0o600
    assert len(first) >= 32 and consumer._api_key() == first   # generated once, kept across sessions

    key_file.chmod(0o644)
    with pytest.raises(consumer.ConsumerError) as caught:
        consumer._api_key()
    assert caught.value.category == "unavailable_environment"

    key_file.unlink()
    (runtime_root / "elsewhere").write_text("stolen\n", encoding="utf-8")
    key_file.symlink_to(runtime_root / "elsewhere")
    with pytest.raises(consumer.ConsumerError):
        consumer._api_key()


def test_open_serves_on_the_fixed_port_with_the_key_in_env_not_argv(tmp_path, monkeypatch, capsys, runtime_root):
    from kev import consumer

    port = _free_port()
    monkeypatch.setenv("KEV_RUNTIME_PORT", str(port))
    registry = _machine_registry(tmp_path / "machine")
    config = _project_config(tmp_path / "consumer")
    _install_runtime_stub(monkeypatch)
    seen = {}
    spawn = consumer._spawn_server

    def record(command, env, *args):
        seen["command"], seen["env"] = command, env
        return spawn(command, env, *args)

    monkeypatch.setattr(consumer, "_spawn_server", record)
    opened = _open(consumer, capsys, config, registry)
    try:
        key = (runtime_root / "api-key").read_text(encoding="utf-8").strip()
        assert opened["endpoint"] == f"http://127.0.0.1:{port}"
        assert opened["api_key_file"] == str(runtime_root / "api-key")
        assert seen["env"]["KEV_API_KEY"] == key
        assert not any(key in part for part in seen["command"])
        assert key not in json.dumps(opened)

        # the runtime refuses a client without the key; the consumer's own calls carry it
        status, _ = consumer._http_json(opened["endpoint"], "GET", "/v1/models", headers={"Authorization": "Bearer wrong"})
        assert status == 200   # _http_json replaces a caller's header with the real key
        import http.client

        raw = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        raw.request("GET", "/v1/models")
        assert raw.getresponse().status == 401
        raw.close()
    finally:
        assert consumer.close_session(opened["session"])["state"] == "closed"


def test_endpoint_reports_the_running_runtime_and_then_unloaded(tmp_path, monkeypatch, capsys, runtime_root):
    from kev import consumer

    monkeypatch.setenv("KEV_RUNTIME_PORT", str(_free_port()))
    assert consumer.runtime_endpoint()["state"] == "unloaded"

    registry = _machine_registry(tmp_path / "machine")
    config = _project_config(tmp_path / "consumer")
    _install_runtime_stub(monkeypatch)
    opened = _open(consumer, capsys, config, registry)
    try:
        assert consumer.main(["endpoint"]) == 0
        reported = json.loads(capsys.readouterr().out)
        assert reported["state"] == "ready"
        assert reported["endpoint"] == opened["endpoint"]
        assert reported["model_id"] == "kev-fixture"
        assert reported["identity"]["model_id"] == "kev-fixture"
        assert reported["auth"] == "bearer" and reported["api_key_file"] == str(runtime_root / "api-key")
        owner = json.loads((runtime_root / "owner.json").read_text(encoding="utf-8"))
        assert owner["owner_token"] not in json.dumps(reported)
    finally:
        consumer.close_session(opened["session"])
    assert consumer.runtime_endpoint()["state"] == "unloaded"


def test_occupied_port_is_reported_and_left_alone(tmp_path, monkeypatch, capsys, runtime_root):
    from kev import consumer

    other = socket.socket()
    other.bind(("0.0.0.0", 0))   # a wildcard listener SO_REUSEADDR would otherwise let us shadow on macOS
    other.listen()
    port = other.getsockname()[1]
    monkeypatch.setenv("KEV_RUNTIME_PORT", str(port))
    registry = _machine_registry(tmp_path / "machine")
    config = _project_config(tmp_path / "consumer")
    _install_runtime_stub(monkeypatch)
    try:
        assert consumer.main(["open", "--config", str(config), "--registry", str(registry)]) == 2
        failure = json.loads(capsys.readouterr().out)["error"]
        assert failure["category"] == "occupied_port"
        assert str(port) in failure["message"]
        assert consumer.runtime_endpoint()["state"] == "unloaded"
        consumer._acquire_slot()   # the failed open released the slot
    finally:
        other.close()


def test_port_in_time_wait_can_be_rebound(runtime_root):
    """Stop then Load: a runtime that closed its connections first leaves the port in TIME_WAIT for ~30 s."""
    from kev import consumer

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    client = socket.create_connection(("127.0.0.1", port))
    accepted, _ = listener.accept()
    accepted.close()   # server side closes first -> TIME_WAIT on the server port
    client.recv(1)
    client.close()
    listener.close()

    rebound = consumer._bind_runtime_socket(port)
    assert rebound.getsockname() == ("127.0.0.1", port)
    rebound.close()


def test_cli_does_not_import_the_model_stack():
    probe = "import sys, kev.consumer; print(sorted(m for m in ('torch', 'transformers', 'mlx') if m in sys.modules))"
    out = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, capture_output=True, text=True, check=True,
                         env={**os.environ, "PYTHONPATH": str(ROOT)})
    assert out.stdout.strip() == "[]"


def test_serve_allows_cross_origin_reads_only_from_loopback_pages():
    from fastapi.testclient import TestClient

    from kev import serve

    client = TestClient(serve.app)
    preflight = {"access-control-request-method": "POST", "access-control-request-headers": "content-type"}
    for origin in ("http://127.0.0.1:3001", "http://localhost:5173", "http://[::1]:8080"):
        allowed = client.options("/v1/systemone", headers={"origin": origin, **preflight})
        assert allowed.headers.get("access-control-allow-origin") == origin
    for origin in ("https://evil.example", "http://127.0.0.1.evil.example", "null"):
        refused = client.options("/v1/systemone", headers={"origin": origin, **preflight})
        assert "access-control-allow-origin" not in refused.headers

    assert serve.cors_options("https://a.example, https://b.example")["allow_origins"] == ["https://a.example", "https://b.example"]


def test_keyed_serve_answers_loopback_preflight_but_still_requires_the_key(monkeypatch):
    """A browser never sends Authorization on a CORS preflight; a keyed server must let CORSMiddleware answer it."""
    from fastapi.testclient import TestClient

    from kev import serve

    monkeypatch.setattr(serve, "API_KEY", "k" * 32)
    client = TestClient(serve.app)
    preflight = {"access-control-request-method": "POST", "access-control-request-headers": "authorization,content-type"}
    allowed = client.options("/v1/systemone", headers={"origin": "http://127.0.0.1:5173", **preflight})
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    refused = client.options("/v1/systemone", headers={"origin": "https://evil.example", **preflight})
    assert "access-control-allow-origin" not in refused.headers
    assert client.post("/v1/systemone", json={}, headers={"origin": "http://127.0.0.1:5173"}).status_code == 401
    assert client.get("/v1/models").status_code == 401


def test_serve_refuses_an_open_server_beyond_loopback(monkeypatch, capsys):
    from kev import serve

    monkeypatch.setattr(serve, "API_KEY", None)
    with pytest.raises(SystemExit) as caught:
        serve.main(["--host", "0.0.0.0", "--run", "runs/none"])
    assert caught.value.code == 2
    assert "KEV_API_KEY" in capsys.readouterr().err
