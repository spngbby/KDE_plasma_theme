# KDE ThemeGen

Turn one image into a complete KDE Plasma 6 dark Global Theme: colour scheme,
application style (Kvantum), Plasma style, installed window decoration choice
(Breeze, Plastik, or an installed Aurorae theme), icon theme choice (Breeze
Dark or Breeze), pointer colour (Breeze Light/white or Breeze Dark/black),
wallpaper, splash screen, and optional login-screen wallpaper.

Built for CachyOS with KDE Plasma 6.

## Requirements

- CachyOS (or Arch) with KDE Plasma 6
- Python 3, PyGObject, GTK 4, libadwaita
- ffmpeg
- Breeze and Breeze icons (provide the installed `breeze-dark`/`breeze` icon
  themes and `Breeze_Light`/`breeze_cursors` pointer themes)
- Kvantum, Plasma command-line tools, KWin, polkit

The Arch package installs all of these as dependencies.

## Install

One command from GitHub (Arch/CachyOS with `git` and `base-devel`; run as your
normal user, not with `sudo`):

```
bash -c "$(curl -fsSL https://raw.githubusercontent.com/spngbby/KDE_plasma_theme/main/install-online.sh)"
```

It shallow-clones the repository into a temporary directory, builds and installs
the package with pacman (`makepkg -si`), then removes the temporary clone.

From a local checkout:

```
git clone https://github.com/spngbby/KDE_plasma_theme.git
cd KDE_plasma_theme
./install.sh
```

This builds the `kdethemegen` package from the current tree and installs it with
pacman. Run it again after changing the code. To remove it:

```
sudo pacman -R kdethemegen
```

This installs `kdethemegen` (command line), `kdethemegen-app` (window), the
"KDE ThemeGen" menu entry, and its lighter playful app icon
(`com.kdethemegen.ThemeGen`, installed in the hicolor icon theme).

## Use the app

1. Open "KDE ThemeGen" from the application menu.
2. Choose an image. Its filename fills in the theme name; the palette is
   extracted automatically and any swatch can be overridden.
3. Adjust options (application style widget style, icons on buttons/menus,
   toolbar labels, wallpaper, Plasma style, icons, pointer colour, splash,
   login wallpaper, window decoration). The window-decoration dropdown lists
   installed decorations and includes **Get more…** to open KDE's decoration
   downloader. The Desktop preview reflects the chosen application style
   (Fusion/Breeze/Kvantum), button and menu icons, toolbar label positions,
   and window decoration. Aurorae themes use their own rc layout (buttons,
   alignment, title/button sizes) and colors extracted from `decoration.svg`.
4. Click **Generate theme**. The complete theme is saved to your library
   (default `dist/` in a checkout, otherwise
   `~/.local/share/kdethemegen/library`).
5. Click **Install & apply** to install it as a Global Theme
   (`com.kdethemegen.<name>`) and apply it to your session.

Each stored theme in the Library list has its own buttons:

- **Apply** installs and applies that theme.
- **Regenerate** rebuilds it from its stored copy of the source image using the
  current settings.
- **Delete** removes it from the library after confirmation.

Generating does not touch your desktop settings; installing/applying is a
separate action.

### Desktop layout snapshots

The **Desktop layout** section in the app backs up and restores your Plasma
layout independently of themes:

- **Back up now** saves panels, widgets, KWin window rules/behaviour, global
  shortcuts, activities and a `kscreen-doctor -o` dump as a timestamped
  `.tar.gz` under `~/.local/share/kdethemegen/layouts/` (optional label).
- **Restore** replaces the current layout files after saving a safety
  snapshot of them first. Log out and back in to load the restored layout.
- Open window positions are not saved; use KWin window rules for persistent
  placement.

## Command line

```
kdethemegen build noi_goat.png --name NoiGoat
kdethemegen list
kdethemegen install dist/NoiGoat
kdethemegen apply NoiGoat
kdethemegen regenerate NoiGoat
kdethemegen palette noi_goat.png
kdethemegen layout backup --name before-upgrade
kdethemegen layout list
kdethemegen layout restore before-upgrade
```

Run `kdethemegen build --help` and `kdethemegen --help` for all component options.
Options can also be stored in a JSON file and passed with `--options file.json`;
explicit command-line flags override values from that file.

`kdethemegen install --dry-run` prints the file copies, config changes and apply
commands without modifying anything.

## What gets installed

The generated theme is a self-contained directory:

