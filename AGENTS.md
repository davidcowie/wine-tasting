# Cowalina Wine Mixer

## Project overview

This is a personal, local-first web app for hosting blind wine tastings. The main experience is one tasting at a time, with a host controlling collection and reveals while participants use their phones or computers.

## Working in the repository

- Read `README.md` for setup, naming and the hosting flow. See `docs/features.md` for the current user-facing feature list and `docs/future-plans.md` for ideas that have not been implemented.
- Keep changes focused on the requested behavior. Preserve existing event data and unrelated working-tree changes. Check `git status` before editing or committing.
- The web app lives in `wineapp/`, with Flask routes in `app.py`, templates in `templates/`, and shared styling and assets in `static/`. Analysis lives in `analysis/`. Event selection is shared through `event_config.py`.
- Use the existing Python environment and `requirements.txt`. The basic app does not require AI SDKs. Avoid adding dependencies unless the feature needs them.
- Keep the interface playful, readable and usable on phones as well as desktop. Reuse the shared layout and styles, including the Cowalina Wine Mixer branding and results navigation.

## Tasting behavior and data

- Event folders under `data/` hold each tasting’s inputs, settings and generated results. Keep reads and writes scoped to the selected event. Avoid modifying real tasting data while testing.
- Event selection follows `--event`, then `WINE_TASTING_EVENT`, then `test3`. Folder IDs and display names are separate. The preferred tasting ID is a manually chosen year-number such as `2027-1`.
- The shared app name is `APP_NAME`. The display name comes from `event_name` in `settings.json` or the folder-name fallback in `tasting_name()`.
- The host opens tasting after setup, then publishes results when submissions are finished. Publication calculates the results once so rankings and personal statistics stay stable.
- Wine names can be revealed individually or together. Awards have a separate reveal and hide control. Personal cards require all wine names to be revealed, and the tasting summary also requires awards to be revealed.
- Preserve existing CSV and JSON data when extending the app. Optional tasting details live in `tasting_details.json`. Wine setup locks when tasting opens, while tasting details remain editable.

## Verification and documentation

- On Windows, run `.\.venv\Scripts\python.exe -m unittest discover -s tests` from the repository root. Add or update tests for changes to behavior, especially lifecycle transitions, event selection and saved data.
- For manual exploration, use `tools/reset_dev_event.py` with the disposable `dev_sandbox` event. Stop the app before resetting it. Never use a real tasting as a disposable test fixture.
- Update `README.md` when the hosting flow or setup changes. Add user-visible changes to the Unreleased section of `CHANGELOG.md` and keep `docs/features.md` aligned with current behavior.
- Put unimplemented ideas in `docs/future-plans.md`. Commit only when asked, and use a descriptive message.
