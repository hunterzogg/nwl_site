# NWL site — brief for Claude

Website for the National Wayzata League (13-season fantasy football league, ESPN league 39276).
Live at https://nwl-site.vercel.app (all features) and https://hunterzogg.github.io/nwl_site/ (static only).
Vanilla HTML/CSS/JS with no build step, data in `data/*.json`, a small Vercel backend in `api/` + `server_lib/`
(Postgres) for Pick'em and ZogGPT.

Hunter works on this from the Claude desktop app **and** the Claude phone app (cloud sessions). Every step below works
from either; don't propose steps that need files only on the Mac.

## Rules
- **The repo is public.** Never commit or print credentials (ESPN cookies, `POSTGRES_URL`, passcodes). Scripts run by
  the workflows commit their stdout to `ops_output/`.
- **Changes go through a PR.** Branch, commit, open a PR, share the Vercel preview link. When Hunter says "Approve",
  squash-merge it yourself once it's mergeable and the Vercel check passed. Never push straight to `main`.
- **Editorial content needs his sign-off.** Power rankings, commentary and Fun Facts stay `published: false` until he
  approves them; Pick'em grades and props are shown to him before the PR is approved. The merge is the sign-off.
- **Never type the Pick'em `ADMIN_PASSCODE`.** For admin-page work, Hunter logs in himself first.
- Every number and "first/most ever" claim comes from the data in `data/`, never from memory. Check the repo
  (`data/`, `scripts/`, workflows) before saying something isn't available.
- Managers are referred to as he/him (the league's stated preference).
- Token efficiency matters: build more, explain less, ask only when genuinely blocked.

## How an update reaches the site
1. ESPN data refreshes on its own (`.github/workflows/weekly-espn-update.yml`): matchups, standings, rosters,
   `player_weeks.json`, `best_ball.json`, and unpublished power-rankings/commentary stubs.
2. Editorial work goes in a PR, Pick'em changes as files in `data/season_2026/`: `pickem_grades.json`,
   `pickem_props_pending.json`, `pickem_updates.json`. Current questions and picks: `pickem_snapshot.json`.
3. When the PR merges, `pickem-ops.yml` runs grade → update → seed → publish for whichever of those files changed.
4. For anything that needs the secrets (a fresh ESPN pull, an ad-hoc DB query, a script), run a workflow:
   Weekly ESPN Update, Pick'em Ops, or Run Script (output lands in `ops_output/`).

The weekly routine (commentary, Fun Facts, power rankings, Pick'em grading and props) is the
`weekly-espn-update` skill in `.claude/skills/`. Follow it for any weekly update.

## Where to look
- `HANDOFF.md`: current state, how updates work, design system, known issues, the latest design decisions.
- `docs/pages.md`: notes for each page (read the page's section before editing it).
- `docs/features-2026.md`: how the 2026 features work (trade tools, draft grades, playoff race, schedule swap...).
- `REVIEW_LOG.md`: data decisions by round. `docs/history.md`: superseded notes.
- Commentary renderer: `pages/season-2026.html` (`## ` subheads only; tables need `<br>` line breaks for mobile, lines
  under ~27 chars, check at 430px).
- Changing `assets/css/style.css` or `assets/js/shared.js` means bumping its `?v=N` in every page that loads it.

## Local preview (desktop)
`python3 -m http.server 8791` from the repo root (or the `nwl-site` entry in `.claude/launch.json`). Pick'em and ZogGPT
need the Vercel preview instead.
