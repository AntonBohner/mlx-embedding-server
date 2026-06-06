from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_LABEL = "com.local.mlx-embedding-server"
LEGACY_LABEL = "com.anton.qwen-embedding-server"
MODERN_HOME = Path.home() / ".mlx-embedding-server"
LEGACY_HOME = Path.home() / ".qwen-embedding-server"


def _legacy_name(name: str) -> str:
    return name.replace("MLX_EMBED_", "QWEN_EMBED_", 1)


def _env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name) or os.environ.get(_legacy_name(name)) or default


def _env_from(values: dict[str, str], name: str, default: str | None = None) -> str | None:
    return values.get(name) or values.get(_legacy_name(name)) or _env(name, default)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _prefer_legacy_home() -> bool:
    return LEGACY_HOME.exists() and not MODERN_HOME.exists()


def service_home() -> Path:
    configured = _env("MLX_EMBED_SERVICE_HOME")
    if configured:
        return Path(configured).expanduser()
    return LEGACY_HOME if _prefer_legacy_home() else MODERN_HOME


def runtime_dir() -> Path:
    env = load_service_env()
    configured = _env_from(env, "MLX_EMBED_RUNTIME_DIR")
    if configured:
        return Path(configured).expanduser()
    return service_home() / "runtime"


def launchd_label() -> str:
    env = load_service_env()
    configured = _env_from(env, "MLX_EMBED_LAUNCHD_LABEL")
    if configured:
        return configured
    launch_agents = Path.home() / "Library" / "LaunchAgents"
    modern = launch_agents / f"{DEFAULT_LABEL}.plist"
    legacy = launch_agents / f"{LEGACY_LABEL}.plist"
    if legacy.exists() and not modern.exists():
        return LEGACY_LABEL
    return DEFAULT_LABEL


def launch_agent_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{launchd_label()}.plist"


def service_env_path() -> Path:
    configured = _env("MLX_EMBED_SERVICE_ENV")
    if configured:
        return Path(configured).expanduser()
    return service_home() / "service.env"


def load_service_env() -> dict[str, str]:
    values: dict[str, str] = {}
    path = service_env_path()
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def base_url() -> str:
    env = load_service_env()
    host = _env_from(env, "MLX_EMBED_HOST", "127.0.0.1") or "127.0.0.1"
    port = _env_from(env, "MLX_EMBED_PORT", "8791") or "8791"
    active_port = runtime_dir() / "active-port"
    if active_port.exists():
        value = active_port.read_text(encoding="utf-8").strip()
        if value:
            port = value
    return f"http://{host}:{port}"


def first_api_key() -> str | None:
    raw = _env_from(load_service_env(), "MLX_EMBED_API_KEYS", "") or ""
    for item in raw.split(","):
        key = item.strip()
        if key:
            return key
    return None


def model_id() -> str:
    return _env_from(load_service_env(), "MLX_EMBED_MODEL_ID", "qwen3-embedding-local") or "qwen3-embedding-local"


def fetch_json(path: str, *, method: str = "GET", payload: dict[str, Any] | None = None) -> tuple[int, Any, str | None]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    api_key = first_api_key()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(base_url() + path, data=body, method=method, headers=headers)
    try:
        with urlopen(request, timeout=60) as response:
            raw = response.read().decode("utf-8", errors="replace")
            return response.status, json.loads(raw), None
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        return exc.status, None, raw
    except (URLError, TimeoutError) as exc:
        return 0, None, str(exc)


def run_script(path: Path, *args: str) -> int:
    return subprocess.call([str(path), *args], cwd=repo_root())


