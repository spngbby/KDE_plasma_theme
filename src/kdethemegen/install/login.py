"""Optional privileged plasmalogin wallpaper installation."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

LOGIN_WALLPAPER_DIR = Path("/var/lib/plasmalogin/wallpapers")
LOGIN_CONFIG = Path("/etc/plasmalogin.conf")
GREETER_WALLPAPER_SECTION = "[Greeter][Wallpaper][org.kde.image][General]"


def greeter_config(current: str, image_uri: str) -> str:
    """Replace only the greeter wallpaper section, keeping everything else."""

    kept: list[str] = []
    skipping = False
    for line in current.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            skipping = stripped == GREETER_WALLPAPER_SECTION
        if not skipping:
            kept.append(line)
    while kept and not kept[-1].strip():
        kept.pop()
    kept.extend(["", GREETER_WALLPAPER_SECTION, f"Image={image_uri}", ""])
    return "\n".join(kept)


@dataclass(frozen=True)
class LoginPlan:
    package: Path
    theme_name: str
    target_dir: Path
    config_path: Path
    config_text: str


def build_login_plan(package: Path | str, theme_name: str, *,
                     config_path: Path | str = LOGIN_CONFIG,
                     wallpaper_dir: Path | str = LOGIN_WALLPAPER_DIR) -> LoginPlan:
    package = Path(package)
    target = Path(wallpaper_dir) / theme_name
    config_path = Path(config_path)
    try:
        current = config_path.read_text() if config_path.exists() else ""
    except OSError:
        current = ""
    return LoginPlan(
        package=package,
        theme_name=theme_name,
        target_dir=target,
        config_path=config_path,
        config_text=greeter_config(current, f"file://{target}"),
    )


def execute_login_plan(plan: LoginPlan, *, dry_run: bool, log=print) -> Path:
    log(f"  install login wallpaper -> {plan.target_dir} (pkexec)")
    if dry_run:
        log(f"  update {plan.config_path} -> Image=file://{plan.target_dir}")
        return plan.target_dir
    if shutil.which("pkexec") is None:
        raise RuntimeError("pkexec is required to install the login screen")
    fd, staged = tempfile.mkstemp(prefix="plasmalogin-", suffix=".conf")
    try:
        with os.fdopen(fd, "w") as handle:
            handle.write(plan.config_text)
        script = " && ".join([
            f"mkdir -p {shlex.quote(str(plan.target_dir.parent))}",
            f"rm -rf {shlex.quote(str(plan.target_dir))}",
            f"cp -r {shlex.quote(str(plan.package))} "
            f"{shlex.quote(str(plan.target_dir))}",
            f"chmod -R a+rX {shlex.quote(str(plan.target_dir))}",
            f"install -m 644 {shlex.quote(staged)} "
            f"{shlex.quote(str(plan.config_path))}",
        ])
        result = subprocess.run(["pkexec", "sh", "-c", script], check=False)
        if result.returncode != 0:
            raise RuntimeError(
                f"login screen install failed (pkexec exit code "
                f"{result.returncode}); nothing was changed if the password "
                "was not entered"
            )
    finally:
        Path(staged).unlink(missing_ok=True)
    return plan.target_dir
