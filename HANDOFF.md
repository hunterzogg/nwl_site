# NWL Site — Handoff Document

Read `CLAUDE.md` first (the short version). This file is the current state; the long per-page and per-feature notes
moved to `docs/` in Dec 2026 (see "Where the rest is documented").

## Project Overview

Website for the National Wayzata League (NWL), a 13-season dynasty-style fantasy football league (league 39276 on
ESPN). Vanilla HTML/CSS/JS, no build step; every page loads JSON from `data/` with `fetch()`, so open it through a
server (`python3 -m http.server 8000`), not by double-clicking. A thin Vercel backend (`api/*.js`, Postgres) runs
Pick'em and ZogGPT.

- **Live:** https://nwl-site.vercel.app (everything) and https://hunterzogg.github.io/nwl_site/ (static pages only;
  Pick'em and ZogGPT don't work there). Both deploy from `main` within about a minute.
- **Repo:** github.com/hunterzogg/nwl_site, **public** (GitHub Pages' free tier needs it). Nothing committed may
  contain credentials, and scripts run by the workflows must never print them.
- **On the Mac:** `~/Documents/Sites/nwl_site` (listed in `~/Documents/Sites/README.md` with Hunter's other sites).
- **Secrets** live in GitHub repo secrets (`ESPN_S2`, `ESPN_SWID`, `POSTGRES_URL`) and Vercel env vars. Local
  copies (`scripts/espn_credentials.json`, `.env.local` from `vercel env pull`) are gitignored and optional: nothing
  in the normal weekly flow needs them.

## How updates work (desktop or phone)

Hunter updates the site from the Claude desktop app or the Claude phone app (a cloud session on this repo). Both use
the same path, and none of it needs anything that only lives on the Mac:

1. **Data refresh, automatic.** `weekly-espn-update.yml` pulls ESPN daily at 6am ET and after Thursday, Sunday and
   Monday games, and commits matchups, standings, rosters, trade values, transactions, `player_weeks.json` and
   `best_ball.json`. Power rankings and the commentary stub land with `published: false`.
2. **Editorial work in a PR.** A session branches, drafts commentary, Fun Facts and power rankings (flipping
   `published: true` only on what Hunter approves), and writes Pick'em changes as files:
   `data/season_2026/pickem_grades.json` (grades), `pickem_props_pending.json` (next week's props),
   `pickem_updates.json` (wording fixes to unlocked questions). It reads `pickem_snapshot.json` for current
   questions and picks. The weekly playbook is `.claude/skills/weekly-espn-update/SKILL.md`.
3. **Review on the Vercel preview.** Every PR gets a Vercel preview link; check it on the phone (430px is the mobile
   width to check).
4. **"Approve" → merge.** Claude squash-merges. The merge is the sign-off.
5. **Pick'em runs itself.** `pickem-ops.yml` sees which Pick'em files the merge changed and runs grade → update →
   seed → publish, then refreshes the snapshot. A post-merge seed refuses to add new prompts to a week that is
   already live (an edited prompt would otherwise become a duplicate question); use `pickem_updates.json` for
   wording, or a manual run for a late extra prop.

Manual tools, from the Actions tab (GitHub's phone app works): **Weekly ESPN Update** (fresh pull now), **Pick'em
Ops** (any single command, incl. `reset-password` for a manager), **Run Script** (runs one `scripts/*.py|js` with the
secrets and commits its output to `ops_output/`). A run waits behind any other run in the `nwl-data` group.

Still manual, only Hunter can do it: typing the Pick'em `ADMIN_PASSCODE` (Claude never does), and replacing the ESPN
cookies (`ESPN_S2`, `ESPN_SWID` repo secrets, editable from github.com on a phone) when they expire. Since #34 the pull
falls back to ESPN's public league view when the cookies are rejected.

**Desktop extras:** `python3 -m http.server 8791` (or the `nwl-site` entry in `.claude/launch.json`) for a local
preview. Merging needs GitHub access: cloud sessions have it; on the Mac install the GitHub CLI (`brew install gh`,
`gh auth login`) or merge in the browser.

## Where the rest is documented

| File | What's in it |
|---|---|
| `CLAUDE.md` | The short brief: rules, layout, where to look |
| `.claude/skills/weekly-espn-update/SKILL.md` | The weekly playbook: pull, commentary, Fun Facts, power rankings, Pick'em grading and props |
| `docs/pages.md` | Page-by-page notes: every page's tabs, data and quirks, Pick'em's build and prop batches, the mock draft, `nfl_position_finishes.json` |
| `docs/features-2026.md` | Feature notes for 2026: Phase 2 ESPN pipeline, draft analysis and grading, Trade Calculator/Finder, playoff race, previews, record watch, trade grades, Shotgun Counter, footer timestamp, commentary subpages, schedule swap |
| `docs/history.md` | Superseded notes kept for context (old resume instructions, mid-season checklists) |
| `REVIEW_LOG.md` | Every data decision, chronological by round |

---

## File Structure

```
nwl_site/
├── CLAUDE.md                     # Short brief every Claude session loads first (rules + where things are)
├── HANDOFF.md                    # This file: current state, how updates work, design system, open issues
├── REVIEW_LOG.md                 # Data decisions, chronological by round
├── docs/                         # pages.md, features-2026.md, history.md (split out of HANDOFF.md, Dec 2026)
├── index.html                    # Homepage with scorebug + nav cards + 2026 Season banner
├── index_standalone_preview.html # Self-contained preview (no server needed)
├── .gitignore                    # Keeps scripts/espn_credentials.json out of git history
├── assets/
│   ├── css/style.css             # All global styles + design tokens (incl. --live amber accent)
│   ├── js/shared.js              # Nav renderer, data loader, managerTag(), posTag(), loadDataSafe()
│   ├── js/trade_engine.js        # Trade valuation engine shared by the Trade Calculator and Trade Finder (evaluateTrade, lineup, settle, ...)
│   ├── js/nwl_sim.js             # Playoff simulator (2026 Hub Playoff Race tab)
│   ├── js/nwl_records.js         # Record watch + This week in NWL history (homepage, Hub)
│   ├── img/nwl_logo.png          # Shield logo, background-removed PNG (see img/nwl_logo_source.jpeg)
│   ├── img/nwl_logo_source.jpeg  # Original flat (white-bg) logo Hunter supplied - reprocess from this if the logo changes
│   └── img/managers/             # Drop {name-lowercase}.jpg here for manager photos (empty)
├── data/
│   ├── managers.json             # 13 managers with colorblind-safe hex colors
│   ├── manager_profiles.json     # 13 rows: favorite_nfl_team (empty) + team_names (filled in)
│   ├── weekly_scores.json        # 2,570 rows: season/week/manager/score/game_type
│   ├── matchup_results.json      # 1,273 rows: winner/loser/scores per matchup - rebuilt from ESPN's real schedules with exact decimal scores (see "Matchup history rebuilt from ESPN")
│   ├── draft_picks.json          # 2,526 rows: every pick since 2013
│   ├── draft_slots.json          # 154 rows: draft slot + finish + PPG per manager-season
│   ├── transactions_with_dates.json  # 1,857 rows: all transactions; 2023-2025 100% exact-dated
│   ├── trades.json               # completed trades 2022-2025 + 2026 (auto from ESPN) with position prefixes
│   ├── league_season_tx.json     # 13 rows: total league transactions per season (authoritative)
│   ├── manager_season_tx.json    # 154 rows: per-manager transaction counts per season
│   ├── team_seasons_regular.json # 154 rows: manager-season PPG/finish/opp_ppg (regular season)
│   ├── team_seasons_playoff.json # 154 rows: manager-season PPG/finish (playoffs)
│   ├── scoring_era_notes.json    # 13 rows: scoring rule changes by season
│   ├── scorigami_combos.json     # 1,087 rows: every unique score combo with count + most recent
│   ├── draft_grades.json         # 2,184 rows: QB/RB/WR/TE picks graded vs half-PPR finish rank
│   ├── nfl_position_finishes.json # 4,918 rows: real-NFL QB/RB/WR/TE half-PPR season finishes 2013-2025 (fantasydata.com), incl. PosRank (e.g. "QB1") - see below
│   └── season_2026/              # NOT shipped - generated by scripts/fetch_espn_week.py once run
│       └── trade_values.json     # Rosters, free agents, ESPN ROS projections + six redraft market sources, from scripts/build_trade_values.py - powers the Trade Calculator
├── scripts/
│   ├── fetch_espn_week.py           # Pulls ESPN data into data/season_2026/*.json - see its docstring
│   ├── build_trade_values.py        # Builds trade_values.json (rosters, free agents, market values) for the Trade Calculator - see its docstring
│   ├── espn_credentials.example.json # Template - copy to espn_credentials.json (gitignored)
│   ├── espn_team_map.json           # ESPN team ID -> manager name (already filled in for league 39276)
│   ├── build_draft_grades.py        # Builds data/draft_grades.json from nflverse half-PPR stats - see its docstring
│   └── .cache/                      # Downloaded nflverse CSVs, gitignored - re-run build_draft_grades.py to refresh
└── pages/
    ├── hall-of-fame.html         # League Records / Head-to-Head / Seasons tabs
    ├── managers.html             # One card per manager: career stats, top picks, moves
    ├── scorigami.html            # Visual grid (winning × losing score), zoom in/out
    ├── rankings.html             # Per-team-season rankings (regular + playoffs)
    ├── draft.html                # Draft board / Round 1-3 Strategy / Slot Analysis / Draft Grades
    ├── transactions.html         # Transaction Log / Trade Database / Summary tabs
    ├── season-2026.html          # Current-season hub - Matchups / Standings / Power Rankings / Commentary
    ├── draft-analysis.html       # 2026 real-draft analysis - Grades / Contender Profile / Superlatives / Reaches & Steals / Upside Ranking tabs
    ├── trade-tools.html          # Trade Calculator (rebuilt Oct 2026) - see docs/features-2026.md
    ├── awards.html               # Year-end awards per season (League History)
    ├── trade-finder.html         # Trade Finder (rebuilt Oct 2026 on the calculator's engine) - see docs/features-2026.md
    └── mock-draft.html           # 15-round mock draft vs 11 CPU managers - archived from nav (real draft is over), still works if visited directly - own detailed handoff in docs/pages.md
```

---

---

## Design System

**Dark mode palette:**
- Background: `#0B0F17` (near-black navy)
- Surface: `#121826` / raised: `#182236`
- Border: `#232E45`
- League blue: `#1E3FCB` / bright: `#3D5FE0`
- League red: `#C8102E`
- Text: `#F4F6F9` / muted: `#7C8798`

**Typography:** Oswald (display/headers), Inter (body), IBM Plex Mono (numbers/scores) — all from Google Fonts.

**Position color coding** (via `posTag()` in shared.js):
- QB: `#E0524A` (red), RB: `#4FA876` (green), WR: `#4F86D6` (blue)
- TE: `#D9B23C` (yellow), D/ST: `#A9784F` (brown), K: `#4FC3D9` (teal), HC: `#7C8798` (gray)

**Manager colors** (13 distinct, colorblind-safe, evenly spaced hue + alternating lightness):
Ainsworth `#D65151`, Conlin `#C37222`, Glaser `#D6D651`, Goetz `#72C322`, Hagan `#51D651`,
Larson `#22C372`, Muenchow `#51D6D6`, Palaia `#2272C3`, Pfaffinger `#5151D6`,
Prodahl `#9B4FE8`, Stover `#D651D6`, Stowe `#9A9A9A` (gray — former manager), Zogg `#C32272`

**Site-wide redesign (Oct 2026), all pages on the new look (`style.css?v=13`, `shared.js?v=19`).**
- **Header/nav** (`renderNav()` in shared.js, "Top nav" block in style.css): slim sticky header with a blurred
  background and a blue→red bottom rule; brand = crest + "NWL / National Wayzata League". Desktop: no Home link (the crest/wordmark goes home),
  amber In Season pills (active = filled amber), and a **League History dropdown** (each page has a one-line
  `desc` in `NWL_PAGES`; the button shows "History · <current page>"). Under 900px: hamburger → full-screen
  grouped menu. Gotcha: `backdrop-filter` makes the header the containing block for `position: fixed`
  children, so `.topnav.nav-open` turns the blur off, or the drawer renders clipped behind the page.
- **Shared components** now live only in style.css (the per-page copies were deleted): `.tab-row`/`.tab-btn`
  (segmented control; add `.live` to the row for the amber in-season active state), `.panel`, `.controls-row`,
  `.methodology`, table header styling, `.hx-hero.live` (amber hero) and `.hx-hero.compact` (short header
  for 2026 Hub and Pick'em, kept short per the earlier "too much space" feedback).
- **Per page:** every page now opens with an `hx-hero` (history pages have stat tiles computed from data they
  already load: Draft picks/best drafter, Transactions totals/biggest FAAB, Scorigami counts, Managers
  leaders). Managers cards got a manager-colored band, titles/record/PPG on the closed card, and an expanded
  card spans the full grid with its sections in columns. The homepage is a split hero (pitch + crest), stat
  tiles, a live 2026 card (week, leader, power #1 from the season_2026 files) and archive cards with a stat each.
- **2026 Hub tab content:** matchup cards (manager-colored sides, big scores, a points-share bar that uses
  projections before kickoff and real points after, line/O-U pills), standings as one card per division
  (record, PF bar, streak pill), power-ranking cards (big rank, manager stripe, movement pill, stat tiles),
  commentary (Week N recap eyebrow, readable width) and Fun Facts (tone-colored accent stripe, big numbers).
- **Pick'em tabs:** question cards with a number badge and status pill (Open · locks…, Locked, ✓ Correct /
  ✗ Missed for the logged-in manager), answer tiles (graded right/wrong overrides the amber selected style),
  a sticky Submit bar with a progress bar, and a leaderboard podium + bar rows with competition ranking
  (ties share a rank). Note `/api/leaderboard` returns point SUMs as strings, so convert with `Number()`.
- Not restyled: `mock-draft.html` (archived, its own design) and `pickem-admin.html` (hidden admin page).

**History UI kit (Oct 2026 redesign, `style.css?v=10`).** The League History pages are moving from plain
record tables to a shared set of `hx-` components at the end of `style.css`: `hx-hero` (gradient header +
`hx-stats` stat tiles), `hx-tabs` (segmented tab bar, toggle with `aria-selected` + the `hidden` attribute),
`hx-card` / `hx-record` (record card: big #1 value, holder in manager color via `--accent`, `hx-mini` top-5
list), `hx-bar-row` (ranked rows with a proportional bar), `hx-podium` (top 3; compact rows under 560px),
`hx-chips` (scrollable year picker), `hx-seg` (sort toggle), `hx-pill` (up/down/gold), `hx-select`, `hx-toolbar`.
A global `[hidden]{display:none!important}` lives there too. Done so far: **Hall of Fame** (records as top-5
cards, champions timeline, rivalry-style Head-to-Head with win-share bar and recent form, Seasons with year
chips, champion card, score heatmap and division standing cards; "Lowest score" is now regular season only,
since late playoff/consolation weeks have unset lineups, 2.2/2.4 pts) and **Team Rankings** (podium + bar rows,
25 at a time, factor bar chart in "How seasons are compared"). All history pages now use it (see the site-wide redesign note above).

**Responsive tables** (`.table-wide` / `.table-cards` in style.css): any table with too many columns to fit a phone screen renders twice — once as the normal `<table>` wrapped in `.table-wide`, once as a stack of `.table-card` divs wrapped in `.table-cards` — and a `@media (max-width: 640px)` rule toggles which one is visible, no JS involved. Used on rankings, draft (board/strategy/slots/grades), transactions (log/trades/summary), and season-2026 standings. Deliberately *not* used on genuine data grids like the Hall of Fame weekly-scores matrix, where a card would just restate the same wide row — that one stays an intentionally scrollable table. When adding a new wide table, follow this pattern rather than introducing a new one.

**Cache-busting:** `style.css` is loaded as `style.css?v=8` from every page (currently) — bump this query string (find/replace across all HTML files) any time style.css changes, since GitHub Pages / most browsers cache it aggressively and won't otherwise pick up edits. Same idea applies to `shared.js?v=14` (bumped this session when `shared.js` changed for the nav update below — same browser-caching reason, confirmed via a real repro: after editing `shared.js` without bumping the version, a fresh page load still showed the pre-edit nav until the version query string changed) if that file is ever changed again, and to `pickem.js?v=5` on `pickem.html` specifically. **Caught the gotcha in the wild again this session**: edited `style.css` for the banner-narrowing pass below, verified in-browser, and the padding change silently didn't apply — turned out to be this exact caching issue since `v=7` hadn't been bumped yet. Always bump immediately after any `style.css` edit, before verifying.

**Gemini-proposed "Modern Design System" evaluated, partially adopted (added this session).** Hunter pasted a full redesign spec from Gemini (new color tokens, JetBrains Mono, system-font headers, glassmorphism, pill badges, horizontal-scroll+sticky-column tables) and asked for a review before touching anything. Recap given: it's a generic sports-dashboard template (placeholder team names, no awareness of this site's actual content model), and two of its pieces directly conflict with deliberate, documented choices — the Oswald-driven uppercase/condensed header identity, and the `.table-wide`/`.table-cards` responsive pattern immediately above this note. Per explicit instruction, only the safe/additive pieces were adopted, typography and tables were left untouched:
- **Card hover-lift**: new shared `.hover-lift` utility in `style.css` (`transform: translateY(-2px)` + `border-color`/`background-color` swap to new `--line-strong`/`--surface-raised` tokens on hover), guarded behind `@media (hover: hover)` (no stuck hover state on tap) and `@media (prefers-reduced-motion: reduce)`. Applied to `season-2026.html`'s `.matchup-card`/`.rank-card`/`.fact-card` and (self-contained, not the shared class, since `.mgr-card` already owned its own `transition` and the cascade would've dropped it - see the class-vs-cascade note in that file) `managers.html`'s `.mgr-card` (skipped on `.expanded` cards so the lift doesn't fight the persistent blue "expanded" border). Deliberately **not** applied everywhere - there are a dozen+ one-off card-like components scattered across per-page `<style>` blocks (draft.html, trade-tools.html, etc.); only the two highest-traffic card-grid pages got it, to keep this a "safe pieces" pass rather than a full redesign.
- **Live pulse animation**: `.nav-live-dot` (the small dot next to "2026 Hub" in the nav and every `.season-banner`) now pulses via a `@keyframes live-pulse` box-shadow ring, previously static.
- **Skeleton loading shimmer**: new shared `.skeleton-block`/`.skeleton-line` classes (a `transform`-animated gradient overlay, not a repainted background, to keep it cheap). Applied only to `season-2026.html`'s five data panels (Matchups/Standings/Power/Commentary/Fun Facts) as their literal initial HTML - the async `loadDataSafe()` calls replace it via `innerHTML =` once real data lands, so there's zero layout shift and no JS needed to toggle it. Not applied elsewhere yet (every other page's content is either instant client-side computation or a lower-traffic path).

**Banner narrowed (same session, explicit "takes up too much page space" feedback):** `.season-banner` (used on `season-2026.html`, `pickem.html`, and the homepage callout) padding cut `20px 24px → 12px 20px`, margin-bottom `24px → 18px`, its `<h1>`/`<h2>` given an explicit `1.3rem` size (was inheriting the browser default `~32px` h1 size - the single biggest contributor to the old height), and the label/paragraph tightened to match (`.season-banner-label` `margin-bottom: 4px → 2px`; each page's inline paragraph style shrunk from `0.9rem`/`340px` to `0.82rem`/`~300px`). Net effect: roughly a 35-40% height reduction at desktop width. All three pages' inline paragraph styles had to be hand-edited (not just the shared CSS class) since the font-size/max-width were set inline per page, not in `style.css`.

**Methodology/description boxes: fully collapse by default, no persistent teaser text (rule refined this session).** Every `.methodology`-style explanatory box on the site must wrap its ENTIRE contents — including what used to be an always-visible one- or two-sentence summary — inside a closed-by-default `<details><summary>Show methodology</summary>...</details>`, so nothing but the "Show methodology" toggle itself is visible until a reader clicks it. This refines (and takes precedence over) the earlier "short always-visible summary + `<details>` for the rest" allowance recorded lower in this doc (see "Collapsed-by-default methodology boxes" session entry) — that pattern is no longer the standard for new boxes; match `draft-analysis.html`'s Grades/Media Buzz-tab style (nothing visible but the toggle) instead. Caught and fixed this session on `pages/trade-tools.html`, which had shipped with a visible teaser sentence above its `<details>` per explicit correction.

**Nav groups:** `renderNav()` splits nav links into two labeled groups instead of one flat list — **In Season** (amber: 2026 Hub, Pick'em, Draft Analysis, Trade Tools - defined as `NWL_IN_SEASON_PAGES` in `shared.js`) and **League History** (the 6 archive pages, unchanged `NWL_PAGES`) — with a small uppercase `.nav-group-label` before each cluster so the distinction is explicit, not just implied by a divider. The Feedback nav link (and its Google Form) was removed entirely per explicit request, along with the now-dead `.nav-feedback` CSS rule. "2026 Season" was renamed to **"2026 Hub"** everywhere — nav label, `season-2026.html`'s `<title>` and banner, and the banner text on `index.html`/`pickem.html` — filename (`pages/season-2026.html`) was deliberately left unchanged to avoid breaking existing links/bookmarks. Mock Draft was later dropped from this array entirely (see "Trade Tools" section below) once the real 2026 draft finished; Trade Tools was added in its place as a new in-season tool.

**Logo sizes reduced this session** (per explicit "too big" feedback, reversing some of the earlier session's enlargement): nav logo `88px` (`.brand img`, down from 120px) with `.brand{font-size:1.15rem}` (down from 1.5rem); homepage hero logo `clamp(260px, 42vw, 420px)` (down from `clamp(360px, 58vw, 580px)`).

**Mobile nav collapse (added this session):** `renderNav()` in `shared.js` now wraps the brand + a `.nav-toggle` hamburger button in a `.nav-top-row`, with a click handler toggling a `.nav-open` class on `.topnav` (plus an outside-click listener to auto-close). Under `@media (max-width:640px)` in `style.css`, `.nav-links` is hidden by default and only shown when `.topnav.nav-open` — desktop is completely unaffected (toggle hidden, links always visible) since it's all scoped inside that one breakpoint. This is the single place nav markup is generated, so no per-page changes were needed.

---

---

## Known Bugs & Data Issues

### Active / Unresolved
1. **Manager profile data incomplete**: favorite NFL team is still empty for every manager in `data/manager_profiles.json` (team name history was filled in this session — see Resolved below). Not in the spreadsheet anywhere; needs Hunter's input directly in that file.

2. **2013-2022 transaction dates**: 2013-2021 has no waiver/FA/trade data at all in the source spreadsheet (only draft picks were tracked before 2022 — confirmed by scanning the master Player Transaction History sheet, not an extraction gap). 2022 has waiver/FA/trade records but genuinely no date data anywhere in the workbook (confirmed by scanning every cell in both the 2021 and 2022 Year End Report sheets for date-typed values — zero found). **2023, 2024, and 2025 are now 100% exact-dated** after two rebuild passes plus Hunter's manual review of the last few holdouts (Rounds 8-10).

### Resolved (documented for context)
- Matchup reconstruction: 2 manually-reviewed matchups (2013 Wk6, 2019 Wk15) remain flagged in `matchup_review_low_confidence.csv` — Hunter to verify against original records.
- 2025 trade dates: all corrected from the 2025 Year End Report trade table (73 fixes, 5 duplicate rows removed).
- Score comparison discrepancies (2023 Wk1 Conlin, 2023 Wk16 Palaia, 2024 Wk17 Zogg) — left as-recorded since no better candidate found.
- DeVon Achane and WanDale Robinson previously showed untagged in the Trade Database — a name-capitalization mismatch across sheets, not a real data gap. Standardized everywhere (see REVIEW_LOG Round 7).
- 2023 Trade Database gap — filled from the 2023 Year End Report's trade table (16 trades, all position-tagged). See REVIEW_LOG Round 8.
- Team name history — extracted from the All Time Team Ranks sheet and added to `data/manager_profiles.json` for all 13 managers. See REVIEW_LOG Round 8. ("Da Raiders", 2014 — confirmed by Hunter to be Ainsworth's team name that season; same quirk also appeared in the Opponent PPG table in Round 9 and was remapped the same way.)
- 2023-2025 transaction date coverage — rebuilt twice (Rounds 8-9) fixing a year-mislabeling bug and an overly aggressive dedup step, then Hunter manually resolved the last 16 holdouts directly (2 duplicates removed, 2 dates added, all 2025 year-only rows removed as confirmed duplicates). **All three years are now 100% exact-dated.** See REVIEW_LOG Rounds 9-10.
- Hall of Fame Seasons tab showed no playoff weeks — the data already existed in weekly_scores.json, just wasn't displayed. Added a second table. See REVIEW_LOG Round 9.

---

## Data Sourcing Quick Reference

| Data | Source in NWL_Master.xlsx |
|---|---|
| Weekly scores | Per-year Stats tabs (2013 through 2025 Stats) |
| Matchup results | Scorigami Source tab |
| Draft picks | Player Draft History tab |
| Transactions | Player Transaction History tab |
| Dated transactions (2023-2025) | Year End Report tabs, transaction log table |
| Trades (2022) | 2022 Year End Report, G505 |
| Trades (2023) | 2023 Year End Report, row 52 |
| Trades (2024-2025) | Year End Report tabs, trade recap table |
| Draft slot + finish | Mgr Summary, row 84 |
| Transaction totals by season | Mgr Summary, row 35 |
| Most/fewest transactions per manager-season | Mgr Summary (derived client-side from manager_season_tx.json, no re-extraction needed) |
| Scoring era notes | All Time Team Ranks tab |
| Manager career summaries | Mgr Summary (various sections) |
| Team name history | All Time Team Ranks tab, "Team Name" column, row 12+ |
| Opponent PPG (regular season) | All Time Team Ranks tab, "Points Against" table, column U row 11+ |
| Playoff weeks | Per-year Stats tabs, columns to the right of the regular-season block (already in weekly_scores.json as game_type: 'playoff') |

---

## Design decisions from the Dec 3-8, 2026 sessions (Weeks 13-14)

Read this before the next weekly update. Hunter's standing rule: once he says "Approve", Claude merges the PR (squash,
once it's mergeable and the Vercel check passed). Since Dec 11, 2026 the merge itself starts Pick'em grading, seeding and
publishing (see "How updates work" above), so there are no workflows to start by hand after a normal weekly PR.

**Automation**
- **Refresh schedule:** daily 6am ET, Thu 11:45pm, Sun 4:30/7:30/11:45pm, Mon 11:45pm (`weekly-espn-update.yml`).
  GitHub starts scheduled runs hours late, so the `gate` job does NOT use the clock. It reads `github.event.schedule`
  (the cron that fired) and compares it with the current EDT/EST offset, so each target has an EDT and an EST cron
  and only the matching one runs. (The first gate allowed 0-50 minutes after the slot and skipped every real run
  from Dec 3 to Dec 8.) Manual runs always pass.
- **Pick'em Ops** (`pickem-ops.yml`): snapshot, grade, seed, publish (needs `week`), update, and `reset-password`
  (needs `manager`; clears the hash so the next login sets a new password, same as the admin page). A run queues
  behind any other run in the `nwl-data` concurrency group, so it can sit "pending" for minutes.
- **Run Script** (`run-script.yml`, manual): runs one `.py`/`.js` under `scripts/` with the ESPN login and
  `POSTGRES_URL`, commits stdout to `ops_output/<name>.txt` and any changed `data/`. The repo is public, so scripts must
  never print credentials. Hunter asked for this so sessions are never blocked waiting on secrets.
- **Best ball is already in the repo:** `best_ball.json` is rewritten on every pull. Do not say it needs ESPN access.
- Snapshot of Pick'em picks shows individual picks only for locked questions (public repo).

**Weekly commentary conventions (Hunter's calls)**
- Lead with visuals, short paragraphs. Standing: week scores bar, PF vs PA scatter, playoff-odds line (append the new
  week from `nwl_sim.js`, do not recompute old points), scenarios, best-ball table (from `best_ball.json`, highlight
  rows whose best-ball record differs).
- Playoff scenarios: seeding is 3 division winners = seeds 1-3, next 3 records = 4-6, tiebreak TOTAL_POINTS_SCORED.
  Enumerate every remaining game (6 games = 64 outcomes), find which games actually move each seed, present (a) each
  team's own win/lose result and (b) a small table per group of games that move seeds together, and state the exact
  total-points margin needed whenever a tie is decided on points. Say which games change nothing.
- Deadline-week content: per-manager section (`## Manager (record, odds)` + `<p class="ti">` with one Minor and one
  Major trade idea, always present even when nothing is "very beneficial"); no trade table; no Prodahl-only table
  unless he has the widest range of outcomes; no lines table when asked to remove it; blockbusters table lists the
  players on each side, two rows per trade; with/without-trade replay covers 1st-12th including the consolation bracket.
- Replay method (`cf.py`, scratch): adjust each score by received starters' points minus the other side's started
  points; replay division winners (1-3), wild cards (4-6), the 6-team bracket and 3rd/5th place games, then the
  consolation ladder: non-playoff teams by W then PF, Week 15 pairs 7v8, 9v10, 11v12, each later round puts winners
  (in prior order) then losers and pairs them (1,2),(3,4),(5,6); Week 17 decides places 7-12. Validated against all
  12 real finishes 2022-2025.
- Renderer (`pages/season-2026.html`): `## ` lines become `<h3 class="cv-h">` (only `## `; `###` is not supported and would
  render as plain text, so use `## ` for every subhead) and raw `<p` lines pass through, table cells
  take raw HTML so `<br>` stacks lines, rows take `_hl`, `_top`, `_em`. **Mobile rule:** table cells do not wrap, so
  keep each line under ~27 characters and break with `<br>`; check on a 430px viewport before publishing.
- "Games missed" analysis: nflverse injuries and weekly stats against drafted rosters, excluding players dropped
  before the injury (use `player_weeks.json` snapshots). Five-team trade ideas were found by simulated annealing over
  `evaluateTrade`.

**Pick'em prop design**
- Avoid several head-to-heads in one week; mix in over/unders, pick-a-manager (most and fewest points), a spread
  cover, teams at 100+, games decided by under 5 points, and Thursday-night player over/unders.
- Thursday props use lesser-known players so the answer is not obvious (everyone picks the star). Lock time is
  Thursday kickoff in UTC (8:15pm ET = 01:15Z the next day).
- Longshot can be a team score (lowest score, tolerance 3) or one player's exact fantasy score (tolerance 3, closest
  bonus 1). Do not state previous scores in question text; reference tiles carry the weekly history (extend the arrays
  each week). Fun Facts always get a longshot-result card (real number, who landed in the window, closest, furthest).
- Grades go in `pickem_grades.json` and are written by the `grade` run after the PR is approved; the PR is the
  sign-off. Player points for Thursday props come from `player_weeks.json`.
- A "trade count" prop counts trades dated between the question and the deadline in `trades.json`.

**Facts and checks worth keeping**
- Historical stats: use the whole league history (2013 on); `matchup_results.json` has exact scores and pairings for
  every season. Only Conlin (2013, 1,410 PF and 1,410 PA) has led a season in both points for and against; Goetz led
  both through Week 13 of 2026. Scoring eras differ, so use season-relative comparisons for scoring levels.
- Round team and player points to whole numbers unless two scores are within a few points.
- Before saying a tool or data source is unavailable, look in the repo (`data/`, `scripts/`, workflows) first.


## Design decisions from the Dec 15, 2026 session (Week 15 playoff preview)
- **Commentary for the playoff week is a preview only** (no recap): field table, title-odds bars (site simulator), base rates, then one section per playoff team with a stat table against its closest historical playoff team. `scripts/playoff_comps.py` builds the profiles and matches (writes `data/season_2026/playoff_comps.json`); `scripts/build_playoff_preview_commentary.py` is the builder used for the Week 15 entry (it reads the comps JSON and rewrites the week-15 commentary entry; edit the prose in it).
- **Matching method:** weighted z-score distance over points for/against relative to the season's league average, average win margin and share of close wins (margin under 9% of the league's average team score; "big" is 25%+), schedule strength (same method as the power rankings: opponents' scoring average excluding games against that team), luck (wins minus all-play expected wins) and draft build (rounds 1-4 by position). In-season starter points by position exist only for 2022+, so they are descriptive, not part of the match. 78 prior playoff teams (final_finish <= 6, 2013-2025).
- Tables in commentary can set `"wrap": true` so cells wrap (used for the three-column comparison tables; without it cells stay on one line and the table scrolls sideways, which feels glitchy on phones).
- **Brackets on the Matchups tab** (`bracketHTML()` in `pages/season-2026.html`, first thing on the tab; moved from Standings on Dec 15). Playoffs: 6 teams, seeds 1-2 get byes, round 1 is 3v6 and 4v5, then re-seed (the #1 seed plays the lowest remaining seed), then the final. Consolation is the reverse (Hunter's rules, Dec 15): non-playoff teams are seeds 7-12 by record then points, 11 and 12 get byes, round 1 is 7v10 and 8v9, the LOSER advances each week, #12 plays the better-seeded round 1 loser and #11 the other, and the loser of the final finishes last. Results are read from matchups.json weeks 15-17 by pair of managers; a pair that is not an ESPN matchup shows "not yet scheduled". ESPN's own consolation ladder pairs 7v8, 9v10, 11v12 in Week 15, so the commissioner has to edit those matchups on ESPN for the site to show scores.
- **Week 15 Pick'em is a Bracket Challenge** instead of weekly props: 11 questions (playoff rounds 1-2 points, consolation likewise), all locking at Thursday's kickoff, graded as each round finishes. Built from existing question types (this_or_that and pick_manager), no new mechanism.
- ZogGPT: `team_seasons` (regular-season record, PF/PA, ranks) and Pick'em tables (`pickem_questions`, `pickem_picks` for locked questions only, `pickem_leaderboard`) were added; the weekly pull falls back to ESPN's public view if the cookies are rejected (trade feed and past seasons still need them).

### Interactive Bracket Challenge (Dec 15, 2026)
- A Pick'em batch whose questions all carry `reference.bracket` slot keys (`po_r1_a/b`, `po_sf1/2`, `po_champ`, `po_runner`, `co_r1_a/b`, `co_r2_12/11`, `co_last`) renders as a clickable bracket in `assets/js/pickem.js` (`renderBracketPanel`) instead of question cards. Picks still save per question, so grading and the leaderboard are unchanged.
- Later rounds fill in from earlier picks (reseeding, consolation loser-advances). Changing an upstream pick clears downstream picks that no longer fit; the runner-up is set automatically from the champion pick. Seeds come from `standings.json`.
- Slot keys were added to the live questions (ids 138-148) through `pickem_updates.json`.
### Bracket placement games (Dec 15, 2026)
- Added to the Standings brackets: 3rd place (semifinal losers, Week 17), 5th place (Round 1 losers, Weeks 16-17 combined), consolation 7th place (consolation Round 1 winners, Weeks 16-17 combined) and 10th place (consolation Round 2 winners, Week 17). Higher score takes the better spot; ties go to the better seed.
- `bracketHTML()` now reads each team's own score per week (`teamWeek`), so bracket games resolve even when the pairing isn't an ESPN matchup (the consolation no longer depends on editing ESPN). Combined games show a running total until both weeks are final.

### Title cards and finish strips (Dec 29, 2026)
- Two commentary visual types in `pages/season-2026.html`: `versus` (`versusHTML`, a title card with a tale of the tape; `tone: 'grim'` is the red last-place version) and `finishes` (`finishesHTML`, a strip of each manager's final finish by season). Week 17 has both.
- Record Watch (`allGames` in `nwl_records.js`) now counts 2026 postseason games, so a playoff loss ends a winning streak.
- Off for the rest of 2026 (per Hunter): the Hub's Playoff Race tab and every link to the Trade Calculator and Trade Finder. The pages and code are intact; to restore them, undo the commented spots in `shared.js` (`NWL_IN_SEASON_PAGES`, Hub `subs`) and the tab button in `season-2026.html`.
- The consolation Round 2 winners' game is labeled 9th place on the Hub, matching the Pick'em bracket.

### Visual bracket tree (Dec 15, 2026)
- `assets/js/bracket_viz.js` (`bvRender`) and `assets/css/bracket_viz.css` lay out a March Madness-style tree: rounds are columns, each game is centered between the two that feed it, with connector lines, and the tree scrolls sideways on phones. Used by the Standings brackets (`bracketHTML`) and the Pick'em Bracket Challenge (`renderBracketPanel`); each page styles its own game boxes. Only these two pages load the new files, so no `?v=` bumps elsewhere.
- Placement games stay as cards under the tree on Standings. The tree draws #1/#2 byes feeding the semifinals even though the semifinal opponent is reseeded (the line is decorative).
- Dec 15: the brackets moved from the Standings tab to the top of the Matchups tab (`#bracketContent`).