def run_launchctl(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["/bin/launchctl", *args],
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def cmd_install(_args: argparse.Namespace) -> int:
    return run_script(repo_root() / "scripts" / "install-launch-agent.sh")


def cmd_start(args: argparse.Namespace) -> int:
    label = launchd_label()
    plist = launch_agent_path()
    if not plist.exists():
        return cmd_install(args)
    result = run_launchctl("kickstart", "-k", f"gui/{os.getuid()}/{label}")
    if result.returncode == 0:
        return 0
    bootstrap = run_launchctl("bootstrap", f"gui/{os.getuid()}", str(plist))
    if bootstrap.returncode != 0:
        sys.stderr.write(bootstrap.stderr or result.stderr)
        return bootstrap.returncode
    run_launchctl("enable", f"gui/{os.getuid()}/{label}")
    return run_launchctl("kickstart", "-k", f"gui/{os.getuid()}/{label}").returncode


def cmd_stop(_args: argparse.Namespace) -> int:
    plist = launch_agent_path()
    if not plist.exists():
        print("LaunchAgent: not installed")
        return 0
    result = run_launchctl("bootout", f"gui/{os.getuid()}", str(plist))
    if result.returncode != 0 and result.stderr:
        sys.stderr.write(result.stderr)
    return 0 if result.returncode in {0, 5} else result.returncode


def cmd_restart(args: argparse.Namespace) -> int:
    cmd_stop(args)
    return cmd_start(args)


def cmd_serve(_args: argparse.Namespace) -> int:
    return run_script(repo_root() / "bin" / "qwenembed-daemon")


def cmd_status(_args: argparse.Namespace) -> int:
    label = launchd_label()
    plist = launch_agent_path()
    print(f"Service home: {service_home()}")
    print(f"Service env:  {service_env_path()}")
    print(f"LaunchAgent:  {'installed' if plist.exists() else 'not installed'} ({label})")
    result = run_launchctl("print", f"gui/{os.getuid()}/{label}")
    print(f"LaunchAgent state: {'loaded' if result.returncode == 0 else 'not loaded'}")
    status, payload, error = fetch_json("/health")
    if payload:
        print(f"API: {payload.get('status')} ({base_url()})")
        print(f"Model: {payload.get('model_id')}")
        print(f"Loaded: {payload.get('loaded')}")
        print(f"Native dimensions: {payload.get('native_dimensions')}")
        print(f"Model path: {payload.get('model_path')}")
        return 0
    print(f"API: offline ({base_url()})")
    if error:
        print(f"API error: {error}")
    return 1


def cmd_logs(args: argparse.Namespace) -> int:
    path = runtime_dir() / ("mlx-embedding-server.err.log" if args.error else "mlx-embedding-server.log")
    legacy_path = runtime_dir() / ("qwen-embedding-server.err.log" if args.error else "qwen-embedding-server.log")
    if not path.exists() and legacy_path.exists():
        path = legacy_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    tail_args = ["tail"]
    if args.follow:
        tail_args.append("-f")
    tail_args.extend(["-n", str(args.lines), str(path)])
    return subprocess.call(tail_args)


def cmd_smoke(_args: argparse.Namespace) -> int:
    status, payload, error = fetch_json("/health")
    if not payload:
        print(f"health failed: {error}")
        return 1
    print("health ok")
    status, payload, error = fetch_json("/v1/models")
    if not payload:
        print(f"models failed: {error}")
        return 1
    print("models ok")
    status, payload, error = fetch_json(
        "/v1/embeddings",
        method="POST",
        payload={"model": model_id(), "input": "Local embedding smoke test."},
    )
    if not payload:
        print(f"embeddings failed: {error}")
        return 1
    dimensions = len(payload["data"][0]["embedding"])
    print(f"embeddings ok ({dimensions} dimensions)")
    return 0


def cmd_unload(_args: argparse.Namespace) -> int:
    status, payload, error = fetch_json("/admin/unload", method="POST", payload={})
    if not payload:
        print(f"unload failed: {error}")
        return 1
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog=Path(sys.argv[0]).name or "mlxembed")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("install", help="install and start the macOS LaunchAgent").set_defaults(func=cmd_install)
    subparsers.add_parser("start", help="start the LaunchAgent").set_defaults(func=cmd_start)
    subparsers.add_parser("stop", help="stop the LaunchAgent").set_defaults(func=cmd_stop)
    subparsers.add_parser("restart", help="restart the LaunchAgent").set_defaults(func=cmd_restart)
    subparsers.add_parser("serve", help="run the server in the foreground").set_defaults(func=cmd_serve)
    subparsers.add_parser("status", help="check service and API status").set_defaults(func=cmd_status)
    subparsers.add_parser("smoke", help="test health, models, and embeddings").set_defaults(func=cmd_smoke)
    subparsers.add_parser("unload", help="unload the model from memory").set_defaults(func=cmd_unload)

    logs_parser = subparsers.add_parser("logs", help="show service logs")
    logs_parser.add_argument("-f", "--follow", action="store_true", help="follow logs")
    logs_parser.add_argument("-n", "--lines", type=int, default=80, help="number of lines")
    logs_parser.add_argument("--error", action="store_true", help="show stderr log")
    logs_parser.set_defaults(func=cmd_logs)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
