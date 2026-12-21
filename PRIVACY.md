# Firefly Desktop Clock 1.0 privacy

Firefly reads the local time, installed fonts and screen layout to draw and
position the clock. It saves preferences, position, themes and schedule rules
on your computer. The clock has no account, telemetry, advertising, cloud
sync or automatic update check. The app does not send these files to us.

- Linux stores settings in `$XDG_CONFIG_HOME/desktop-clock-dev`, normally
  `~/.config/desktop-clock-dev`. Windows uses the Qt generic configuration
  folder, normally `%LOCALAPPDATA%/desktop-clock-dev`.
- Windows portable mode uses the adjacent Data folder when portable.ini is
  present. Anyone with access to an exported theme or backup can read it.
- Optional startup creates a Linux login entry or a Windows Run value.
  Optional gaming shortcuts register specific key combinations with the
  desktop. Firefly does not record typed text.
- A temporary lock identifies the running process. Settings survive removal.
  To erase them, disable startup, quit and remove the applicable profile folder
  and any exports or backups you made. Older previews share this folder.

Source installation can contact Python package servers. GitHub downloads,
public bug reports and operating system services have their own policies.
Review screenshots and logs before posting. Never upload an entire profile.
