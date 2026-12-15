#!/usr/bin/env bash
# Run with bash setup.sh [--model] [--start] [--dry-run]
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$HOME/.codex/bin:$PATH"
model=0 start=0 dry=0
for arg in "$@"; do
  case "$arg" in
    --model) model=1 ;;
    --start) start=1 ;;
    --dry-run) dry=1 ;;
    *) echo "Usage: bash setup.sh [--model] [--start] [--dry-run]" >&2; exit 2 ;;
  esac
done

if (( EUID == 0 && !dry )); then
  echo "Run as your normal Ubuntu user. Only system packages need sudo." >&2
  exit 1
fi
command -v apt-get >/dev/null || { echo "Requires Ubuntu or Ubuntu on WSL." >&2; exit 1; }
packages=()
for pkg in python3 curl zstd ca-certificates; do
  if [[ $(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true) != 'install ok installed' ]]; then
    packages+=("$pkg")
  fi
done
if (( ${#packages[@]} )); then
  echo "Required packages: ${packages[*]}"
  if ((!dry)); then
    sudo apt-get update
    sudo apt-get install -y "${packages[@]}"
  fi
fi
if ((!dry)); then
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else "Python 3.9+ required")'
  tempdir=$(mktemp -d)
  trap 'rm -rf -- "$tempdir"' EXIT
fi

failed=0
install_cli() {
  local name=$1 url=$2 shell=$3
  if command -v "$name" >/dev/null; then
    echo "Already installed: $(command -v "$name")"
    return
  fi
  echo "Install $name from $url"
  if ((dry)); then return; fi
  if curl --proto '=https' --proto-redir '=https' -fsSL --retry 2 "$url" -o "$tempdir/$name.sh" &&
     "$shell" "$tempdir/$name.sh" && command -v "$name" >/dev/null; then
    echo "Ready: $name"
  else
    echo "Could not install or locate $name. Check the installer output and PATH." >&2
    failed=1
  fi
}

install_cli claude https://claude.ai/install.sh bash
install_cli codex https://chatgpt.com/codex/install.sh sh
install_cli ollama https://ollama.com/install.sh sh
if ((model)); then
  name=${CODELABS_MODEL:-qwen2.5-coder:7b}
  echo "Check local model $name (may download several GB)"
  if ((!dry)); then
    if ! ollama list >/dev/null 2>&1; then
      echo "Start ollama serve in another terminal, then rerun setup with --model." >&2
      failed=1
    elif ! ollama show "$name" >/dev/null 2>&1; then
      ollama pull "$name" || failed=1
    fi
  fi
fi
if ((dry)); then echo "Preview only. No changes made."; exit 0; fi
echo 'In your terminal, sign in with claude and codex login using your own accounts.'
if ((failed)); then echo "Setup incomplete. Rerun after resolving the errors." >&2; exit 1; fi
if ((start)); then python3 launch.py; fi
