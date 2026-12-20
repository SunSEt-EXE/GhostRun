# GhostRun

**Quake-style drop-down terminal for Windows.** Press `] + \` and a floating console
appears over whatever you're doing. Run a command in cmd, PowerShell, bash, WSL, Python
or Node, copy the result, hide it again. One portable `.exe` — no installer, no admin rights.

[![Release](https://img.shields.io/github/v/release/SunSet-EXE/GhostRun)](https://github.com/SunSet-EXE/GhostRun/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/SunSet-EXE/GhostRun/total)](https://github.com/SunSet-EXE/GhostRun/releases)
[![License](https://img.shields.io/github/license/SunSet-EXE/GhostRun)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11%20x64-blue)
![Portable](https://img.shields.io/badge/portable-single%20exe-success)

![GhostRun floating console overlay](docs/screenshot.png)

**English** · [Русский](#русский) · [Download](https://github.com/SunSet-EXE/GhostRun/releases/latest)

---

## Why

You need `git status`, a quick calculation, or a one-off Python line — but opening a
terminal, alt-tabbing back and losing your place costs more than the command itself.

GhostRun is a **terminal overlay**, not another terminal window to manage:

- always one keystroke away, no taskbar button, no alt-tab entry;
- runs the shells you already have installed instead of replacing them;
- shell commands, dot-commands, calculator and web search all live in the same line;
- portable — settings live in your profile, nothing is written next to the exe.

## Features

![GhostRun output panel](docs/output.png)

### Any shell, one line
Switch interpreters on the fly: `.cmd`, `.ps` (Windows PowerShell 5.1), `.pwsh`
(PowerShell 7), `.bash` / `.sh` (Git for Windows), `.wsl`, `.node`, `.py`, `.php`,
`.lua`, `.ruby`, `.perl`. Aliases work too: `.powershell`, `.gitbash`, `.linux`, `.js`, `.py3`.

Shells are auto-detected on startup and after `.rescan` — install Python or Git and
GhostRun picks them up without a restart. Missing ones come with the exact install command.
Add your own via JSON. Per-shell output encoding (OEM / UTF-8) is handled for you.

### Input that keeps up
`Tab` completion for paths, dot-commands, aliases and bookmarks · `Ctrl+R` live history
search · ghost hints from history (`→` to accept) · command aliases with `{args}` / `{cwd}` ·
folder bookmarks with hit counters · `..`, `...`, `cd -` navigation.

### Calculator in the command line
Everything after `=` is evaluated and copied to the clipboard. Percentages, unit and
base conversions, variables, 50+ functions. Parsing goes through an AST whitelist —
no `eval`, no access to files, processes or network.

```text
= 2+2*10            42
= 200 + 15%         230
= 20% of 500        100
= 255 to hex        0xff
= 5 km to m         5000
= 100 c to f        212
= 1 gb to mib       953.674…
= x := 5; x*3       15
```

### Built-in utilities
Screenshot of all monitors (`.shot`) · screen color picker (`.pick 3`) · timers with tray
notifications (`.timer 25m tea`) · notes (`.note`) · clipboard history (`.clip`, RAM only) ·
system summary (`.sys`) · lock workstation (`.lock`) · monitor off (`.monoff`).

Screenshots are captured through GDI and written as PNG by hand — Pillow is not bundled.

### Output you can actually copy
Normal mouse selection, `Ctrl+C` / `Ctrl+A`, right-click menu, optional copy-on-select,
`.grep` filter, `.save` to file, `.copy sel|last|cmd|N`. Long commands can notify the tray
when they finish; `■` or `Ctrl+Shift+K` kills the whole process tree, not just the shell.

### Plugins in Python
Drop a `.py` file into the data folder and get your own `.commands` — no rebuild needed.

### Self-updating
Checks GitHub Releases at most once a day, shows a dialog with the changelog, downloads
with progress, verifies SHA256, keeps a backup of the previous version and restarts.
Turn it off with `.update auto off`.

## Install

1. Download **`GhostRun.exe`** from [Releases](https://github.com/SunSet-EXE/GhostRun/releases/latest).
2. Put it in a permanent folder, e.g. `C:\Tools\GhostRun\`.
3. Run it. Press `] + \`.

Python is not required. Nothing is installed into the system except an autostart registry
key — and only if you enable it with `.autostart on`.

> **SmartScreen warning:** the exe is not code-signed, so Windows may show
> "Windows protected your PC". Click **More info → Run anyway**. See [FAQ](#faq).

## Hotkeys

| Keys | Action |
|---|---|
| `] + \` | show / hide (stays silent in fullscreen apps) |
| `Enter` | run |
| `Ctrl+Shift+Enter` | run elevated (UAC) |
| `↑` / `↓` | command history |
| `Ctrl+R` | live search through history |
| `Tab` | complete paths, dot-commands, aliases, bookmarks |
| `→` / `Ctrl+E` | accept the ghost hint |
| `Ctrl+Tab` | next shell |
| `Ctrl+C` / `Ctrl+A` / right-click | copy, select all, context menu in the output panel |
| `Ctrl+Shift+C` | copy from anywhere |
| `Ctrl+Shift+K` | kill the running command tree |
| `Ctrl+L` / `Ctrl+U` | clear the input line |
| `Ctrl+Backspace` | delete word backwards |
| `Ctrl+wheel` | window opacity |
| `Esc` | collapse output, then hide |
| right-click the shell name | shell menu |
| drag the panel / `◢` | move / resize |

## Commands

| Command | What it does |
|---|---|
| `.help`, `.help keys`, `.help calc`, `.help all` | built-in documentation |
| `.shells`, `.rescan` | list detected shells / rescan the system |
| `.cmd` `.ps` `.pwsh` `.bash` `.wsl` `.node` `.py` … | switch shell |
| `cd`, `..`, `...`, `cd -`, `.pwd` | navigation (the folder is remembered) |
| `.mark`, `.marks`, `.j <name>` | folder bookmarks and jumps |
| `.alias add gg git {args}` | command aliases |
| `= <expr>` / `.calc` | calculator, `.calc funcs` lists everything |
| `.shot`, `.pick 3` | screenshot, color picker |
| `.timer 25m tea`, `.timers`, `.timer stop 2` | timers |
| `.note`, `.notes`, `.clip` | notes and clipboard history |
| `.grep`, `.copy`, `.save`, `.clear`, `.log` | output handling |
| `.sys`, `.pin`, `.lock`, `.monoff` | system info, focus pin, lock, monitor off |
| `.cfg`, `.data`, `.plugins` | settings, data folder, plugins |
| `.update`, `.restart`, `.autostart`, `.admin`, `.exit` | app control |
| `g`, `yt`, `w`, `gh`, `so`, `maps` | web search prefixes (editable) |

Full reference lives inside the app: `.help all`.

## Data & privacy

Everything lives in `%APPDATA%\GhostRun`: config, history, log, notes, screenshots,
plugins, update downloads and backups. Move it anywhere (a flash drive, a synced folder)
via `.cfg → Выполнение → Папка данных`, or override the path with the `GHOSTRUN_DATA`
environment variable. **Nothing is created next to the exe.**

Network requests: the GitHub API for update checks (GitHub sees your IP) and your browser
for web search. No telemetry, no analytics, no hidden requests. Clipboard history stays
in RAM and is never written to disk.

## Plugins

Put a `.py` file into `%APPDATA%\GhostRun\plugins`:

```python
def register(api):
    api.add_command(".hi", lambda arg: api.out("hello " + arg), "greeting")
    api.add_command(".snap", lambda arg: api.out(api.screenshot()), "screenshot")
