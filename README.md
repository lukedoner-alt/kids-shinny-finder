# Kids' Shinny Finder

A one-page app that lists kids' shinny times at City of Toronto outdoor rinks within about 7 km of Park Lawn & The Queensway. You can filter by age, distance, shinny type and day.

## Files

- `index.html`: the page (layout, styles and filtering logic)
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

Replace `data.json` with fresh data, then commit and push:

```
git add data.json
git commit -m "Refresh schedule"
git push
```
