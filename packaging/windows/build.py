"""Cross-build Windows x64 packages on Linux with NSIS and PySide6."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from identity import APP_VERSION
from install import APP_FILES

INPUTS = {
    "python.zip": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "PySide6_Essentials-6.8.3-cp39-abi3-win_amd64.whl": "3c0fae5550aff69f2166f46476c36e0ef56ce73d84829eac4559770b0c034b07",
    "shiboken6-6.8.3-cp39-abi3-win_amd64.whl": "bca3a94513ce9242f7d4bbdca902072a1631888e0aa3a8711a52cc5dbe93588f",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def removal(folder, legacy):
    # Delete only packaged files. Preserve any unrelated user files.
    lines = ["!macro RemovePayload sub"]
    # Older releases bundled these DLLs. Only remove them from a previous payload.
    lines.append('!if "${sub}" == "Previous"')
    for name in sorted(legacy):
        lines.append('Delete "$INSTDIR\\Previous\\runtime\\' + name.replace("/", "\\") + '"')
    lines.append('!endif')
    for f in sorted(folder.rglob("*"), reverse=True):
        name = str(f.relative_to(folder)).replace("/", "\\").replace("$", "$$")
        verb = "RMDir" if f.is_dir() else "Delete"
        lines.append(verb + ' "$INSTDIR\\${sub}\\' + name + '"')
    lines.extend(['RMDir "$INSTDIR\\${sub}"', "!macroend"])
    return "\n".join(lines)


def microsoft_runtime(name):
    return Path(name).name.lower().startswith(("msvcp140", "vcruntime140", "concrt140",
                                              "vcamp140", "vccorlib140", "vcomp140"))


def required(name):
    """Ship the Widgets stack without the QML toolchain or development tools."""
    if microsoft_runtime(name):
        return False
    if not name.startswith("PySide6/"):
        return True
    part = name.removeprefix("PySide6/")
    if part == "plugins/imageformats/qpdf.dll":
        return False
    if part.startswith(("support/", "plugins/styles/", "plugins/imageformats/",
                        "plugins/iconengines/", "plugins/platforms/qwindows.dll")):
        return True
    if "/" in part:
        return False
    if part.startswith("Qt"):
        return part in {f"Qt6{module}.dll" for module in ("Core", "Gui", "Widgets", "Network", "Svg", "Test")} or part in {
            "QtCore.pyd", "QtGui.pyd", "QtWidgets.pyd", "QtNetwork.pyd", "QtTest.pyd"}
    return part.endswith(".py") or (part.endswith(".dll") and part not in
                                    {"opengl32sw.dll", "pyside6qml.abi3.dll"})


def build(work, inputs, out):
    shutil.copyfile(ROOT/"firefly.ico", work/"clock.ico")
    payload = work/"payload"
    runtime = payload/"runtime"
    runtime.mkdir(parents=True)
    legacy = set()
    for name, expected in INPUTS.items():
        path = inputs/name
        if digest(path) != expected:
            raise RuntimeError(f"Input mismatch: {name}")
        with ZipFile(path) as archive:
            legacy.update(n for n in archive.namelist() if microsoft_runtime(n))
            archive.extractall(runtime, members=[n for n in archive.namelist() if required(n)])
    for name in APP_FILES:
        shutil.copyfile(ROOT/name, runtime/name)
    shutil.copyfile(HERE/"launch.py", runtime/"launch.py")
    for name in ("LICENSE", "PRIVACY.md", "docs/windows.md", "packaging/windows/NOTICES"):
        shutil.copyfile(ROOT/name, payload/Path(name).name)
    for name in ("LGPL-3", "GPL-3"):
        shutil.copyfile(Path("/usr/share/common-licenses")/name, payload/name)
    for script in ("launcher.nsi", "setup.nsi"):
        shutil.copyfile(HERE/script, work/script)
    def compile_script(script):
        subprocess.run(["makensis", "-V2", "-DVERSION="+APP_VERSION, script], cwd=work, check=True)
    compile_script("launcher.nsi")
    stem = "Firefly-Desktop-Clock-"+APP_VERSION+"-Windows-x64"
    portable = out/(stem+"-Portable.zip")
    with ZipFile(portable, "w", ZIP_DEFLATED, compresslevel=3) as bundle:
        for path in sorted(payload.rglob("*")):
            if path.is_file():
                bundle.write(path, path.relative_to(payload))
        bundle.writestr("portable.ini", "; File present = save to Data. Rename to use your Windows profile.\r\n")
    (payload/"installed.flag").write_text("desktop-clock-dev\n")
    (work/"remove.nsh").write_text(removal(payload, legacy))
    compile_script("setup.nsi")
    setup = out/(stem+"-Setup.exe")
    shutil.copyfile(work/"ClockWizard.exe", setup)
    (out/"SHA256SUMS").write_text("".join(f"{digest(p)}  {p.name}\n" for p in (setup, portable)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        build(Path(temp), args.inputs.resolve(), args.output.resolve())
