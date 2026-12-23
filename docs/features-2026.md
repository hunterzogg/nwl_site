# NWL Site — 2026 feature notes

Split out of HANDOFF.md (Dec 2026). Design and method notes for the features built during the 2026 season, oldest first.

## Manager profiles and Phase 2 (ESPN pipeline)

### Manager profile data (Hunter input needed)
`data/manager_profiles.json` has `team_names` filled in for all 13 managers now — only
`favorite_nfl_team` is still empty. Hand-edit that file directly to add it. Manager photos: drop
`{name-lowercase}.jpg` into `assets/img/managers/` (e.g. `conlin.jpg`) — no photos added yet.

### Phase 2 — Live ESPN data (2026 season) ✅ built and hosted, waiting on real season data
The site itself (including the 2026 Season page) is built and live at
https://hunterzogg.github.io/nwl_site/ - that part is done. What's still pending is the *season
data itself*: the 2026 NFL season doesn't start until September, so `data/season_2026/` stays
empty (real empty state, not a bug) until Hunter runs the fetch script for real once games start.
Nothing left to build.

**Decisions locked in:**
- Nav: new top-level "2026 Season" section (not a homepage takeover), same one-page-with-tabs
  pattern as every other section (Hall of Fame, Draft, Transactions).
- Four tabs: Matchups, Standings (both mechanical, no review needed), Power Rankings and
  Commentary (editorial - drafted by the fetch script, then reviewed/edited by Hunter before
  being marked `published: true`).
- Publishing mechanism: no backend, no admin page. A script pulls ESPN data into JSON files each
  week; Hunter reviews/edits the editorial ones directly; everything gets committed and the
  static site redeploys. The review step *is* the approval gate.
- ESPN auth can never live in client-side JS (private league - the espn_s2/SWID cookie would be
  stealable from anyone viewing page source), so even the mechanical pages go through the same
  script → JSON → redeploy path, not a live browser fetch.

