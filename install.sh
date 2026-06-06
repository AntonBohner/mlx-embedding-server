#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${MLX_EMBED_INSTALL_REPO:-https://github.com/antonboehner/mlx-embedding-server.git}"
INSTALL_DIR="${MLX_EMBED_INSTALL_DIR:-$HOME/.local/src/mlx-embedding-server}"
SCRIPT_PATH="${BASH_SOURCE[0]:-$0}"
SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" 2>/dev/null && pwd || true)"

# If this script is executed from a raw curl pipe, it is not inside the repo.
# Clone/update the repo first, then run the checked-out installer.
if [[ ! -f "$SCRIPT_DIR/scripts/install-launch-agent.sh" ]]; then
  if ! command -v git >/dev/null 2>&1; then
    echo "ERROR: git is required for the one-line installer." >&2
    exit 1
  fi
  mkdir -p "$(dirname "$INSTALL_DIR")"
  if [[ -d "$INSTALL_DIR/.git" ]]; then
    git -C "$INSTALL_DIR" pull --ff-only
  else
    git clone "$REPO_URL" "$INSTALL_DIR"
  fi
  exec "$INSTALL_DIR/install.sh" "$@"
fi

exec "$SCRIPT_DIR/scripts/install-launch-agent.sh" "$@"
