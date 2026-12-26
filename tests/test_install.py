import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kdethemegen.install.apply import (
    execute_plan,
    install,
    sync_panel_opacity,
)
from kdethemegen.install.login import build_login_plan, greeter_config
from kdethemegen.install.plan import build_plan
from kdethemegen.model.manifest import read_manifest

from helpers import build_fixture_theme


class LoginPlanTests(unittest.TestCase):
    def test_greeter_config_preserves_everything_else(self):
        current = (
            "[Autologin]\nUser=alice\nRelogin=true\n\n"
            "[Greeter][Wallpaper][org.kde.image][General]\nImage=file:///old\n"
            "FillMode=2\n\n[Other]\nKey=Value\n"
        )
        updated = greeter_config(current, "file:///new/wall")
        self.assertIn("[Autologin]\nUser=alice\nRelogin=true", updated)
        self.assertIn("[Other]\nKey=Value", updated)
        self.assertIn("Image=file:///new/wall", updated)
        self.assertNotIn("file:///old", updated)
        self.assertNotIn("FillMode=2", updated)

    def test_build_login_plan_reads_config(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            config = temp / "plasmalogin.conf"
            config.write_text("[Autologin]\nUser=alice\n")
            package = temp / "wallpaper"
            package.mkdir()
            plan = build_login_plan(package, "Theme", config_path=config,
                                    wallpaper_dir=temp / "wallpapers")
            self.assertEqual(plan.target_dir, temp / "wallpapers" / "Theme")
            self.assertIn("Image=file://" + str(plan.target_dir),
                          plan.config_text)
            self.assertIn("[Autologin]", plan.config_text)


class InstallPlanTests(unittest.TestCase):
    def test_dry_run_plan_and_execute_do_not_touch_home(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(temp, "Plan")
            home = temp / "home"
            plan = build_plan(theme, home=home)
            targets = {copy.component: copy.target for copy in plan.copies}
            self.assertEqual(
                targets["colors"],
                home / ".local/share/color-schemes/Plan.colors",
            )
            self.assertEqual(
                targets["lookandfeel"],
                home / ".local/share/plasma/look-and-feel/com.kdethemegen.plan",
            )
            self.assertNotIn("icons", targets)
            self.assertNotIn("cursors", targets)
            self.assertFalse(any("/icons/" in str(target)
                                 for target in targets.values()))
            self.assertEqual(targets["kvantum"],
                             home / ".config/Kvantum/Plan")
            self.assertEqual(plan.panel_config, home / ".config/plasmashellrc")
            self.assertEqual(plan.panel_opacity, 1)
            self.assertIsNone(plan.login)
            commands = [command.argv for command in plan.commands]
            self.assertIn(("lookandfeeltool", "-a", "com.kdethemegen.plan"),
                          commands)
            self.assertIn(
                ("kwriteconfig6", "--file", "kcminputrc", "--group", "Mouse",
                 "--key", "cursorTheme", "Breeze_Light"),
                commands,
            )
            self.assertIn(
                ("kwriteconfig6", "--file", "kdeglobals", "--group", "Icons",
                 "--key", "Theme", "breeze-dark"),
                commands,
            )
            image_uri = (
                home / ".local/share/wallpapers/Plan/contents/images/"
                "320x180.png"
            ).as_uri()
            lock_prefix = (
                "kwriteconfig6", "--file", "kscreenlockerrc",
                "--group", "Greeter", "--group", "Wallpaper",
                "--group", "org.kde.image", "--group", "General",
            )
            self.assertIn((
                "kwriteconfig6", "--file", "kscreenlockerrc",
                "--group", "Greeter", "--key", "WallpaperPlugin",
                "org.kde.image",
            ), commands)
            self.assertIn(lock_prefix + ("--key", "Image", image_uri), commands)
            self.assertIn(lock_prefix + ("--key", "PreviewImage", image_uri),
                          commands)
            self.assertIn(home / ".config/kscreenlockerrc", plan.config_backups)

            messages = []
            outcome = execute_plan(plan, apply=True, dry_run=True,
                                   log=messages.append)
            self.assertFalse(home.exists())
            self.assertEqual(outcome.commands[0][0], "lookandfeeltool")
            self.assertTrue(any("lookandfeeltool -a com.kdethemegen.plan" in line
                                for line in messages))

    def test_login_dry_run_does_not_call_pkexec(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(temp, "LoginTheme")
            plan = build_plan(theme, home=temp / "home", login=True)
            self.assertIsNotNone(plan.login)
            messages = []
            outcome = execute_plan(plan, apply=False, dry_run=True,
                                   log=messages.append)
            self.assertEqual(outcome.login_target, plan.login.target_dir)
            self.assertTrue(any("pkexec" in line for line in messages))

    def test_apply_only_files_and_kvantum_config(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(
                temp, "ApplyMe", **{"appstyle.widget_style": "kvantum"}
            )
            home = temp / "home"
            plan = build_plan(theme, home=home)
            self.assertEqual(len(plan.config_writes), 1)
            outcome = execute_plan(plan, apply=False, dry_run=False,
                                   log=lambda _m: None, state_dir=temp / "state")
            self.assertEqual(outcome.failures, [])
            self.assertEqual(outcome.commands, [])
            self.assertTrue((home / ".local/share/color-schemes/ApplyMe.colors").is_file())
            self.assertTrue((home / ".local/share/plasma/look-and-feel/"
                             "com.kdethemegen.applyme/metadata.json").is_file())
            self.assertFalse((home / ".local/share/icons").exists())
            self.assertTrue((home / ".local/share/wallpapers/ApplyMe/metadata.json").is_file())
            self.assertFalse((home / ".local/share/aurorae").exists())
            self.assertTrue((home / ".local/share/plasma/desktoptheme/ApplyMe/colors").is_file())
            kvantum = home / ".config/Kvantum/kvantum.kvconfig"
            self.assertEqual(kvantum.read_text(), "[General]\ntheme=ApplyMe\n")

    def test_apply_commands_and_panel_sync_with_fake_tools(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(temp, "Applied")
            home = temp / "home"
            config_dir = home / ".config"
            config_dir.mkdir(parents=True)
            panels = config_dir / "plasmashellrc"
            panels.write_text(
                "[PlasmaViews][Panel 1]\npanelOpacity=0\n\n"
                "[PlasmaViews][Panel 2]\nheight=44\n\n"
                "[Other]\nkey=value\n"
            )
            locker = config_dir / "kscreenlockerrc"
            locker.write_text(
                "[Greeter][Wallpaper][org.kde.image][General]\n"
                "Image=file:///old/wallpaper\n"
            )
            bindir = temp / "bin"
            bindir.mkdir()
            calls = temp / "calls.log"
            for tool in ("lookandfeeltool", "plasma-apply-colorscheme",
                         "plasma-apply-desktoptheme",
                         "plasma-apply-wallpaperimage", "kwriteconfig6",
                         "qdbus6"):
                script = bindir / tool
                script.write_text(
                    "#!/bin/sh\n"
                    f"echo \"{tool} $*\" >> {calls}\n"
                    "exit 0\n"
                )
                script.chmod(script.stat().st_mode | stat.S_IEXEC)
            env = {
                "PATH": f"{bindir}:/usr/bin:/bin",
                "HOME": str(home),
            }
            with mock.patch.dict(os.environ, env, clear=True):
                plan = build_plan(theme, home=home)
                self.assertEqual(plan.panel_opacity, 1)
                self.assertEqual(plan.panel_config, panels)
                outcome = execute_plan(
                    plan, apply=True, dry_run=False, log=lambda _m: None,
                    state_dir=temp / "state",
                )
            self.assertEqual(outcome.failures, [])
            called = calls.read_text()
            self.assertIn("lookandfeeltool -a com.kdethemegen.applied", called)
            self.assertIn("qdbus6 org.kde.KWin /KWin reconfigure", called)
            self.assertIn(
                "kwriteconfig6 --file kcminputrc --group Mouse --key "
                "cursorTheme Breeze_Light", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group Icons --key "
                "Theme breeze-dark", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group KDE --key "
                "widgetStyle Fusion", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group KDE --key "
                "ShowIconsOnPushButtons true", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group KDE --key "
                "ShowIconsInMenuItems true", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group Toolbar style --key "
                "ToolButtonStyle TextBesideIcon", called)
            self.assertIn(
                "kwriteconfig6 --file kdeglobals --group Toolbar style --key "
                "ToolButtonStyleOtherToolbars TextBesideIcon", called)
            self.assertIn(
                "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 "
                "--key library org.kde.breeze", called)
            self.assertIn(
                "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 "
                "--key theme Breeze", called)
            image_uri = (
                home / ".local/share/wallpapers/Applied/contents/images/"
                "320x180.png"
            ).as_uri()
            self.assertIn(
                "kwriteconfig6 --file kscreenlockerrc --group Greeter "
                "--key WallpaperPlugin org.kde.image", called)
            self.assertIn(
                "kwriteconfig6 --file kscreenlockerrc --group Greeter "
                "--group Wallpaper --group org.kde.image --group General "
                f"--key Image {image_uri}", called)
            self.assertIn(
                "kwriteconfig6 --file kscreenlockerrc --group Greeter "
                "--group Wallpaper --group org.kde.image --group General "
                f"--key PreviewImage {image_uri}", called)
            text = panels.read_text()
            self.assertIn("[PlasmaViews][Panel 1]\npanelOpacity=1", text)
            self.assertIn("[PlasmaViews][Panel 2]\npanelOpacity=1\nheight=44", text)
            self.assertIn("[Other]\nkey=value", text)
            backups = list((temp / "state").rglob("plasmashellrc"))
            self.assertEqual(len(backups), 1)
            self.assertIn("panelOpacity=0", backups[0].read_text())
            lock_backups = list((temp / "state").rglob("kscreenlockerrc"))
            self.assertEqual(len(lock_backups), 1)
            self.assertIn("file:///old/wallpaper",
                          lock_backups[0].read_text())

    def test_sync_panel_opacity_no_file(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "missing"
            messages = []
            self.assertEqual(sync_panel_opacity(missing, 1,
                                                log=messages.append), 0)
            self.assertTrue(messages)

    def test_install_high_level_dry_run(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            theme, _paths = build_fixture_theme(temp, "High")
            messages = []
            outcome = install(theme, login=False, apply=True, dry_run=True,
                              log=messages.append, home=temp / "home")
            self.assertFalse((temp / "home").exists())
            manifest = read_manifest(theme)
            self.assertEqual(manifest["name"], "High")
            self.assertTrue(outcome.installed)


if __name__ == "__main__":
    unittest.main()
