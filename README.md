# pomo

Pomodoro TUI (Textual) that runs commands when work periods start and end
(default: pause/resume whatever media player is playing, through MPRIS), sends desktop
notifications and shows up in waybar. It records your work time as named entries, exported as
iCalendar files (e.g. for Google Calendar), and also has a stopwatch mode with laps.
Press `?` in the app for the list of keys.

![Main view](docs/screenshots/main-view.png)

> **AI disclosure:** this project was built with AI assistance. The code, scripts and
> documentation were largely written by Claude (Anthropic) through
> [Claude Code](https://claude.com/claude-code), following the author's requirements and
> direction. Review it as you would any other third-party code before relying on it.

Dependencies: `python-textual`, `libnotify`, `playerctl`, `waybar`. To control mpv, it needs
`mpv-mpris` (browsers, Spotify and most players expose MPRIS natively).

## Installation

```bash
./install.sh               # install (offers to install missing dependencies with pacman)
./install.sh --link        # symlinks to this directory (edits here take effect immediately)
./install.sh --no-waybar   # skip the waybar integration
./install.sh --force       # also overwrite an existing config.toml and waybar style
./install.sh --terminal T  # terminal used by the app launcher entry (default: auto-detect)
./install.sh --no-desktop  # skip the app launcher entry
./install.sh --uninstall   # uninstall (~/.config/pomo is kept)
```

Without `--force`, an existing `config.toml` is never touched. `style.css` is backed up as
`*.bak-pomo` before being modified, and the script can be rerun safely without creating duplicates.

> **⚠ Required manual step: the waybar bar config.**
> The script **never modifies** the waybar bar file (`~/.config/waybar/bars/top-bar.jsonc`,
> or `~/.config/waybar/config.jsonc` depending on your setup). It installs the module, but
> adding it to the bar is up to you:
>
> 1. add the module to `include`:
>    ```jsonc
>    "include": [
>      ...
>      "~/.config/waybar/modules/custom-pomo.jsonc",
>    ],
>    ```
> 2. put `"custom/pomo"` wherever you like in `modules-left`, `modules-center` or `modules-right`:
>    ```jsonc
>    "modules-center": ["custom/music", "custom/pomo"],
>    ```
> 3. reload waybar: `pkill -SIGUSR2 waybar`
>
> When uninstalling, remove those two lines manually the same way.

### App launcher (rofi, app menus)

The installer adds a `pomo.desktop` entry and its icon, so pomo shows up in rofi (`drun` mode),
wofi, fuzzel or any app menu; search for "pomo", "pomodoro", "timer" or "stopwatch".

The entry opens pomo in a terminal picked at install time: `$TERMINAL` if set, otherwise the
first of kitty, foot, alacritty, wezterm or ghostty (override with `--terminal`). The window class
is `pomo`, so you can style it in your compositor, e.g. on Hyprland:

```
windowrule {
  name = pomo
  float = on
  size = 900 500
  match:class = ^(pomo)$
}
```

### Manual installation

| Project file                         | Destination                                      |
|--------------------------------------|--------------------------------------------------|
| `bin/pomo` (launcher)                | `~/.local/bin/pomo`                              |
| `pomo/` (the Python package)         | `~/.local/lib/pomo/pomo/`                        |
| `bin/pomo-media`                     | `~/.local/bin/pomo-media`                        |
| `config/pomo/config.toml`            | `~/.config/pomo/config.toml`                     |
| `waybar/scripts/pomo.py`             | `~/.config/waybar/scripts/pomo.py`               |
| `waybar/modules/custom-pomo.jsonc`   | `~/.config/waybar/modules/custom-pomo.jsonc`     |
| `waybar/pomo.css`                    | append to `~/.config/waybar/style.css`           |
| `share/pomo.svg`                     | `~/.local/share/icons/hicolor/scalable/apps/pomo.svg` |
| `share/pomo.desktop`                 | `~/.local/share/applications/pomo.desktop`, with `@EXEC@` replaced by e.g. `kitty --class pomo -e ~/.local/bin/pomo` |

Then do the manual bar config step described above.

## Usage

```bash
pomo                    # default profile
pomo -p deep            # profile "deep"
pomo -w 40 -s 8 -c 2    # work / short break / cycles (override the profile)
pomo -L                 # list profiles
pomo --on-work-start "CMD" --on-work-end "CMD"   # one-off hooks
pomo --no-hooks         # start with the hooks disabled (c enables them)
pomo --lang en          # force the UI language
pomo --stopwatch        # start in stopwatch mode
pomo --export-ics       # export the recorded time entries to pomo-sessions.ics
```

### Keys

| Group | Key       | Pomodoro                  | Stopwatch                |
|-------|-----------|---------------------------|--------------------------|
| Timer | `space`   | start / pause / resume    | start / pause / resume   |
| Timer | `n` / `l` | `n`: next phase           | `l`: record a lap        |
| Timer | `+`       | extend the current phase (work or break) by 5 min | — |
| Timer | `-`       | shorten the current phase by 5 min; with 5 min or less left, end it (like `n`) | — |
| Timer | `>`       | add a work session to the current cycle (the long break comes later) | — |
| Timer | `<`       | remove a work session from the cycle, never below the current one | — |
| Timer | `r`       | full reset (back to work, cycle and count at zero) | reset the time and laps |
| App   | `p`       | switch profile            | —                        |
| App   | `m`       | switch to the stopwatch   | switch to the pomodoro   |
| App   | `c`       | disable / enable the hooks | —                       |
| App   | `?` `h` `F1` | help: lists the keys of the current mode | same      |
| App   | `q`       | quit                      | quit                     |

The key hints at the bottom of the screen only show the essentials, on a single line: the main
timer keys (`space`, `n` or `l`, `r`), then help and quit. Press `?` (or `h`, `F1`) for
the full list of keys of the current mode. The hints say what each key does right now (`space`
shows Start, Pause or Resume), labels are clickable, and on narrow terminals the hints wrap
without splitting a key from its label.

![Help](docs/screenshots/help.png)

Waybar: click = pause/resume, right click = next phase (or lap in stopwatch mode).

The waybar module shows the remaining time (here: work running, work paused, short break,
stopwatch):

![Waybar module](docs/screenshots/waybar-module.png)

`p` opens a menu listing the profiles (the config file is reread, so profiles added while pomo
runs show up). Move with `↑`/`↓` or `j`/`k`, press `Enter` to load the profile, `Esc` to cancel.
Loading a profile resets the app as if it had just been launched with `-p NAME`: the timer and
pomodoro count start over, and CLI duration/hook overrides no longer apply (`--no-hooks` and
`--lang` are kept).

![Profile menu](docs/screenshots/profile-menu.png)

### Stopwatch mode

Press `m` (or launch with `--stopwatch`) to switch to a classic stopwatch; press `m` again to go
back to the pomodoro, which restarts fresh with the current profile.

- `space` starts / pauses, `l` records a lap, `r` resets the time and laps.
- The lap table lists the newest lap first with its lap time and total time; the fastest lap is
  shown in green, the slowest in red.
- The waybar module shows `⏱ MM:SS`; right click records a lap.
- No hooks or notifications run in stopwatch mode. Switching modes during a work period runs
  `on_work_end` with `POMO_EVENT=switch`.

![Stopwatch mode](docs/screenshots/stopwatch.png)

### Time entries and calendar export (Google Calendar)

pomo records your **work time** (stopwatch time is never recorded):

- work separated by at most the profile's **short break** (5 min by default) makes a single time
  entry, pauses and short breaks included: a cycle without longer pauses gives one entry, from
  the first work to the long break. A longer timer pause splits the work into several entries,
  and `n` during work ends the entry early (unless the next work starts within a short break);
- entries shorter than **5 minutes** are dropped (after merging);
- nothing is written until the **end of the cycle** (when the long break starts). A form then asks
  for a **title** (required) and a **description** (optional), with a live preview of the entries;
  **Save** (`Ctrl+S`) records them, **Discard** drops them;
- an unfinished cycle is not lost: the form also opens before `r`, `q` or a profile/mode switch,
  and work left by a closed window or a crash (saved every 30 s) is offered at the next launch.

Naming: a cycle with a single entry uses the title as is; with several entries they are named
`<title>_work_<n>`, where `<n>` is the number of the work the entry starts in, plus `.<k>` when
that work was split by a pause longer than the short break (e.g. `API_work_1`, `API_work_2.1`, `API_work_2.2`, `API_work_3`).

When you save, pomo writes the cycle's entries to an `.ics` file in the profile's `ics_dir`
(default `~/.local/share/pomo/ics`, override with `--ics-dir`), named
`YYYY-MM-DD_HHMM_<title>.ics`; the form shows the target file before you save:

```toml
[profiles.deep30]
work = 30
short_break = 10
cycles = 3
ics_dir = "~/Documents/Pomodoro"
```

All entries are also kept in `~/.local/share/pomo/sessions.jsonl`. To export several cycles at
once as a single iCalendar file, one event per entry:

```bash
pomo --export-ics                          # -> ./pomo-sessions.ics
pomo --export-ics ~/week.ics --since 2026-10-05 --until 2026-10-11
pomo --export-ics - > entries.ics          # to stdout
```

To add them to Google Calendar:

1. (recommended, once) create a dedicated calendar: *Settings → Add calendar → Create new
   calendar*, e.g. "Pomodoro", so imported entries stay separate and are easy to remove;
2. *Settings → Import & export → Import*, pick an `.ics` file from `ics_dir` (or an export) and
   the "Pomodoro" calendar.

Each event keeps the same UID across exports, so re-importing a file should not duplicate the
entries already imported; use `--since` to export only the new ones and keep imports small.

## Configuration

`~/.config/pomo/config.toml`:

```toml
default_profile = "classic"
language = "auto"                 # auto | en | fr

[hooks]                           # applies to every profile
on_work_start = "pomo-media resume"
on_work_end = "pomo-media pause"

[profiles.classic]
work = 25                         # minutes
short_break = 5
cycles = 4                        # work sessions before the long break
long_break = 15                   # optional

[profiles.silent]                 # per-profile hook override
work = 25
short_break = 5
cycles = 4
on_work_start = ""
on_work_end = '[ "$POMO_EVENT" = pause ] || echo "end $POMO_PROFILE" >> ~/.local/state/pomo.log'
```

| Config key      | CLI option          | Default |
|-----------------|---------------------|---------|
| `work`          | `-w, --work`        | `25` |
| `short_break`   | `-s, --short-break` | `5`  |
| `long_break`    | `-l, --long-break`  | `15` |
| `cycles`        | `-c, --cycles`      | `4`  |
| `on_work_start` | `--on-work-start`   | `pomo-media resume` |
| `on_work_end`   | `--on-work-end`     | `pomo-media pause`  |
| `ics_dir`       | `--ics-dir`         | `~/.local/share/pomo/ics` |
| `language`      | `--lang`            | `auto` |

`>` / `<` change the number of work sessions of the cycle for the current session only: `r` or a
profile switch goes back to the profile's `cycles`.

`cycles = -1` (or `-c -1`) makes an unlimited cycle: only short breaks, never a long break. The
info line shows `cycle 3/∞`, and `>` / `<` do nothing. As the cycle never ends, its work is
recorded when you leave it (`r`, `q`, a profile or mode switch), not at a long break.

Precedence: defaults < `[hooks]` < profile < CLI options. An empty string `""` disables a hook.

Press `c` in pomodoro mode to disable or re-enable the hooks for the rest of the session (the
info line shows "hooks off" while they are disabled). Toggling runs nothing by itself: it only
affects the next start / end events. `--no-hooks` starts with the hooks disabled.

### Hooks

| Hook            | Runs when                                                                    |
|-----------------|------------------------------------------------------------------------------|
| `on_work_start` | a work period starts; the timer resumes during work                          |
| `on_work_end`   | work ends (naturally or with `n`); timer paused during work; `q`, reset, profile or mode switch during work |

Environment variables passed to hooks:
`POMO_EVENT` (`start`/`resume` for the start hook, `end`/`pause`/`quit`/`switch`/`reset` for the end hook),
`POMO_PROFILE`, `POMO_DONE` (completed pomodoros), `POMO_CYCLES`, `POMO_WORK_MIN`.

Hooks run through `sh -c` with pomo's own directory prepended to `PATH`, so `pomo-media`
is found even when pomo is started from a launcher whose `PATH` lacks `~/.local/bin`.

### Media control (`pomo-media`)

The default hooks call `pomo-media`, a small helper installed next to `pomo`:

```bash
pomo-media pause            # pause every MPRIS player that is playing, remember which ones
pomo-media resume           # resume only the players it paused
pomo-media pause mpv,chromium   # restrict to some players (names as in `playerctl -l`)
```

A player you paused yourself is never restarted, and music you start during a break keeps
playing. Run `playerctl -l` to see which players are visible; mpv only shows up with `mpv-mpris`.

## Localization

User-facing text (TUI, notifications, waybar tooltip, CLI help) is in English by default.
The language is resolved from `--lang`, then `$POMO_LANG`, then `language` in the config,
then the system locale (`LC_ALL`, `LC_MESSAGES`, `LANG`). Available: `en`, `fr`.

To add a language, add an entry to `TRANSLATIONS` in `pomo/i18n.py` and `waybar/scripts/pomo.py`
(English strings are the keys).

## Development

`bin/pomo` is a small launcher: it finds the `pomo` package (next to it in the repository, or
in `~/.local/lib/pomo`) and calls `pomo.main`. From the repository, run `bin/pomo` directly; with
`./install.sh --link` the installed launcher uses the repository's package, so edits take effect
immediately.

| Module          | Role |
|-----------------|------|
| `pomo/main.py`    | command line options, entry point |
| `pomo/app.py`     | the Textual app (screen, keys, help, profile menu, time entries form); it delegates to the current mode |
| `pomo/modes.py`   | timer logic without Textual: `TimerMode` interface, `PomodoroMode`, `StopwatchMode` |
| `pomo/entries.py` | work time entries: naming, log, crash recovery, `.ics` files and export |
| `pomo/config.py`  | defaults, reading and validating `config.toml`, profiles |
| `pomo/system.py`  | clocks, hooks, desktop notifications, waybar signal and state file |
| `pomo/i18n.py`    | translations and choice of the language |

Tests use the standard library only (no pytest needed):

```bash
python3 -m unittest discover -s tests
```

`tests/test_modes.py` tests the modes directly; the other files drive the real TUI with a fake
clock and only check what pomo shows or does, so they survive refactorings.

## License

[MIT](LICENSE) © 2026 Charles-Henry Dufetel
