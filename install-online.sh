#!/usr/bin/env bash
# One-command installer for KDE ThemeGen from GitHub.
#
# Usage:
#   bash -c "$(curl -fsSL https://raw.githubusercontent.com/spngbby/KDE_plasma_theme/main/install-online.sh)"
set -euo pipefail

repo_url="https://github.com/spngbby/KDE_plasma_theme.git"

fail() {
    echo "Error: $*" >&2
    exit 1
}

if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
    fail "Run this as your normal user, not with sudo or as root (makepkg refuses to run as root; it will ask for your password when needed)."
fi

command -v git >/dev/null 2>&1 || fail "git is not installed. Install it with: sudo pacman -S --needed git base-devel"
command -v pacman >/dev/null 2>&1 || fail "This installer targets Arch/CachyOS with pacman and makepkg."
command -v makepkg >/dev/null 2>&1 || fail "makepkg is not installed. Install it with: sudo pacman -S --needed git base-devel"

tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/kdethemegen-install.XXXXXX")"
trap 'rm -rf "$tmpdir"' EXIT

echo "Cloning KDE ThemeGen into a temporary directory..."
git clone --depth 1 "$repo_url" "$tmpdir/KDE_plasma_theme"

echo "Building and installing KDE ThemeGen..."
"$tmpdir/KDE_plasma_theme/install.sh"

echo "Done. Launch \"KDE ThemeGen\" from the application menu or run: kdethemegen-app"