```

Then run `.plugins reload`. Available API: `add_command`, `out`, `expand`, `balloon`,
`screenshot`, `cwd`, `cfg`, `data_dir`, `version`.

A plugin is ordinary Python running with the app's permissions — don't install plugins
you haven't read.

## Build from source

Requires Python 3.9+ (64-bit) on Windows.

```bat
git clone https://github.com/SunSet-EXE/GhostRun.git
cd GhostRun
build.bat
```

The script creates a venv, installs PyInstaller + customtkinter + keyboard, builds
`dist\GhostRun.exe` and prepares `release\` (exe, sha256, zip). UPX is optional but
shrinks the exe by 20–30% — with it the result is about 7 MB.

Run the logic self-test without opening the GUI:

```bat
py selftest.py
```

## FAQ

**Windows says the file is dangerous.**
The binary is unsigned — a code-signing certificate costs more than this hobby project
earns. SmartScreen → *More info* → *Run anyway*. You can verify the download against
`GhostRun.exe.sha256` published with every release, or build it yourself from source.

**My antivirus flags it.**
PyInstaller's bootloader triggers false positives in some engines. Upload the file to
VirusTotal to see the ratio, or build locally — the source is right here.

**Does it need admin rights?**
No. Elevation is only requested for `.admin` / `Ctrl+Shift+Enter`, and for replacing the
exe during an update if it lives in a protected folder like `Program Files`.

**The hotkey doesn't fire in my game.**
By design — GhostRun stays silent when a fullscreen app is in the foreground. Disable it
in `.cfg → Окно → Молчать в полноэкранных приложениях`.

**Does it replace Windows Terminal?**
No. It runs your existing shells in an overlay. Keep using your terminal for long sessions.

**Portable mode?**
Set `GHOSTRUN_DATA` to a folder next to the exe (or anywhere else) and everything follows.

## How it compares

Looking for a drop-down / Quake-style terminal on Windows? Here's the honest map:

| Tool | How GhostRun differs |
|---|---|
| **Windows Terminal** (Quake mode) | A full terminal emulator with a dropdown mode. GhostRun is a single portable exe that also switches between shells and interpreters, and adds a calculator, bookmarks, screenshots and plugins. |
| **ConEmu / Cmder** | Full-featured terminal emulators with tabs and panes. GhostRun is one input line plus an output panel — nothing to manage. |
| **Guake / Yakuake / Tilda** | The same drop-down idea, but Linux-only. GhostRun is the Windows take. |
| **PowerToys Run / Flow Launcher / Wox** | Launchers: find and open things. GhostRun runs commands and streams their output. |
| **A custom AutoHotkey script** | Same goal, DIY. GhostRun ships with tray integration, updates, plugins and a settings UI. |

## Русский

Плавающая консоль для Windows 10/11 — «quake-терминал» по хоткею `] + \`.
Если ты искал «консоль поверх окон по горячей клавише» или «выпадающий терминал для
Windows», это оно. Один exe, живёт в трее, не занимает кнопку в панели задач.

**Что умеет**
- Оболочки на лету: cmd, PowerShell 5.1/7, bash/sh (Git), WSL, Node, Python, PHP, Lua, Ruby, Perl.
  Автопоиск в системе, свои оболочки через JSON, подсказки по установке отсутствующих.
- Ввод: дополнение путей по `Tab`, живой поиск по истории `Ctrl+R`, подсказки из истории,
  алиасы с `{args}`/`{cwd}`, закладки папок со счётчиком переходов.
- Калькулятор в строке: `= 200 + 15%`, `= 255 to hex`, `= 5 km to m`, переменные, 50+ функций.
- Утилиты: скриншот всех мониторов, пипетка цвета, таймеры с уведомлением в трей, заметки,
  история буфера, сводка системы, блокировка станции, гашение монитора.
- Веб-поиск префиксами: `g`, `yt`, `w`, `gh`, `so`, `maps`.
- Плагины: свои `.команды` на Python из папки данных, без пересборки exe.
- Автообновление с GitHub Releases: проверка не чаще раза в сутки, SHA256, бэкап старой
  версии, перезапуск. Отключается: `.update auto off`.
- Прерывание команды вместе с дочерними процессами, таймауты, уведомления о долгих командах.

**Установка.** Скачай `GhostRun.exe` со страницы Releases, положи в постоянную папку
(например `C:\Tools\GhostRun`) и запусти. Python не нужен, установщик не нужен,
админ-права не нужны.

**SmartScreen.** exe не подписан сертификатом, поэтому Windows может предупредить.
*Подробнее → Выполнить в любом случае*. Целостность можно сверить с `GhostRun.exe.sha256`
из того же релиза или собрать exe самому из исходников.

**Данные и приватность.** Всё в `%APPDATA%\GhostRun`: конфиг, история, лог, заметки,
скриншоты, плагины, загрузки обновлений и бэкапы. Путь меняется в
`.cfg → Выполнение → Папка данных` с переносом файлов; переменная `GHOSTRUN_DATA`
перебивает путь. Рядом с exe не создаётся ничего. Сетевые запросы — только GitHub API
для обновлений и браузер для веб-поиска. Телеметрии нет, история буфера живёт только в памяти.

**Справка внутри приложения:** `.help`, `.help keys`, `.help calc`, `.help all`.

**Удаление:** `.autostart off`, затем `.exit`, удалить exe и папку `%APPDATA%\GhostRun`.

## License

MIT — see [LICENSE](LICENSE).

Dependencies: [customtkinter](https://github.com/TomSchimansky/CustomTkinter) (MIT),
[keyboard](https://github.com/boppreh/keyboard) (MIT), Tcl/Tk (BSD), Python (PSF).
Screenshots use Win32 GDI, HTTPS uses WinINet — no Pillow, no OpenSSL in the build.