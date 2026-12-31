# Wine Tasting

A small Flask app for running a blind wine tasting. Tasters submit scores and comments for letter-coded wines. The app calculates wine rankings, value scores, score variability, taster statistics and playful awards. Wine names can be revealed as the tasting progresses.

## Requirements

Use Python 3.13 (tested on Windows). The basic app needs Flask, pandas and Pillow. NumPy is installed automatically as a pandas dependency. No OpenAI or xAI SDK is needed.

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

Event selection uses `--event` first, then the `WINE_TASTING_EVENT` environment variable, then `test3`. The app and analysis share this default. Select another event with `--event`:

```powershell
.\.venv\Scripts\python.exe main.py --event first_wine_mixer
```

To let other devices on your local network connect, bind to all interfaces and share your computer's local IP address with port 8000. Use this only on a trusted network.

```powershell
.\.venv\Scripts\python.exe main.py --host 0.0.0.0
```

Use `--port 8001` to change the port. The Flask development server is intended for local use.

## Naming

- **App name** — Cowalina Wine Mixer. This is the shared brand shown in the app and on downloaded cards. It is defined by `APP_NAME` in `wineapp/app.py`.
- **Tasting name** — the name of one tasting. The suggested convention is `year-number`, such as `2027-1` and `2027-2`, with the number increasing for each tasting that year. The app reads `event_name` from that tasting’s `settings.json`. If it is unset, the app derives a display name from the folder name. Year-number names stay as written, while `dev_sandbox` becomes **Dev Sandbox**.

### Folder IDs and display names

- **Folder ID** — `--event` selects the directory under `data/`. The app creates it on startup if it is missing and uses the supplied ID exactly. It does not replace spaces or hyphens. Prefer IDs without spaces, such as `2027-1`.
- **Display name** — `tasting_name()` first checks `event_name` in the selected folder’s `settings.json`. You can use spaces in this value without changing the folder ID.
- **Default display name** — when `event_name` is unset, IDs matching `year-number` (four digits, a hyphen, then one or more digits) are displayed unchanged. For other IDs, underscores and hyphens become spaces and the words are title-cased. For example, `2027-1` displays as **2027-1**, and `friday-wine_tasting` displays as **Friday Wine Tasting**.

For example, `main.py --event 2027-1` uses `data/2027-1/`. Setting `"event_name": "January Wine Tasting"` in that folder’s `settings.json` changes the display name to **January Wine Tasting** while the folder remains `2027-1`. The year-number sequence is chosen manually.

## Hosting a tasting

The app runs one active event at a time. The host opens tasting, publishes results when everyone is ready, and reveals wine names during the results discussion.

### Before the tasting

1. Collect the bottles and assign each one a letter. Label the bottles or tasting stations with those letters.
2. Start a new event from the repository root. Choose a folder name for the event.

   ```powershell
   .\.venv\Scripts\python.exe main.py --event friday_tasting --host 0.0.0.0
   ```

3. Open `http://127.0.0.1:8000/manage_reveal` on the host computer, or the same path using the host's local IP address on your phone. Log in to the host view.
4. Select **Tasting setup / Edit wines**. Optionally save the tasting date, time and description under **Tasting details**. Add each wine, its letter, name, year and price. Grape and ABV are optional. Save the wine list. The wine list locks when tasting opens to keep scores matched to the correct wines. Tasting details can be updated later.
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
4. Return to the dashboard to discuss rankings, individual taster pages and wine details.
5. When you’re ready to announce the celebrations, open **Host settings** and select **Reveal tasting awards**. The awards page and its event-summary highlights unlock separately from wine names.
   Use **Hide tasting awards** to lock them again if revealed early.

### Downloading keepsakes

After all wine names are revealed, each taster page enables **Download my tasting card**. The dashboard enables **Download tasting summary** once both all wine names and the awards are revealed. Hiding a name or the awards locks the corresponding downloads again. Cards are generated on demand as PNGs.

Cards include both names described in [Naming](#naming).

The bundled DM Serif Display and DM Sans fonts are distributed under the Open Font License. Their license files are in `wineapp/static/fonts/`.

Published rankings and personal statistics remain fixed. Reveals change wine names only. You can mark the event complete in host settings when finished, then stop the server with Ctrl+C.

For ideas about tracking tasters across events, see [future plans](docs/future-plans.md).

## Event data

The host’s **Tasting details** form saves optional metadata in `tasting_details.json` in the selected event folder. It contains `date` in `YYYY-MM-DD` format, `time` in `HH:MM` format and `description` as text. Empty fields are saved as empty strings. The time is a local wall-clock time with no timezone stored.

Each event lives in its own folder under `data/`. The app reads `wines.csv` for letter-coded wine metadata and `responses.csv` for scores and comments. Wine metadata includes `Letter`, `Wine Name`, `Year` and `Price`. Grape labels are saved lowercase by the host form and normalized when read, including for manually edited CSVs. Responses use `Timestamp`, `name`, a score column for each letter and optional columns such as `A Comments`. `DNT` marks a skipped wine.

On publication, analysis generates summary CSV and JSON files in the selected event folder. Existing events with responses and no lifecycle state are treated as published on first startup. Submitting again under the same name replaces that taster's previous response. Existing `revealed.json` and `settings.json` are preserved on startup. Keep a copy of an event folder if you want to retain its current results before running the app.

## Developer sandbox

Use the disposable `dev_sandbox` event to explore the app in your browser. From the repository root in PowerShell, reset it to a scenario and start the app in one command.

```powershell
.\.venv\Scripts\python.exe tools/reset_dev_event.py tasting --serve
```

Open [the app](http://127.0.0.1:8000/) or [host settings](http://127.0.0.1:8000/manage_reveal). Stop the server with Ctrl+C before resetting to another scenario.

| Scenario | Starting point |
|---|---|
| `scratch` | Empty setup, ready to enter wines |
| `wines` | Wines entered, tasting not yet open |
| `open` | Tasting open, no submissions |
| `tasting` | Tasting open with four fictional submissions |
| `published` | Results published, wine names hidden |
| `revealed` | Results published, all wine names revealed |
| `completed` | Event complete, names revealed |

Replace `tasting` in the command with any scenario above. Omit `--serve` to reset without starting the server. You can then run `main.py --event dev_sandbox` with the virtual environment's Python.

Each reset replaces the contents of `data/dev_sandbox/`, including changes made through the app. This folder is ignored by Git. The utility refuses to reset an unmarked event or one containing unexpected files. Other event folders are untouched.

## Project layout

- `main.py` starts the web app and accepts command-line options.
- `wineapp/` contains the Flask routes, HTML templates and static assets.
- `analysis/generate_analysis.py` calculates and writes event summaries.
- `analysis/comment_analysis.py` contains optional AI experiments. The basic app does not require their SDKs.
- `wineapp/freezer.py` is an optional static-site export script. It requires the separate `Frozen-Flask` package and is excluded from the basic requirements.
- `data/` contains event inputs and generated results.

To regenerate analysis without starting the server, run this from the repository root. An explicit argument selects the event, or omit it to use the environment variable and default.

```powershell
.\.venv\Scripts\python.exe -c "from analysis.generate_analysis import run_analysis; run_analysis('test3')"
```
