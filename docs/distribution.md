# Distribution for Firefly Desktop Clock 1.0

GitHub downloads are free. The [license](../LICENSE) covers personal and workplace use, private changes and resale restrictions. Share the release link rather than mirroring the application. Original contributions and third-party libraries retain their respective rights.

## Library sources

Download **Firefly-1.0.0-Library-Sources.zip** from the same [release](https://github.com/DanielHansonDev/firefly-desktop-clock/releases/tag/v1.0.0) as the application. It contains the matching Qt 6.8.3 source archives and their published SHA-256 hashes. Retain this download while distributing the binaries. The dynamically linked libraries are replaceable. See the [Linux notices](../packaging/linux/NOTICES) and [Windows notices](../packaging/windows/NOTICES) for instructions.

The packaging scripts pin each wheel by hash. Both bundles include Qt Core, GUI, Widgets, Network, Test and SVG libraries, PySide6 and Shiboken6. Linux includes XCB, D-Bus and ICU libraries, selected plugins and system Python integration. Windows includes Python 3.12.10 and image format, style and platform plugins. The Microsoft runtime is installed separately. No application font files are shipped.

## Maintainers

Use the inputs named in the two build scripts. Run from the project root on x86-64 Linux with Python 3.12, NSIS, desktop-file-utils, dpkg and the development dependencies.

```sh
python3 packaging/linux/build.py /path/to/linux-wheels /tmp/linux-out
python3 packaging/windows/build.py /path/to/windows-inputs /tmp/windows-out
```

The Python Windows embeddable archive is named python.zip in the inputs. Keep NSIS on PATH. Verify the packages and the source archive with SHA256SUMS. The application uses the stable desktop-clock-dev ID to upgrade earlier installations. Keep any future store builds separate from this distribution.
