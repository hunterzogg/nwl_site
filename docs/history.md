# NWL Site — superseded notes

Kept for context only; HANDOFF.md and CLAUDE.md describe how things work now.

## Original project overview (before Dec 2026)

Static website for the National Wayzata League (NWL), a 13-season dynasty-style fantasy football league. Built with vanilla HTML/CSS/JS. All data is stored as JSON files loaded via `fetch()` — requires a local server or real hosting to run (double-clicking HTML files won't work due to browser `file://` security restrictions).

**Live in two places, both auto-deployed from the same `main` branch:**
- **https://hunterzogg.github.io/nwl_site/** (GitHub Pages, static only). Public repo - GitHub
  Pages' free tier requires it; there's no true "private but shared" middle ground without
  paying for GitHub Pro.
- **https://nwl-site.vercel.app** (Vercel — added this session so the Pick'em feature has
  somewhere to run its `/api/*` serverless functions + Postgres database, which GitHub Pages
  can't do). All the static pages work identically on both; **Pick'em only works on the Vercel
  URL**. Neither host has been retired — both stay in sync automatically on every push.

**Project lives at `~/Sites/nwl_site`** (moved out of Downloads - see REVIEW_LOG Round 15; later
relocated from `~/nwl_site` into `~/Sites/` - macOS's conventional per-user local web root) and is
a real git repo now (see REVIEW_LOG Round 16 for the full hosting setup). To publish a change:
```
cd ~/Sites/nwl_site
git add -A
git commit -m "describe the change"
git push
# Both GitHub Pages and Vercel rebuild automatically, usually live within a minute
```
`scripts/espn_credentials.json` is gitignored - never gets committed or pushed, stays local only.
`.env.local` (pulled via `vercel env pull`, holds `POSTGRES_URL`/`SESSION_SECRET`/etc.) is also
gitignored and stays local only - needed for any one-off script that talks to the database
directly (e.g. `scripts/seed_managers.js`, or an ad-hoc `node -e "..."` query).

**To run locally (for testing before you push):**
```
cd ~/Sites/nwl_site
python3 -m http.server 8000
# then open http://localhost:8000
```

---

## Mid-Session Changes — all verified complete

All items below were re-verified in a live browser (not just read) as of the latest session:

1. **Transactions summary tab** — `renderSummary()` uses `league_season_tx.json` and `manager_season_tx.json`. **Status: verified working, no console errors.**
2. **Managers page** — built (`pages/managers.html`). **Status: complete.** See NOT YET BUILT above for the manual profile-data step still needed.
3. **Rankings manager + season filter** — **Status: verified working.**
4. **Draft strategy year filter** — **Status: verified working, defaults to most recent season.**
5. **Hall of Fame rename** — **Status: complete.** (Note: a stale homepage link to the old `pages/lookup.html` filename was found and fixed in this pass — it 404'd.)

Phase 1 (historical archive) is now feature-complete. Remaining open items are the manual
manager-profile data entry (above) and Phase 2 (live 2026 season data, below).

---

## Old resume instructions (before CLAUDE.md)

The project is no longer a zip handoff - it's a live git repo at `~/Sites/nwl_site`
(github.com/hunterzogg/nwl_site), deployed to **both** https://hunterzogg.github.io/nwl_site/
(static pages) and https://nwl-site.vercel.app (adds Pick'em's `/api/*` + Postgres). To pick up
where things left off, tell Claude:

> "We're continuing the NWL fantasy football website project at ~/Sites/nwl_site. Read HANDOFF.md and REVIEW_LOG.md there for full context. Phase 1 (historical archive), Phase 2 (2026 season hub), and Pick'em (draft-night props, self-service accounts) are built and live on Vercel - what's left is [e.g. grading the draft-night questions, entering season-long/weekly props, or whatever else you want done next]."

Key context to re-establish:
- Stack: vanilla HTML/CSS/JS static site, no build tools, **plus** a thin Vercel serverless
  backend (`/api/*.js`, no framework) and Postgres for Pick'em only - everything else is still
  pure static/no-backend.
- Publishing: `git add -A && git commit -m "..." && git push` from `~/Sites/nwl_site` - both
  GitHub Pages and Vercel rebuild automatically within about a minute. There is no more
  zip-file workflow.
- Editing live Pick'em content (questions, grading, manager password resets) happens through
  `pickem-admin.html` on the **Vercel** URL, gated by `ADMIN_PASSCODE` - Claude cannot type that
  passcode in on Hunter's behalf (a hard rule, not a technical limitation), so any live
  admin-page work needs Hunter to log in himself first, then Claude can drive the rest of the
  page via the browser tools.
- Data source for anything not yet extracted: `NWL_Master.xlsx` at
  `~/Documents/Fantasy Football/NWL/NWL_Master.xlsx` (re-upload/re-point to it if a fresh session
  needs to pull something new from the spreadsheet)
- `scripts/espn_credentials.json` is gitignored and holds Hunter's personal ESPN login session -
  never read its contents into a place that could get echoed into a commit, a memory file, or
  anywhere persisted; never overwrite it during testing (learned that one the hard way this
  session - see REVIEW_LOG Round 11)
- All changes go through Hunter's review before being pushed
- Token efficiency is a priority — build more, explain less, ask only when genuinely blocked
- REVIEW_LOG.md tracks all data decisions and known issues, chronologically by round

---

## Running the weekly editorial work without a laptop (added Nov 24, 2026)

Two gaps kept the weekly update tied to the desktop: player-level ESPN extras for commentary, and Pick'em database
work. Both now run in GitHub Actions, which already hold the secrets.

- **ESPN extras:** `weekly-espn-update.yml` now also runs `scripts/compute_best_ball.py --json
  data/season_2026/best_ball.json` (best-ball standings, per-week flips, zero/negative starters, started-HC wins,
  mid-game injuries). `data/player_weeks.json` already carries every player's weekly points and starter/bench slot.
  A session with no ESPN access reads both from the repo. The step is `continue-on-error`.
- **Pick'em:** `.github/workflows/pickem-ops.yml` + `scripts/pickem_ops.js`. Needs one new repo secret,
  `POSTGRES_URL` (same value as in `.env.local`). `snapshot` runs Tuesdays and by hand (read-only, writes
  `data/season_2026/pickem_snapshot.json`; individual picks only for locked questions, since the repo is public).
  `grade`, `seed` and `publish` run only when someone presses "Run workflow": `grade` applies
  `data/season_2026/pickem_grades.json`, `seed` inserts `pickem_props_pending.json` as unpublished, `publish` takes a
  week number. Sign-off still comes first: the draft file is committed and shown, and the run is the approval.
- Both workflows share a `nwl-data` concurrency group so they never push at the same time. A workflow only shows up
  under the Actions tab's "Run workflow" button once it is on the default branch.
- Still manual: the ADMIN_PASSCODE (never typed by Claude), and refreshing ESPN cookies when they expire.

(Superseded Dec 11, 2026: a merged PR now starts grade/seed/publish by itself. See HANDOFF.md, "How updates work".)
