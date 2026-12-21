# Public 1.0 requirements and roadmap

The product helps people keep track of local time during gaming or desktop
work. Users should see a readable clock immediately and be able to customize
it extensively. Keep the default quiet, local, and usable without an account.
The public name is Firefly Desktop Clock. This document records the original roadmap.

## Feature inventory

| Area | In M9 | Target for public 1.0 |
| --- | --- | --- |
| Clock | Local 12/24-hour time, optional seconds, stable width | Regional formats and leading-zero preference |
| Placement | Drag, reset, off-screen recovery, sticky workspace request | Lock, snapping, monitor selection and recoverable click-through where available |
| Visibility | Always-on-top request, hide/show, tray | Global visibility shortcut, clear fallback when the desktop lacks tray support |
| Appearance | Five styles, four text and three background swatches, size and padding sliders | Visual font browser, installed fonts, custom colors, favorites, opacity, gradients, images, textures, borders, shadows and glow |
| Themes | Base appearance and individual profile overrides | Curated presets, create, duplicate, edit, import and export themes |
| Scheduling | Named daily ranges, independent toggles, midnight support, conflict checks, preview | Whole-day editing, snapping, theme assignment, weekly schedules, exceptions, pause and next-change display |
| Settings | Appearance, Schedule and General tabs with previews | Polished navigation, tray menu, keyboard access, contrast, light/dark support, help and backup/restore |
| Distribution | Local Linux source and user installer | Tested Windows and Linux downloads, accessible release notes and documented compatibility |

Keep public 1.0 focused on the clock. Timers, countdowns, alarms, stopwatches
and world clocks are candidates for later releases. Cosmetic schedules should
never force an interruption. Preserve a fast path to a legible preset and a
reliable way to recover control if click-through is enabled.

## Platform matrix

| Target | Status and release criteria |
| --- | --- |
| Linux Mint 22.2, Cinnamon, X11, x86-64 | M9 baseline. Keep prior placement, tray, rendering and schedule behavior. |
| Ubuntu, Debian, Fedora, Kubuntu, Pop!_OS, Zorin OS | Primary evaluation targets. Select maintained releases, test each package and record the desktop and session type. |
| Arch, Manjaro, openSUSE, elementary OS, SteamOS | Additional evaluation targets, subject to test coverage. |
| Wayland | Investigate each compositor's placement, topmost, workspace, hotkey and tray capabilities. Publish feature limits by session. |
| Windows 11 x64 | First Windows target. Require a Microsoft-supported release and a tested build. |
| Other Microsoft-supported Windows editions | Evaluate separately at release time. Check exact edition, version, support lifecycle and toolkit requirements before listing support. |
| Retired Windows releases, including Windows 7 | Excluded. No legacy branch planned. |

Microsoft support is necessary for a Windows support claim. A successful
launch alone is insufficient. Record the exact editions and builds tested
and revisit eligibility at each release. Review [Microsoft Lifecycle](https://learn.microsoft.com/lifecycle/)
and the selected [Qt platform matrix](https://doc.qt.io/qt-6.8/supported-platforms.html).
Linux qualification includes installation, startup, tray or fallback,
multi-monitor scaling and fullscreen visibility on actual desktop sessions.

## Milestones

| Gate | Outcome and acceptance focus |
| --- | --- |
| M9 · 0.1.0 | Independent baseline, settings isolation and policy documents |
| M10 | Separate OS-specific lifecycle, placement, tray and startup behavior behind small interfaces. Keep Mint working. |
| M11 | Windows feasibility build. Check focus, DPI, fullscreen, launcher and shutdown on supported Windows. |
| M12 · 0.2 | Appearance engine, fonts, colors and backgrounds. Check readability, clipping and rendering cost. |
| M13 · 0.3 | Themes, persistence and portable imports. Reject malformed files safely. |
| M14 · 0.4 | Settings and tray redesign. Verify navigation and keyboard access. |
| M15 · 0.5 | Interactive day timeline with conflict feedback and preview. |
| M16 | Weekly rules, exceptions and pause. Test overnight and week boundaries. |
| M17 · 0.6 | Desktop and gaming controls. Verify recovery from lock and click-through. |
| M18 · 0.7.0 | Linux Debian package and portable archive. Test upgrades and clean removal. |
| M19 · 0.7.1 | Windows installer and portable builds. Test upgrades and clean removal. |
| 0.8 alpha | Internal cross-platform regression and performance review. |
| M20 · 0.9 | Public beta after branding, licensing, privacy, package and publication approval. |
| M21 · 1.0 release candidate | Extended operation, compatibility results and defect resolution. |
| M22 · 1.0 | Approved public release with downloads, notices, support information and store listings where eligible. |

Versions after M9 are planning targets. Each milestone requires a runnable
build, regression results, known limitations, rollback instructions and
owner acceptance before the next milestone begins.
