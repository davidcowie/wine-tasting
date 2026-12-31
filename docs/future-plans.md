# Future plans

## Cross-event taster history

The current app keeps responses and statistics within each event folder. A future taster page could bring together one person's reviews across events.

Possible features

- A taster directory with a stable identifier for each person, independent of their display name.
- A history of events attended, wines tasted, scores and comments.
- Trends in scoring and recurring flavor preferences across events.
- Links from an event's taster page to the person's overall profile.

## Data organization to consider

For now, event folders and CSV files keep the single-event workflow simple. If cross-event history becomes a priority, consider a small SQLite database with separate tables for tasters, events, wines and tasting responses. An event can have multiple wines and each response can link a taster to a wine in that event.

Decide how hosts identify returning tasters and handle duplicate names before migrating existing records. Preserve the original event files during any migration and verify imported scores against them.

## Single-event improvements

- Show the host which participants have submitted, beyond the current submission count.

## Event stages

The app now stores setup, tasting, published and completed stages in `settings.json`. The host opens tasting after setup and publishes results when collection is finished. Publication calculates the saved statistics once. Wine-name reveals remain independent of publication.

## Reopen and republish

A potential future feature is an explicit host workflow to correct a submission after publication. It could reopen collection, hide the previous results while changes are made, and require the host to publish a new snapshot. Decide how to preserve or reset wine-name reveals and whether to retain prior snapshots before implementing it.

## Personality Overview fallback

Newly published analysis assigns "Tasting participant" when no other personality rule matches. Keep this fallback covered when adding new rules.


## Misc

- Add year (hosting event info) to the event when created somehow
  - like location, etc. Some metadata. Might be fun to have. (time, etc)
- `DATA_SUBFOLDER = os.environ.get("WINE_TASTING_EVENT", "test3")` in `app.py`, is hard-coded (does allow override from the env var). Check that there isn't anywhere else this is hardcoded or set.
  - Should always use the env var and that same default (mainly, the data_subfolder is the event, which needs to be in sync.
  - Looks like the command line option for `--event` might be another input? Are those in sync?
- Do I have an entry for 'who' brought a given wine?
  - Might need to handle if a couple brought a single wine (I guess that would show up as 2 users brought the same wine somehow).
  - Thinking, at the end, could reveal who brought the highest rated wine. And/or on each wine page, could include who brought the wine.
  - And still need to account for if there are more than 1 of the same wine brought to the same event (brought by different people).
  - For now, maybe that would just be displayed, but potentially, could eventually use that data to show a ranking of who has brought the highest rated wines.
    - Or like the average rating of the wine a certain person brought.

