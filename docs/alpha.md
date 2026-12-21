# 0.8.0 alpha review

The clock now checks the wall clock at the next displayed boundary, with a
five-second maximum wait for time changes, resume and shutdown requests.
It refreshes immediately when shown. Hidden appearance pages stop their
preview timers. Font faces reuse the layout of each digit and AM/PM label.

## Measurements

These are observations from one run on each platform, not performance
guarantees. The probe creates the clock and Settings with a temporary
profile. It keeps Settings closed during idle measurement and does not
register a real tray icon. CPU is process time divided by elapsed time,
as a percentage of one logical CPU. Linux reports resident memory.
Windows reports the working set. The platforms use different counters.

| Platform and version | Seconds | Duration | Timer callbacks | Paints | CPU | Memory (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Linux Mint 22.2 X11, 0.7.1 | Off | 15 s | 59 | 1 | 0.043% | 140.4 |
| Linux Mint 22.2 X11, 0.8.0 | Off | 90 s | 18 | 2 | 0.005% | 138.1 |
| Linux Mint 22.2 X11, 0.7.1 | On | 15 s | 60 | 15 | 0.099% | 140.4 |
| Linux Mint 22.2 X11, 0.8.0 | On | 90 s | 90 | 90 | 0.074% | 137.7 |
| Windows 11 VM, 0.7.1 | Off | 15 s | 58 | 0 | 0.729% | 110.4 |
| Windows 11 VM, 0.8.0 | Off | 30 s | 5 | 0 | Below timer resolution | 111.2 |
| Windows 11 VM, 0.7.1 | On | 15 s | 59 | 15 | 0.521% | 110.6 |
| Windows 11 VM, 0.8.0 | On | 30 s | 30 | 30 | 0.208% | 110.0 |

With seconds on, both alpha runs painted once per second. Without seconds,
the Linux callback rate dropped from 3.93 per second to 0.20. Short CPU
samples are sensitive to background activity and timer granularity.

The stress test changed appearance and simulated time on every iteration.
Every tenth iteration opened Settings, rotated pages and closed Settings.
The Linux process measured 141.6 MiB after 100 cycles and 141.8 MiB after
10,000. The Windows process measured 118.4 MiB after 100 and 111.0 MiB after
2,000. No sustained increase appeared in these samples. These accelerated
runs do not substitute for overnight testing.

## Rendering

Median milliseconds to redraw and capture a changing frame, 100 frames
per preset at default size, 100% scale and seconds enabled. Each pair
compares 0.7.1 with 0.8.0. This includes capture overhead.

| Preset | Mint before | Mint after | Windows before | Windows after |
| --- | ---: | ---: | ---: | ---: |
| Arcade | 0.324 | 0.191 | 0.308 | 0.271 |
| Midnight | 1.519 | 1.142 | 1.515 | 1.259 |
| Parchment | 0.960 | 0.744 | 0.613 | 0.437 |
| Pine | 2.597 | 1.649 | 2.791 | 2.375 |
| Afterglow | 0.331 | 0.311 | 0.613 | 0.602 |
| Overlay | 4.762 | 4.201 | 2.148 | 2.091 |

Sample offscreen Midnight, Pine and Overlay frames matched byte for byte
before and after layout reuse on Linux. Overlay remains the most expensive
Linux face. Its eight outline passes are a future optimization candidate.

## Scheduling and accessibility

The conflict checker now sorts intervals by weekday and compares neighbors.
A synthetic 500-slot check on Linux took about 2.4 ms, down from 772 ms in
a single before-and-after run. Tests include 1,440 adjacent slots, 100
seeded random schedules compared with occupied minutes, a two-week
minute-by-minute comparison of upcoming changes, leap day, overnight
pauses, a year of skipped dates and backward clock jumps.

The floating clock exposes its formatted time to accessibility tools.
The day buttons have full weekday names, and selectors for fonts, effects,
backgrounds and schedule options have explicit labels. Automated checks
exercise keyboard toggling and timer behavior across pages. A live screen
reader review and user feedback on contrast and clipping are still needed.

## Repeat the tests

Use an isolated GUI session. The probe opens test windows. Do not run it
over a user's active desktop. Start from the project root with the project's
Python environment. On Windows, place the probe in the bundled runtime's
tests folder and use that interpreter. The probe uses temporary settings.

```sh
python -m unittest discover -s tests
python tests/alpha_probe.py --seconds 90 --loops 10000
```

Use QT_SCALE_FACTOR values 1, 1.5 and 2 in separate processes. Use 30
seconds and 2,000 loops for the shorter Windows comparison. For the baseline
use the same probe with the 0.7.1 application files.

## Compatibility and remaining work

| Session | 100% | 150% | 200% |
| --- | ---: | ---: | ---: |
| Mint 22.2 X11 virtual screen | 62 passed | 62 passed | 62 passed |
| Customized Windows 11 x64 VM, build 26200.10251 | 55 passed | 55 passed | 55 passed |

Windows skipped seven Linux or X11 checks at each scale. The native smoke
test also passed tray, topmost, input transparency, gaming shortcuts,
theme import/export, schedule activation, pause and restoration checks.
The 0.7.1 to 0.8.0 Windows installer upgrade kept sample themes, settings and
the login entry. The new launcher and uninstaller worked. On Mint, portable
launch, a running user-install replacement and removal preserved saved data.
A Debian 12 container upgraded from 0.7.0 to 0.8.0 and launched the new
build. Checksums of both profiles matched after the upgrade. Removal cleared
the application directory, launcher and system menu entry.

Scaling was simulated with Qt. It does not establish that mixed-DPI monitor
moves, hardware disconnection or physical games work. Stock Windows, actual
login and sleep/resume cycles, native Wayland, overnight use, screen readers
and hardware game coverage remain separate release checks. No additional
Windows release is claimed as supported. Packages are private test builds.
