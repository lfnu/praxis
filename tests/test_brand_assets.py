"""The app, website and installer must keep the same identity after a fork sync."""

import plistlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
KIT = SITE / "brand"


def test_installer_and_app_identity():
    app = plistlib.loads((ROOT / "app/Resources/Glide-Info.plist").read_bytes())
    assert app["CFBundleDisplayName"] == "MapleAI Glide"
    assert app["CFBundleIdentifier"] == "org.mapleai.glide.app"
    assert "REPO='mapleaiorg/glide'" in (SITE / "install.sh").read_text()
    assert "MapleAI Glide" in (SITE / "index.html").read_text()


def test_kit_artwork_is_current_and_downloads_are_local():
    for asset in ("glide-mark.svg", "glide-icon.png"):
        assert (KIT / asset).read_bytes() == (ROOT / "assets" / asset).read_bytes()
    assert (KIT / "glide-mark.svg").read_bytes() == (SITE / "favicon.svg").read_bytes()
    downloads = re.findall(r'<a download href="([^"]+)"', (KIT / "index.html").read_text())
    assert {"glide-mark.svg", "glide-on-light.svg", "glide-on-dark.svg", "../og.png"} <= set(downloads)
    for link in downloads:
        target = (KIT / link).resolve()
        assert target.is_relative_to(SITE) and target.is_file() and target.stat().st_size > 0
