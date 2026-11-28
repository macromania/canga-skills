#!/usr/bin/env bash
# Install a pinned waza release and verify it against SHA-256 sums committed here.
# The sums come from the v0.42.0 release's checksums.txt; a mismatch aborts the install.
set -euo pipefail

VERSION="v0.42.0"
DEST_DIR="${WAZA_INSTALL_DIR:-$HOME/.local/bin}"

sha_for() {
  case "$1" in
    waza-darwin-arm64) echo "4bf97aff186753b945ac16f7101ae22be791e5b4cd040dad69a3b88211c1cfe9" ;;
    waza-darwin-amd64) echo "716d6653b4d62c69cc7f5a4b272a381cd6ec7476a56fafde8dfad6d74592e66a" ;;
    waza-linux-arm64)  echo "c799144b16d1dbebb3cd065501a320517a229bf90f23a92cde19633448666647" ;;
    waza-linux-amd64)  echo "9865ce51080d005e34db343bda2d63280de864a30f9a95d6c986bf026935b40f" ;;
    *) echo "unsupported platform asset: $1" >&2; return 1 ;;
  esac
}

case "$(uname -s)" in Darwin) os=darwin ;; Linux) os=linux ;; *) echo "unsupported OS" >&2; exit 1 ;; esac
case "$(uname -m)" in arm64|aarch64) arch=arm64 ;; x86_64|amd64) arch=amd64 ;; *) echo "unsupported arch" >&2; exit 1 ;; esac
asset="waza-${os}-${arch}"
want="$(sha_for "$asset")"

if command -v waza >/dev/null 2>&1 && waza --version 2>/dev/null | grep -q "${VERSION#v}"; then
  echo "waza ${VERSION} already installed at $(command -v waza)"
  exit 0
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
echo "Downloading ${asset} ${VERSION}..."
curl -fsSL -o "$tmp/$asset" "https://github.com/microsoft/waza/releases/download/${VERSION}/${asset}"
got="$(shasum -a 256 "$tmp/$asset" | awk '{print $1}')"
if [ "$got" != "$want" ]; then
  echo "checksum mismatch for ${asset}: got ${got}, want ${want}" >&2
  exit 1
fi
mkdir -p "$DEST_DIR"
install -m 0755 "$tmp/$asset" "$DEST_DIR/waza"
echo "Installed waza ${VERSION} to ${DEST_DIR}/waza (sha256 ${got})"
