# Linux preview 0.7.0

Private evaluation on x86-64 X11 desktops with system Python 3.10–3.13.
Quit the previous clock from the tray first. Pick one installation method.
The preview shares themes and settings across these methods.

## Mint, Ubuntu and Debian

Open the .deb in the software installer or run
`sudo apt install ./desktop-clock-dev_0.7.0-2_amd64.deb` in its folder.
Launch Desktop Clock Preview from the applications menu. To upgrade,
quit the clock and install the newer file. To remove, switch off Launch at
login and run `sudo apt remove desktop-clock-dev`. If left enabled, the
login entry stays dormant while the package is absent.

## Portable or per-user installation

Extract the entire tar.gz folder. Run `./Run` from that folder to try it.
For a menu entry and optional login startup, use `./Install` without sudo.
To upgrade, run the new folder's Install. To remove, run `./Uninstall`.
Keep the extracted folder for these commands. A portable-only copy needs
no uninstall command. Quit and delete just its extracted folder.

## Compatibility and recovery

Both builds include Qt and its Python bindings. No pip downloads are needed.
System X11, graphics, font and keyboard libraries are required. If a library
is missing, run from a terminal to see the error. On Debian-family systems
the .deb declares dependencies for the package manager. On other systems
install the equivalents of the libraries in the included dependencies file.
The optional wmctrl utility enables workspace requests. Native Wayland,
exclusive fullscreen and physical multi-monitor behavior need separate tests.

A per-user launcher takes priority over a system package. Remove the old
installation before switching methods. Both keep settings.json and themes.json
in ~/.config/desktop-clock-dev (or under XDG_CONFIG_HOME). Back up this folder
before testing. To roll back, quit, remove the preview and start the previous
build. Use the tray's Unlock and show clock option to recover mouse control.