- `colorscheme/<Name>.colors`
- `kvantum/<Name>` (recoloured Kvantum theme)
- `plasma/<Name>` (Plasma desktop style with palette panel backgrounds)
- `wallpaper/<Name>` (multi-resolution)
- `look-and-feel/com.kdethemegen.<name>` (Global Theme package with defaults,
  splash screen and previews)
- `source.<ext>` (stored copy used for regeneration)
- `manifest.json`

Installing copies these into standard user locations and applies the Global
Theme via `lookandfeeltool -a com.kdethemegen.<name>`, followed by explicit
per-component commands for settings KDE might not apply itself. The window
decoration dropdown lists installed KWin decorations and passes the selected
one through to KWin: Breeze uses `library=org.kde.breeze`, `theme=Breeze`;
Plastik uses `library=org.kde.kwin.aurorae`,
`theme=kwin4_decoration_qml_plastik`; installed Aurorae themes use
`library=org.kde.kwin.aurorae.v2` with `theme=__aurorae__svg__<ThemeDir>`.
These values are written to the Global Theme defaults and explicitly to
`kwinrc`; **Get more…** opens KDE's window-decoration downloader so newly
installed themes appear in the dropdown. When a theme
has a wallpaper, both the desktop wallpaper and the lock-screen wallpaper
(`~/.config/kscreenlockerrc`, greeter `Image` and `PreviewImage`) are set to
it.

Kvantum is generated for every theme; select **Application style → Kvantum**
(CLI `--appstyle kvantum`) to make it the active widget style. Fusion is the
default.

The **Application style** section exposes the KDE Application Style settings
as dropdowns: Application style, Show icons on buttons, Show icons in menus,
Main toolbar label and Secondary toolbar label. They map to the CLI flags
`--appstyle`, `--appstyle-icons-on-buttons`, `--appstyle-icons-in-menus`,
`--appstyle-main-toolbar-label` and `--appstyle-secondary-toolbar-label`
(choices `show`/`hide`, and `none`/`text-only`/`beside-icons`/`below-icon`).
They are written to the Global Theme defaults under `[kdeglobals][KDE]`
(`widgetStyle`, `ShowIconsOnPushButtons`, `ShowIconsInMenuItems`) and
`[kdeglobals][Toolbar style]` (`ToolButtonStyle`,
`ToolButtonStyleOtherToolbars`), and applied explicitly with
`kwriteconfig6`.

### Icon theme

Icons are not generated. Choose **Icons → Icon theme** in the app or
`--icons-theme breeze-dark|breeze` on the CLI (default **breeze-dark**):

- breeze-dark → installed Breeze Dark icon theme
- breeze → installed Breeze (light) icon theme

The Global Theme records `Theme=` in `[kdeglobals][Icons]`, and install
applies it with `kwriteconfig6`.

### Pointer colour

Cursors are not generated. Choose **Cursors → Pointer colour** in the app or
`--cursor-color white|black` on the CLI (default **white**):

- white → installed `Breeze_Light` cursor theme
- black → installed `breeze_cursors` (Breeze Dark) cursor theme

The Global Theme records `cursorTheme=` in `[kcminputrc][Mouse]`, and install
applies it with `kwriteconfig6`.

Files modified directly by the installer (Kvantum, panel and lock-screen
config) are backed up under `~/.local/state/kdethemegen/backups/` (or
`$XDG_STATE_HOME`).

### Login screen wallpaper

The login screen needs administrator rights. With `--login` (CLI) or "Set login
screen wallpaper" enabled (GUI), installing asks for your password through
`pkexec`, copies the wallpaper package to
`/var/lib/plasmalogin/wallpapers/<Name>` and updates the greeter `Image=` in
`/etc/plasmalogin.conf`. `[Autologin]` is left unchanged.

## Where things are stored

- Library: `dist/` in a checkout, otherwise `~/.local/share/kdethemegen/library`
  (override with `KDETHEMEGEN_LIBRARY`)
- Preview cache: `~/.cache/kdethemegen/preview` (override `KDETHEMEGEN_CACHE`)
- Backups of modified config files: `~/.local/state/kdethemegen/backups`

Existing data, cache and state under the old `kdathemegen` name are moved to
`kdethemegen` automatically on first launch.

## Development

```
make test
make build    # builds NoiGoat from noi_goat.png into dist/
```

Generated libraries (`dist/`), package build outputs, and caches are ignored
by git.

## Licence

GPL-3.0-or-later. See `LICENSE`. Third-party assets and their licences are
listed in `NOTICE`.

The app is provided without warranty. Installing a theme changes your desktop
settings, and installing the login wallpaper changes a system file.
