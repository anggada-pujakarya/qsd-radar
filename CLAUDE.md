# QSD Radar: rules for anyone (or any AI) changing this repo

- **Purpose.** News radar and sentiment monitor for Snapdragon, Qualcomm and Dragonwing, in Indonesia and globally.
  Admins use the app, client executives the website. Credit: PUJAKARYA.
- **How it fits.** `crawler/` (Python, GitHub Actions, about every 3 hours) → `backend/Code.gs` (Apps Script, owns the private
  Sheet and Drive folder) → `portal/` (GitHub Pages) and `app/` (Kotlin, Compose).
- **This repo is public.** Never commit news data, passcodes, keys, e-mail addresses, Sheet or folder IDs. Action logs are
  public: print source names and counts only. No artifacts or caches with data.
- **$0 to run.** No service that needs a card. Everything must work without Gemini.
- **Numbers come from code, never from AI.** Missing is a dash, never zero. Share of voice is always labelled an estimate.
  An admin's sentiment correction always wins.
- **Indonesia (`id`) and Global (`global`, all others)** have their own sentiment, stories and bulletin. Never mix them.
- **Asia Watch** (`asia`) and newsrooms (`pr`) never count in either.
- **Sources.** No scraping of Instagram, TikTok, X or marketplaces. Never store names of private people.
- **Languages.** English first, then Indonesian and Simplified Chinese: `t(en, id, zh)` in the portal, `tr(en, id, zh)`
  in the app. Every text needs all three. Titles In Title Case. Times are WIB.
- **Look.** Snapdragon `#E71324`, Qualcomm `#3253DC`, Dragonwing `#31017D` on cool white. Logos are flat white on brand colors
  and brand-colored on white. Never write "Qualcomm Snapdragon".
- **Screens.** Check phone, unfolded Galaxy Z Fold8 and desktop. The app never locks orientation or restarts on folding.

## Check before pushing

```
pip install -r crawler/requirements.txt
python -m unittest discover -s crawler/tests -t .
node backend/test/engine.test.js
./gradlew assembleRelease
```

Try it all without Google: `python -m crawler.main --local out`, then `node backend/test/dev-server.js --crawl out`.

## Releasing

- **Engine:** raise `ENGINE_VERSION`, paste `Code.gs`, then Deploy → Manage deployments → Edit → New version. A new
  deployment disconnects everyone.
- **App:** run *Release APK* with a higher version. `1.2.3` is code `10203` in both `release.yml` and `Updater.kt`.
- **Website:** publishes itself on `main`. The crawler uses `main` at its next run.

## Never change

- The package `net.pujakarya.qsdradar`, `signing/release.jks.enc` and its passphrase: updates would stop installing.
- Tab names and column headers in the Sheet, section keys, and existing JSON fields: only add.
- Script properties `SALT` and `SECRET`: every passcode and sign-in would stop working.
