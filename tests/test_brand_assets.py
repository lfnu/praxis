"""The app, website and installer must keep the same identity after a fork sync."""

import plistlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
KIT = SITE / "brand"


def test_installer_and_app_identity():
    app = plistlib.loads((ROOT / "app/Resources/Praxis-Info.plist").read_bytes())
    assert app["CFBundleDisplayName"] == "LFNU Praxis"
    assert app["CFBundleIdentifier"] == "org.lfnu.praxis.app"
    assert "REPO='lfnu/praxis'" in (SITE / "install.sh").read_text()
    assert "LFNU Praxis" in (SITE / "index.html").read_text()


def test_kit_artwork_is_current_and_downloads_are_local():
    for asset in ("praxis-mark.svg", "praxis-icon.png"):
        assert (KIT / asset).read_bytes() == (ROOT / "assets" / asset).read_bytes()
    assert (KIT / "praxis-mark.svg").read_bytes() == (SITE / "favicon.svg").read_bytes()
    downloads = re.findall(r'<a download href="([^"]+)"', (KIT / "index.html").read_text())
    assert {"praxis-mark.svg", "praxis-on-light.svg", "praxis-on-dark.svg", "../og.png"} <= set(downloads)
    for link in downloads:
        target = (KIT / link).resolve()
        assert target.is_relative_to(SITE) and target.is_file() and target.stat().st_size > 0
