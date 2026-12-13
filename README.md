# V.A.R.I.S.

A personal AI desktop assistant for Windows, built with Python and PySide6 (Qt).
It lives in a compact pop-up window with a small analog watch, greets you with a spoken
briefing when it starts, and keeps your tasks, workouts and favourite links in one place.

It is a real desktop app (not a web page), and it is designed to stay light on RAM and CPU.

## Screenshots

| Dashboard | Workout | Links |
|:---:|:---:|:---:|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Workout](docs/screenshots/workout.png) | ![Links](docs/screenshots/links.png) |

## Features

- **Spoken briefing on start:** a short intro plays instantly (saved audio), then V.A.R.I.S. tells
  you the date, time, weather, today's workout and your pending tasks.
- **Analog watch and clock:** a small analog watch plus a 12-hour digital clock and a day-progress bar.
- **Tasks:** add, complete, postpone to tomorrow and delete. Overdue tasks are highlighted.
  Everything is stored locally in SQLite.
- **Workout planner:** an editable weekly plan, a week strip showing finished days, and a
  "mark as done" button. At 6 PM you get a notification and a spoken reminder if today's
  workout is not done.
- **Quick links:** one-click buttons for websites and project folders (edit `shortcuts.py`).
- **System tray:** closing the window hides it to the tray; use the tray menu to quit.
- **Auto-start:** optionally starts when you sign in to Windows.
- **Quiet hours:** no automatic voice or reminders between 10 PM and 7 AM.
- **Three themes:** Obsidian (dark blue, default), Crystal (icy glass) and Light.

## Requirements

- Windows 10 or 11
- Python 3.13
- Internet connection for the weather and the voice (see "How it works")

## Install and run

```
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Start automatically at sign-in (and undo it):

```
python make_autostart.py
python make_autostart.py remove
```

## Settings

| What | Where |
|---|---|
| Theme (`obsidian`, `crystal`, `light`) | `THEME` in `theme.py` |
| Spoken briefing on start, start hidden in the tray, stay on top | top of `main.py` |
| Workout reminder hour and quiet hours | top of `main.py` |
| Weather location | `LATITUDE`, `LONGITUDE`, `CITY` in `weather.py` |
| Voice, speed and pitch | top of `voice.py` |
| Quick links | `shortcuts.py` |
| Weekly workout plan | the **Edit** button in the Workout tab |

## How it works

- **Voice:** text-to-speech with [edge-tts](https://github.com/rany2/edge-tts), which uses
  Microsoft's online voices. The fixed intro lines are saved as audio files so they play instantly.
  This is an unofficial service, so it may change or stop working.
- **Weather:** [Open-Meteo](https://open-meteo.com/) (free, no API key).
- **Data:** tasks and workouts are stored in a local SQLite file (`varis.db`), which is not
  committed to Git.
- **Responsiveness:** network and voice work run in background threads and report back to the
  window with Qt signals, so the interface never freezes.
- **Low CPU:** the window background is drawn once and cached, not redrawn every second.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | Window, analog watch, tabs, tray icon, briefing, reminders |
| `theme.py` | Color palettes, background painting, shared UI helpers |
| `db.py` | SQLite database (tasks, workout plan, workout log) |
| `tasks_panel.py` | Tasks tab |
| `workout_panel.py` | Workout tab |
| `shortcuts.py`, `shortcuts_panel.py` | Links tab and its list of links |
| `briefing.py` | The sentences V.A.R.I.S. speaks |
| `voice.py` | Speech creation and caching |
| `weather.py` | Weather request |
| `make_autostart.py` | Adds or removes the Windows start-up shortcut |

## Roadmap

- AI planning ("what should I do next?") using the Gemini API
- Voice commands
- Morning news briefing
- Music control
- Android phone link
