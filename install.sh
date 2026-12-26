#!/usr/bin/env bash
# Build and install KDE ThemeGen (kdethemegen) on CachyOS / Arch with KDE Plasma 6.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here/packaging/arch"

if ! command -v makepkg >/dev/null 2>&1; then
    echo "makepkg is not installed. It comes with pacman (base-devel)." >&2
    exit 1
fi

exec makepkg -si "$@"
