# Hosting the game on Vercel (and collecting playtest data)

The game is static files plus two tiny server functions (`api/submit.js`, `api/delete.js`). Vercel builds it with
`python3 web/build.py` (see `vercel.json`). Pyodide loads from its CDN, so hosting is free.

## One-time setup (about 10 minutes, needs your own logins)

1. **Create a Vercel account** at vercel.com with "Continue with GitHub".
2. **Import the repo:** *Add New... > Project > Import* `Edtwo/learned-behavior`.
   - Leave the settings as they are; `vercel.json` sets the build.
   - Click **Deploy**.
3. **Pick the branch to publish.** Vercel publishes `main`, but the web game lives on `web-engine` until it's merged.
   - Either merge `web-engine` into `main` first,
   - or go to *Project > Settings > Git > Production Branch* and set it to `web-engine`, then redeploy.
4. **Add the free database for playtest data:** *Project > Storage > Create Database > Upstash for Redis* (free plan) > connect it to this project.
   - This adds the `KV_REST_API_URL` and `KV_REST_API_TOKEN` environment variables automatically.
   - **Redeploy** afterwards (*Deployments > ... > Redeploy*), so the functions see them.
5. **Test it yourself:**
   1. Open your `https://<name>.vercel.app` link.
   2. Tap BEGIN, then **Join the experiment**, play one run, and answer the survey.
   3. Back on the title screen it should say **RUNS SENT: 1**.
   4. In *Storage > your database > Data Browser* you should see the keys `pt:players` and `pt:<code>`.

## How playtest mode behaves

- **When it's on:** automatically on the hosted site, and off on `localhost` (add `?playtest=1` there to test it).
- **What players see:** a short opt-in screen. "Just play" records nothing.
- **What gets sent:** if they join, each finished run is sent anonymously when its survey is answered or skipped. Unsent runs are retried on their next visit.
- **Deleting:** "Delete my data" on the title screen removes their runs from the device and from the database.
- **Never collected:** names, emails or free text. Each player only has a random 12-character code.

## Getting the data for CP6

1. In Vercel: *Storage > your database > `.env.local` tab*, and copy `KV_REST_API_URL` and `KV_REST_API_TOKEN`. **These are secrets: never commit them** (`.env*` is in `.gitignore`).
2. Set them in your shell.
   - Mac / Linux:
     ```bash
     export KV_REST_API_URL="..." KV_REST_API_TOKEN="..."
     ```
   - Windows PowerShell:
     ```powershell
     $env:KV_REST_API_URL="..."; $env:KV_REST_API_TOKEN="..."
     ```
3. Download and check everything, then analyze:
   ```bash
   python -m analysis.fetch_playtests
   ```
   ```bash
   python -m analysis.cp6_report
   ```
   - `fetch_playtests` saves raw downloads in `data/inbox/` and stores only runs that pass `analysis/schema.py` in `data/human/`. Both folders are kept out of git.
   - `cp6_report` writes `reports/cp6/SUMMARY.md`, the plots and `report.json`.

## Testing locally (no Vercel needed)

```bash
python web/build.py
```
```bash
python web/dev_server.py 8001
```

Open `http://localhost:8001/?playtest=1`. The dev server imitates `/api/submit` and `/api/delete` with the real Python validator and saves to `data/synthetic/dev_submissions/` (test data, never `data/human/`). Autoplay check: `?playtest=1&autoplay=1&runs=2`.

## If something goes wrong

- **The build fails with "python3: command not found":** Vercel's build image normally has Python 3. If not, run `python web/build.py` locally, commit `web/dist/` (remove it from `.gitignore`), and set the build command to `echo prebuilt`.
- **"RUNS SENT" stays at 0 on the hosted site:** the database isn't connected, or you didn't redeploy after connecting it. *Deployments > Functions > `api/submit`* shows the error.
- **Free-tier limits** (Upstash: about 256 MB and 500,000 commands a month) are far more than a class of playtesters needs. Each run is about 20-100 KB.
