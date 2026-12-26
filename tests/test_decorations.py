import json
import tempfile
import unittest
from pathlib import Path

from kdethemegen.model.decorations import (
    aurorae_preview_spec,
    aurorae_theme_dir,
    decoration_config,
    discover_decorations,
)


class DecorationDiscoveryTests(unittest.TestCase):
    def test_discovers_aurorae_and_qml_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            user_root = root / "user"
            system_root = root / "system"

            aurorae = user_root / "aurorae" / "themes" / "MyTheme"
            aurorae.mkdir(parents=True)
            (aurorae / "metadata.desktop").write_text(
                "[Desktop Entry]\nName=My Theme\n"
            )

            plastik = (
                system_root / "kwin" / "decorations" /
                "kwin4_decoration_qml_plastik"
            )
            plastik.mkdir(parents=True)
            (plastik / "metadata.json").write_text(json.dumps({
                "KPackageStructure": "KWin/Decoration",
                "KPlugin": {
                    "Id": "kwin4_decoration_qml_plastik",
                    "Name": "Plastik",
                },
            }))

            custom = system_root / "kwin" / "decorations" / "custom_qml"
            custom.mkdir(parents=True)
            (custom / "metadata.json").write_text(json.dumps({
                "KPackageStructure": "KWin/Decoration",
                "KPlugin": {"Id": "custom_qml", "Name": "Custom QML"},
            }))

            choices = discover_decorations(
                data_dirs=[user_root, system_root], include_builtin=False
            )
            by_id = {choice.id: choice for choice in choices}
            self.assertEqual(set(by_id), {
                "__aurorae__svg__MyTheme",
                "plastik",
                "qml:custom_qml",
            })
            self.assertEqual(by_id["__aurorae__svg__MyTheme"].label,
                             "My Theme")
            self.assertEqual(by_id["__aurorae__svg__MyTheme"].library,
                             "org.kde.kwin.aurorae.v2")
            self.assertEqual(by_id["plastik"].theme,
                             "kwin4_decoration_qml_plastik")
            self.assertEqual(by_id["plastik"].library,
                             "org.kde.kwin.aurorae")
            self.assertEqual(by_id["qml:custom_qml"].theme, "custom_qml")
            self.assertEqual(
                decoration_config("__aurorae__svg__MyTheme"),
                ("org.kde.kwin.aurorae.v2", "__aurorae__svg__MyTheme"),
            )
            self.assertEqual(
                decoration_config("qml:custom_qml"),
                ("org.kde.kwin.aurorae", "custom_qml"),
            )

    def test_aurorae_preview_spec_reads_rc_and_svg_colors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / "aurorae" / "themes" / "Demo"
            folder.mkdir(parents=True)
            (folder / "metadata.desktop").write_text(
                "[Desktop Entry]\nName=Demo Theme\n"
            )
            (folder / "Demorc").write_text(
                "[General]\n"
                "ActiveTextColor=202,203,209\n"
                "TitleAlignment=Left\n"
                "LeftButtons=XIA\n"
                "RightButtons=\n\n"
                "[Layout]\n"
                "TitleHeight=18\n"
                "ButtonWidth=13\n"
                "ButtonHeight=14\n"
                "ButtonSpacing=8\n"
                "BorderBottom=3\n"
                "BorderLeft=2\n"
                "BorderRight=4\n"
            )
            (folder / "decoration.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg">'
                '<rect fill="#0c0e14"/><rect fill="#0c0e14"/>'
                '<rect fill="#3498db"/><rect fill="#3498db"/>'
                '<rect fill="#ff00ff"/><rect fill="#ff00ff"/>'
                "</svg>"
            )
            self.assertEqual(
                aurorae_theme_dir("__aurorae__svg__Demo", [root]), folder
            )
            spec = aurorae_preview_spec("__aurorae__svg__Demo", [root])
            self.assertIsNotNone(spec)
            self.assertEqual(spec.left_buttons, "XIA")
            self.assertEqual(spec.right_buttons, "")
            self.assertEqual(spec.title_alignment, "left")
            self.assertEqual(spec.title_height, 18)
            self.assertEqual((spec.button_width, spec.button_height), (13, 14))
            self.assertEqual(spec.button_spacing, 8)
            self.assertEqual(
                (spec.border_bottom, spec.border_left, spec.border_right),
                (3, 2, 4),
            )
            self.assertEqual(spec.active_text_color, (202, 203, 209))
            self.assertEqual(spec.background_color, (12, 14, 20))
            self.assertEqual(spec.accent_color, (52, 152, 219))
            self.assertIsNone(aurorae_preview_spec("breeze"))
            self.assertIsNone(aurorae_theme_dir("__aurorae__svg__../Demo"))
            self.assertIsNone(aurorae_preview_spec(
                "__aurorae__svg__Missing", [root]
            ))

    def test_user_theme_overrides_system_theme_same_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for base, name in (("user", "User Name"), ("system", "Sys Name")):
                folder = root / base / "aurorae" / "themes" / "Shared"
                folder.mkdir(parents=True)
                (folder / "metadata.desktop").write_text(
                    f"[Desktop Entry]\nName={name}\n"
                )
            choices = discover_decorations(
                data_dirs=[root / "user", root / "system"],
                include_builtin=False,
            )
            self.assertEqual(len(choices), 1)
            self.assertEqual(choices[0].label, "User Name")


if __name__ == "__main__":
    unittest.main()
