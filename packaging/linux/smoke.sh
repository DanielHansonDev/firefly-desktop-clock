#!/bin/sh
# Use an unprivileged account on an isolated X11 test display.
set -eu
case "${1:-}" in
 system) ;;
 portable) archive=$(realpath "${2:?Specify the archive path}") ;;
 *) echo "Choose system or portable ARCHIVE" >&2; exit 2 ;;
esac
unset XDG_DATA_HOME XDG_CONFIG_HOME XDG_CACHE_HOME
export HOME=$(mktemp -d)
export XDG_RUNTIME_DIR="$HOME/runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
cd "$HOME"
app=desktop-clock-dev
data="$HOME/.local/share/$app"
config="$HOME/.config/$app"
auto="$HOME/.config/autostart/$app.desktop"
lock="$XDG_RUNTIME_DIR/$app.lock"
launch(){
 "$1" --version
 timeout -k 2 30 "$1" --settings >"$HOME/log" 2>&1 &
 wrapper=$!
 sleep 2
 pid=$(head -1 "$lock")
 kill -0 "$pid" || { cat "$HOME/log"; exit 1; }
 test "$pid" -gt 1
 if timeout 5 "$1" >duplicate 2>&1; then exit 1; fi
 grep -q 'already running' duplicate
}
stopclock(){
 kill -INT "$pid"
 wait "$wrapper"
 test ! -f "$lock"
}
populate(){
 (cd "$1"; python3 -EsB - <<'PY'
from configuration import Preferences, Schedule, Profile
from themes import Library
from pathlib import Path
p=Preferences()
assert p.change_appearance(size=421)
assert not p.change_schedule(Schedule(True,(Profile("Night",1200,360),)))
lib=Library(p.path.with_name('themes.json'))
lib.change(name="Sample",appearance=p.appearance)
import desktop_integration as x
x.set_autostart(True)
assert x.autostart_enabled()
PY
 )
 sha256sum "$config"/*.json > "$HOME/pre"
 test -f "$config/themes.json"
}
if [ "$1" = system ]; then
 test -f "/usr/share/applications/$app.desktop"
 populate "/usr/lib/$app"
 grep -q "^TryExec=/usr/bin/$app" "$auto"
 launch "/usr/bin/$app"
 stopclock
 sha256sum -c pre
 echo "system launch, login, duplicate rejection and exit passed"
 exit
fi
tar xzf "$archive"
mv desktop-clock-dev-*-linux-x86_64 'Clock folder'
cd 'Clock folder'
launch ./Run
stopclock
./Install
test -f "$HOME/.local/share/applications/$app.desktop"
populate "$data/current/app"
launch "$data/run"
previous=$(readlink -f "$data/current")
./Install
wait "$wrapper"
test ! -d "$previous"
test -f "$auto"
sha256sum -c "$HOME/pre"
launch "$data/run"
./Uninstall
wait "$wrapper"
test ! -e "$data"
test ! -f "$auto"
test ! -f "$HOME/.local/share/applications/$app.desktop"
sha256sum -c "$HOME/pre"
echo "portable, per-user upgrade and uninstall passed"
