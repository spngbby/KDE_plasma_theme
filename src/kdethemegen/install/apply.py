"""Execute an install plan: copy files, edit configs, apply the theme."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .login import LoginPlan, execute_login_plan
from .plan import InstallPlan, build_plan

PANEL_SECTION = re.compile(
    r"(^\[PlasmaViews\]\[Panel \d+\][ \t]*\n)(.*?)(?=^\[|\Z)",
    re.M | re.S,
)


@dataclass
class InstallOutcome:
    installed: dict[str, str] = field(default_factory=dict)
    backup_dir: Path | None = None
    commands: list[list[str]] = field(default_factory=list)
    failures: list[tuple[list[str], int, str]] = field(default_factory=list)
    login_target: Path | None = None
    panel_changed: int = 0


def sync_panel_opacity(config: Path, opacity: int, *, log=print,
                       dry_run: bool = False) -> int:
    try:
        text = Path(config).read_text()
    except OSError:
        log(f"  ! panel configuration not found: {config}")
        return 0
    changed = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal changed
        header, body = match.group(1), match.group(2)
        key = re.search(r"^panelOpacity=.*$", body, re.M)
        if key:
            if key.group(0).strip() == f"panelOpacity={opacity}":
                return match.group(0)
            changed += 1
            return header + re.sub(
                r"^panelOpacity=.*$", f"panelOpacity={opacity}", body,
                count=1, flags=re.M,
            )
        changed += 1
        return header + f"panelOpacity={opacity}\n" + body

    updated = PANEL_SECTION.sub(replace, text)
    if changed and not dry_run:
        Path(config).write_text(updated)
    log(f"  panelOpacity={opacity} on {changed} panel(s)")
    return changed


def _remove_target(target: Path) -> None:
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.is_dir():
        shutil.rmtree(target)


def _copy_into_place(source: Path, target: Path, is_dir: bool) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if is_dir:
        if target.exists() or target.is_symlink():
            _remove_target(target)
        shutil.copytree(source, target, symlinks=True)
    else:
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        shutil.copy2(source, target)


def _backup(paths: list[Path], root: Path, log) -> Path | None:
    existing = [path for path in paths if path.is_file()]
    if not existing:
        return None
    root.mkdir(parents=True, exist_ok=True)
    for index, path in enumerate(existing):
        name = path.name
        if any((root / candidate).name == name for candidate in existing[:index]):
            name = f"{index}-{name}"
        shutil.copy2(path, root / name)
    log(f"  backup -> {root}")
    return root


def _state_root() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or str(
        Path.home() / ".local" / "state"
    )
    return Path(base) / "kdethemegen" / "backups"


def _restart_plasmashell(log, dry_run: bool) -> None:
    log("  restarting plasmashell to reload all panel backgrounds")
    if dry_run:
        log("  $ systemctl --user restart plasma-plasmashell.service")
        return
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        log("  ! no graphical session; restart plasmashell to apply")
        return
    if shutil.which("systemctl"):
        result = subprocess.run(
            ["systemctl", "--user", "restart", "plasma-plasmashell.service"],
            check=False, capture_output=True, text=True,
        )
        if result.returncode == 0:
            return
    if shutil.which("kquitapp6"):
        subprocess.run(["kquitapp6", "plasmashell"], check=False,
                       capture_output=True, text=True)
        time.sleep(0.5)
    if shutil.which("plasmashell"):
        subprocess.Popen(
            ["plasmashell", "--replace"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def _resolve_command(argv: tuple[str, ...],
                     alternates: tuple[tuple[str, ...], ...],
                     log) -> list[str] | None:
    for candidate in (argv, *alternates):
        if shutil.which(candidate[0]):
            return list(candidate)
    log(f"  ! skipped, tool not found: {argv[0]}")
    return None


def execute_plan(plan: InstallPlan, *, apply: bool = True,
                 dry_run: bool = False, log=print,
                 state_dir: Path | str | None = None) -> InstallOutcome:
    outcome = InstallOutcome()
    log(f"installing {plan.name}")

    for copy in plan.copies:
        log(f"  copy {copy.source} -> {copy.target}")
        if not dry_run:
            _copy_into_place(copy.source, copy.target, copy.is_dir)
        outcome.installed[copy.component] = str(copy.target)

    config_paths = [write.path for write in plan.config_writes]
    if apply:
        if plan.panel_config is not None:
            config_paths.append(plan.panel_config)
        config_paths.extend(plan.config_backups)
    if config_paths and not dry_run:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        root = Path(state_dir) if state_dir is not None else _state_root()
        outcome.backup_dir = _backup(
            config_paths, root / f"{plan.name}-{stamp}", log
        )

    for write in plan.config_writes:
        log(f"  {write.description}: {write.path}")
        if not dry_run:
            write.path.parent.mkdir(parents=True, exist_ok=True)
            write.path.write_text(write.content)

    if plan.login is not None:
        outcome.login_target = execute_login_plan(
            plan.login, dry_run=dry_run, log=log
        )

    if apply:
        log("applying theme to the current session")
        for command in plan.commands:
            if dry_run:
                log("  $ " + " ".join(command.argv))
                outcome.commands.append(list(command.argv))
                continue
            resolved = _resolve_command(
                command.argv, command.alternates, log
            )
            if resolved is None:
                continue
            log("  $ " + " ".join(resolved))
            outcome.commands.append(resolved)
            try:
                result = subprocess.run(
                    resolved, check=False, capture_output=True, text=True
                )
            except OSError as exc:  # pragma: no cover - environment dependent
                log(f"  ! could not run {resolved[0]}: {exc}")
                outcome.failures.append((resolved, 127, str(exc)))
                continue
            if result.returncode != 0:
                detail = (result.stderr or result.stdout).strip().splitlines()
                message = detail[-1] if detail else ""
                log(f"  ! {resolved[0]} exited {result.returncode}: {message}")
                outcome.failures.append((resolved, result.returncode, message))

        if plan.panel_config is not None and plan.panel_opacity is not None:
            changed = sync_panel_opacity(
                plan.panel_config, plan.panel_opacity, log=log, dry_run=dry_run
            )
            outcome.panel_changed = changed
            if changed:
                _restart_plasmashell(log, dry_run)
        log("  note: restart running apps to pick up the application style")
    return outcome


def install(theme_dir: Path | str, *, login: bool = False,
            apply: bool = True, dry_run: bool = False, log=print,
            home: Path | str | None = None,
            state_dir: Path | str | None = None) -> InstallOutcome:
    plan = build_plan(theme_dir, home=home, login=login)
    return execute_plan(plan, apply=apply, dry_run=dry_run, log=log,
                        state_dir=state_dir)
