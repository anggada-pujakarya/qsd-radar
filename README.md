# QSD Radar

News radar and sentiment monitor for **Snapdragon**, **Qualcomm** and **Dragonwing**, in Indonesia and around the world.
Executives read it on a website with a personal passcode. Admins use an Android app. It costs $0 to run.

## How it works

```
GitHub Actions            Your Google account                 People
crawler, every 3 hours →  private Sheet + Drive folder    →   website (GitHub Pages), passcode per person
                          run by the engine (Code.gs)     →   Android app, admins only
```

- **Crawler** (`crawler/`): reads Google News in its Indonesian, global and four Asian editions, more than 130 direct feeds from
  technology, business and trade media and company newsrooms, YouTube channels, Hacker News, Qualcomm's own pages and Indonesia's
  public certificate register. It filters out other meanings of "Snapdragon", judges sentiment, counts share of voice, and writes
  the bulletins, alerts and the weekly PDF.
- **Indonesia and Global** (every other country) are always kept apart: each has its own mentions, sentiment, share of voice, stories and weekly
  bulletin. A story belongs to Indonesia when the medium is Indonesian or the headline is written in Indonesian. The website, the app
  and the PDF open with Indonesia; one tap shows Global, or both side by side.
- **Asia Watch**: stories found only in media from China, Taiwan, Hong Kong, Malaysia, Vietnam or India. They are shown apart and
  never change the figures of either.
- **Engine** (`backend/Code.gs`): lives in your Sheet. It keeps the data private and decides who may see what.
- **Website** (`portal/`) and **Android app** (`app/`): show only what a passcode allows.

This repository is public so that GitHub Actions minutes are free. It holds only code. The news, passcodes and reports stay in
your Google account.

## Set up

You need the QSD Radar Google Sheet and this repository. About 20 minutes.

### 1. Engine

1. Open the Sheet, then **Extensions → Apps Script**. Delete what is there and paste all of [`backend/Code.gs`](backend/Code.gs). Save.
2. Choose the function `setUp` and press **Run**. Allow access when Google asks. Because it is your own script, Google shows
   "Google hasn't verified this app": choose **Advanced → Go to (unsafe)**.
3. Go back to the Sheet: a window shows your **admin passcode** and the **crawler key**. (No window? They are in the *Execution log*
   in Apps Script.) Save the passcode in a password manager, it is shown only once. Reload the Sheet to get the menu **QSD Radar**,
   where *Show Crawler Key* shows the key again and *New Admin Code* makes a new passcode.
4. In Apps Script: **Deploy → New deployment → Web app**. Execute as **Me**, access **Anyone**. Deploy and copy the address
   that ends in `/exec`. "Anyone" only means that the page can be reached: without a passcode it gives nothing.

### 2. Repository

In **Settings → Secrets and variables → Actions**:

| Kind | Name | Value |
|---|---|---|
| Variable | `ENGINE_URL` | The address ending in `/exec` |
| Secret | `CRAWLER_KEY` | The crawler key from step 1 |
| Secret | `SIGNING_PASSPHRASE` | 20 or more random characters. Keep it safe: without it the app can never be updated |
| Secret, optional | `GEMINI_API_KEY` | A free key from Google AI Studio, for AI summaries and translations |

Then **Settings → Pages → Source: GitHub Actions**.

### 3. First run

1. **Actions → Crawl → Run workflow**, with `30` as the number of past days. It takes about 12 minutes.
2. **Actions → Website → Run workflow**. The address appears when it is done. Put it in the Sheet, tab **Control**, `PORTAL_URL`.
3. **Actions → Release APK → Run workflow**, version `1.0.0`. Download the APK from **Releases** on the phone, allow the install
   and sign in with the admin passcode.

## Every day

- **Give someone access:** Android app → Access → New Access. Or the Sheet menu **QSD Radar → Create Access Code**.
- **Correct a sentiment:** Android app → News → Correct. Or the column *Your Correction* in the News tab. Your answer always wins.
- **Add or check facts:** edit the tabs Events, Upcoming Tech, Milestones, Devices, Online Partners, Offline Stores, Official
  Channels, Partners And Sponsors and Social Log. Set *Status* to `Verified` once you have checked a row. The site follows within
  five minutes.
- **Switch a source off:** write `No` in the column *Active* of the Sources tab. **Actions → Source test** shows which ones answer.
- **Add a source:** test its address in **Actions → Source test** first. Then add a row to the Sources tab: *Type* `Feed`, a *Region*,
  *Use* `News`, `Trade` or `Newsroom` (a company's own press releases, shown but left out of the sentiment), the *Address*, *Active* `Yes`.

## Keep it running, or stop it

- It runs by itself. GitHub switches off schedules in public repositories after 60 days without a commit, so the Crawl workflow
  makes one empty commit when the last one is 45 days old.
- **Pause:** Android app → Control → Crawler, or the Sheet menu **QSD Radar → Stop Crawler**. The site keeps the last data.
- **Stop completely:** GitHub → **Actions → Crawl → ⋯ → Disable workflow**.

## Good to know

- **Share of voice is an estimate** from news headlines. It is not market share. Qualcomm's own figure starts on the first day of
  the radar and is complete after a week.
- **Instagram, TikTok, X and marketplaces** do not allow free automatic reading. Log important posts by hand.
- **Gemini's free tier** may use what it receives to improve Google's products. Only public headlines are sent, never names or passcodes.
- **Translations** are shown only when their numbers, brands and model names match the original (`crawler/translate.py`). A headline still waiting, or refused by the checks, keeps its own language and gets a link to a translator.

## Development

```bash
pip install -r crawler/requirements.txt
python -m unittest discover -s crawler/tests -t .   # crawler rules
node backend/test/engine.test.js                    # engine, on fake Google services
python -m crawler.main --local out --backfill 7     # a real crawl into a folder
node backend/test/dev-server.js --crawl out         # engine and website on localhost, prints a passcode
./gradlew assembleRelease                           # Android app
```

After a change to `Code.gs`: paste it again, then **Deploy → Manage deployments → Edit → New version**. A *new deployment* changes
the address and disconnects everyone.

Snapdragon and Qualcomm Dragonwing are products of Qualcomm Technologies, Inc. and/or its subsidiaries. Snapdragon, Qualcomm and
Dragonwing are trademarks or registered trademarks of Qualcomm Incorporated. Independent monitoring tool by PUJAKARYA. The font
Plus Jakarta Sans is used under the SIL Open Font License (`portal/fonts/OFL.txt`).
