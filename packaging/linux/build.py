"""Build amd64 Debian and portable Linux packages from verified wheels."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from identity import APP_ID, APP_NAME, APP_VERSION
from install import APP_FILES, GENERATE_ICON

WHEELS = {
    "PySide6_Essentials": "fd57fa0c886ef99b3844173322c0023ec77cc946a0c9a0cdfbc2ac5c511053c1",
    "shiboken6": "295a003466ca2cccf6660e2f2ceb5e6cef4af192a48a196a32d46b6f0c9ec5cb",
}
ENV = dict(os.environ, QT_QPA_PLATFORM="offscreen", SOURCE_DATE_EPOCH="1767225600")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, text, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755 if executable else 0o644)


def required(name):
    """Bundle only the X11 Widgets runtime, excluding unrelated Qt modules."""
    if not name.startswith("PySide6/"):
        return True
    part = name.removeprefix("PySide6/")
    if part.startswith(("support/", "Qt/lib/libicu", "Qt/plugins/platformthemes/",
                        "Qt/plugins/iconengines/", "Qt/plugins/platforminputcontexts/")):
        return True
    if part in ("Qt/plugins/platforms/libqxcb.so", "Qt/plugins/platforms/libqoffscreen.so",
                "Qt/plugins/imageformats/libqico.so", "Qt/plugins/imageformats/libqsvg.so",
                "Qt/plugins/imageformats/libqjpeg.so"):
        return True
    if "/" not in part and (part.endswith(".py") or part.startswith("libpyside6.")):
        return True
    return any(part in (f"Qt{m}.abi3.so", f"Qt/lib/libQt6{m}.so.6")
               for m in ("Core", "Gui", "Widgets", "Network", "DBus", "XcbQpa", "Svg", "Test"))


def payload(app, wheels):
    app.mkdir(parents=True)
    for name in (*APP_FILES, "LICENSE", "requirements.txt"):
        shutil.copyfile(ROOT/name, app/name)
    shutil.copyfile(ROOT/"PRIVACY.md", app/"PRIVACY.md")
    inventory = []
    for package, expected in WHEELS.items():
        wheel = wheels/f"{package}-6.8.3-cp39-abi3-manylinux_2_28_x86_64.whl"
        if digest(wheel) != expected:
            raise ValueError(f"Unexpected wheel content for {package}")
        inventory.append(f"{expected}  {wheel.name}")
        with ZipFile(wheel) as archive:
            archive.extractall(app, members=[n for n in archive.namelist() if required(n)])
    write(app/"bundle.txt", "\n".join(inventory)+"\n")
    for name in ("LGPL-3", "GPL-3"):
        shutil.copyfile(Path("/usr/share/common-licenses")/name, app/name)
    shutil.copyfile(HERE/"NOTICES", app/"NOTICES")
    subprocess.run(["/usr/bin/python3", "-EsB", "-c", GENERATE_ICON, "icon.png"], cwd=app, env=ENV, check=True)


def build(work, wheels, out, revision):
    version = f"{APP_VERSION}-{revision}"
    portable = work/f"{APP_ID}-{APP_VERSION}-linux-x86_64"
    app = portable/"app"
    payload(app, wheels)
    shutil.copyfile(ROOT/"install.py", app/"install.py")
    shutil.copyfile(HERE/"dependencies", portable/"dependencies")
    shutil.copyfile(ROOT/"docs/linux.md", portable/"README.md")
    for name, action in (("Run", "clock.py"), ("Install", "install.py install"),
                         ("Uninstall", "install.py uninstall")):
        write(portable/name, '''#!/bin/sh
set -eu
cd -P -- "$(dirname -- "$0")"
export QT_QPA_PLATFORM=xcb
exec /usr/bin/python3 -EsB "$PWD/app/''' + action.split()[0] + '" ' +
              (" ".join(action.split()[1:]) or '"$@"') + "\n", True)
    archive = out/f"Firefly-Desktop-Clock-{APP_VERSION}-Linux-x86_64.tar.gz"
    subprocess.run(["tar", "--sort=name", "--mtime=@1767225600", "--owner=0", "--group=0",
                    "--numeric-owner", "-czf", archive, "-C", work, portable.name], check=True)
    tree = work/"package"
    target = tree/"usr/lib"/APP_ID
    target.parent.mkdir(parents=True)
    (app/"install.py").unlink()
    app.rename(target)
    write(tree/"usr/bin"/APP_ID, f'''#!/bin/sh
export QT_QPA_PLATFORM=xcb
exec /usr/bin/python3 -EsB /usr/lib/{APP_ID}/clock.py "$@"
''', True)
    entry = tree/f"usr/share/applications/{APP_ID}.desktop"
    write(entry, f"""[Desktop Entry]
Type=Application
Name={APP_NAME}
Comment=Show a floating clock on the desktop
Exec=/usr/bin/{APP_ID}
Icon={APP_ID}
Terminal=false
StartupNotify=false
Categories=Utility;Clock;
""")
    subprocess.run(["desktop-file-validate", entry], check=True)
    icons = tree/"usr/share/icons/hicolor/128x128/apps"
    icons.mkdir(parents=True)
    shutil.copyfile(target/"icon.png", icons/f"{APP_ID}.png")
    scalable = tree/"usr/share/icons/hicolor/scalable/apps"
    scalable.mkdir(parents=True)
    shutil.copyfile(target/"firefly.svg", scalable/f"{APP_ID}.svg")
    docs = tree/"usr/share/doc"/APP_ID
    docs.mkdir(parents=True)
    shutil.copyfile(ROOT/"docs/linux.md", docs/"README.md")
    write(docs/"copyright", (ROOT/"LICENSE").read_text()+"\n"+(HERE/"NOTICES").read_text())
    deps = ", ".join((HERE/"dependencies").read_text().split())
    size = sum((f.stat().st_size+1023)//1024 for f in tree.rglob("*") if f.is_file())
    write(tree/"DEBIAN/control", f"""Package: {APP_ID}
Version: {version}
Architecture: amd64
Section: utils
Priority: optional
Maintainer: Firefly Desktop Clock <DanielHansonDev@users.noreply.github.com>
Installed-Size: {size}
Depends: python3 (>= 3.10), python3 (<< 3.14), {deps}
Recommends: wmctrl
Description: Customizable floating clock for X11 desktops
 Includes local themes, weekly scheduling and optional gaming controls.
""")
    deb = out/f"Firefly-Desktop-Clock-{APP_VERSION}-Linux-amd64.deb"
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zgzip", "-z6", "--build", tree, deb],
                   env=ENV, check=True)
    write(out/"SHA256SUMS", "".join(f"{digest(f)}  {f.name}\n" for f in (archive, deb)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheels", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", type=int, default=1)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as temp:
        build(Path(temp), args.wheels.resolve(), args.output.resolve(), args.revision)
