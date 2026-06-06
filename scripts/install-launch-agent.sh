#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
MODERN_HOME="$HOME/.mlx-embedding-server"
LEGACY_HOME="$HOME/.qwen-embedding-server"
DEFAULT_LABEL="com.local.mlx-embedding-server"
LEGACY_LABEL="com.anton.qwen-embedding-server"

if [[ -n "${MLX_EMBED_SERVICE_HOME:-}" ]]; then
  SERVICE_HOME="${MLX_EMBED_SERVICE_HOME}"
elif [[ -n "${QWEN_EMBED_SERVICE_HOME:-}" ]]; then
  SERVICE_HOME="${QWEN_EMBED_SERVICE_HOME}"
elif [[ -d "$LEGACY_HOME" && ! -d "$MODERN_HOME" ]]; then
  SERVICE_HOME="$LEGACY_HOME"
else
  SERVICE_HOME="$MODERN_HOME"
fi

SERVICE_RUNTIME="${MLX_EMBED_RUNTIME_DIR:-${QWEN_EMBED_RUNTIME_DIR:-$SERVICE_HOME/runtime}}"
SERVICE_ENV="${MLX_EMBED_SERVICE_ENV:-${QWEN_EMBED_SERVICE_ENV:-$SERVICE_HOME/service.env}}"
SERVICE_BIN="$HOME/bin/mlxembed-daemon"
CLI_LINK="$HOME/bin/mlxembed"
LEGACY_CLI_LINK="$HOME/bin/qwenembed"
PLIST_TEMPLATE="$REPO_ROOT/launchd/mlx-embedding-server.plist"

if [[ -n "${MLX_EMBED_LAUNCHD_LABEL:-}" ]]; then
  LABEL="${MLX_EMBED_LAUNCHD_LABEL}"
elif [[ -n "${QWEN_EMBED_LAUNCHD_LABEL:-}" ]]; then
  LABEL="${QWEN_EMBED_LAUNCHD_LABEL}"
elif [[ -f "$HOME/Library/LaunchAgents/${LEGACY_LABEL}.plist" && ! -f "$HOME/Library/LaunchAgents/${DEFAULT_LABEL}.plist" ]]; then
  LABEL="$LEGACY_LABEL"
else
  LABEL="$DEFAULT_LABEL"
fi
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"

set_env_line() {
  local key="$1"
  local value="$2"
  local tmp="${SERVICE_ENV}.tmp"
  touch "$SERVICE_ENV"
  if grep -q "^${key}=" "$SERVICE_ENV"; then
    sed "s#^${key}=.*#${key}=${value}#" "$SERVICE_ENV" > "$tmp"
  else
    cp "$SERVICE_ENV" "$tmp"
    printf '%s=%s\n' "$key" "$value" >> "$tmp"
  fi
  mv "$tmp" "$SERVICE_ENV"
}

mkdir -p "$HOME/bin" "$HOME/Library/LaunchAgents" "$SERVICE_RUNTIME" "$(dirname "$SERVICE_ENV")"
install -m 755 "$REPO_ROOT/bin/qwenembed-daemon" "$SERVICE_BIN"
ln -sfn "$REPO_ROOT/bin/mlxembed" "$CLI_LINK"
ln -sfn "$REPO_ROOT/bin/qwenembed" "$LEGACY_CLI_LINK"

if [[ ! -s "$SERVICE_ENV" ]]; then
  cp "$REPO_ROOT/.env.example" "$SERVICE_ENV"
fi

set_env_line "MLX_EMBED_REPO_ROOT" "$REPO_ROOT"
set_env_line "MLX_EMBED_RUNTIME_DIR" "$SERVICE_RUNTIME"
set_env_line "MLX_EMBED_LAUNCHD_LABEL" "$LABEL"
if ! grep -q '^MLX_EMBED_PYTHON_BIN=' "$SERVICE_ENV" && ! grep -q '^QWEN_EMBED_PYTHON_BIN=' "$SERVICE_ENV"; then
  if [[ -x "/opt/miniconda3/envs/mlx-embed/bin/python" ]]; then
    set_env_line "MLX_EMBED_PYTHON_BIN" "/opt/miniconda3/envs/mlx-embed/bin/python"
  fi
fi
chmod 600 "$SERVICE_ENV"

sed \
  -e "s#__LABEL__#${LABEL}#g" \
  -e "s#__SERVICE_BIN__#${SERVICE_BIN}#g" \
  -e "s#__SERVICE_HOME__#${SERVICE_HOME}#g" \
  -e "s#__SERVICE_RUNTIME__#${SERVICE_RUNTIME}#g" \
  "$PLIST_TEMPLATE" > "$PLIST_DST"
chmod 644 "$PLIST_DST"

launchctl bootout "gui/$(id -u)" "$PLIST_DST" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
launchctl enable "gui/$(id -u)/${LABEL}"
launchctl kickstart -k "gui/$(id -u)/${LABEL}"

echo "LaunchAgent installed: $PLIST_DST"
echo "CLI: $CLI_LINK"
echo "Legacy CLI alias: $LEGACY_CLI_LINK"
echo "Daemon: $SERVICE_BIN"
echo "Service env: $SERVICE_ENV"
