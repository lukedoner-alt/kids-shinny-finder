# Kids' Shinny Finder

A one-page app that lists kids' shinny times at City of Toronto outdoor rinks within about 7 km of Park Lawn & The Queensway. You can filter by age, distance, shinny type and day.

Live at https://tdothockey.github.io/kids-shinny-finder/

## Files

- `index.html`: the page (layout, styles and filtering logic)
- `favicon.svg`: the tab icon (hockey stick and puck)
- `data.json`: rink list and session schedule from City of Toronto Open Data (drop-in programs feed)
  - `updated`: date the times were pulled
  - `through`: last date the City has published times for
  - `rinks`: id, name, address, lat/long, optional note
  - `s`: sessions as `[rinkId, category, minAge, maxAge, daysOfWeek, start, end, from, to, holidayFlag]`

## Run it locally

The page loads `data.json` with `fetch`, so opening `index.html` by double-clicking won't work. Serve the folder instead:

```
python -m http.server 8000
```

Then open http://localhost:8000.

## Updating the schedule

This happens on its own. The **Update rink times** GitHub Action (`.github/workflows/update-data.yml`) runs every day at about 5 am Toronto time. It runs `scripts/update_data.py`, which pulls the City's drop-in feed, rebuilds the sessions in `data.json`, and commits the result. GitHub Pages then republishes the site.

- The rink list (names, addresses, map points, notes) is kept as-is; only times change. To add a rink, add it to `rinks` in `data.json` with its City location ID.
- To run it now: GitHub → Actions → Update rink times → Run workflow. Tick *dry run* to see what would change without committing.
- If the City's feed is down or empty, the run fails, nothing is changed, and GitHub emails you.
