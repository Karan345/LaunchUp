#!/usr/bin/env bash
set -euo pipefail

MDBOOK_VERSION="0.5.4"
BIN_DIR="$HOME/.local/bin"

mkdir -p "$BIN_DIR"

# Ensure non-interactive shells (via BASH_ENV) keep ~/.local/bin on PATH.
if [ -f "$HOME/.bashrc" ]; then
  sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true
else
  touch "$HOME/.bashrc"
fi
grep -qxF 'export PATH="$HOME/.local/bin:$PATH"' "$HOME/.bashrc" \
  || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
export PATH="$BIN_DIR:$PATH"

# Install mdBook v0.5.4 if missing or a different version.
current_mdbook=""
if command -v mdbook >/dev/null 2>&1; then
  current_mdbook="$(mdbook --version 2>/dev/null || true)"
fi

if [[ "$current_mdbook" == *"v${MDBOOK_VERSION}"* ]]; then
  echo "[env-setup] mdbook v${MDBOOK_VERSION} already installed ($(command -v mdbook))."
else
  arch="$(uname -m)"
  case "$arch" in
    x86_64)  target="x86_64-unknown-linux-gnu" ;;
    aarch64|arm64) target="aarch64-unknown-linux-musl" ;;
    *)
      echo "[env-setup] Warning: unsupported Linux architecture '$arch' for prebuilt mdbook." >&2
      target=""
      ;;
  esac

  if [ -n "$target" ]; then
    url="https://github.com/rust-lang/mdBook/releases/download/v${MDBOOK_VERSION}/mdbook-v${MDBOOK_VERSION}-${target}.tar.gz"
    tmpdir="$(mktemp -d)"
    trap 'rm -rf "$tmpdir"' EXIT
    echo "[env-setup] Attempting to download mdBook v${MDBOOK_VERSION} (${target})..."
    if curl -fsSL --connect-timeout 8 --max-time 30 "$url" -o "$tmpdir/mdbook.tar.gz"; then
      tar -xzf "$tmpdir/mdbook.tar.gz" -C "$BIN_DIR" mdbook
      chmod +x "$BIN_DIR/mdbook"
      echo "[env-setup] Installed $(mdbook --version) at $BIN_DIR/mdbook"
    else
      echo "[env-setup] Warning: could not download mdBook v${MDBOOK_VERSION} (outbound access to release-assets.githubusercontent.com may be restricted)." >&2
      echo "[env-setup] Enable Turbo mode or allow release-assets.githubusercontent.com to install mdbook locally; GitHub Actions will still build Knowledge/ on push." >&2
    fi
    rm -rf "$tmpdir"
    trap - EXIT
  fi
fi

# Verify C++ and Rust compilers for dual-language DSA snippet verification.
if command -v g++ >/dev/null 2>&1; then
  echo "[env-setup] C++ compiler: $(g++ --version | head -n 1)"
else
  echo "[env-setup] Warning: g++ not found on PATH." >&2
fi

if command -v rustc >/dev/null 2>&1; then
  echo "[env-setup] Rust compiler: $(rustc --version)"
else
  echo "[env-setup] Warning: rustc not found on PATH." >&2
fi

if command -v python3 >/dev/null 2>&1; then
  echo "[env-setup] Python: $(python3 --version)"
fi

echo "[env-setup] Environment setup complete."
