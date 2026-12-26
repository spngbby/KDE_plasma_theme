"""Command line interface for kdethemegen (flags generated from the option model)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ..build.pipeline import build_theme
from ..imaging.ffmpeg import extract_palette
from ..install.apply import install as install_theme
from ..layout.backup import (
    LayoutError,
    backup as backup_layout,
    default_layouts_root,
    list_backups,
    resolve_backup,
    restore as restore_layout,
)
from ..library.library import (
    default_library,
    find_theme,
    list_themes,
    source_image,
)
from ..model.options import (
    ThemeOptions,
    option_specs,
    parse_resolutions,
)
from ..paths import migrate_legacy_paths


def _add_option_flags(parser: argparse.ArgumentParser) -> None:
    for spec in option_specs():
        if not spec.cli:
            continue
        kwargs: dict = {
            "dest": spec.dest,
            "default": argparse.SUPPRESS,
            "help": (spec.help or spec.label).replace("%", "%%"),
        }
        if spec.kind == "bool":
            parser.add_argument(
                spec.flag, action=argparse.BooleanOptionalAction, **kwargs
            )
        elif spec.kind == "choice":
            parser.add_argument(
                spec.flag, choices=spec.choices,
                type=lambda value: value.strip().lower(), **kwargs,
            )
        elif spec.kind == "int":
            parser.add_argument(spec.flag, type=int, **kwargs)
        elif spec.kind == "float":
            parser.add_argument(spec.flag, type=float, **kwargs)
        else:
            parser.add_argument(spec.flag, type=str, **kwargs)


def _options_from_args(args: argparse.Namespace) -> ThemeOptions:
    if args.options:
        base = ThemeOptions.from_dict(
            json.loads(Path(args.options).read_text())
        )
    else:
        base = ThemeOptions()
    updates: dict[str, object] = {}
    for spec in option_specs():
        if spec.cli and hasattr(args, spec.dest):
            updates[spec.path] = getattr(args, spec.dest)
    if args.resolution:
        data = base.to_dict()
        data["resolutions"] = [
            list(r) for r in parse_resolutions(args.resolution)
        ]
        base = ThemeOptions.from_dict(data)
    if updates:
        from ..model.options import apply_updates

        base = apply_updates(base, updates)
    return base.normalized()


def _build(args: argparse.Namespace) -> int:
    options = _options_from_args(args)
    log = None if args.quiet else print
    out_root = Path(args.out).expanduser() if args.out else default_library()
    theme = build_theme(
        Path(args.image).expanduser(), args.name, out_root,
        options=options, log=log,
    )
    print(theme)
    return 0


def _install(args: argparse.Namespace) -> int:
    outcome = install_theme(
        Path(args.theme_dir), login=args.login, apply=not args.no_apply,
        dry_run=args.dry_run,
    )
    if outcome.failures and not args.dry_run:
        print(f"{len(outcome.failures)} apply command(s) failed")
    return 0


def _palette(args: argparse.Namespace) -> int:
    print(json.dumps(extract_palette(Path(args.image)).as_hex(), indent=2))
    return 0


def _library_root(args: argparse.Namespace) -> Path:
    return Path(args.library).expanduser() if args.library else default_library()


def _list(args: argparse.Namespace) -> int:
    root = _library_root(args)
    themes = list_themes(root)
    if not themes:
        print(f"no themes in {root}")
        return 0
    for theme in themes:
        print(
            f"{theme.name}\t{theme.accent or '-'}\t{theme.created}\t"
            f"{theme.look_and_feel_id or '-'}\t{theme.path}"
        )
    return 0


def _apply(args: argparse.Namespace) -> int:
    root = _library_root(args)
    path = find_theme(root, args.name)
    if path is None:
        print(f"theme {args.name!r} not found in {root}")
        return 1
    outcome = install_theme(
        path, login=args.login, apply=not args.no_apply,
        dry_run=args.dry_run,
    )
    if outcome.failures and not args.dry_run:
        print(f"{len(outcome.failures)} apply command(s) failed")
    return 0


def _regenerate(args: argparse.Namespace) -> int:
    root = _library_root(args)
    path = find_theme(root, args.name)
    if path is None:
        print(f"theme {args.name!r} not found in {root}")
        return 1
    image = source_image(path)
    manifest_options = json.loads((path / "manifest.json").read_text()).get(
        "options"
    )
    options = ThemeOptions.from_dict(manifest_options)
    log = None if args.quiet else print
    build_theme(image, args.name, root, options=options, log=log)
    return 0


def _layouts_root(args: argparse.Namespace) -> Path:
    override = getattr(args, "layouts", None)
    return Path(override).expanduser() if override else default_layouts_root()


def _layout_backup(args: argparse.Namespace) -> int:
    try:
        path = backup_layout(args.name, root=_layouts_root(args))
    except LayoutError as exc:
        print(f"layout backup failed: {exc}")
        return 1
    print(path)
    return 0


def _layout_list(args: argparse.Namespace) -> int:
    root = _layouts_root(args)
    snapshots = list_backups(root)
    if not snapshots:
        print(f"no layout snapshots in {root}")
        return 0
    for entry in snapshots:
        label = entry.label or "-"
        print(f"{entry.name}\t{label}\t{entry.subtitle()}\t{entry.path}")
    return 0


def _layout_restore(args: argparse.Namespace) -> int:
    root = _layouts_root(args)
    try:
        archive = resolve_backup(root, args.name)
    except LayoutError as exc:
        print(f"layout restore failed: {exc}")
        return 1
    if not args.yes:
        print("This replaces your current Plasma layout files.")
        print("A safety snapshot of the current layout is saved first.")
        try:
            answer = input("Restore? [y/N] ").strip().lower()
        except EOFError:
            answer = ""
        if answer not in ("y", "yes"):
            print("cancelled")
            return 1
    try:
        result = restore_layout(archive, root=root)
    except LayoutError as exc:
        print(f"layout restore failed: {exc}")
        return 1
    print(f"restored {len(result.restored)} item(s) from {result.source}")
    if result.safety_backup is not None:
        print(f"safety snapshot saved: {result.safety_backup}")
    print("log out and back in to apply the restored layout")
    return 0


def _app(_args: argparse.Namespace) -> int:
    import sys

    from ..gui.app import main as gui_main

    return gui_main([sys.argv[0]])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kdethemegen", description="Build a KDE Plasma theme from an image."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="generate a complete theme from an image")
    build.add_argument("image", help="source image (any ffmpeg-supported format)")
    build.add_argument("--name", required=True, help="theme name")
    build.add_argument("--out", default=None,
                       help="output library directory (default: library)")
    build.add_argument("--resolution", action="append", metavar="WxH",
                       help="wallpaper resolution (repeatable)")
    build.add_argument("--options", metavar="JSON",
                       help="theme options JSON (explicit flags override it)")
    build.add_argument("--quiet", action="store_true")
    _add_option_flags(build)
    build.set_defaults(func=_build)

    install = sub.add_parser("install",
                             help="install and apply a generated theme")
    install.add_argument("theme_dir")
    install.add_argument("--login", action="store_true",
                         help="also install the login screen wallpaper (pkexec)")
    install.add_argument("--no-apply", action="store_true",
                         help="install files without applying to the session")
    install.add_argument("--dry-run", action="store_true")
    install.set_defaults(func=_install)

    palette = sub.add_parser("palette", help="print the extracted palette")
    palette.add_argument("image")
    palette.set_defaults(func=_palette)

    listing = sub.add_parser("list", help="list stored themes")
    listing.add_argument("--library", help="library folder")
    listing.set_defaults(func=_list)

    apply = sub.add_parser("apply", help="install and apply a stored theme by name")
    apply.add_argument("name")
    apply.add_argument("--library", help="library folder")
    apply.add_argument("--login", action="store_true")
    apply.add_argument("--no-apply", action="store_true")
    apply.add_argument("--dry-run", action="store_true")
    apply.set_defaults(func=_apply)

    regenerate = sub.add_parser(
        "regenerate", help="rebuild a stored theme from its stored image/options"
    )
    regenerate.add_argument("name")
    regenerate.add_argument("--library", help="library folder")
    regenerate.add_argument("--quiet", action="store_true")
    regenerate.set_defaults(func=_regenerate)

    layout = sub.add_parser(
        "layout", help="back up or restore the Plasma desktop layout"
    )
    layout_sub = layout.add_subparsers(dest="layout_command", required=True)

    layout_backup = layout_sub.add_parser(
        "backup", help="save a snapshot of panels, widgets and window layout"
    )
    layout_backup.add_argument("--name", default=None,
                               help="optional snapshot label")
    layout_backup.add_argument("--layouts", default=None,
                               help="snapshot folder (default: app data)")
    layout_backup.set_defaults(func=_layout_backup)

    layout_list = layout_sub.add_parser("list", help="list layout snapshots")
    layout_list.add_argument("--layouts", default=None,
                             help="snapshot folder (default: app data)")
    layout_list.set_defaults(func=_layout_list)

    layout_restore = layout_sub.add_parser(
        "restore", help="restore a layout snapshot"
    )
    layout_restore.add_argument("name", help="snapshot file, stem or label")
    layout_restore.add_argument("--layouts", default=None,
                                help="snapshot folder (default: app data)")
    layout_restore.add_argument("-y", "--yes", action="store_true",
                                help="skip the confirmation prompt")
    layout_restore.set_defaults(func=_layout_restore)

    app = sub.add_parser("app", help="launch the graphical application")
    app.set_defaults(func=_app)
    return parser


def main(argv: list[str] | None = None) -> int:
    migrate_legacy_paths()
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
