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
  - like location, etc. Some metadata. Might be fun to have. (time, etc).
  - Brief description
- Do I have an entry for 'who' brought a given wine?
  - Might need to handle if a couple brought a single wine (I guess that would show up as 2 users brought the same wine somehow).
  - Thinking, at the end, could reveal who brought the highest rated wine. And/or on each wine page, could include who brought the wine.
  - And still need to account for if there are more than 1 of the same wine brought to the same event (brought by different people).
  - For now, maybe that would just be displayed, but potentially, could eventually use that data to show a ranking of who has brought the highest rated wines.
    - Or like the average rating of the wine a certain person brought.
- Should each taster have a separate like 'sign in' type of page first?
  - Partially, to get taster names to be more consistent between tastings.
  - Wondering if a separate data file that contains the tasters would be useful? Rather than only pulling the users from the submitions?
- Maybe have tasters enter their email.
  - Or at least some unique key that we could always use to identify a given taster. Email should be unique and consistent between tastings.
- Should the 'derived' output files be put into a different sub folder?
  - Like separate folders for like input (wines.csv, submitions (probably)). Then the files that are created from the analysis go in a separate directory?
- Want a way to produce something that tasters can 'take home' with the results.
  - Maybe something they could screen shot? or an image itself?
  - Could have a summary of all wines? and then each tasters page could be saved as an image? Maybe each page just has an export button? Doesn't need to be live. I think it is better to think of it as an image (meaning it doesn't have live links, etc.). That isn't the point. It is just to have a way to quickly save the rankings, or if their personality is funny, they can save it for a memory.
  - some 'tasting' cards?
    - for the 'card' for a specific taster, could have smoe fun different 'style' options.
      - Would use them at different events (so in code, need a way to have that selected somehow [maybe host setting]).
      - But could have like baseball card, or pokemon card 'look'. Could be fun ideas. Then just like some normal 'good looking' one. etc.
- Update the page style and look. Make a bit more fun.
- Add in more profile pictures for specific people.
  - This is also tied into having 'users' tracked somewhere other than just in a single events submissions file.
  - So, I wonder for the users/tasters, how we want to track that. Because for me (a single host), I would be fine tracking all users ever in a single file. (meaning it is outside of a single event).
    - But maybe it still needs to be encapsulated somehow?
    - Like so I could have test users and data (the dev_sandbox).
- Add in a hook to have an AI agent read tasters comments/reviews and provide a short funny paragraph review of their review.
  - Need to make sure this doesn't always run (because I imagine it will cost tokens). So, might be disabled by default and the host can select if we want that analysis to run. Some way of protecting that. And wouldn't want/need to re-run that for previous events necessarily.
- Thinking, that the tasting event data shouldn't actually live alongside the code. Like, the real tasting data from different events. So, should figure out how that would be organized.
- Update to `uv`
- Maybe re-consider the `value` score that is on the wine rating summary table.
  - I wonder if there is a better way to calculate that metric. Because it basically always leans towards the cheaper wine (which, maybe that is always the case). But idk, something to look at. And how to compare to other 'value' numbers from other wines.
- Maybe a side-panel on the web pages for easier navigation?
  - Like for the different wines, people, etc. I'm thinking semi-like the mkdocs kind of style or something.
- Add a 'joke' ad banner to the bottom of the page.
  - Like 'sponsored by scenic side of sav' or something would be funny.
- Could make non-alcoholic a distinction somehow. For now, I'll just put in 0.0 for the alc %. Can figure that out later if want them distinct.
- Eventually, when tracking peoples tastes over longer periods of time, that will open the door to more stats related to that.
  - Can include more stupid but funny ones such as 'on fridays taster X perfers Y grape'. But to do that, I'll need a record of the date of the tastings.

## Event selection

Resolved. The shared event configuration chooses `--event` first, then
`WINE_TASTING_EVENT`, then `test3`. The app and analysis use that selection.
The developer reset utility intentionally targets `dev_sandbox`.
