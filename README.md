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

## Hosting a tasting

The app runs one active event at a time. The host opens tasting, publishes results when everyone is ready, and reveals wine names during the results discussion.

### Before the tasting

1. Collect the bottles and assign each one a letter. Label the bottles or tasting stations with those letters.
2. Start a new event from the repository root. Choose a folder name for the event.

   ```powershell
   .\.venv\Scripts\python.exe main.py --event friday_tasting --host 0.0.0.0
   ```

3. Open `http://127.0.0.1:8000/manage_reveal` on the host computer, or the same path using the host's local IP address on your phone. Log in to the host view.
4. Select **Tasting setup / Edit wines**. Add each wine, its letter, name, year and price. Grape and ABV are optional. Save the list. Setup locks when tasting opens to keep scores matched to the correct wines.
5. Select **Open tasting**, then share `http://<host-local-ip>:8000/submit` with tasters on the same network. Open `http://127.0.0.1:8000/` on the host computer for the dashboard once responses have been submitted.

You can still prepare `wines.csv` manually using an included event as a template. A new event can also start with just its name and the web setup form.

### During the tasting

1. Each taster opens the submission link, enters their name and continues to the tasting form.
2. They score the letter-coded wines, add optional comments and mark wines they did not taste.
3. They submit the form. The app saves their response and shows a waiting page. They can submit again with the same name to replace their response before publication. The waiting page refreshes automatically.

Results and personal statistics stay hidden during tasting. The host settings page shows the submission count.

### After everyone finishes

1. Open the dashboard and select the gear button, or go to `/manage_reveal`, and log in to the host view.
2. Select **Publish results and close submissions** when everyone is ready. This calculates and saves the final statistics.
3. Select **Reveal** beside each wine letter as you announce the bottles, or **Reveal all wine names** to reveal them together. The host view also lets you hide a name again.
4. Return to the dashboard to discuss rankings, individual taster pages, wine details and awards.

Published rankings and personal statistics remain fixed. Reveals change wine names only. You can mark the event complete in host settings when finished, then stop the server with Ctrl+C.

For ideas about tracking tasters across events, see [future plans](docs/future-plans.md).

## Event data

Each event lives in its own folder under `data/`. The app reads `wines.csv` for letter-coded wine metadata and `responses.csv` for scores and comments. Wine metadata includes `Letter`, `Wine Name`, `Year` and `Price`. Responses use `Timestamp`, `name`, a score column for each letter and optional columns such as `A Comments`. `DNT` marks a skipped wine.

On publication, analysis generates summary CSV and JSON files in the selected event folder. Existing events with responses and no lifecycle state are treated as published on first startup. Submitting again under the same name replaces that taster's previous response. Existing `revealed.json` and `settings.json` are preserved on startup. Keep a copy of an event folder if you want to retain its current results before running the app.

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
