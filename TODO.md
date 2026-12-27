# TODO

Rebuild KDE ThemeGen from the ground up with a clean architecture.

Decisions:
- Python 3 + GTK4/libadwaita, ffmpeg.
- One image generates every theme component: colour scheme, application
  style, Plasma style, window decoration, splash, wallpaper, and a
  complete Global Theme (Look-and-Feel).
- Icons are not generated: the user chooses Breeze Dark (default) or Breeze.
- Cursors are not generated: the user chooses white (Breeze Light, default)
  or black (Breeze Dark) cursors.
- Clean break: old themes, CLI and manifests are not compatible.
- Old tree was archived during the rebuild and deleted in the local cleanup;
  it is not in git.
- Test image: `noi_goat.png` everywhere; no `kamipoi` references remain.
- Generating saves to the library; installing/applying is a separate action.

## Done

- [x] Archive old tree to `archive/v1/`
- [x] Scaffold new package tree and carry over templates
- [x] Model: colour helpers, palette, declarative option registry, manifest v2
- [x] Imaging: ffmpeg renderer/cache, palette extraction, SVG rendering,
      minimal PNG decoder, preview assets/CSS
- [x] Build pipeline and uniform component contract; staged atomic builds
- [x] Components: colours, Kvantum app style, Plasma style, Aurorae decoration,
      wallpaper, splash
- [x] Icon generation removed; `icons.theme` option chooses Breeze Dark
      (`breeze-dark`, default) or Breeze (`breeze`), written to the Global
      Theme defaults and applied with `kwriteconfig6`; icon scanning/PNG/SVG
      helpers and rsvg-convert dependency removed
- [x] Cursor generation removed; `cursors.color` option chooses white
      (`Breeze_Light`, default) or black (`breeze_cursors`), written to the
      Global Theme defaults and applied with `kwriteconfig6`
- [x] Installer sets the lock-screen wallpaper via `kscreenlockerrc`
      (`[Greeter] WallpaperPlugin=org.kde.image` and greeter `Image` /
      `PreviewImage` pointing at the theme wallpaper PNG) and backs up the file
- [x] Global Theme assembler (`com.kdethemegen.<id>`, defaults, previews, splash)
- [x] Installer: manifest-driven plan, file copies, kvantum config, panel
      opacity sync, apply commands, config backups, login wallpaper plan
- [x] Library store with stored source image copy and confined deletion
- [x] CLI (`build`, `install`, `palette`, `list`, `apply`, `regenerate`, `app`)
      with flags generated from the option registry
- [x] GUI rewrite: shared option controls, palette editor, preview pane
      (Desktop, Splash, Login, Palette), background workers
- [x] Exposed all KDE Application Style settings (`appstyle.*`: widget style,
      Show icons on buttons, Show icons in menus, Main toolbar label,
      Secondary toolbar label) as dropdowns in the GUI and CLI flags; written
      to Global Theme defaults (`kdeglobals`, `Toolbar style`) and applied
      explicitly with `kwriteconfig6`
- [x] Fixed Aurorae window decoration application on Plasma 6.8: Global Theme
      defaults and explicit `kwinrc` writes now use
      `library=org.kde.kwin.aurorae.v2` and
      `theme=__aurorae__svg__<ThemeId>`; `kdeglobals` and `kwinrc` are backed
      up before installation
- [x] Replaced the 27 generated Aurorae tuning options and bundled Aurorae
      template assets with one dynamic **Window decoration** dropdown listing
      installed KWin decorations (Breeze, Plastik, and installed Aurorae/QML
      themes) plus a **Get more…** button opening KDE's decoration downloader;
      selection applies the matching plugin/theme keys to Global Theme
      defaults and `kwinrc`
- [x] Desktop preview responds to Application Style (Fusion/Breeze/Kvantum
      widget styling, button and menu icons, main/secondary toolbar labels)
      and window decoration selection (Breeze/Plastik/Aurorae mock styling
      and caption); preview tests cover every choice
- [x] Aurorae themes get per-theme previews: `<name>rc` layout (buttons,
      alignment, title/button sizes, borders) and representative colors from
      `decoration.svg` are applied instead of one generic Aurorae style