**Built this session:**
- `scripts/fetch_espn_week.py` - pulls matchups + standings from ESPN (league 39276, confirmed
  private via a direct API test: `401 AUTH_LEAGUE_NOT_VISIBLE` from
  `lm-api-reads.fantasy.espn.com`) and writes `data/season_2026/matchups.json` +
  `standings.json`. Also computes a **real power rankings draft** (not just a standings copy -
  see methodology below) into `power_rankings.json`, and creates a blank `commentary.json` stub.
  Both are written `published: false` for Hunter to review/edit before they go live - the script
  never writes opinion or prose, only data-driven blurbs.

  **Power ranking methodology** (Hunter's own formula from a previous season, matched exactly):
  a weighted composite of four factors, tunable via `POWER_WEIGHTS` at the top of the script
  (default weights: expected wins 40%, record 30%, points scored 20%, recent form 10%):
  - `win_pct` - season record (ties = 0.5 win)
  - `avg_points` - season PPG, min-max normalized against the field so it's on the same 0-1
    scale as the other three factors
  - `expected_win_pct` - "all-play" record: each week, a team's score is compared against
    *every* other team's score that week (not just their real opponent) - beating a lower score
    = 1 expected win, tying = 0.5. This is the standard luck-adjustment: a team with a losing
    record but high expected wins has just run into the league's best scores repeatedly; a team
    with a winning record but low expected wins has been winning on weak scores. Verified with a
    constructed 4-team/3-week test case before shipping: a team with a losing 1-2 record but the
    league's best scores correctly ranked #1, while a team with the best 2-1 record but the
    league's worst scores correctly ranked last.
  - `recent_form` - last 3 games (fewer early in the season), blending recent win% with recent
    normalized PPG, so a current hot or cold streak shifts a team's rank independent of their
    full-season record.
  Trend arrows compare each week's computed rank against the previous week's computed rank
  (whether or not that previous week was ever published).
- `scripts/espn_credentials.example.json` - template for the two cookies needed
  (`espn_s2`, `swid`). Real file is `scripts/espn_credentials.json`, gitignored -
  **never commit this file**, it's Hunter's personal login session. Docstring at the top of the
  script explains exactly how to get the cookie values from a browser's DevTools.
- `scripts/espn_team_map.json` (created by running `--map-teams`) - maps ESPN's numeric team IDs
  to the manager names used everywhere else on the site. One-time setup per season; needs
  credentials to populate since the team list itself requires auth.
- `.gitignore` added to the site root (didn't exist before) specifically to keep the credentials
  file out of any future git history.

**Pipeline validated end-to-end**: Hunter ran the script against real 2025 season data
(`--season 2025 --week 1`). Every score matched this site's own historically-extracted
`weekly_scores.json` exactly across all 12 managers. Auth, team mapping, and JSON output are all
confirmed working. Two bugs found and fixed along the way (see REVIEW_LOG Round 11): an SSL
certificate error common to python.org's macOS installer (fixed by bundling `certifi` and an
explicit `ssl.SSLContext`), and a path-resolution bug where running the script from inside its
own folder wrote output to the wrong directory (fixed with `Path(__file__).resolve().parent`).

**`pages/season-2026.html` built** - four tabs (Matchups, Standings, Power Rankings, Commentary),
each with a week selector where relevant. Power Rankings and Commentary only ever show entries
where `published: true` - the script's auto-drafted stubs stay invisible to site visitors until
Hunter reviews and flips that flag. All four tabs have a real empty state ("Check back once the
2026 season kicks off in September") rather than looking broken when `data/season_2026/` doesn't
exist yet, via a new `loadDataSafe()` helper in `shared.js` that returns a fallback instead of
throwing on a 404.

**Visually separated from the historical archive, per Hunter's request:**
- New `--live` amber accent color (`style.css`), used *only* in this section - every other page
  keeps the existing blue/red brand palette untouched.
- Nav: `Home · 2026 Season | Hall of Fame · Managers · ...` - Home and 2026 Season (amber, small
  glowing dot) come first, then a vertical divider, then the historical links (`shared.js`).
- The page itself uses a `.season-banner` treatment (amber border/glow) instead of the plain
  `<h1>` + `<p>` every archive page uses, and its internal tabs highlight amber instead of blue.
- Homepage got a matching amber `.season-banner` linking to the page, placed *above* and visually
  distinct from the "Explore the archive" card grid - not just a 7th card blended into the
  historical six.

**Nothing left to build for Phase 2.** What's left is entirely operational: run the fetch script
weekly once the season starts, review/edit the Power Rankings and Commentary drafts, flip
`published` to `true`, redeploy.

---

## 2026 Draft Analysis (added this session)

The real 2026 draft finished in ESPN; a new script pulls it and grades every team. Originally
shipped as a 5th tab on `pages/season-2026.html`, then **moved to its own dedicated page**,
`pages/draft-analysis.html`, per explicit request - grouped in nav under "In Season" (alongside
2026 Hub, Mock Draft, Pick'em), with three tabs of its own: **Grades**, **Superlatives**, and
**Reaches & Steals**. `season-2026.html` is back to its original 4 tabs (Matchups/Standings/
Power Rankings/Commentary) with no draft content.

- **`scripts/fetch_espn_draft.py`** - new, one-time-per-draft pull (safe to re-run, just
  overwrites the output). Pulls `view=mDraftDetail` from the same authenticated league endpoint
  `fetch_espn_week.py` already uses (same `espn_credentials.json`/`espn_team_map.json`) for the
  180 real picks, and the public no-auth `kona_player_info` endpoint (same one the mock draft
  tool's ADP refresh uses - see that tool's own HANDOFF) for every skill player's 2026 projected
  points and real ADP, matched by ESPN's numeric player ID (more reliable than name-matching).
  Head Coach picks come back from `mDraftDetail` with a negative playerId encoding the NFL team
  (`-14000 - proTeamId`) since `kona_player_info` doesn't cover coaches - those are matched
  against the 32-team coach pool already embedded in `pages/mock-draft.html` instead.
- Starters/bench aren't read from ESPN's live roster (it changes all season) and aren't just
  "whoever was drafted into which round" either - `assign_optimal_lineup()` re-assigns each
  manager's full 15-man draft class to the best possible starting lineup by projected points
  (1 QB, 2 RB, 2 WR, 1 TE, 1 TE/WR flex, 1 FLEX (RB/WR/TE), 1 HC - confirmed against this
  league's real `mSettings` `rosterSettings.lineupSlotCounts`), not the order things were
  drafted in. QB/HC have no competition for their single slot; RB/WR/TE share a nested set of
  slots (WR/TE can also fill the flex, RB/WR/TE can also fill FLEX) and are processed together
  in points-descending order, each player taking the most specific slot still open to it - the
  standard (and optimal, by an exchange argument) greedy for this kind of nested/laminar
  flex-slot structure. Fixed a real case this caught: a lower-projected tight end taken earlier
  no longer blocks a higher-projected one taken later from starting.
- Overall team grade = percentile blend across all 12 teams of **four** signals, reweighted per
  explicit follow-up feedback: **55% best-lineup starting points (heaviest), 15% bench points,
  15% ADP-reach value, 15% VBD upside** (`GRADE_WEIGHTS`) - up from the first pass's 3-signal,
  points-only-for-starters formula. Position sub-grades (QB/RB/WR/TE/HC) use the original 3-way
  points-dominant blend (`SUBGRADE_WEIGHTS`, 80/8/12), but are scoped to **starters only** at
  that position per explicit fix - extra bench-only picks at a position no longer move that
  position's grade either way, since they're already captured in the separate bench grade
  instead. (Concrete case that motivated the fix: Zogg's WR corps graded D+ under the old
  "sum of every WR pick's points" metric, because teams that happened to draft more total WRs
  racked up a bigger sum regardless of lineup quality - his actual 4 starting WRs were
  excellent. Now scored on starters only, it grades A.) The bench-only badge uses the same
  3-way blend, scoped to bench-slotted picks regardless of position - unchanged. No rookie/
  breakout bonus on the upside term (unlike the mock draft tool) - ESPN's live API doesn't
  expose either flag for real players. Writes `data/season_2026/draft_grades_2026.json`:
  overall + per-position (QB/RB/WR/TE/HC) + bench grades per manager, plus the full pick list.
- The Grades tab reads that file via `loadDataSafe()`, and reuses `pages/draft.html`'s
  expandable-leaderboard CSS/JS pattern (`.grade-lead`/`.grade-detail`/`gradeBadge()`) rather
  than inventing a new one - copied inline into `draft-analysis.html`'s own `<style>`/`<script>`
  since those classes live per-page, not in shared `style.css`. The per-pick table dropped its
  "vs ADP" column and green/red highlighting entirely per explicit feedback - ADP is still shown
  for context, just not diffed/colored against the pick number. Verified live in-browser
  (desktop + mobile widths, table-cards breakpoint), no console errors.
- Run it again (`python3 scripts/fetch_espn_draft.py`) any time projections/ADP move before the
  season starts - it's a pure recompute, nothing to review/approve first (no `published` gate,
  unlike Power Rankings/Commentary), since it's grading input data, not editorial content.
- **ADP source swapped from ESPN's own number to real market-consensus ADP**, per explicit
  request: FantasyPros' half-PPR overall ADP page (average of Yahoo/Sleeper/RTSports) now feeds
  every value/reach signal (the per-pick "vs ADP" number, `avg_adp_value`, and the `value`
  component of both the overall and sub-grade blends) instead of ESPN's in-house ADP. FantasyPros
  paywalls everything past the top 5 rows without a login, and Claude can't create accounts or
  log in - so this isn't a live pull. Hunter exported the full CSV himself and it's checked into
  `scripts/fantasypros_adp_2026.csv` (a one-time snapshot, not a secret, not auto-refreshed - it
  needs a fresh manual export + overwrite if you want current numbers later in the season).
  `load_fantasypros_adp()` parses it and matches to ESPN's player pool by normalized name (strip
  punctuation/Jr./Sr./II-IV, lowercase) - matched 168/168 drafted skill players cleanly on the
  first pass. ESPN's own ADP is kept as a fallback (`espn_adp` field) for anything unmatched, and
  Head Coach ADP is untouched (FantasyPros doesn't carry coach entries - still sourced from
  `pages/mock-draft.html`'s coach pool as before). This also reshuffled the "biggest reach"
  answer used for the Pick'em draft-night question - see REVIEW_LOG-equivalent chat history if
  you need the before/after numbers.
- **Superlatives tab**: `data/season_2026/draft_superlatives_2026.json` - one hand-curated
  fun-fact "award" per manager (12 total, each a distinct category so no two managers get the
  same kind of superlative - steals, reaches, position stacks, QB/TE/bench extremes, draft-open
  streaks, etc.), each with a funny title + a data-backed blurb citing real numbers from that
  manager's draft. This is NOT auto-generated by a formula - it's a one-time curated write-up
  (Claude picked the most interesting/distinct storyline per manager from the computed stats,
  by hand, the same way Power Rankings/Commentary blurbs get human judgment applied) - there's
  no script that regenerates this file, so if the ADP source or grading methodology changes
  again, the specific numbers cited in these blurbs could go stale and would need a manual
  re-check/rewrite, not just a script re-run.
- **Reaches & Steals tab**: no separate data file - computed entirely client-side in
  `draft-analysis.html` from `draft_grades_2026.json`'s existing per-pick `adp`/`value` fields
  (top 10 steals by `pick - adp`, top 10 reaches by `adp - pick` restricted to `round <= 13`
  per explicit request to exclude the last two dart-throw rounds). Head Coach picks excluded
  from both (no real market ADP for coaches).
- **Nav**: added `NWL_DRAFT_ANALYSIS_PAGE` to `assets/js/shared.js`'s `NWL_IN_SEASON_PAGES`
  array (renderNav's single source of truth for nav links - no per-page nav markup to update
  elsewhere). Bumped `shared.js?v=11` (then `v=12` for the Upside Ranking page below) across
  every HTML file's script tag per the site's cache-busting convention, since `shared.js`
  itself changed each time.

---

## Upside Ranking (added this session; moved + broadened next session)

Ranks our 168 drafted skill-position players by how often real fantasy football media named them
as a "sleeper," "breakout," or "league winner" for 2026. **Originally its own top-level page**
(`pages/upside-ranking.html`, `NWL_UPSIDE_RANKING_PAGE` in nav) - per explicit follow-up request,
**moved to live as a tab inside `pages/draft-analysis.html` instead** (final tab: "Upside
Ranking", with its own small `.subtab-btn` toggle between **Player Rankings** and **By Manager**,
since it's really two sub-views, not two top-level tabs). `pages/upside-ranking.html` was deleted
and `NWL_UPSIDE_RANKING_PAGE` removed from `shared.js`'s `NWL_IN_SEASON_PAGES` - Draft Analysis
is now the only nav entry for all of this.

- **Not a stats projection** - a media-buzz signal. Research was broadened from the original pass
  (12 articles, 8 outlets, 70/168 players matched) to **24 articles across 13 outlets** (added
  Bleacher Report, 4for4, FantasyPros' own written sleeper articles, The Falcoholic/SB Nation's
  "32 teams, 32 sleepers" list, and DIRECTV Insider) per explicit request for more comprehensive
  coverage - now **79 of 168 drafted skill players (47%)** show up in at least one article, 254
  total mentions. Same extraction method throughout: read each article, pull every named player,
  normalize name, match against our actual draft picks.
- FantasyPros' own sleepers *hub* (`fantasypros.com/content/nfl/sleepers-nfl/`) is still not used
  as a source - it's a login-gated aggregator page, not a discrete player list - but FantasyPros'
  own *written* sleeper articles (e.g. "20 Fantasy Football Sleepers Experts Love to Draft") are
  fully public and were added this pass.
- Score = raw mention count (an ESPN "10 analysts pick a sleeper per position" grid or a
  "32 teams, 32 sleepers" list counts each pick as its own mention). Ties broken by real market
  ADP (FantasyPros, same file the draft grading uses) - earlier-ADP player ranks higher on a tie.
- **Hand-researched, not script-generated** - same caveat as the Superlatives file: there's no
  script that re-runs this search. `data/season_2026/upside_rankings_2026.json` is a point-in-time
  snapshot (articles dated May-Aug 2026); re-running this later in the season means redoing the
  web research pass by hand, not just re-executing something.
- Interesting cross-reference with the Draft Analysis grades: **Glaser** has both the league's
  worst overall draft grade (F) and the single most media hype on the roster (27 total mentions
  across 10 flagged players after the broadened pass) - a "boom or bust" profile the two pages
  tell different halves of.
- Verified live in-browser (desktop + mobile widths, table-cards breakpoint), no console errors.

---

## Per-pick Value grade + Contender Profile (added this session)

Two more additions to `pages/draft-analysis.html` / `scripts/fetch_espn_draft.py`, both from the
same follow-up request as the Upside Ranking move above.

**Per-pick Value grade** (Grades tab): expanding a manager's row now shows a letter grade on
every individual pick, not just raw stats - a new "Value" column on the pick table (desktop
table and mobile `.table-card` both). Mirrors `pages/mock-draft.html`'s `computePickGrades`
shape: **75% quality** (VBD percentile) + **25% value** (percentile of the `value` field), both
percentile-ranked across **all 180 real picks** (not per-manager) via the new
`compute_pick_grades()` in `fetch_espn_draft.py`, writing `pick_grade`/`pick_percentile` onto
every pick record. Head Coach picks are quality-only, consistent with how the rest of the script
already treats them. **Note:** this was ADP-based when first written; a later change this same
session switched the underlying `value` field to be ECR-based instead - see "Value grading
switched from ADP to ECR" further down for the full story. `compute_pick_grades()` itself didn't
need to change, since it just reads whatever `value` already means.

**Contender Profile** (new Draft Analysis tab, 2nd position, right after Grades): the
"does roster construction predict winning" framework Hunter asked for. Before building anything,
Claude analyzed all 13 years of NWL championship-winning drafts (`data/team_seasons_playoff.json`
`final_finish == '1'` joined against `data/draft_picks.json` and `data/draft_grades.json`) to see
what actually correlates with winning:
- **Positional pick mix** (RB%/WR%/QB%/TE% of total picks) does NOT distinguish champions from
  the field - both are ~31% RB / ~36% WR.
- **Our own existing draft-grade methodology** (the z-scored ADP-value-vs-finish composite
  `pages/draft.html` already computes) is a weak predictor - the champion's own within-season
  draft-grade rank averaged **6th of ~12** (league-average) across 13 years, and the 2014
  champion (Glaser) had the single **worst-graded draft in the league that year** and still won
  it all.
- **"Difference-maker depth"** - how many picks finished as a top-12 or top-24 fantasy performer
  at their position that season, regardless of when drafted - was the best signal found, but only
  **moderate**: champions averaged roughly top-3-of-12 in the league on this measure.

Given confirmed with Hunter directly: because the signal is real but too weak to justify moving
a team's letter grade, **Contender Profile is informational only - it is NOT blended into the
overall/position/bench grades**. For 2026 (no actual finishes exist yet), the metric is proxied
by ranking every drafted player's 2026 projected points against the full projected pool at their
position (`assign_position_pool_ranks()` in `fetch_espn_draft.py`, run once right after
`fetch_player_pool()` - flags every pick `is_top12`/`is_top24`), then blending each manager's
`top12_hits`/`top24_hits` counts **60/40** (top-12 was the tighter historical correlate) into a
`contender_profile.grade` per manager via `compute_contender_profile()`. The tab itself leads
with the honest historical writeup (verbatim, from `CONTENDER_HISTORICAL_CONTEXT` in the script
so the page and this doc always agree) before the leaderboard, explicitly captioned as directional
pattern-matching against a 13-team-year sample, not a prediction.

Both re-ran cleanly (`python3 scripts/fetch_espn_draft.py`) and were verified live in-browser
(desktop table + mobile cards for the Value column; Contender Profile tab renders the full
historical writeup + per-manager leaderboard), no console errors.

---

## Value grading switched from ADP to ECR (added this session)

Hunter provided a personal FantasyPros API key (`scripts/fantasypros_credentials.json`,
gitignored - never commit this) with explicit instructions: draft value should be measured
against **ECR** (expert consensus rank) instead of ADP, since ECR reflects actual analyst
judgment on a player's value rather than just crowd draft behavior. This turned into real
API-limitation archaeology - documented in full here since it explains why the data pipeline
looks the way it does:

- **FantasyPros' official v2 API, free tier, caps every bulk request at 10 results** -
  `consensus-rankings` and the players-list endpoint both report the true `count` (e.g. 165 RBs)
  but only ever return 10 player objects, regardless of `position`/`scoring`/any other filter.
  Undocumented in their public docs (which only call it "the free limited public API"). A brief
  window early in this key's life returned full uncapped data (165 RBs, 226 WRs, 598 ADP
  players) before settling into this cap - looked like a trial burst, not something that can be
  relied on.
- **Single-player lookups (`/nfl/players?player={id}`) are NOT subject to the 10-result cap**
  (they only ever return 1 result) - but the free tier has no name-search endpoint, so there's no
  bulk way to resolve our 168 ESPN-sourced player names into FantasyPros' own numeric player IDs.
  Worked around this by scraping each player's **public FantasyPros page**
  (`fantasypros.com/nfl/players/{slug}.php`) - not behind any login/paywall, unlike the
  gated ADP table - for their embedded `player-id`, then calling the single-player API endpoint
  with that ID. This path got rate-limited (HTTP 429) after roughly 20 calls in a session.
- **Net result** (`scripts/fantasypros_snapshot_2026.json`, `_meta` key has the same summary):
  100% of drafted RBs and WRs (132/132) have real ECR data, from the lucky uncapped bulk window.
  Only 22 of 36 drafted QBs/TEs do, from individual lookups before hitting the rate limit. The
  other 14 fall back to a neutral (0.0) value contribution in grading - not a guess, an honest
  "no signal" default.
- **Two different data shapes feed the same grading math**, because of how each half was
  obtained: RB/WR entries carry `position_ecr_rank`/`position_ecr_pool_size` (POSITIONAL rank,
  from the position-scoped bulk pull); QB/TE entries carry `overall_ecr_rank`/`overall_adp_rank`
  (OVERALL rank, from the single-player lookup, which doesn't expose positional rank).
  `build_grades()` in `scripts/fetch_espn_draft.py` handles both: RB/WR use the
  `position_draft_rank` vs `position_ecr_rank` diff (normalized by pool size, mirroring the
  historical `normalized_diff` convention - see the Contender Profile section above); QB/TE fall
  back to `overall pick - overall_ecr_rank`, divided by 180 (the draft size) to land on a
  roughly comparable scale to the normalized RB/WR values.
- **ADP display was deliberately kept uniform (ESPN's own number, for every player)** rather
  than mixing FantasyPros' overall ADP (only available for the same 22 QB/TE) with ESPN's ADP
  for everyone else - a mixed source would have skewed the Reaches & Steals tab, making QB/TE
  picks look like outsized reaches/steals purely because of a source discrepancy, not real
  value. ADP no longer drives any grading math (ECR does), so precision there matters less than
  consistency. `scripts/fantasypros_adp_2026.csv` (the old hand-exported ADP snapshot from
  before this session) was deleted as a result - fully superseded.
- **New script: `scripts/fetch_fantasypros_snapshot.py`** - the actual one-off tool that
  produced the snapshot (bulk RB/WR pull + per-player QB/TE lookups with retry/backoff,
  incremental saving so a 429 mid-run doesn't lose progress). Re-run it to refresh the snapshot;
  it picks up wherever the previous run left off rather than starting over. A paid/higher-tier
  FantasyPros key would make this whole script (and the RB/WR-vs-QB/TE data-shape split above)
  unnecessary - `fetch_espn_draft.py` could just read the bulk endpoint directly, uncapped.
- `scripts/fetch_espn_draft.py` itself no longer talks to FantasyPros at all - it just loads
  `scripts/fantasypros_snapshot_2026.json`. Re-ran and verified live in-browser (Grades tab pick
  values, Reaches & Steals tab, no console errors) after every change described above.

---

## Contender Profile dropdown, Real-Time ADP, Upside Ranking simplified (added this session)

Three follow-up tweaks to `pages/draft-analysis.html` / `scripts/fetch_espn_draft.py`.

**Contender Profile per-manager dropdown**: each manager's row is now clickable (reuses the same
`.grade-lead`/`.grade-detail` expand pattern as the Grades tab leaderboard) and expands to list
which specific picks were flagged `is_top12` - player, position, pick number - instead of only
showing the raw `top12_hits`/`top24_hits` counts. `compute_contender_profile()` in
`fetch_espn_draft.py` now also builds `top12_players` (sorted by pick) per manager into the output
JSON. The "Show the full historical findings" `<details>` block defaults to **collapsed** now
(was `open` by default) per explicit request - the two-sentence summary above it still shows
without expanding.

**ADP switched from ESPN to FantasyPros' Real-Time ADP**: the `adp` field used by the Grades tab's
per-pick display and the Reaches & Steals tab is no longer ESPN's own `averageDraftPosition` -
it's now FantasyPros' Real-Time ADP (`fantasypros.com/nfl/real-time-adp/`), the crowd-consensus
number FantasyPros itself markets as their most current ADP feed (distinct from the ECR snapshot
used for the actual letter grades, which is untouched). This is a **new, separate snapshot file**,
`scripts/fantasypros_realtime_adp_2026.json` (300 players, skill positions + K + DST, rank 1-300) -
not the same file as `fantasypros_snapshot_2026.json` (ECR). Real ADP archaeology, since this took
a few wrong turns before landing on a working method:
- FantasyPros' free-tier v2 API (the same `x-api-key`-based API used for ECR) caps **every** bulk
  request at 10 results, confirmed this time even with `type=ADP` explicitly requested and every
  `limit`/`page`/`scoring` variation tried - there was no repeat of the ECR fetch's earlier "brief
  uncapped window" for ADP specifically.
- The public, unpaywalled `fantasypros.com/nfl/real-time-adp/` page itself, though, renders the
  **full ~300-player list** with no login and no cap. It's entirely client-rendered (nothing in
  the raw HTML - confirmed via `curl`), so it had to be driven with a real browser rather than a
  simple script fetch. Inspecting the page's own network calls found the exact backing endpoint:
  `api.fantasypros.com/v2/json/nfl/2026/consensus-rankings?week=0&filters=79:236:4350&position=ALL&type=adp&scoring=HALF&experts=show`
  (note: `api.fantasypros.com/v2/...`, no API key, NOT the same host/path as the capped
  `api.fantasypros.com/public/v2/...` key-based API) - called from the page's own JS with
  `fetch(url, {credentials:'include'})`, it returned all 300 players uncapped.
- That same URL called directly from a script (`curl`/`urllib`, even with a matching
  `Origin`/`Referer` and browser User-Agent) gets a flat `403 Forbidden` - almost certainly
  request-fingerprint bot detection (TLS/JA3, not a missing header), not something worth chasing
  further for a once-per-refresh snapshot. So, like the Superlatives and Upside Ranking data, this
  is a **hand-fetched browser snapshot** (see the file's own `_meta` key for the exact refresh
  steps: open the real-time-adp page in a real browser, call that same URL from the page's own JS
  console/context, save the result) - `fetch_espn_draft.py` just loads the file, same pattern as
  the ECR snapshot.
- `fetch_realtime_adp()` in `fetch_espn_draft.py` loads it keyed by normalized player name -
  covers 242 of the 168+ pool's relevant players cleanly; anyone outside the top-300 (deep bench/
  waiver-wire fliers) falls back to ESPN's own ADP, same fallback pattern already used for ECR
  gaps. Verified: Jahmyr Gibbs (adp 1), Amon-Ra St. Brown (adp 8), DeVonta Smith (adp 31) all match
  the live page's numbered list exactly; Caleb Douglas (outside FantasyPros' top 300) correctly
  fell back to ESPN's 170.3.
- Nothing about the **grading math** changed - `position_ecr_rank`/`overall_ecr_rank` (from the
  separate ECR snapshot) still drive the letter grades entirely, per the "Value grading switched
  from ADP to ECR" section above. Only the informational `adp` field (Reaches & Steals, the
  per-pick ADP column) moved sources.

**Upside Ranking simplified to one view**: per explicit request, the "Player Rankings" sub-tab was
removed from the Upside Ranking tab - it now shows only the "By Manager" view directly, no sub-tab
toggle. `renderUpsidePlayers()` and the `.subtab-btn`/`.subpanel` markup/CSS/click-handling were
deleted outright (dead code, not hidden) since nothing else on this page used that pattern.

All three verified live in-browser (fresh tab, no console errors): Contender Profile rows expand
to show the top-12 player list and the historical-findings block loads collapsed; Reaches & Steals
now shows FantasyPros ADP values (spot-checked against the two archaeology bullets above); Upside
Ranking loads straight into the by-manager view with no leftover sub-tab UI.

---

## Collapsed-by-default methodology boxes, integer ADP, Media Buzz rename (added this session)

Three more follow-ups to `pages/draft-analysis.html`, per explicit request.

**Description boxes default collapsed site-wide**: audited every page for a `.methodology`-style
explanatory box (checked all of `pages/*.html`) - `draft.html` and `rankings.html` already followed
the pattern (a short always-visible summary sentence + a `<details>` for the rest, closed by
default), and three of `draft-analysis.html`'s four `.methodology` boxes already did too. The one
outlier was the Reaches & Steals tab's box, which had no `<details>` at all - always fully open.
Wrapped it in a closed-by-default `<details>` (matching the Grades/Media Buzz tabs' fully-collapsed
style, since its text doesn't split naturally into a short teaser + longer detail). This is now the
standard for any future description/methodology box on the site - collapsed by default, expand to
read.

**Reaches & Steals ADP shown as whole numbers**: since ADP display switched to FantasyPros'
Real-Time ADP this session (integer ranks, see above), every value in this tab was rendering as
e.g. "97.0" - a decimal that never varies. Both the ADP column and the +/- delta badge now use
`Math.round()` instead of `.toFixed(1)`. Scoped to just this tab (the Grades tab's per-pick ADP
column was left as-is, out of scope for this request).

**"Upside Ranking" renamed "Media Buzz Ranking"**, plus a stricter inclusion rule: per explicit
request, a player should only count if they're *consistently* flagged across sources, not just
mentioned once. The old `mentions` count could come entirely from a single outlet's list-style
article (e.g. an ESPN "10 experts, 10 sleepers" grid counts as multiple mentions from one site) -
that's not really a cross-media consensus. Re-filtered the existing research data
(`len(set(sources)) >= 2`, i.e. at least 2 *distinct* outlets, not just 2 mentions) down from 79 to
44 qualifying players, re-ranked by mention count with the existing ADP tiebreak preserved, and
reworded the methodology note to state the new criterion explicitly. This is still hand-researched
data (see the "Upside Ranking" section above) - no new web research was done, just a stricter
filter applied to the same 24-article dataset. Renamed the underlying file
`data/season_2026/upside_rankings_2026.json` &rarr; `media_buzz_rankings_2026.json` (old file
deleted) and renamed every "upside"-labeled identifier in `draft-analysis.html`'s JS to
`mediaBuzz`/`renderMediaBuzz`/etc. (the unrelated VBD "upside" signal used elsewhere in the
Grades tab's grade-weights blend was left untouched - different concept, same word).

All three verified live in-browser (fresh tab, no console errors): Reaches & Steals methodology now
starts collapsed with plain-integer ADP/delta values; the tab reads "Media Buzz Ranking" and shows
all 12 managers' filtered hyped-pick lists.

---

## Late-round per-pick grades weighted toward upside, not ADP reach (added this session)

Per explicit feedback: late-round picks (round 12+) are low-cost "lottery ticket" swings, so a
reach past ECR consensus there shouldn't drag the per-pick grade down the way the same reach would
in an early/mid round, where a miss costs an actual competitive roster spot. This only touches the
**per-pick "Value" badge** (`pick_grade`, shown when a manager's row is expanded on the Grades
tab) - the team-level overall/position/bench grades and Reaches & Steals were untouched.

`PICK_GRADE_WEIGHTS` (quality 75% / value 25%, quality = VBD-based "how good is this player",
value = ECR-based reach/value) is now round-dependent via a new
`pick_grade_weights_for_round()` in `fetch_espn_draft.py`: unchanged through round 11, then the
25% value/reach weight tapers linearly to 0% by round 15 (round 12 &asymp; 19% value, round 13
&asymp; 12.5%, round 14 &asymp; 6%, round 15 = 0%, quality absorbing the difference each step) - so
a round-15 pick is graded entirely on projected quality/upside, with no ADP-reach penalty at all.
Verified against real output: Adonai Mitchell (round 12, WR taken well ahead of ADP but middling
projected points) still only grades D+, since the reach no longer counts against him but his real
upside is genuinely modest - while Brock Purdy and Bo Nix (round 13 QB reaches with real
top-QB-tier upside) now grade B- instead of being dragged down by the ADP gap. Re-ran
`fetch_espn_draft.py` and verified live in-browser (Grades tab per-pick table, no console errors).

**Follow-up same session - added the overall pick number, and fixed a second problem this
surfaced**: `pickTableHTML()` in `draft-analysis.html` now shows the overall pick number next to
round.pick (e.g. "12.9 (141)" / "Pick 12.9 (141)" on the mobile card), both desktop table and card.

Hunter then asked directly: with the taper above, is an A grade even reachable in a late round? It
wasn't - checked the real output and the best round-12+ pick in the whole draft only reached B-
(0.56 percentile). The taper zeroes out the *value/reach* penalty by round 15, but `quality` (VBD)
was still percentile-ranked against **all 180 picks**, including round-1 studs with VBD well over
+80. A round-15 flier would need to out-project players taken in the first two rounds to crack A -
structurally impossible, since a player still on the board in round 15 is there precisely because
they don't project that well in absolute terms.

Fixed by re-ranking the quality signal for round-12+ picks **within that cohort only** (a second
`percentile_ranks()` call scoped to `round >= PICK_GRADE_LATE_ROUND_START`, in
`compute_pick_grades()`), instead of against the full draft - answers "is this a good pick for
this late," which is what a lottery-ticket grade should mean. Verified: the best round-12+ pick
this draft (Bo Nix, round 13) now grades A- (0.84 percentile, up from B-/0.56); the Buffalo Bills
Head Coach pick (round 14, graded on quality alone since HC has no ECR data) hit A+. Round 15 in
this particular draft still tops out around C+ (Calvin Ridley) - not every round is guaranteed a
top grade, but it's no longer mathematically impossible the way it was before. Re-ran
`fetch_espn_draft.py` and verified live in-browser (per-pick pick-number display and the new
late-round grades), no console errors.

**Second follow-up same session - replaced the round-12 cutoff with a continuous rolling
comparison, and applied the same idea to the overall team grade**: per explicit feedback, a hard
switch exactly at round 12 meant a pick at 11.12 and a pick at 12.1 could grade very differently
for no real reason, and "compare against the round-12+ cohort" is a fixed group, not genuinely
"the players around them." Replaced every late-round special-case in `fetch_espn_draft.py` with
one shared `lateness_ramp(pick_number, total_picks)` - a continuous 0..1 function of a pick's
*overall* draft position (not its round number): 0 through the first 60% of the draft (the same
boundary the old round-9 full-weight cutoff implied), then rising linearly to 1.0 at the very last
pick. No per-round table, no step function - two picks a few spots apart always get nearly
identical treatment now, regardless of which round each happens to land in.

This one ramp now drives three things that were previously three separate hard-cutoff mechanisms:
1. **Per-pick quality percentile** (`compute_pick_grades`): blends the whole-draft VBD percentile
   with a new `rolling_quality_percentile()` - each pick's VBD re-ranked only against the
   `PICK_GRADE_WINDOW_RADIUS` (15) nearest picks on either side by overall draft order, clipped at
   the draft's edges - weighted by the ramp. An early pick is graded almost entirely against the
   whole draft (unchanged from the original behavior); a very late pick is graded almost entirely
   against its actual neighbors; the transition in between is smooth pick-by-pick, not a jump.
2. **Per-pick quality/value blend weight** (`pick_grade_weights_for_pick`, replacing
   `pick_grade_weights_for_round`): the same shape as before (75/25 fading to 100/0), just driven
   by the ramp instead of a round lookup table.
3. **Team-level overall grade's round-weighting** (`round_weight_for_pick`, replacing the
   `GRADE_ROUND_WEIGHT` per-round dict) - per Hunter's explicit follow-up ask to fold this same
   logic into the overall grade too. Same shape (full weight down to a 0.2 floor at the very last
   pick), same continuous ramp, used when averaging `value`/`upside` into each manager's overall
   grade - so a manager's overall grade no longer has a hidden round-12-ish step either.
Verified no discontinuity: picks 121-139 (spanning the old round-11/round-12 boundary at pick 133)
grade on a smooth continuum with no jump at the boundary. Grades stayed sane overall (top managers
still Prodahl A / Hagan A- / Ainsworth A-, matching the pre-change ordering) and a late lottery
pick can still reach the top of the scale (round 14/15 Head Coach picks hit A/A+ this run, round
13 Bo Nix hit B+). Re-ran `fetch_espn_draft.py` and verified live in-browser, no console errors.

**Third follow-up same session - the rolling window was making grades WORSE for late-round gems,
fixed by widening to a shared late-tier pool**: Hunter checked and pointed out most round-12+
grades had actually gone *down* under the rolling-window version, when the goal was to *reward*
finding good players late, not just stop penalizing them. Diagnosed why: draft order roughly
tracks real value (ADP-like), so a narrow window of a pick's ~15 closest neighbors on either side
is already full of similarly-drafted, similarly-talented players - comparing a good round-13 pick
only to its immediate neighbors just finds more mediocre round-13 company, regression to the mean,
not a way for a real standout to separate. Tried widening the window (tested radius up to 90) and
it didn't help - a *symmetric* window that wide starts pulling in stronger earlier-round players
too, which pulls the bar back up. What actually worked in testing: comparing a late pick against
the full pool of *every* pick from a fixed point in the draft onward (not a narrow window, not
symmetric) - the same shape as the earlier round-12-cohort fix, just re-derived as a continuous
fraction of overall pick number instead of an integer round, and blended into the final grade via
the same continuous ramp so there's still no discontinuity anywhere.

`rolling_quality_percentile()` (narrow sliding window) was replaced with
`late_tier_quality_percentile()` (percentile within the pool of every pick past
`PICK_GRADE_RAMP_START_FRAC`, currently 0.55 - i.e. "the rest of the late-round field," not just a
handful of neighbors). The per-pick grade also got its own dedicated ramp
(`PICK_GRADE_RAMP_START_FRAC=0.55` &rarr; `PICK_GRADE_RAMP_END_FRAC=0.80`, roughly rounds 8-12),
separate from the team-level `round_weight_for_pick` ramp (still 0.6&rarr;1.0/round 9-15) - tuned
empirically so a real late-round standout is compared almost entirely against its late-round peers
by the time it matters, instead of still being dragged down by a lingering blend with the
whole-draft percentile. Verified: Bo Nix, Matthew Stafford, Mark Andrews, and Brock Purdy (the
same real standouts from the very first fix) are back to A- grades, and the round-11/12 boundary
(picks 118-140) still shows a smooth continuum driven by underlying VBD, no jump. Re-ran
`fetch_espn_draft.py` and verified live in-browser, no console errors.

**Fourth follow-up same session - back to a rolling window (much wider than the original), plus
Head Coaches split into their own pool**: two more pieces of explicit feedback. First, the
"everyone from round 8 on" pool from the third follow-up had its own problem Hunter caught: it's
an unbounded comparison group anchored at a fixed early point, so a round-13+ pick's VBD is
*permanently* diluted by comparison to the stronger round-8/9 talent in that pool - no round-15
pick could ever grade well, no matter how good it actually was, since the pool always contains
better-projected players taken much earlier. Reverted to a genuine rolling window (the original
approach from the second follow-up) but sized way up from the original 15-pick radius that had
caused the regression-to-the-mean problem in the first place - tested radius values from 20 to 90
against the real data; 45 (so up to a ~90-pick window, about 3 rounds either side, clipped at the
draft's edges) was the sweet spot where genuine standouts (Bo Nix, Stafford, Purdy, Andrews) climb
back to A/A- while the grade distribution still has plenty of C/D/F for picks that are just
ordinary lottery tickets - a real curve, not a blanket reward. `PICK_GRADE_WINDOW_RADIUS = 45`,
used by the reinstated `rolling_quality_percentile()`.

Second: Head Coach picks were getting graded on the same quality percentile as skill players, but
"vbd" for a coach is just raw projected-wins-based points (no VBD_REPLACEMENT_RANK baseline
exists for HC) - not remotely the same scale as a skill player's points-over-replacement, which is
exactly the pre-existing quirk flagged (but left unfixed) after the very first follow-up, where
late-round HC picks were landing implausible A+/A grades just by being compared against
skill-position busts. Per explicit request, HC picks are now percentile-ranked **only against the
other 11 Head Coach picks** in the draft - no round/lateness adjustment, no value component (they
never had ECR data anyway). Verified: the 12 HC picks now spread sensibly from A+ (Kansas City
Chiefs, the best real projected-wins coach pick) down to F (New England Patriots, the worst),
instead of the previous scale-mismatched inflation. `compute_pick_grades()` now builds `skill_idx`/
`hc_idx` up front and keeps every percentile computation (global quality, rolling window, ECR
value) scoped to skill picks only, so HC's differently-scaled numbers never leak into a skill
pick's comparison group either. Re-ran `fetch_espn_draft.py` and verified live in-browser, no
console errors.

---

## Trade Calculator (rebuilt from scratch, Oct 16 2026)

Per explicit request, the old Trade Tools page (Trade Finder + Trade Calculator, both on an in-house VBD
model with QB/TE haircuts, star premiums, consolidation gates, etc.) and its `fetch_espn_rosters.py` /
`rosters.json` pipeline were **scrapped entirely** and replaced with a single new Trade Calculator,
modeled on Dynasty Daddy's calculator (https://dynasty-daddy.com/trade-calculator) for both UI and logic,
plus NWL league context. The Trade Finder was later rebuilt on this engine (see "Trade Finder" below).
Nav label is now "Trade Calculator" (`shared.js?v=18`); the file is still `pages/trade-tools.html` so
old links work.

**Data: `scripts/build_trade_values.py` → `data/season_2026/trade_values.json`** (~95 KB; runs in the
scheduled GitHub Action in place of the old roster script, and in the weekly skill's pull step). One file
with everything:
- League context from ESPN: every roster (active + IR), the top 300 free agents, lineup slots, roster
  size (15), games remaining, records, and the 2026 weekly score SD (from `matchups.json`, ~24.4).
  Projections are ESPN's **rest-of-season** stat entry: `statSourceId 1, scoringPeriodId 0,
  statSplitTypeId 0` (`appliedTotal` = remaining points, `appliedAverage` = per game). Note that the old
  script used `statSplitTypeId 2`, which is the full-season projection, not rest of season.
- Six redraft market sources (`sources.<name>[espnId] = value`), each optional; one failing to load just
  drops out:
  - `fantasycalc`: FantasyCalc API, redraft half PPR 12-team 1QB, matched by `espnId`.
  - `ktc`: KeepTradeCut redraft rankings page (`/fantasy-rankings`, JSON in `<script id="ktc-players">`,
    `oneQBValues.value`), matched via MFL id → ESPN id from Dynasty Daddy. KTC's scale is flatter at
    the low end (fringe players ~3,000-4,000).
  - `fantasypros`: FantasyPros ROS half-PPR ECR (`var ecrData` on the rankings page), matched by name + position.
  - `espn` / `fanduel` / `fantasyguys`: positional ROS ranks from Dynasty Daddy's public feed
    (`/api/v1/player/all/today`, which also provides the ESPN/MFL/Sleeper id crosswalk).
  - Rank-only sources are converted with FantasyCalc's curve: positional rank N = FantasyCalc's Nth-best
    player at that position (exponential tail past its list).
- `market[espnId]` = **weighted median** of the sources, FantasyPros ECR counting double (`SOURCE_WEIGHT`,
  also written to the JSON as `source_weights` for the page's ROS-rank median). HCs have no market value.
- **Missing = past the end of the list, not "no opinion"**: when a source doesn't list a player, rank sources
  count him one spot below their deepest-ranked player at his position (recorded in `unranked`), value
  sources at 80% of their lowest listed value. Added after Marvin Harrison Jr. (FanDuel didn't rank him)
  showed a higher value than Rome Odunze (1,107 vs 1,066) despite ranking WR47 vs WR36: the missing source
  shifted his median onto FantasyCalc's outlier. Now 467 vs 1,212.
- Python 3.7 locally can't negotiate KTC's TLS; `get()` falls back to `curl` (Actions uses 3.11, fine).

**Logic (all client-side in `trade-tools.html`):**
- **Market value**: a side is worth `(Σ value^1.5)^(1/1.5)` (`EXP`), so piles of small pieces don't buy a
  star (Dynasty Daddy's stated principle). Within 8% (`FAIR`) = fair; >25% = "Favors". "Even it out"
  solves for the single value that closes the gap on the same scale, then lists players from the favored
  team's own roster within 0.5-1.6x of it, with each one's lineup cost.
- **Value add per team** (now blended pts/g + next-4-weeks injuries, same as the Trade Finder; see that section): best legal lineup (QB, 2 RB, 2 WR, W/T, TE, FLEX, HC) on ROS points/game before
  vs after. `settle()` applies roster reality to both: over 15 → drop whoever costs the lineup least (never
  the only HC); under 15 → claim the free agents that help most. So a 2-for-1 credits the open spot and
  charges the forced drop. Shows Δ pts/wk on a shared diverging scale, ROS points (Δ × games left),
  expected wins (`games × (Φ(Δ/(sd·√2)) − ½)`), position-group league rank changes, lineup in/out, FA adds
  and drops.
- **Grade per team**: `0.5 × market gap (±100%) + 0.5 × lineup Δ (±4 pts/wk = full)` → A+…F, B ≈ even.
- **Market verdicts**: each source totals both sides with the same consolidation math → Fair / favors X
  (+ "big" over 25%), with coverage (how many traded players that source values).
- **Waiver-level players count at half value** (replaced the standalone Free agent check box, per explicit request).
  The waiver bar per position is the `REPL_DEPTH` (3rd)-best *healthy* free agent (OUT/IR/DOUBTFUL/suspended
  excluded), taken separately by projection and by consensus ROS rank (`replacement()`). A traded player is
  waiver-level only if BOTH agree: projected within `WAIVER_MARGIN` (0.5) pts/g of the bar AND ranked no better
  than it. (First version compared projection only, against the single best FA. One outlier projection,
  e.g. a doubtful Adonai Mitchell at 8.0/g, flagged 60 of 168 rostered players, starters like Waddle WR24 and
  Loveland TE9 included. Now 24/168, all deep bench.) Such a player
  counts at `WAIVER_DISCOUNT` (50%) of his value in every source's totals (`tv()`), shows a struck-through
  value + "½ waiver" on his card, and is never suggested in "Even it out". Originally zeroed; changed to
  half per explicit feedback that market value also prices contingent upside (handcuff RBs).
- **Overall verdict card** (top of results): winner = higher grade score, with a sentence reconciling the
  market read and the lineup read. Added after a real confusion: Conlin gets Odunze/Brown/Wicks for
  Jeanty/Washington/Boston showed "Leans Conlin" (market, Brown 6,068 vs Jeanty 4,840) next to Conlin F /
  Zogg A+ (lineup: Jeanty 15.3 and Boston 12.5 pts/g vs Brown 13.2 and Odunze 9.0 → ±5.7 pts/wk). The market
  card is now titled "Market value (on paper)", and "Even it out" says it balances market value only (with
  a heads-up when the side it asks to add more is already the overall loser).
- **Trend arrows** (▲ green / ▼ red before the value): `trends` in the JSON, only significant moves. The
  builder saves one consensus-value snapshot per day to `data/season_2026/trade_value_history.json` (35 days
  kept; the Action commits it) and compares today with the snapshot nearest 14 days ago (11–17 days back),
  needing ≥15% AND ≥250 points (`TREND_MIN_*`). History started Oct 16 2026, so until ~Oct 27-30 the builder
  falls back to FantasyCalc's own `trend30Day` (FantasyCalc-listed players only, stricter `FC30_MIN_*` = 30%/500);
  the tooltip names the basis. On Oct 16 the stand-in flagged 60 players (55 rostered).
- **ROS rank** (amber, next to value on cards, picker rows and suggestions): median of the raw positional
  ranks the builder stores in `ranks` (FantasyPros ECR, ESPN, FanDuel, FantasyGuys); hover for each.
- **UI**: pick Team 1 and Team 2; each side's "gets" list pulls from the *other* team's roster through a
  picker (centered dialog on desktop, full-screen sheet ≤640px; starters/bench groups, search, position
  chips). Copy link (state in `?a=&b=&ag=&bg=`), Clear.


## Trade Finder (rebuilt on the calculator engine, Oct 16 2026)

`pages/trade-finder.html`, nav "Trade Finder" next to Trade Calculator (`NWL_TRADE_FINDER_PAGE`, `shared.js?v=22`).
Pick your team, then filter: **Trade for** (position; only offers bringing you that position), **Trade partner**
(default "Any team" searches all 11 others, 10 graded per shape per partner, up to 20 shown with at most 3 per
partner, each card naming its partner; one partner goes deeper, 40 per shape) and **Magnitude** (Key players = at
least one current starter changes hands; Bench players = no starters on either side; pieces come from each bench, and "helps" means no lineup loss plus
+0.3 per net incoming player at one of the team's needs, since bench swaps rarely move a lineup). **Player** (search box with suggestions, `?pl=`): one of your players = only deals sending him away; another
team's = only deals bringing him to you, which locks the partner to his team (`autoB`, undone if you switch
back or clear). The picked player is always in his team's asset pool, even outside the top 14, is first so
he's in triples, and is exempt from the magnitude filter. Filters apply before
grading, so the grading budget goes to matching trades. Team situation is automatic (no override; the size chips
and the second team box were removed per feedback). It searches for fair trades that help both sides, grades them with the calculator, and
links each one to the calculator (`trade-tools.html?a=&b=&ag=&bg=`) for editing. The calculator's actions row has
a "Find trades between these teams" link back to it.

**Shared engine.** The calculator's valuation logic now lives in `assets/js/trade_engine.js` (plain globals,
loaded after shared.js; the page sets `D`). `evaluate()` became `evaluateTrade(aMgr, bMgr, aGets, bGets)`, so a
finder card and the calculator show identical grades. `lineup(ids, ptsFn)` takes an optional points function.
Refactor verified: 3 saved trades gave byte-identical values/grades/source gaps before and after.

**New data in `trade_values.json`** (from `build_trade_values.py`):
- `schedule`: `{team: {week: opponent | null (bye)}}`, current week → last playoff week, from ESPN's public
  `seasons/2026?view=proTeamSchedules_wl`.
- `def_vs_pos`: `{QB|RB|WR|TE: {defense: fantasy pts allowed per game}}`, ESPN's league-scored "OPRK" data
  (`positionAgainstOpponent`), which comes back free on the existing `kona_player_info` free-agent call.
- `playoff_weeks`: `[15, 16, 17]` (14-week regular season, 6 teams = 3 one-week rounds, from mSettings).
- `sos_source`: `"espn"`. **FantasyPros SoS** (opponent-adjusted, better) needs a logged-in FantasyPros session:
  the SoS page is account-gated, and the free API key returns 403 on SoS. Decision: ship on ESPN, and plug FP
  into `defense_vs_position()` later if Hunter supplies a session cookie (gitignored file + Action secret, same
  pattern as ESPN). Set `sos_source` to `"fantasypros"` then, and update the finder's methodology text.

**Logic (client-side):**
- **Team mode**: projected wins = W + games left × Φ((best lineup − league avg)/(sd·√2)). Ranks 1–5 Contender,
  6–8 Bubble, 9–12 Chasing (automatic). URL state: `?a=&b=&pos=&mag=`.
- **Matchup multiplier** per player-week = points allowed to his position ÷ league mean, shrunk 50% toward 1,
  clamped 0.8–1.2. A bye is 0. HC gets the bye adjustment only. Injury discount on the weeks right ahead (ESPN's
  per-game ROS projection assumes he plays): OUT 0 this week, doubtful 0.25, questionable 0.8, IR 0 for 4 weeks,
  suspended 0 for 2 (`AVAIL`). Added after Pfaffinger's top "points now" trade was an OUT Zach Charbonnet.
  Scaled by record (`tolOf`): winning teams take half the discount (buy injured players low), losing teams count
  the absence twice as long (sell them), even records unchanged. Cards say "Buys low on X" / "Moves X while hurt".
- **Window weights** (next 4 wks / rest of regular season / playoffs): Chasing 70/30/0, Bubble 20/60/20,
  Contender 0/40/60. Window pts/g = `ros_pg` × weighted mean multiplier.
- **Needs**: one combined rank per position group (`groupStrength`, `NEED_W` = 60% rest of season + 40% next 4
  weeks), shown as a single rank (Hunter asked not to split the two horizons in the UI). Rest of season ignores
  injuries; each player = ½ ESPN ROS pts/g + ½ the pts/g his consensus ROS rank implies (rank N = Nth-best ESPN
  projection at the position), because ESPN's projection alone had Zogg's Dak Prescott last of the 12 starting QBs
  while every rank source had him QB6-7. The next 4 weeks rebuild the lineup each week with expected missed games
  taken out (byes ignored: one bye made Glaser's QBs look like the league's worst), so a backup filling in counts.
  The result is that Goetz with an OUT Lamar Jackson is QB 6th (was 10th on an injury-only view) and Zogg is QB 10th.
  **The calculator now uses the same logic** (moved into `trade_engine.js`, `?v=2`): `blendPg` is the default
  lineup value, `posStrength(ids, tol)` / `leagueRanks` use the 60/40 horizon blend, and each team's lineup change
  is `dppg = 0.6 × ΔROS + 0.4 × Δnext-4-weeks` (`dRos`/`dShort` kept on the result), with injury discounts
  scaled by that team's record (`AVAIL`, `avail`, `tolOf`). Calculator grades therefore changed from the Oct 16
  launch numbers; a finder card and its calculator page give identical grades/Δ/values (verified on Goetz–Larson). Starters rank 8th or worse, or RB/WR with no healthy backup. Top 2 by gap to the
  league median. Surplus = a bench player at or above the league's median weakest starter at that position.
- **Search**: top 14 non-HC, non-waiver-level assets per team by market value (triples from the top 10).
  Shapes 1-1, 2-1, 2-2, 3-2, 3-3 (both directions). The other side's packages are sorted by `adj(tv)`, and a
  binary search keeps pairings within 20% market value (~5-9k combos per pair). Cheap pass: both
  schedule-weighted lineups must gain more than 0.15 pts/wk, plus a +0.4 bonus per top need lifted 2+ league
  spots. Dedupe by core pair per shape. Then the top 40 per shape go through `evaluateTrade()`, keeping trades
  where both grade B or better and the market gap is 25% or less.
- **Ranking**: match per team = ½ calculator grade score + ½ clamp(fit/4). Sorted by the lower team's match. A
  bigger deal is hidden if a sub-deal inside it matches better. "All" shows up to 3 of each size first, then the
  best of the rest (15 max).
- Searches take 0.2–1.6 s per pair, 1–2.5 s for all 11 partners, on Oct 16 data. Some pairs legitimately return nothing (Goetz–Conlin: both need WR).
  The empty state names the shared need.
- **Schedule previews are switched off** (`SHOW_SCHEDULE = false` in trade-finder.html, per Hunter on Oct 16):
  the per-player week chips, their legend and the "Playoff schedule: X has 2 easy…" line are built but hidden
  until the fantasy playoffs are closer. Flip the flag to true then (a few weeks out). SoS still feeds the scoring.
- Each card has a market-value meter (values per side, Fair / Leans X verdict, knob slides toward the team getting
  more; half the bar = 50% gap, green band = the 8% fair zone). Team situation pills show only on your team's panel.
- Local testing gotcha: the browser caches `trade_values.json`, so after re-running the builder, refetch it with
  `cache:'reload'` or the page silently runs on the old file (it showed "no schedule data" until refreshed).

## Six features added Oct 17 2026 (playoff race, previews, record watch, history card, trade grades, awards)

**New data and scripts**
- `data/season_2026/schedule.json` (from `fetch_espn_week.py`, committed by the weekly Action): every 2026
  regular-season game, the playoff format (weeks 15-17, 6 teams, 2 byes) and each team's division.
- `scripts/build_history_points.py` → `data/player_weeks.json` (~400 KB): every NWL roster, every week, 2022-2025,
  with NWL points and starter/bench/IR slot from ESPN box scores. Team ids are mapped per season by matching week
  1-3 scores. Checked: starters add up to the real weekly score in 810 of 816 team-weeks (the 6 misses are 2022
  week 17). **This account has no pre-2022 detail** (2018-2021 return 401, since the account wasn't a member then;
  2013-2017 return 404, archived). We don't work around ESPN's access control. An optional gitignored
  `scripts/espn_credentials_legacy.json` (cookies from an account that was a member then) adds 2018-2021.
- `scripts/build_player_highlights.py` → `data/player_week_highlights.json`: the biggest single-game player
  performances per week 2013-2025 (nflverse half-PPR from `scripts/.cache`), each with its NWL owner and
  started/benched status (2022+) or who drafted him.
- `scripts/build_trade_grades.py` → `data/trade_grades.json`: all 69 trades graded (details below).
- Rerun all three after each season. They're not in the weekly Action; 2026 needs its own team map, since
  `weekly_scores.json` has no 2026 rows. Use `scripts/espn_team_map.json` for 2026 when adding it.

**`data/trades.json` corrections.** The 13 2022 rows got real dates from ESPN's 2022 trade log (`precision:
"espn_accept"`). For trades this account wasn't in, ESPN shows only the acceptance (date and accepting team), and
the rows match one-to-one in order; the 4 Zogg trades are confirmed by player lists. Two rows had the sides swapped
(2022 Prodahl–Stover and Hagan–Goetz; every player moved the other way on ESPN's rosters) and were corrected. Open
questions for Hunter: ESPN shows **two more trades accepted by Palaia on 2022-11-05** that aren't in trades.json,
and the grader warns on **two 2025 Zogg–Conlin rows** (trades 30 and 31), where the one matched player moved the
opposite way.

**Playoff Race tab (2026 Hub; first built as "Playoff Odds", renamed per Hunter)**, `assets/js/nwl_sim.js`: 10,000 seeded-random seasons. Team mean = blend of
actual PPG and the projected lineup (trade engine `settle().pts`, scaled to the league's real scoring), with
projection weight = games left ÷ 14, clamped to 0.35-0.75. sd = `score_sd`. Seeding per Hunter: division winners
are seeds 1-3, then wild cards, with points for as the tiebreak; top 2 get byes; 3v6, 4v5, then #1 vs the lowest
remaining seed. The arrows compare with the same model before last week's games (computed in the browser; there is
no stored snapshot). The **Proj. seed** column applies the seeding rules to projected wins and points
(`NWL_SIM.projectedSeeds`), so seeds 1-12 each appear once, and the table is sorted by it. (It first showed each
team's most likely seed, which duplicated seeds and mixed in "Nth place"; Hunter asked for seeds 1-12 only.)
What-if picks lock game results. **The What-if section is archived until week 12** (`WHATIF_FROM_WEEK` in
season-2026.html, per Hunter). It reappears by itself once `schedule.json`'s `current_week` reaches 12. Checked: playoff odds sum to 6.000, byes to 2, division
titles to 3, the title to 1, wins to 84.

**Matchup previews (2026 Hub Matchups):** a "Preview" expander on undecided games, all computed: win probability
from projections, all-time H2H (playoff meetings count only when both teams finished top 6, because weeks 15-17
include consolation games), last meeting, last-3 form and power rank, top 3 projected starters to watch, and stakes
(playoff odds with a win vs. a loss, simulated when the preview is opened).

**Record watch banner (homepage + Hub)** and **This week in NWL history (homepage card + Hub Matchups strip)** live
in `assets/js/nwl_records.js`, using Hall of Fame definitions: streaks across all games and seasons, season records
regular season only, lowest score regular season only. Win/loss pace = current record + remaining games at the
manager's **all-play rate** (how often his weekly score beat every other team's), not the raw record stretched to
14 games. A plain 0-5 pace said Pfaffinger was headed for 14 losses; on his scoring it's about 11.5, and the
simulator says about 10.5. Scoring-pace items need a top-3 (or bottom-3) season. Managers in the same spot share
one sentence ("Muenchow and Goetz are both 3-2 and project to..."). Site copy refers to managers as "him"/"his"
(Hunter's preference), with "their" only when a sentence covers several. Record watch shows at most 3 items, one per manager:
season pace (PPG high/low, wins, losses), streaks within 2 of the record, projections within 15 of the
highest/lowest score, and career milestones reachable this week. It hides itself when nothing qualifies. The history
card shows the best team moment, a rotating second one, 2 player games from different seasons, each naming the manager who had him
(plain text, not bold). 2022 on: from ESPN box scores ("for Glaser" / "on Hagan's bench"). Before 2022: the manager
who drafted him ("on Larson's team"), unless ESPN's end-of-season roster (leagueHistory mRoster, the only roster
ESPN keeps for those years; `end_owner` in player_week_highlights.json) shows he finished the year elsewhere, in which
case the game is skipped, as are undrafted pre-2022 games (per Hunter). Sanity check: 55-70% of drafted players are
still with their drafter at season's end in 2013-2021, the same as the known 2022-2025 rosters (55-62%), and a trade or a
$20+ FAAB buy within 3 days of today's date in a past season.

**Trade Grades tab (Transactions):** each received player is followed from the week he actually changed rosters
(read from ESPN's weekly rosters, falling back to Tuesday-to-Monday weeks from the date) to week 17, while that
team kept him. Points over replacement each week (vs. the average of ranks 13-18 at QB/TE/HC and 31-36 at RB/WR
among rostered players, floored at 0), playoff weeks ×1.5. Grades are on the net, calibrated to the 2022-2025
spread (median |net| about 31): A+ ≥80, A ≥50, A− ≥30, B+ ≥15, B ±15, C ≥−40, D ≥−80, F. Started points are shown
but not graded; FAAB and picks are listed only. Hand-checked: Kamara 2022 for Hagan 123.5 pts over 11 weeks, Maye
2025 for Prodahl 239.6 (212.3 started). Name aliases for trades.json spellings are in the script (`ALIASES`).

**Awards page** (`pages/awards.html`, League History nav, `shared.js?v=23`): completed seasons only (a season shows
once it has a champion). Every year: Champion, Sacko, Most points, Highest score, Biggest blowout, Closest loss,
Unluckiest/Luckiest (actual vs. all-play wins), Steal/Bust/Best draft (draft_grades). 2022+: MVP (most points
started for one team, regular season), Best pickup (started points while held), Bench blunder (benched player vs.
the lowest starter at his position in a loss, flagged when it flips the result), Best/Worst trade, Most active,
Biggest FAAB splash.

Versions: `style.css?v=17`, `shared.js?v=23`, `trade_engine.js?v=2`, `nwl_sim.js?v=1`, `nwl_records.js?v=2`.

## Shotgun Counter (2026 Hub Standings tab, added Oct 20 2026)

League lingo (Hunter): a starter who scores exactly **0** is a **shotgun**, a **negative** score is a **snorkel**,
and **two zeros in one week** is a **double barrel**. Head Coaches never count. The Standings tab's "Shotgun
Counter" card lists every manager by number of weeks with a shotgun (beer icons), with double-barrel and
snorkel pills and a callout line for each (newest first). Starters hurt during their game still count but are
tagged "hurt in game".

Data: `data/season_2026/zero_starts.json` (`weeks: {week: [{manager, player, team, points, hurt}]}`), written by
`fetch_zero_starts()` in `scripts/fetch_espn_week.py` on every pull and committed by the Action. It reads ESPN
box scores (`mBoxscore`) for completed weeks, keeps saved weeks, and refetches only the latest completed week for
stat corrections. Injury flags reuse `compute_best_ball.injured_out()`. Checked against `compute_best_ball.py`'s
zero-or-negative starters for weeks 1-6: identical.

## 2026 trades in the Transaction Log, Trade Database and Trade Grades (added Oct 22 2026)

- **Detection** (`scripts/fetch_espn_transactions.py`: `detect_trades` / `write_trades`, run by the daily Action):
  ESPN's mTransactions2 only lists the items of trades that involve the account's own team (Zogg). **Since Dec 3,
  2026 the primary source is the league activity feed** (`fetch_trade_feed`: the `/communication/` endpoint with an
  `X-Fantasy-Filter` header, `filterIncludeMessageTypeIds: [244]`; each executed trade is a set of messages with
  `from`, `to` and `targetId` = playerId, negative = Head Coach), which lists every piece. The roster-diff method
  below is only the fallback, because it broke when a player moved through several teams in days (Prescott went
  Larson -> Prodahl -> Conlin; Waddle and Freiermuth were missing). Per-period roster inference (mRoster): the roster before
  the trade (with adds/drops made earlier that day applied, e.g. Conlin's same-day waiver claim of Kendrick
  Bourne) vs. the roster after, ignoring later adds by the receiving team. Draft-pick trades show as "Pick N"
  and the Trade Database adds who the pick was used on (`picks_used_on`, from the 2026 draft data).
- **FAAB is traded outside ESPN**, so it can't be detected. Add it by hand to `data/trade_extras.json`
  (season, date, manager who received it, items like "2 FAAB"); it then shows in trades.json and the log.
- `write_trades` rebuilds the season's rows in `data/trades.json` and adds `acquisition_type: "trade"` rows
  to `transactions_with_dates.json` each run.
- **Grades:** `build_history_points.py --seasons 2026` adds completed 2026 weeks to `player_weeks.json`, then
  `build_trade_grades.py` grades 2026 trades as `in_progress` (with `weeks_counted`). The tab shows "Too early
  to grade" (no completed weeks), "X leads by" / "Even so far", or "Draft picks only"; in-progress and
  pick-only trades are left out of leaderboards and the most-lopsided list until the season ends.

---

## Smaller features (Nov 2026)

**Footer "Data last updated" (Nov 5, 2026).** Every page with a `<footer>` gets a second line, "Data last updated
<time>", added by `shared.js` (`footerUpdated`): it reads `data/season_2026/standings.json`'s `updated_at` (rewritten
by every `fetch_espn_week.py` run, including the scheduled Action) and shows it in the viewer's time zone. Pages
without a footer (Pick'em admin) are skipped. Versions: `style.css?v=19`, `shared.js?v=25`.

**Commentary subpages (Nov 5, 2026).** A `commentary.json` entry may carry `subpages: [{title, href, blurb}]`; the
2026 Hub shows them as sub-tabs next to that week's recap (Recap | <title>), each loading its page with `?embed=1`
in a frame (the page hides its nav, header and footer in embed mode and posts its height to the Hub, which sizes
the frame). First use: Week 9 -> `pages/waivers-trades-2026.html`
(a static snapshot through Nov 4 waivers: FAAB ledger and bid accuracy, team-by-team best/worst pickups, trade grades,
trade offers; generated outside the repo, not refreshed by the Action).

### Schedule swap (Nov 19 2026)
`assets/js/schedule_swap.js` computes and draws every manager's record with each other manager's schedule (the
weeks a schedule's owner played that team, the team plays the league median instead: a win if he beat that week's
median score, per Hunter Nov 19; ties count half). It's used by the 2026 Schedule Swap page
(`pages/schedule-swap-2026.html`: `?through=10` is the Week 11 commentary sub-tab; without `through` it's the final
regular-season version with findings cards, the Week 16 sub-tab) and by the Hall of Fame Seasons tab,
which shows a Schedule swap section for every past season's regular season, with findings cards (best and worst
possible schedule, luckiest and unluckiest, hardest and easiest schedule). A League median row plays a team that scores
the week's median score on every schedule (a neutral difficulty check). Nothing is precomputed; both read the
existing matchup data.
