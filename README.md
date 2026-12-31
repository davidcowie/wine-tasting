# Wine Tasting

A small Flask app for running a blind wine tasting. Tasters submit scores and comments for letter-coded wines. The app calculates wine rankings, value scores, score variability, taster statistics and playful awards. Wine names can be revealed as the tasting progresses.

## Requirements

Use Python 3.13 (tested on Windows). The basic app needs Flask and pandas. NumPy is installed automatically as a pandas dependency. No OpenAI or xAI SDK is needed.

## Set up on Windows

From the repository root in PowerShell, create one virtual environment and install the dependencies.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

You can use the environment directly as shown here without activating it. If you prefer activation, run `.\.venv\Scripts\Activate.ps1`, then use `python` in place of the full executable path.

## Run the app

```powershell
.\.venv\Scripts\python.exe main.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Use [the submission form](http://127.0.0.1:8000/submit) to enter a taster name and scores, and [awards](http://127.0.0.1:8000/awards/) to view tasting awards. The management page at `/manage_reveal` controls name reveals and whether submissions are accepted. Stop the server with Ctrl+C.

The default event is `data/test3`. Select another included event with `--event`:

```powershell
.\.venv\Scripts\python.exe main.py --event first_wine_mixer
```

To let other devices on your local network connect, bind to all interfaces and share your computer's local IP address with port 8000. Use this only on a trusted network.

```powershell
.\.venv\Scripts\python.exe main.py --host 0.0.0.0
```

Use `--port 8001` to change the port. The Flask development server is intended for local use.

## Event data

Each event lives in its own folder under `data/`. The app reads `wines.csv` for letter-coded wine metadata and `responses.csv` for scores and comments. Wine metadata includes `Letter`, `Wine Name`, `Year` and `Price`. Responses use `Timestamp`, `name`, a score column for each letter and optional columns such as `A Comments`. `DNT` marks a skipped wine.

On startup and after a submission, analysis regenerates summary CSV and JSON files in the selected event folder. Submitting again under the same name replaces that taster's previous response. Existing `revealed.json` and `settings.json` are preserved on startup. Keep a copy of an event folder if you want to retain its current results before running the app.

## Project layout

- `main.py` starts the web app and accepts command-line options.
- `wineapp/` contains the Flask routes, HTML templates and static assets.
- `analysis/generate_analysis.py` calculates and writes event summaries.
- `analysis/comment_analysis.py` contains optional AI experiments. The basic app does not require their SDKs.
- `wineapp/freezer.py` is an optional static-site export script. It requires the separate `Frozen-Flask` package and is excluded from the basic requirements.
- `data/` contains event inputs and generated results.

To regenerate analysis without starting the server, run this from the repository root:

```powershell
.\.venv\Scripts\python.exe -c "from analysis.generate_analysis import run_analysis; run_analysis('test3')"
```