- [x] Fixed GUI launch via `kdethemegen app` / `make run`: the CLI no longer
      forwards the `app` subcommand to GApplication as a file argument
- [x] Packaging: `pyproject.toml`, PKGBUILD, desktop entry, `install.sh`,
      `bin/` wrappers, `.gitignore`, README, NOTICE
- [x] Added playful vector app icon `packaging/icons/com.kdethemegen.ThemeGen.svg`
      with rendered 16–512 PNG hicolor variants; desktop entry uses
      `Icon=com.kdethemegen.ThemeGen` and the GTK app sets the default icon
- [x] 56 unit/integration tests passing (`make test`)
- [x] Wheel builds successfully (`python3 -m build --wheel --no-isolation`)
- [x] Full theme built from `noi_goat.png`: `dist/NoiGoat`
      (colour scheme, Kvantum, Plasma style, decoration, wallpaper, splash,
      Global Theme; no generated icons/cursors)
- [x] Preview CSS parses with `Gtk.CssProvider`; GUI modules import cleanly
- [x] Desktop layout backup/restore module (`layout/backup.py`): managed
      Plasma/KWin configs, activities, screen dump, timestamped `.tar.gz`
      snapshots, safe restore with pre-restore safety snapshot and archive
      member validation
- [x] CLI: `kdethemegen layout backup|list|restore`
- [x] GUI: "Desktop layout" section with optional label, Back up now,
      snapshot list and Restore confirmation
- [x] Layout tests (`tests/test_layout.py`) and full test suite passing
      (56 tests)
- [x] Renamed app to KDE ThemeGen and all identifiers/paths from
      `kdathemegen`/`themegen` to `kdethemegen`: module package, CLI/GUI
      entry points (`kdethemegen`, `kdethemegen-app`), app ID
      (`com.kdethemegen.ThemeGen`), Global Theme ID
      (`com.kdethemegen.<id>`), env vars (`KDETHEMEGEN_*`), package name,
      desktop file and PKGBUILD
- [x] Legacy `~/.local/{share,cache,state}/kdathemegen` directories migrate
      automatically to `kdethemegen`; `kdathemegen` package conflicts with and
      replaces the old package name
- [x] Migration test added (`tests/test_migration.py`)
- [x] Git repository initialised on `main` and pushed to private GitHub repo
      `spngbby/KDE_plasma_theme`
- [x] Local cleanup (option C): removed `archive/`, `dist/`, package build
      outputs (`packaging/arch/{src,pkg,*.pkg.tar.zst}`), and `__pycache__`
- [x] Fixed `.gitignore` (`build/` -> `/build/`) and committed the previously
      ignored `src/kdethemegen/build/` package
- [x] Removed old `kdathemegen` package and installed rebuilt `kdethemegen`
      0.2.0-1 from local PKGBUILD; old `themegen` commands and desktop entry
      are gone
- [x] Made GitHub repo `spngbby/KDE_plasma_theme` public
- [x] Added `install-online.sh` one-command installer (shallow-clones the repo
      to a temp dir, runs `install.sh`, cleans up) and documented the
      `bash -c "$(curl -fsSL .../install-online.sh)"` one-liner in README

## Verification (complete)

- [x] Real install/apply test (writes to `~/.local`, `~/.config` and runs KDE
      tools) — requires user permission before running outside the project.
- [x] Login wallpaper install via `pkexec` — requires user permission and
      password entry.
- [x] Visual GUI check on a graphical session (no display available here):
      including the new Desktop layout section (backup, list, restore dialog)
- [x] Real layout backup/restore check against a live KDE session — requires
      user permission before touching `~/.config` / `~/.local/share`
- [x] Visual check of NoiGoat Global Theme in System Settings → Global Themes
      after a real install.
- [x] Confirm Breeze/Breeze Dark icon and Breeze Light/Breeze Dark pointer
      choices apply in Plasma/KWin.
- [x] Optional: build and install the Arch package with `./install.sh`
      (installs system-wide, needs approval).

## Notes

- `archive/`, `dist/`, root `build/`, and package build outputs are ignored by
  git and were removed in the local cleanup.
