"""Package the Windows app (PyInstaller one-folder build) as an MSIX for the Microsoft Store.

    python scripts/build_msix.py [--app-dir dist/AutoTypeExpress] [--out dist/...msix]

The package is left unsigned: the Microsoft Store signs packages it distributes. The package
identity must match the app reserved in Partner Center (Product identity page):

    MSIX_IDENTITY_NAME            e.g. 12345ClientsDemos.AutoTypeExpress
    MSIX_PUBLISHER                e.g. CN=12345678-1234-1234-1234-123456789ABC
    MSIX_PUBLISHER_DISPLAY_NAME   e.g. ClientsDemos

Without them a placeholder identity is used, which is only good for validating the packaging
(CI does this on every build). Needs makeappx.exe from the Windows SDK (found automatically, or
set MAKEAPPX) and PySide6 (to scale the icon).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess  # nosec B404 - runs makeappx with fixed arguments
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from autotype_express import _meta  # noqa: E402

PLACEHOLDER = {
    "MSIX_IDENTITY_NAME": "AutoTypeExpress.PackagingTest",
    "MSIX_PUBLISHER": "CN=AutoType Express Packaging Test",
    "MSIX_PUBLISHER_DISPLAY_NAME": _meta.PUBLISHER,
}
LOGOS = {"Square44x44Logo.png": 44, "Square150x150Logo.png": 150, "StoreLogo.png": 50}

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<Package
  xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
  xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
  xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
  IgnorableNamespaces="uap rescap">
  <Identity Name="{identity}" Publisher="{publisher}" Version="{version}"
            ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{name}</DisplayName>
    <PublisherDisplayName>{publisher_display}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
    <Description>{description}</Description>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0"
                        MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="en-us" />
  </Resources>
  <Applications>
    <Application Id="AutoTypeExpress" Executable="AutoTypeExpress.exe"
                 EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{name}" Description="{description}"
                          BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png" />
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""


def msix_version(version: str) -> str:
    """Store packages need four numeric parts, and the last one must be 0."""
    parts = [int(p) for p in version.split("-")[0].split(".")]
    major, minor, patch = [*parts, 0, 0, 0][:3]
    return f"{major}.{minor}.{patch}.0"


def manifest(identity: str, publisher: str, publisher_display: str) -> str:
    return MANIFEST.format(
        identity=escape(identity, {'"': "&quot;"}),
        publisher=escape(publisher, {'"': "&quot;"}),
        publisher_display=escape(publisher_display),
        version=msix_version(_meta.__version__),
        name=escape(_meta.APP_NAME),
        description=escape(f"{_meta.APP_NAME} - {_meta.TAGLINE}", {'"': "&quot;"}),
    )


def write_logos(assets: Path) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    source = QImage(str(ROOT / "src" / "autotype_express" / "assets" / "icon.png"))
    if source.isNull():
        raise SystemExit("could not read the application icon")
    assets.mkdir(parents=True, exist_ok=True)
    for name, size in LOGOS.items():
        image = source.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        if not image.save(str(assets / name), "PNG"):
            raise SystemExit(f"could not write {name}")


def find_makeappx() -> Path:
    if os.environ.get("MAKEAPPX"):
        return Path(os.environ["MAKEAPPX"])
    program_files = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    kits = Path(program_files) / "Windows Kits/10/bin"

    def sdk_version(path: Path) -> tuple[int, ...]:
        return tuple(int(x) for x in path.parent.parent.name.split("."))

    candidates = sorted(kits.glob("10.*/x64/makeappx.exe"), key=sdk_version)
    if not candidates:
        raise SystemExit("makeappx.exe not found: install the Windows SDK or set MAKEAPPX")
    return candidates[-1]


def build(app_dir: Path, out: Path, work: Path) -> Path:
    if not (app_dir / "AutoTypeExpress.exe").is_file():
        raise SystemExit(f"{app_dir} does not contain AutoTypeExpress.exe (build the app first)")
    identity = {k: os.environ.get(k) or v for k, v in PLACEHOLDER.items()}
    if any(not os.environ.get(k) for k in PLACEHOLDER):
        print(
            "Note: using a placeholder package identity (packaging check only, not for the Store)."
        )
    layout = work / "msix-layout"
    shutil.rmtree(layout, ignore_errors=True)
    shutil.copytree(app_dir, layout)
    write_logos(layout / "Assets")
    (layout / "AppxManifest.xml").write_text(
        manifest(
            identity["MSIX_IDENTITY_NAME"],
            identity["MSIX_PUBLISHER"],
            identity["MSIX_PUBLISHER_DISPLAY_NAME"],
        ),
        encoding="utf-8",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    subprocess.run(  # nosec B603 - fixed makeappx arguments
        [str(find_makeappx()), "pack", "/d", str(layout), "/p", str(out), "/h", "SHA256", "/o"],
        check=True,
    )
    print(f"Wrote {out} ({out.stat().st_size:,} bytes, version {msix_version(_meta.__version__)})")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--app-dir", type=Path, default=ROOT / "dist" / "AutoTypeExpress")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "dist" / f"AutoTypeExpress-{_meta.__version__}-store.msix",
    )
    parser.add_argument("--work", type=Path, default=ROOT / "build")
    args = parser.parse_args()
    build(args.app_dir, args.out, args.work)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
