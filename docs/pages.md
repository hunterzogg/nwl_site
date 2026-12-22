# NWL Site — Page notes

Split out of HANDOFF.md (Dec 2026). Detailed notes per page, including Pick'em's build and its prop batches.

## Pages

### index.html ✅
Scorebug showing 3 stats (seasons, total points scored all-time, matchups), a distinct amber "2026 Hub" banner linking to the current-season hub, nav cards to all 6 historical-archive sections, NWL shield logo via `.hero-logo`. Logo sizing has been tuned back and forth across sessions — see the Design System section above for current sizes (nav logo `88px`, hero logo `clamp(260px, 42vw, 420px)`), both scaled back down this session after growing too large in an earlier one. Subtitle copy is deliberately grand ("Thirteen years of rivalries, dynasties, and legendary collapses...") rather than utilitarian. A prominent blue "Run a Mock Draft" CTA button (`.hero-cta`) sits directly below the scorebug stats row, linking to `pages/mock-draft.html`.

### season-2026.html ✅
The current-season hub — visually separate from the historical archive (see Phase 2 section below for the full design rationale). Four tabs: Matchups, Standings, Power Rankings, Commentary. Reads from `data/season_2026/*.json`, populated by `scripts/fetch_espn_week.py`. Empty states everywhere until the season starts.

**Real bug found and fixed once the season actually started (Week 1/2 catch-up session)**:
`cmd_fetch_week()` only ever built `matchups.json`'s entry for the single "current" week each run
(`m.get("matchupPeriodId") != week: continue`) - so once ESPN's `scoringPeriodId` advanced past a
week, that week's entry was frozen forever at whatever it looked like the last time it *was*
current (in Week 1's case, literally 0-0/UNDECIDED, since that first run happened before kickoff).
Meanwhile `standings.json` and the power-rankings computation were both already correct, since
they read the live full-season `schedule` response directly rather than the frozen file - only
matchups.json (i.e. the actual box scores shown on the Matchups tab) was stuck. Fixed by rebuilding
every played-or-current week's entry from that same schedule response on every run (ESPN's
`mMatchupScore` view already returns final scores for completed weeks in one call - the old code
was just throwing that away by filtering to the current week only). Also skips fetching live
projections for weeks that already have a real winner (moot once a week's decided). One-time manual
fix needed too: Week 1's `power_rankings.json` entry had been permanently stuck at `rankings: []`
(computed the one time it ran, pre-kickoff, before `_ensure_stub`'s "don't clobber an existing
entry" guard locked it in) - recomputed by hand via `compute_power_rankings()` for weeks 1 and 2
(week 2 needed a recompute too, since its `trend` arrows had been comparing against that empty
Week 1 baseline the whole time). Week 3's already-existing entry didn't need touching - its
`rank` values (the only thing a later week's trend calc actually reads from a prior entry) were
never affected by the bug, only Week 1's were.

**New script: `scripts/fetch_espn_transactions.py`** - free agent/waiver acquisitions weren't
being pulled at all before this session (only draft picks and, from prior seasons, spreadsheet-
extracted history). ESPN's `mTransactions2` view doesn't return the whole season in one call the
way `mMatchupScore` does for matchups - passing `scoringPeriodId` returns a rolling window of
transactions *around* that period, with real gaps if you only ever ask for the current week - so
this script queries every `scoringPeriodId` from 0 through the current week and merges by
transaction id for full coverage, then keeps only `status: EXECUTED` + `type: WAIVER/FREEAGENT`
(actual successful pickups). Writes into `data/transactions_with_dates.json` under `season:
"2026"` - the exact same file/schema the 2013-2025 archive already uses - so `pages/transactions.html`'s
existing Transaction Log tab and season filter picked up 2026 data with zero site code changes.
Head Coach picks resolve via ESPN's synthetic negative player IDs (`-(14000 + proTeamId)`,
confirmed against the real HC entries already in `rosters.json`) rather than an API call. Now
wired into `.github/workflows/weekly-espn-update.yml` alongside the other two pulls, so it stays
current automatically going forward.

**Losing bids added (later follow-up, "the offers report")**: ESPN doesn't have a dedicated
won/lost report - what it returns is every individual claim transaction, and a losing bid is its
own transaction with a real `bidAmount` and a status of `FAILED_INVALIDPLAYERSOURCE` or
`FAILED_PLAYERALREADYDROPPED` (ESPN's two ways of saying someone else got there first).
`find_losing_bids()` in `fetch_espn_transactions.py` groups every `WAIVER`-type transaction (any
status) by the player being added; where 2+ different teams went after the same player, the
`EXECUTED` one is the winner and every non-zero-dollar `FAILED` one from a different team is a
real competing bid, written with `bid_outcome: "lost"` - excludes `FAILED_ROSTERLIMIT` (a
roster-mechanics failure, not a competition) and zero-dollar fails (stale claims, not real money on
the table). `pages/transactions.html`'s existing losers-nest-under-winner-on-exact-date-match
display logic (already built for the historical archive) picked this up with zero site changes -
first real multi-bidder war surfaced was Tyler Shough (Ainsworth won at $56 over four other bids
totaling $81 more). **Important formatting note**: `transactions_with_dates.json`
has always been stored as compact single-line JSON (unlike the pretty-printed `season_2026/*.json`
files) - the script uses `separators=(", ", ": ")` on write specifically to match that, since a
plain `indent=2` dump reformats all 1800+ existing historical rows and turns a 61-row append into
a 19,000-line diff. Match this convention if this file is ever touched by another script.

**Power rankings trend now shows spots moved, not just up/down/same (added same-thread follow-up
session)**: `compute_power_rankings()` in `fetch_espn_week.py` now returns a numeric `delta`
alongside `trend` (positive = moved up that many spots since the last published week, 0 for a
manager's first-ever ranked week - same as "no movement"). `season-2026.html`'s `trendLabel()`
renders it as `▲3`/`▼2`/`—`, and appends 🔥 for any swing bigger than +2 or ❄️ for bigger than -2 -
exactly ±2 gets no emoji. Existing Week 1/2/3 `power_rankings.json` entries were recomputed to
backfill the new field (Zogg's Week 1→2 jump was +6, the biggest swing so far).

**Rank by Week chart (Dec 2026)**: `renderPowerTrend()` draws every published week above the ranking
cards, so it picks up each new week when the rankings are published. The latest top four start
highlighted and chips toggle teams.

**Power rankings restyled as stacked bullet stats + strength-of-schedule rank added (later
follow-up)**: per explicit request, the single `blurb` string (e.g. "2-0 actual (1.9 expected
wins) · 141.9 PPG · last 2: 2.0-0.0, 141.9 PPG") was replaced with structured per-manager fields -
`record_actual`, `expected_wins`, `ppg`, `recent_games`/`recent_record`/`recent_ppg`, and a new
`sos_rank`/`sos_total` - rendered by `season-2026.html` as a `.rank-stats` `<ul>`, one stat per
line, instead of one middot-separated line. Record strings use Python's `:g` format (not a fixed
decimal count) so a clean record reads "2-0" while a tie-affected one still shows "1.5-0.5" rather
than always forcing a decimal - this is also what fixed the earlier "2.0-0.0" recent-record
formatting per explicit feedback. **Strength of schedule** is new: each manager's opponents' own
season PPG (not that single game's score - their full-season scoring average), averaged and
ranked 1 (toughest slate so far) to 12 (easiest) against the field - computed in
`compute_power_rankings()` from a new `opponents` map built alongside the existing `results`/
`by_week` tracking, display-only (doesn't feed the composite score). Real early finding: Larson's
2-0 start ranks 12th/12 (easiest) strength of schedule, which is exactly why the power rankings
already had them 3rd rather than 1st despite being unbeaten - the new field makes that visible
instead of implicit in the composite math. `blurb` was removed entirely (all three
weeks' entries recomputed to backfill the new fields) rather than kept alongside the new ones.
**SoS refined (later session, Week 4)**: Hunter noticed SoS didn't line up with points against.
That's by design, since SoS measures opponent quality while PA measures what opponents actually
scored against you. But there was a real flaw: each opponent's PPG included the game against the
manager being rated, so SoS partly re-measured that manager's own PA (a third of it after 3
weeks). Each opponent's rating now excludes their game(s) against that manager, falling back to
the full PPG when the head-to-head is their only game (week 1). All published weeks' `sos_rank`
values were backfilled, with nothing else in those entries touched. The Larson 12th/12 finding
above no longer holds: with the head-to-head excluded they were 8th after Week 2 and are 1st
(toughest) after Week 3. SoS is still opponents played so far only, not the remaining schedule.

**"Same" rank now shows how many weeks running (later follow-up)**: per explicit request, a
manager whose rank hasn't moved shows how many consecutive published weeks they've held it (e.g.
"— 2 wks") instead of just a bare dash. New `rank_streak` field in `compute_power_rankings()` -
carries forward the prior week's own `rank_streak` (+1) when `trend == "same"`, resets to 1 the
moment the rank actually moves (or on a manager's first-ever ranked week) - same carry-forward
pattern as `delta`/`trend` already use against `prev_rankings`. `trendLabel()` in
`season-2026.html` renders it only in the no-movement case; the ▲/▼ arrow cases are unchanged.
`.rank-trend`'s fixed width bumped 38px -> 64px to fit "— N wks" without wrapping. All three
weeks' entries recomputed again to backfill it (Ainsworth/Glaser have both held their spot for all
3 weeks so far; Larson took over 3rd in Week 2 and has held it since).

**New tab: "Brian's Fun Facts" (added same session)** - a fifth tab next to Commentary, reading
`data/season_2026/fun_facts.json`. Same review/publish pattern as commentary/power rankings
(`published: false/true` per week) but a different shape - each week is a `facts` array of
`{label, headline, num, sub, tone, wide}` cards rather than free-text title/body, rendered in a
2-column grid (`.fact-grid`/`.fact-card`) that collapses to 1 column on mobile. `headline` is a
template string with a literal `{{num}}` placeholder the JS replaces with a styled
`<span class="num">` - lets one card highlight a number mid-sentence ("Ainsworth by 165.56")
without embedding raw HTML in the JSON. `tone` (`hot`/`cold`/`green`/`red`/none) colors that
number using the same palette as everywhere else on the site (`--live-bright` amber for hot,
`--blue-bright` for cold, `--red`, and the same green literal `rank-trend.up` already uses).
`wide: true` spans both grid columns for a card that needs more room. No script writes this file
yet (unlike matchups/standings/rosters) - it's hand-authored per week, same as commentary.

**Week-numbering convention standardized (Week 4 onward)**: updates happen on Tuesdays, and power
rankings, commentary, and Fun Facts are all labeled with the *upcoming* week while recapping the
week just played. For example, the "Week 4" entries recap Week 3 and can end with a short Week 4
preview. Power rankings already worked this way, since the script labels them with ESPN's current
scoring period. Commentary and Fun Facts now match. Weeks 1-2 (published earlier, each recapping
its own week) were left as they are. The unused empty Week 3 commentary stub was removed, so the
Week 3 recap lives under Week 4. The commentary tone is a funny recap grounded in league history
(see the weekly-espn-update skill's step 3 for the ESPN box-score call that supplies player-level
detail).

**Matchup history rebuilt from ESPN (same session)**: Hunter caught a Fun Facts claim that Larson
started 2022 at 3-0. They actually started 2-1: ESPN has Larson losing Week 3 to Goetz,
98.52-93.70. The root cause was that most 2013-2022 rows in `data/matchup_results.json` were
`source: "inferred"`, meaning the scores were real but the opponent pairings were reconstructed,
and 110 of those pairings (or winners) were wrong, plus one 2022 game was missing entirely. ESPN's
API returns the real schedule for every season back to 2013:
`/apis/v3/games/ffl/seasons/<year>/segments/0/leagues/39276?view=mMatchupScore&view=mTeam`, with
the same cookie auth as `fetch_espn_week.py`. Team IDs changed hands over the years, so the
rebuild mapped them to managers per season by matching scores against `weekly_scores.json`; all
13 seasons mapped with no ambiguity.
- `matchup_results.json` is now 1,273 rows, all `source: "espn"`, and stores **exact decimal
  scores** (e.g. `"98.52"`) instead of the old truncated whole numbers, so close games and ties
  are no longer distorted by rounding. The real ties (4 ever, all in 2013-14) list the home team
  as `winner`, same as the prior convention of counting them as a W/L pair.
- `weekly_scores.json`: 49 manager-weeks were aligned to ESPN's final scores. They were a mix of
  workbook typos (e.g. 2019 Stover 110.5 vs. the real 100.5) and small late stat corrections.
- `scorigami_combos.json` was regenerated with the same algorithm (whole-number bins, truncated),
  which was verified to reproduce the old file exactly from the old data before being re-run.
- `team_seasons_regular.json`'s `opp_ppg` already matched ESPN to within about 0.1 (it came from
  the workbook, not the inferred pairings), so it was left untouched. The same goes for the
  `ppg`/`total_points` aggregates, which differ only by the handful of corrected weekly scores.
- `hall-of-fame.html`'s "Closest game" now skips exact ties, since with decimal scores the
  closest game would otherwise always be one of the 4 real ties shown as "X over Y".
- Published Week 1 commentary and Week 2 Fun Facts were corrected: the old Week 1-2 margin record
  was Muenchow's 67.98-point win over Stover (2022), not Pfaffinger's over Conlin (2015), and
  historical 2-0 starts were 39 (5 champions), not 37 (4 champions), with Palaia leading at 7.

**Commentary visuals + best-ball section (Week 5).** `commentary.json` entries can now carry an
optional `visuals` array (`table` or `bar`, plain HTML/CSS, no chart library), placed inline by a
body paragraph that is exactly `{{visual:<id>}}`. See `commentaryBodyHTML()`/
`commentaryVisualHTML()` in `season-2026.html` and the weekly-espn-update skill's step 3 for the
shape. The body now renders as `<p>` per blank-line-separated paragraph instead of one
`white-space: pre-wrap` block (older entries look the same). Week 5 added a recurring best-ball
table: optimal lineup vs. optimal lineup, with flipped records highlighted. Same pass: power-ranking
cards dropped "actual" after the record and "of 12" after the SoS rank, and the manager name is now larger with the rank-change arrow/emoji shown small beside it (it used to be its own column). Later the same day: the SoS label became "(1st = hardest, 12th = easiest)", and a new
**Remaining SoS** line was added (`remaining_sos_rank`/`remaining_games` from `compute_power_rankings()`:
unplayed regular-season opponents rated by their full season PPG to date, 1 = hardest). It was backfilled for
Week 5 only; earlier weeks hide the line, since their "remaining" schedule can't be recomputed after the fact.

**Week 6 Pick'em corrections (Oct 16): voided props and the `void:` pick convention.**
- **Prop 68** (does Hagan start Purdy) was voided because Jalen Hurts is out. Its 6 picks were deleted and
  the question set `published=false`; it stays in the table for the record.
- **Prop 69** (trade in Week 6): the league's first 2026 player trade was accepted Wed Oct 14 at 19:44:53 UTC
  (ESPN `TRADE_ACCEPT`, Palaia). The prop's `lock_at` was moved back to that moment, and it was graded Yes.
  Picks submitted after it (Muenchow, Stover, Palaia) were rewritten to `choice = 'void:' || choice`, so they
  can never equal `correct_option` and score 0, but the original answer is still in the row.
- Caveat: a resubmit refreshes `submitted_at` on every pick in the batch, so "submitted after" means the last save.
- Reuse the `void:` prefix to zero out specific picks without deleting them.

**Injury rule for bench criticism + `scripts/compute_best_ball.py` (Week 6).** *(Updated Oct 20: best ball no longer locks injured starters in. It's pure hindsight, per Hunter; `--lock-injured` keeps the old behavior. The no-criticism rule still applies to commentary. Play-by-play team codes are aliased in `PBP_TEAM` (WAS→WSH, LA→LAR, JAC→JAX): Washington injuries were never detected before, which missed Terry McLaurin in Week 6 and Jayden Daniels in Week 2.)* Commentary never
suggests a team should have started a worse player over one who got hurt during the game. The
new read-only `scripts/compute_best_ball.py` locks mid-game-injured starters into the optimal
lineup, detected from ESPN NFL play-by-play. It also prints zero-point starters and started-HC
wins for Pick'em grading. Applying the rule corrected the published Week 5 recap: it dropped a
Saquon Barkley (hurt mid-game) bench line, Prodahl's Week 4 optimal went from 139.06 to 135.56 and
their bench miss from 47.28 to 43.78 (Ja'Marr Chase was hurt), and bench-points-left values were
recomputed. No best-ball record changed.

**Projected lines use each team's best possible projected lineup (Week 6).** Before this change,
`fetch_projected_points()` in `fetch_espn_week.py` summed ESPN projections for the lineup currently
set. On the Tuesday the update runs, most lineups still have bye-week and injured starters, so the
lines were nonsense (Week 6 had Pfaffinger projected at 46.9 and a 45.5-point spread). It now fills
the starting slots optimally from every non-IR player's ESPN weekly projection, using the shared
`optimal_lineup()`/`starting_slots()` helpers, which now live in `fetch_espn_week.py`; the best-ball
script imports them from there. The Week 6 lines moved a lot: Muenchow by 26 became Ainsworth by 9.5.

**Bye-week holes are filled with the top free agent (Week 8, per Hunter).** If a team can't cover a
starting slot from its roster (every eligible player projects to exactly 0, i.e. bye or OUT, or there's
no eligible player at all), `fetch_projected_points()` adds the best-projected available free agent for
that slot (`fetch_free_agent_projections()`: FREEAGENT + WAIVERS, top 300 by % owned, starting positions
and HC). Rostered backups always come first, however low their projection, and a negative projection (a
Head Coach expected to lose) still counts as a real start. Each team picks independently, so several
teams can lean on the same free agent (in Week 8 three teams used the Bengals coach). The script prints a
`projected line: team N has no X to start, using free agent ...` line for each fill. First run: Hagan had
no QB behind Brock Purdy (49ers bye), and Geno Smith's 18.5 took Palaia's spread from 30.5 to 12.

**Weekly 3-point longshot prop (from Week 8, per Hunter).** Every weekly Pick'em batch gets one
`points = 3` prop that's hard for everyone to hit but not impossible, roughly a 5-15% chance whichever
answer a manager picks. A one-sided `this_or_that` doesn't qualify, since anyone can take the safe side.
Week 8's (#84) is a `number_guess` on the game of the week's combined score. Hunter widened its window from
±2 to ±5, so `questions` got a nullable `tolerance` column (null = the old ±2): `api/leaderboard.js` grades with
`COALESCE(q.tolerance, 2)`, `api/questions.js` returns it, and `pickem.js` shows "within ±N counts" and grades
the card with it. At ±5 a perfect guess hits about 14% of the time (2026 game totals have an SD of about 29).
**Closest-guess bonus** (Hunter, Oct 27): `questions.closest_bonus` (nullable int) gives the closest
`number_guess` pick(s) that many extra points, whether or not they're inside the tolerance. `api/leaderboard.js`
works out each question's smallest miss in a `closest` CTE and adds the bonus to every pick that matches it (ties
all get it); `api/questions.js` returns `closest_bonus` and, once graded, `closest_diff`, which `pickem.js` uses to
show "closest guess" on the card. #84 is the first, with 1.
**Each week's longshot has to be a different question** (Hunter, Oct 27): the skill's "Weekly Pick'em props" section has the
query that lists earlier longshots and a table of candidate stats with measured spreads, windows and hit rates, plus
a "Used" column to keep current.

**Draft Analysis folded into League History → Draft.** `pages/draft-analysis.html` is now a
redirect to `draft.html#a26-grades`. Its five tabs are a labeled "2026 Draft" tab row on
`draft.html` (`a26-*` tab ids, `.a26`-scoped CSS), with the JS moved to
`assets/js/draft_analysis_2026.js` (an IIFE exposing only `initDraftAnalysis2026`, because draft.html
already has top-level `draftGrades`/`gradeBadge`/`renderGrades`). `draft.html` tabs can now be deep-linked by
hash. The nav's In Season group is now 2026 Hub / Pick'em / Trade Tools (`shared.js?v=17`).

### hall-of-fame.html ✅ (formerly lookup.html)
Three tabs: League Records (single-game, season, streaks), Head-to-Head (pick 2 managers → full matchup history), Seasons (weekly scores + standings + a top-3/last-place header, per year). Career Stats tab removed — moved to Managers page. Seasons tab shows two weekly-score tables — Regular Season and Playoffs (playoff weeks/managers vary correctly by era) — and standings grouped by division, sorted by wins.

**More all-time records (Oct 20 2026).** The League Records tab went from 11 to 31 record cards (same `recordCard()` top-5 style):
- **Single game:** most points in a loss, fewest points in a win (regular season), and the highest- and lowest-scoring games (combined, lowest regular season only).
- **Season:** most and fewest points against, plus unluckiest and luckiest season (actual wins minus all-play expected wins).
- **New Career section:**
  - playoff trips (top-6 finish), title-game trips (top 2), runner-up finishes (Palaia 5)
  - longest playoff streak (Palaia 8, 2017-24) and drought
  - most Sackos (Glaser 3: 2018, 2020, 2024)
  - most 150-point games
- **New Rivalries section (12+ games):** most lopsided and most even.
- **New Player games section** (from `player_weeks.json`, 2022 on, loaded after the other cards): biggest game started, biggest game benched, most points started in a season.

History only (2013-2025); 2026 games aren't in these files until the season is archived.

### managers.html ✅
One card per manager (13 total), click to expand. Tenure + season count computed dynamically (no hardcoded dates). Former managers (Stowe, 2013-2016) get a badge and sort last. Expanded view shows: career stats (titles, sackos, W-L record, career/playoff PPG, playoff trips — trips only count top-6 finishes), full team name history (all 13 managers, extracted from All Time Team Ranks), Favorite Players (highest total roster-appearance count across draft + waiver/FA + trades — not draft capital), top 5 waiver/FA pickups by FAAB bid, 5 most recent trade acquisitions. Profile picture support via `assets/img/managers/{name}.jpg` (falls back to colored initials circle, no photos added yet). **Favorite NFL team is still empty for everyone** — not in NWL_Master.xlsx anywhere, hand-edit `data/manager_profiles.json` to add it.

### scorigami.html ✅
SVG scatter grid of every unique winning × losing score combo in league history (no filtering). Loads one zoom step in from a pure fit-to-viewport calculation (`computeFitCellSize()`) — true fit makes the squares nearly invisible, so it opens slightly closer while still showing the whole grid with minimal scrolling, with zoom in/out buttons + slider + "Fit to Screen" reset (which snaps back to the true fit size) for finding a specific score. Winning-score (top) and losing-score (left) axis labels stay pinned via CSS sticky while panning at any zoom level. Hover/tap tooltip: count + most recent occurrence. Stat strip: unique scores, happened once, most common, highest combined.

### rankings.html ✅ (renamed "Team Rankings" in nav)
Per-team-season rankings (not career averages). Regular season and playoffs in separate tabs. Three sort toggles: Adjusted PPG, Raw PPG, and Opponent PPG (Regular Season tab only — no opponent-PPG source data for playoffs). Each row shows only the PPG metric currently being sorted by (not all of Adj/Raw/Opp at once — switch the sort to see a different one), plus rank/manager/season; the Games-played column was removed entirely as of this session (it wasn't part of any ranking anyway). Playoffs tab has a "Reg. Rank − Playoff Rank" column (fixed rank, unaffected by the current filter/sort) — green when the playoff rank beat the regular-season rank, red when it didn't. Manager filter + season filter on each tab. Rank column always shows the manager-season's true rank against the full unfiltered population, not a re-rank of the filtered subset. Both tables switch to stacked cards on mobile (see Design System → Responsive tables).

### draft.html ✅
All eight tabs' tables switch to stacked cards on mobile (see Design System → Responsive tables).
Eight tabs:
- **Draft Board**: filterable by season, manager, position, NFL team, player name search. NFL teams capitalized. Positions color-coded.
- **Round 1-3 Strategy**: filterable by manager and year (defaults to most recent). Shows finish column for each season. Summary table of strategy effectiveness (uses, avg finish, championships, sackos). Position combos shown as e.g. `RB/RB/WR` (not `RB - RB - WR`) so they fit on one line.
- **Draft Slot Analysis**: avg PPG, avg finish, championships, sackos by draft position. Sourced from Mgr Summary A84 (authoritative). Best avg PPG highlighted green, worst highlighted red.
- **Draft Grades**: every QB/RB/WR/TE pick since 2013 graded — see `scripts/build_draft_grades.py` docstring for the raw-data half of the methodology (nflverse half-PPR sourcing, name-matching, position draft rank vs. finish rank). The letter grade itself blends two equally-weighted, z-scored signals computed client-side in `draft.html`: **value** (normalized diff between position draft rank and position finish rank — e.g. the 3rd WR taken in our draft is WR3, compared against where that player actually finished league-wide that season by half-PPR points) and **production** (that player's raw finish percentile at the position that season, regardless of draft slot — added so a pick like "drafted RB1, finished RB3" grades well instead of mediocre just because of a small negative rank diff; a top-3 RB season is exactly what an RB1 pick is for). Both signals are z-scored across all picks before blending so they carry comparable weight, then the blended composite is curved into a percentile-based letter grade (A+ through F) — a "Value Score" (0–100, the percentile) is shown instead of the raw composite since the raw number is systematically negative for everyone (our draft pool is much smaller than the full NFL positional pool, a scale artifact, not a bug). The methodology box on the page is collapsed to a two-sentence summary by default with a "Show full methodology" `<details>` toggle for the rest. Manager Draft Rankings leaderboard at the top, ranked by overall Value Score, each row expandable (click) to show that manager's season-by-season grades with a grade-distribution chip row (e.g. `5A 4B 3C 1D`) explaining how the seasons rolled up — each season row is itself expandable inline to a "how you got this grade" line (picks graded → grade mix → Value Score → letter grade) plus the full pick-by-pick table. "Every Draft, Graded" below is a flat table of the same manager-seasons (no manager filter — the leaderboard above already serves that), defaults to the most recent season, sorted descending by Value Score; clicking a row expands the identical pick-by-pick breakdown inline directly beneath that row (not in a separate section). About 1.4% of picks had no matching stat line that season (real season-ending injuries/suspensions/holdouts, verified by hand) and are correctly scored as full busts.
- **Handcuffs** (added new session, see below).
- **Mid/Late WRs** (added new session, see below).
- **TE Analysis** (added new session, see below; tab originally shipped as "TEs", renamed per follow-up feedback).
- **QB Analysis** (added new session, see below).

**Handcuffs tab (added new session)** — started as a one-off analysis requested outside the site
(published as a standalone Artifact first, then explicitly asked to be added as a live tab). Shows
every time a manager drafted a 2nd RB from the same NFL team as an RB already on their board, in the
same draft, and how often that handcuff pick actually paid off. Lives on `draft.html` rather than
`draft-analysis.html` because it's a historical, all-years analysis (2013-2025) — `draft-analysis.html`
is scoped to the current 2026 draft only.

Reuses `picks` and `draftGrades`, both already loaded client-side for the Draft Board/Draft Grades
tabs — no new data fetch or script for the historical side. `computeHandcuffEvents()`: groups each
manager's RB picks per season by `player_nfl_team`; for any team with 2+ RBs drafted, the earliest
by `overall_pick` is "the lead back" and every later one is a handcuff pick, joined to `draftGrades`
on `(season, manager, player)` for that season's `half_ppr_points`/`position_finish_rank`. Outcome
tiers are a plain points cutoff, not a value-over-ADP grade: **Meaningful** (100+ half-PPR points,
roughly flex-caliber across a season), **Marginal** (50–99), **Bust** (under 50).

Layout: a 4-tile stat strip (total picks, meaningful hit rate among graded picks, best/worst single
pick by points), two full callout cards below it naming the actual best/worst pick (manager, season,
round, which lead RB it was drafted behind — added in a same-session follow-up since the stat strip
alone named the player/points but not which manager made the pick), a stacked-bar leaderboard by
manager (sorted by total handcuff picks), manager/year filter dropdowns (matching the Round 1-3
Strategy tab's `controls-row` pattern) above the full pick table (newest season first, same
`table-wide`/`table-cards` responsive pattern as the other tabs), and a collapsed-by-default
methodology box. Colors reuse the site's existing green/amber/red convention (same hexes as the
A/D/F draft-grade colors) rather than introducing a new palette.

**2026 picks (added same session, follow-up)** — the current season's draft lives in a differently-
shaped file (`season_2026/draft_grades_2026.json`'s `managers[].picks[]`, fetched separately via
`loadDataSafe` since `draft.html` otherwise only reads the historical `draft_picks.json`/
`draft_grades.json`) and has no `half_ppr_points` yet since the season hasn't been played.
`normalized2026RbPicks()` flattens that structure to the same shape as a historical `picks` row so
it merges into the identical grouping/join logic. A handcuff pick with no matched grade record is
only skipped when it's from a *past* season (real missing data, unchanged behavior); for the
*current* season it's kept with `tier: 'pending'`, points/finish rendered as em-dashes and a "Season
not started" note — it counts toward each manager's total in the stat strip and leaderboard (a 4th
gray segment) but not toward the meaningful/marginal/bust rate, since there's no stat line yet to
grade it on. 5 real 2026 handcuff pairs exist already (e.g. Goetz has both Jahmyr Gibbs and Isiah
Pacheco, both DET) — all-time total is 47 (42 graded + 5 pending).

**Manager/year filters (same follow-up)** — `handcuffEvents` is now a module-level array computed
once by `renderHandcuffs()`; the two new filter selects call `renderHandcuffTable()` on change,
which re-filters and re-renders only the `#handcuffTableWrap` table — the stat strip/callouts/
leaderboard above it intentionally still reflect *all* picks regardless of the table's filter state.

Verified live in-browser: totals (47 total, 5 pending / 12 of 42 graded scored meaningfully / best=
Bucky Irving 220.9 pts RB14 / worst=Jeremy McNichols 0.0 pts RB160) match a manual data check, year
filter isolates the 5 pending 2026 picks, manager filter shows Goetz's 7 historical + 1 pending pick
in one list, leaderboard segment widths sum correctly per manager, all other Draft History tabs
still work, no console errors.

**Doubling Up, round-timing analysis, and a real data-error fix (same session, follow-up)** —
- **"Doubling Up: 2+ Handcuffs in One Draft"** — a manager drafting 2 handcuff picks (different NFL
  teams) in the same draft is a distinct, rarer pattern from the career totals in the leaderboard,
  so it gets its own small section (`handcuffDoubleUpHTML()`). Happened 3 times ever: 2016 Goetz,
  2020 Palaia, 2026 Conlin (pending). No manager has ever done it 3+ times in one draft. Initially
  built as three large padded callout cards; per explicit follow-up feedback ("takes up too much
  page space") compacted into one bordered box with dense single-line rows instead - same
  information, far less vertical space.
- **Real bug caught while building this**: analyzing "what round do handcuffs get drafted"
  surfaced a Rod Smith (2018, Larson, behind Ezekiel Elliott) pick tagged round 5 - but his
  `overall_pick` of 172 only makes sense as a round 15 pick in a 12-team draft
  ((172-1)/12 = round 15, not round 5). Flagged to Hunter, who confirmed and fixed it in the
  source workbook's Player Draft History sheet; patched `data/draft_picks.json` and
  `data/draft_grades.json` to match (round field only - overall_pick and every derived stat were
  already correct). No other data file references this pick. Everything on this tab (and Round 1-3
  Strategy / Draft Slot Analysis / Draft Grades) computes live client-side from these two files, so
  the fix propagated automatically with no other code changes needed.
- **"When To Draft Your Handcuff"** (`handcuffTimingHTML()`/`handcuffTimingStats()`) - a
  hit-rate-by-round-range breakdown (average round drafted overall lives in the stat strip's "Avg
  Round Drafted" tile instead, not repeated here). Individual rounds have too few picks each to
  compare (some rounds have n=1), so rounds are bucketed. After the Rod Smith fix, no handcuff has
  ever gone before round 7, so buckets are **Early (Rd 7-9)**, **Rd 10-11**, **Rd 12-13**, **Late
  (Rd 14-18)** - re-grouped from an initial 3-bucket Early/Mid/Late split per explicit feedback,
  since the flat "Mid (Rd 10-13)" bucket held 66% of all picks and was averaging away real
  variation: split apart, Rd 10-11 hits 20% of the time vs. Rd 12-13's 55% - a genuinely different
  signal the merged bucket was hiding. Each bucket row shows its own `n=` count directly, and a
  header row labels the columns "Hit Rate"/"N" so the % is unambiguous - both added per explicit
  feedback that the original version buried sample sizes in a small caveat sentence and never
  labeled what the % actually meant. The section originally opened with an explanatory paragraph
  (avg round, best-bucket callout, hit-rate definition) - removed per explicit follow-up feedback
  once the header row/column labels already conveyed the same thing, so it was just repeating
  what the chart itself now shows. Current numbers: Early n=6 (33%), Rd 10-11 n=15 (20%), Rd 12-13
  n=11 (55%, the best range), Late n=10 (10%).
- **Stat-strip decluttered**: the Best/Worst point tiles were dropped (duplicated the green/red
  callout cards below, which already name the same picks with more context) and replaced with Avg
  Round Drafted and Best Hit Rate Range, so the freed grid slots show new information instead of
  sitting empty.

Verified live in-browser throughout: Rod Smith round updates from 5 to 15 and correctly reclassifies
from the Early to Late bucket, all bucket math/stat-strip numbers match a manual recompute, Doubling
Up renders as one compact box, no regressions on the other four Draft History tabs, no console
errors. (Caught one non-issue while testing: the dev-server browser tab cached the pre-fix JSON
after editing the file on disk - confirmed via `curl` and a `cache:'reload'` fetch that the file and
server were correct; a real page load/deploy is unaffected, this was purely a local testing
artifact.)

**Explanatory paragraph removed + Round column added (same session, follow-up)** — the "When To
Draft Your Handcuff" section originally opened with a paragraph restating avg round/best-bucket/
hit-rate-definition; removed per explicit feedback once the header row's "Hit Rate"/"N" column
labels already conveyed the same thing (the now-unused `avgHitRound` computation was dropped from
`handcuffTimingStats()` too). Separately, "Every Handcuff Pick" gained a dedicated **Round** column
(desktop table) / "Drafted Round X" line (mobile cards) showing when the handcuff itself was
drafted - previously only a small inline superscript next to its name on desktop, missing entirely
on mobile.

**Mid/Late WRs tab (added new session)** — same origin story as Handcuffs: started as a one-off
analysis published as a standalone Artifact first ("do some analysis on when in the draft WRs were
drafted, similar to the handcuff analysis"), then added as a live tab. Shows every WR drafted
**round 6 or later** since 2013 - round 1-5 WRs are excluded on purpose, since those are the true
WR1/WR2 targets, a different question than "does a WR I got as depth/upside pan out." 557 graded
picks (plus 43 pending 2026 picks, same Pending-tier treatment as Handcuffs - see below).

Structurally a near-clone of the Handcuffs tab, reusing `picks`/`draftGrades`/`draftGrades2026`
already loaded above (no new data fetch): a 4-tile stat strip, a hit-rate-by-round-range breakdown
(`latewrTimingHTML()`), a by-manager leaderboard (`latewrLeaderboardHTML()`), and a collapsed
methodology box - all reusing the Handcuffs tab's existing `hc-timing-*`/`hc-lb-*`/`hc-callouts`/
`hc-double-box` CSS rather than duplicating it. One real difference: **outcome tiers are
recalibrated for WR scoring specifically** (140+ = Meaningful, 70-139 = Marginal, under 70 = Bust),
not reused from the Handcuffs tab's RB-based 100/50 cutoffs - WRs score meaningfully more than RBs
at a comparable draft-relevance tier (a league-average WR36/flex-caliber finish is worth ~143
half-PPR pts, vs. the RB equivalent's much lower bar). Round buckets are Rd 6-8 / Rd 9-11 / Rd 12-14
/ Rd 15-18 (roughly even-sized, n=114 to n=193). Current numbers: Rd 6-8 has by far the best hit
rate (48%, more than double every later range); rounds 9 onward are all roughly the same (~19-21%) -
once you're past round 8 there's no real timing edge left to chase.

The other real difference: **no full pick table**. At 557+ rows a table the size of Handcuffs' would
dominate the page, so it's replaced with a **Best & Worst Picks** section (`latewrBestWorstHTML()`)
- top 10 by points each way, in a new two-column `wr-pick-*` list style (no existing pattern on the
page fit a dense ranked list like this). Best ever: Deebo Samuel Sr. (Goetz, 2021, Round 8, 300.5
pts, finished WR2). Worst: John Ross (Glaser, 2017, Round 13, -0.8 pts, finished dead last of 214).

**A real bug caught and fixed while building this**: the original standalone Artifact's timing bars
used `hc-timing-*` classes copy-pasted from the live Handcuffs tab's markup, but that Artifact's own
stylesheet only defined plain `timing-*` (no prefix) - so the bars silently rendered as nothing, no
console error. Caught by the user testing the Artifact directly ("that is not displaying the gauge
bar chart for me"). Fixed in both the Artifact (renamed its CSS to match) and this live tab (which
never had the bug, since it correctly reuses `draft.html`'s own already-defined `hc-timing-*` rules).

**Also this session**: both Handcuffs' and Mid/Late WRs' "Scored meaningfully" stat-strip tile now
shows a percentage alongside the raw fraction (e.g. "165/557 (30%)"), not just the fraction alone.

Verified live in-browser: 600 total WR picks (557 graded + 43 pending) matches a manual recompute,
timing bars/leaderboard/best-worst list all render, no regressions on the other five Draft History
tabs, no console errors.

**TE Analysis and QB Analysis tabs (added new session)** — same origin story again: each started as
a standalone Artifact ("do some analysis on the entire tight end position... draw conclusions of
when the best time to draft one is... break down by manager in the same way as the mid/late WRs and
handcuff RB analyses"), then added as live tabs. Unlike Handcuffs/Mid-Late WRs (which filter to a
slice of the position - handcuff picks only, round 6+ only), these two cover the **whole position,
all rounds**, since the question is specifically early vs. mid vs. late.

Structure (`computeTeEvents()`/`computeQbEvents()`, both following the same
`normalized2026{Position}Picks()` + grade-join pattern as Handcuffs/Mid-Late WRs):
- Stat strip (4 tiles, same pattern as the other tabs).
- **"Early vs. Mid vs. Late"** - a new dual-metric layout (`te-timing-box`/`te-timing-block`, reused
  identically for QB) showing BOTH hit rate and bust rate side by side per round range, added per
  explicit feedback after an earlier single-hit-rate-only version - TE's hit rate declines steadily
  with no recovery (70% → 36% → 30%) while bust rate climbs in lockstep (8% → 14% → 24%), a pattern
  the single-metric version couldn't show. Round buckets are Early (Rd 1-5) / Mid (Rd 6-10) / Late
  (Rd 11-17) for both positions, for direct comparability.
- The usual outcome leaderboard by manager (`teLeaderboardHTML()`/`qbLeaderboardHTML()`, identical
  shape to Handcuffs/Mid-Late WRs' - reuses `hc-lb-*` CSS).
- **New: "When Each Manager Drafts Their {Position}"** (`teWhenManagerHTML()`/`qbWhenManagerHTML()`,
  new `wm-*` CSS) - a *second* stacked bar per manager, this one showing the Early/Mid/Late mix of
  *when* they draft the position (not outcome tiers), sorted by average round drafted. Added per
  explicit follow-up request ("I also want to know when each manager drafts TEs by the range
  buckets"). Real finding: Glaser has never once drafted an early TE in 13 years (0 of 21 picks in
  Rd 1-5) - latest average round in the league (11.4) and a below-average hit rate to show for it.
- Best & Worst Picks list (top 10 each way), same `wr-pick-*` CSS/shape as Mid-Late WRs.

**Outcome tiers are calibrated per-position**, not shared with Handcuffs/Mid-Late WRs' cutoffs -
each position scores on a genuinely different scale at a comparable draft-relevance tier: TE uses
120/60 (a TE12/startable finish averages ~119 half-PPR pts historically), QB uses 270/150 (this is a
**single-QB league**, so QB12 - literally every team's own starter - is the natural bar, averaging
~272 pts, far higher than any other position). QB finding: Early (60% hit) and Mid (52%) are close
with the same 12% bust rate - a real but not dramatic edge to going early; Late falls off on both
ends (33% hit, 22% bust), closer to TE's pattern than the flatter Mid/Late-WR one.

**A judgment call on TE's worst-picks list**: the actual statistical minimum is a 2015 16th-round
TE (Aaron Hernandez) who never played that season for reasons unrelated to football - a real 2013
legal case, not a fantasy bust. His 0 points still count in every aggregate stat (an honest data
point, `TE_WORST_LIST_EXCLUDE` only filters the spotlight list), but he's excluded from the
worst-picks ranking specifically, since a lighthearted "worst pick" frame is the wrong one for that
outcome regardless of how neutrally it's worded. No equivalent exclusion was needed for QB - its
statistical worst picks (Andrew Luck's 0-pt 2017 season, etc.) are all normal football outcomes
(injuries, benchings) with no sensitivity concern.

**A real bug found and fixed the same session: stacked-bar tooltips were invisible.** Every stacked
bar on the page (`hc-lb-seg`, `wm-seg`) already carried a `title` attribute for a native hover
tooltip; per explicit request ("introduce a hover/click functionality... to see what the quantity
for each bar is") this was upgraded to a custom `[data-tip]` CSS pattern (hover shows it on desktop,
a global `click` delegate toggles a `.tip-open` class for touch/tap) - added once, shared by every
tab. The first pass shipped with the tooltip completely invisible: `.hc-lb-track`/`.wm-track` (the
bar background) had `overflow: hidden`, needed to clip the colored fill segments to the track's
rounded corners - but the tooltip's `::after` pops up *above* the segment, entirely outside the
14-16px-tall track's box, so `overflow: hidden` clipped it to nothing regardless of hover/click
state. The initial verification pass only checked computed style/CSS specificity in isolation,
which doesn't account for ancestor clipping - the actual gap, caught when the user reported "the
hover is not working" against the real page. Fixed by removing `overflow: hidden` from both tracks
and replacing the rounded-corner effect with `:first-child`/`:last-child` `border-radius` on the
segments themselves, so the corner styling survives without clipping content that intentionally
renders outside the track. Re-verified visually this time (a real screenshot showing the tooltip
rendered), not just computed-style checks.

**Also renamed** per explicit request: the TE tab's label went from "TEs" to "TE Analysis" (the new
QB tab shipped directly as "QB Analysis") - Handcuffs and Mid/Late WRs' labels were left as-is,
only the two whole-position analysis tabs were renamed.

Verified live in-browser: tooltip visibility confirmed via screenshot after the fix, 260 total TE
picks (241 graded + 19 pending) and 265 total QB picks (248 graded + 17 pending) both match manual
recomputes, correct tab labels, no regressions on the other six tabs, no console errors.

### transactions.html ✅
Log, Trade Database, and Summary tables switch to stacked cards on mobile (see Design System → Responsive tables) — trade cards show both sides of the deal as separate lines since a trade doesn't compress to one line.
Three tabs:
- **Transaction Log**: filterable by season, manager, type, player search. Losing waiver bids nest under winning bid when exact dates match. **2023-2025 are 100% exact-dated** (Rounds 9-10), year-only for 2013-2022 (no date source exists for those years in the workbook).
- **Trade Database**: filterable by season, manager, and now player name search. 2022 is year-only precision, 2023-2025 have exact dates. Player format: "POS - Player Name".
- **Summary**: historical league totals by season (from Mgr Summary A35, covers all 2013-2025), per-manager career counts (now includes Most/Fewest transactions in a season, with the year), acquisition type breakdown. On mobile, the per-manager career card splits avg/season onto its own line from most/fewest (previously all three were crammed onto one `.table-card-sub` line).

### pages/pickem.html + pages/pickem-admin.html ✅ live on Vercel
Season-long NWL-specific pick'em competition — draft-night props, season-long calls, and weekly
props (see `NWL_Pickem_Flier` artifact/PDF for the league-facing description), self-service
manager accounts, manual grading by Hunter via a hidden admin page, and a season + weekly
leaderboard. **The site is now hosted on Vercel** (`https://nwl-site.vercel.app`), not just
GitHub Pages — GitHub Pages can't run the `/api/*` serverless functions or talk to a database,
so Pick'em only works on the Vercel deployment. Static pages still work identically on either
host; GitHub Pages has not been retired.

**Accounts are self-service, not admin-distributed** (changed from the original passcode design
this session — see "Level of effort" discussion in session history if resuming this thread):
`managers.passcode_hash` starts `NULL` for every manager; `api/login.js` does double duty as
claim-or-verify — if the hash is `NULL`, whatever the manager types in becomes their password
(hashed via `bcryptjs`) and logs them in; otherwise it's a normal password check. No email flow.
Forgot-password equivalent: the admin page's "Manager Accounts" panel resets a manager's hash
back to `NULL` so their next login re-claims the account. `scripts/seed_managers.js` only ever
creates unclaimed rows now (`ON CONFLICT DO NOTHING`, safe to re-run for new managers next
season) — it no longer generates or prints passcodes. **Stowe** (former manager, 2013-2016) is
explicitly excluded from every Pick'em manager-choice surface (login dropdown, `pick_manager`
question options, admin grading/reset dropdowns) via a hardcoded `PICKEM_INACTIVE_MANAGERS`
array in both `pickem.js` and `pickem-admin.html` — he stays in `data/managers.json` untouched
since the historical archive pages still need him.

**Three question types**, all sharing the same `questions`/`picks` schema:
- `this_or_that` / `over_under` — two fixed options (`option_a`/`option_b`), stored/compared as
  literal `'a'`/`'b'`. (`over_under` is really just a display label — mechanically identical to
  `this_or_that`, e.g. "Over 20.5" / "Under 20.5" as the two option strings.)
- `pick_manager` — no fixed options; the frontend renders all 12 active managers as live choices
  from `data/managers.json`. `option_a`/`option_b` are `NULL` for these rows (column is nullable
  — required a manual `ALTER TABLE ... DROP NOT NULL` on the already-live DB when this type was
  added, since the original schema had them `NOT NULL`).
- `number_guess` — free-form numeric answer (e.g. "how many tendies get eaten"), graded within
  **±2** of the real number instead of an exact match. `api/leaderboard.js`'s point-awarding SQL
  is a shared `CORRECT_CASE` expression: numeric-distance comparison for `number_guess`, exact
  string equality for everything else — needed `sql.query()` (parameterized, not the tagged
  template) since the CASE expression itself is built as a string.

**Pick submission is Submit/Edit, not autosave** (changed this session per explicit feedback):
clicking an option only updates a local `draftPicks` object and re-renders — nothing hits the
API until "Submit Picks" is clicked, which saves every answered-but-unlocked question in one
pass and switches the page to a read-only "saved" view (green "✓ Your picks are saved."
confirmation, all not-yet-locked question cards visually greyed out/desaturated via a
`.submitted` class). "Edit Picks" reopens it; changes require hitting Submit again to actually
persist — nothing autosaves. Graded questions are excluded from the grey-out (the
correct/incorrect coloring matters more there than the generic "submitted" look). **Updated in a
later session**: whether a manager lands in the saved view is now scoped to the *currently open*
batch specifically, not their pick history overall (see `computePageMode()` in the "2026
season-long Pick'em props" section's follow-ups below) — a fresh batch always starts open and
editable even for a manager who's submitted picks before. The "This Week's Picks" single tab
described here was also later split into per-batch tabs (This Week / Leaderboard / one archive
tab per locked week) — see the same section below for the current tab structure.

**Admin page (`pickem-admin.html`, bookmark-only — not in `NWL_PAGES`/nav, gated by a separate
`ADMIN_PASSCODE`)** has four sections: New Question (all 3 types, options row hides itself for
`pick_manager`/`number_guess`), Manager Accounts (reset any manager's password), Bulk Update
Lock Time (re-locks every question in a given week at once — added after discovering there was
no way to edit an already-created question's `lock_at`, needed when the real draft date/time
shifted), and Manage Questions (publish + grade — `pick_manager`/`number_guess` grading uses a
dropdown/number-input respectively instead of the two win-buttons `this_or_that` uses).

**Known sharp edge, already hit once and fixed:** any numeric field that can legitimately be
`0` (like `week` for the "Draft Day" bucket) breaks a naive `!value` truthiness check in
JavaScript, since `0` is falsy — `api/admin/questions.js`'s POST validation had exactly this bug
(every week-0 question silently failed as "missing required fields" until fixed). Watch for the
same pattern anywhere else a numeric ID/index could be `0`.

**Current live status (as of this session): all 12 draft-day questions are graded, draft-night
Pick'em is complete.** 11 of 12 active managers submitted picks (Ainsworth, Conlin, Glaser,
Goetz, Hagan, Larson, Muenchow, Palaia, Prodahl, Stover, Zogg) — **Pfaffinger never submitted and
has no score.** Final standings: Hagan and Conlin tied for the lead at 9 points; Glaser,
Ainsworth, Stover at 8; Goetz, Muenchow, Larson at 7; Palaia, Zogg at 6; Prodahl at 5.

Grading answers (10 of the 12 questions were objectively determinable from the real draft data
already pulled - see the "2026 Draft Analysis" section above): Highest ESPN draft grade → Hagan
(Hunter's own call, not derivable from our data); most WRs in Round 1 → Over 5.5 (6 WRs); first
manager to draft a rookie → Larson (Jeremiyah Love, pick 20); most RBs in rounds 1-3 → Under 18.5
(15); teams opening 3-in-a-row at one position → Over 1.5 (Prodahl WR-WR-WR, Larson RB-RB-RB);
first two picks both RBs → Yes; first Packer, Larson or Stover → Stover (Josh Jacobs, pick 22);
first TE before pick 20 → Under 20.5 (Brock Bowers went pick 26); first QB before pick 25 → Under
25.5 (Josh Allen went pick 36); total rookies → Over 9.5 (14, full list cross-referenced against
`pages/mock-draft.html`'s `rk` flags); biggest reach vs. real market ADP → Over 29.5 (Caleb
Douglas, 86 picks ahead of ADP - note this used FantasyPros ADP, sourced differently across the
session, see the "Value grading switched from ADP to ECR" section for the full ADP-sourcing
history); tendies eaten (number_guess, ±2 window) → 50, provided directly by Hunter once known
(Hagan's own recorded guess was also corrected from 49 to 50 at Hunter's explicit request - a
data correction, not a scoring change, since 49 was already within the ±2 window either way).

**Grading was done via a direct one-off Postgres write** (same `.env.local`/`POSTGRES_URL`
pattern as `scripts/seed_managers.js`), not through `pickem-admin.html` - Claude does not have
and will never type the `ADMIN_PASSCODE` (a hard rule, established earlier in this doc). Direct
DB writes for grading are an accepted alternative already precedented for this kind of one-off
script, per Hunter's explicit request each time. Weekly props are still just designed/described
in the flier, not yet entered as real questions in the database. **Season-long props are now in
the database** - see the "2026 season-long Pick'em props" section below.

**League-facing flier**: `NWL_Pickem_Flier.pdf` was generated by rendering a hand-built HTML page
(dark navy/amber, matching the site's own palette) through headless Chrome's print-to-PDF —
notably renders in a *light* theme by default (Chrome headless resolves `prefers-color-scheme:
light`), which turned out to be a better fit for an actual printable handout anyway. Needed an
explicit `<meta charset="UTF-8">` (was missing initially, corrupted the em dash) and print-media
CSS (`-webkit-print-color-adjust: exact`, `break-inside: avoid` on cards) to render backgrounds
and avoid ugly mid-item page breaks. Source file isn't part of the site repo — it lived in the
session's scratchpad — regenerate from scratch if the flier needs updating again rather than
looking for it in this repo.

### 2026 season-long Pick'em props (added this session)

16 season-long prop questions (as opposed to draft-night or weekly props) - standings, scoring,
transactions, and novelty categories. Brainstormed interactively with Hunter, then grounded in
real historical data before finalizing lines: most props are `over_under` with a line derived
from the last 4 seasons only (2022-2025) - the current scoring format's full window, since the
last scoring rule change was in 2022 (see `data/scoring_era_notes.json`); mixing in older seasons
would have meant comparing against a different scoring system. A few notable findings from that
research that shaped the final props:
- **Sub-1-point matchups**: the site's historical scores are stored as whole numbers (a
  spreadsheet-extraction artifact), so "under 1 point" only ever showed up historically as exact
  ties. Real live ESPN scoring in 2026 has decimal precision, where an exact tie is essentially
  impossible but a genuine sub-1-point *non-tie* finish is fairly common - so the prop was
  tightened to "under 0.5 points" to keep it a real toss-up instead of a near-lock "Yes".
- **Winless-month and waiver-top-12 props both hit in 100% of the last 4 seasons** (checked
  directly against the data) - kept as-is per Hunter's call, since he chose not to add historical
  context to those two anyway (see the punch list below).
- **FAAB line went through two rounds of adjustment** - the naive "average of each season's single
  biggest bid" (2022-2025: 80, 163, 172, 100) skewed high because of two outlier record bids;
  final line (74.5) is well below even the lowest of those four, since the *median* winning
  waiver bid over that span is only $6 and even a typical season's 2nd-biggest bid averages $86.

Final punch list (question / type / line / historical context included):
1. League champion - `pick_manager`, no context
2. Sacko (last place) - `pick_manager`, no context
3. Most regular-season wins - `over_under` 10.5, context: "Muenchow led with 12 wins last year, but the previous 2 seasons the highest was only 9 and 10 wins"
4. Most total points scored, regular season - `over_under` 1618.5, context: last year's number only (1619.1, Muenchow)
5. Highest single-game score - `over_under` 159.5, context: last year's number only (161.2, Larson)
6. Manager with the most total transactions - `pick_manager`, no context
7. Total trades league-wide - `over_under` 17.5, context: last year's number only (27)
8. Widest margin of victory in a single matchup - `over_under` 83.5, context: last year's number only (101)
9. Will any matchup be decided by under 0.5 points - `this_or_that`, no context
10. Lowest score to still win a matchup - `over_under` 72.5, context: last year's number only (66)
11. Will any manager go winless across a full calendar month - `this_or_that`, no context
12. Will an undrafted/late-round waiver pickup finish top-12 at their position - `this_or_that`, no context
13. Will a manager voluntarily bench a first-3-round pick for a full game (not injury/bye) - `this_or_that`, no context (no historical data source exists for this one)
14. Will any manager start the season 4-0 or 0-4 - `this_or_that`, no context
15. Total distinct starting QBs used league-wide, all season - `number_guess`, no line (also no data source - ESPN's API doesn't expose weekly lineups, so this needs Hunter to manually track starts all season)
16. Most FAAB spent on a single waiver pickup - `over_under` 74.5, no context

Inserted via a new one-off script, `scripts/seed_pickem_season_props.js` (same direct-Postgres-write
pattern as grading, since Claude still doesn't type the `ADMIN_PASSCODE`) - all 16 landed as
question IDs 13-28, `week = -1` (a new bucket, distinct from Draft Day's `week = 0` and the real
weekly props 1-17, so these can be bulk-managed independently via the admin page's lock-time tool),
`lock_at = 2026-09-09T20:20:00-04:00` (Week 1 kickoff), `published = false` for all of them -
Hunter still needs to flip each to `true` in `pickem-admin.html` whenever he wants them live.
Per his explicit instruction, none are graded until the season ends - `correct_option` stays NULL
all season, same mechanism as any other ungraded question, no code changes needed for that part.

**Manual setup already completed this session** (for reference, if standing up a fresh
environment or a future season): Vercel account created, GitHub repo imported, Postgres
provisioned via Storage tab, `SESSION_SECRET`/`ADMIN_PASSCODE` env vars set, `scripts/schema.sql`
run (one statement at a time — the query console rejects multi-statement pastes), all 13
managers seeded via `scripts/seed_managers.js` (Stowe excluded).

**Season-long props bumped to 3 points each** (up from the schema default of 1), per explicit
request that they should carry more weight than draft-night/weekly props since they're a
season-long commitment rather than a single week's guess - direct `UPDATE questions SET points =
3 WHERE week = -1` (same connection pattern as everything else, no new script needed for a
one-line change). Also **published live** (`UPDATE questions SET published = true WHERE week =
-1`) - all 16 are now visible and pickable on `pages/pickem.html`, still ungraded, still locking
Week 1 kickoff.

**Pick'em page restructured into per-batch tabs** (`assets/js/pickem.js`, `pages/pickem.html`):
previously there were only two static tabs, "This Week's Picks" (literally every published
question, regardless of whether it had locked weeks ago) and "Leaderboard" - meaning locked
Draft Day questions and open Preseason questions were just mixed together in one long list. Per
explicit request, this is now dynamic:
- **"This Week"** - pools every question that hasn't locked yet, across whatever week bucket(s)
  it belongs to (in practice there's only ever one open batch at a time, but nothing breaks if
  two happen to overlap) - this is the only tab where picks are editable/submittable.
  **"Leaderboard"** - unchanged.
- **One archive tab per fully-locked week bucket** - built once at page load
  (`buildTabs()` in `pickem.js`), sorted chronologically and labeled via a small `weekLabel()`
  helper: `week === 0` → "Draft", `week === -1` → "Preseason", everything else → "Week N". Numeric
  week order doesn't match chronological order (-1 sorts before 0 but Draft Day happened before
  Preseason props lock), so there's a separate `weekSortKey()` that maps 0→-2 and -1→-1 before
  sorting, rather than sorting on the raw week number.
- Card rendering itself didn't need new logic - `questionCardHTML()` (extracted from the old
  monolithic `renderPicks()`) already handled the "locked" display correctly (disabled buttons,
  correct/incorrect coloring once graded, "picks are locked" note), so archive tabs just feed it
  a filtered `questionsList` with no action bar, while "This Week" gets the same renderer plus the
  Submit/Edit action bar.
- Verified against real production data (fetched `/api/questions` from the live Vercel deployment
  and ran the new grouping/labeling/rendering logic against it, in a scratch in-page test that
  didn't touch any deployed files): 28 real questions correctly split into "This Week" (16 -
  the Preseason props, not locked until Sept 9) and a "Draft" archive tab (12, all locked)); tab
  switching, card counts, and per-card meta lines (labels, points, lock state) all matched
  expectations exactly. Bumped `pickem.js?v=6` per the site's cache-busting convention.

**Action bar placement, per explicit follow-up feedback**: the first-time Submit bar stays at the
bottom of a panel's question cards (below whatever you're actively answering) - unchanged. But
once picks are saved, the "&#10003; Your picks are saved / Edit Picks" bar now renders at the
**top** instead of the bottom - a manager returning to a panel wants to see "am I locked in, and
how do I change that" immediately, not after scrolling back down through every card they already
answered. `renderQuestionsPanel()` in `pickem.js` now builds `topBar`/`bottomBar` separately
instead of one shared `actionBar` appended after the cards. Verified with a `vercel dev` local
preview (real Postgres, not a static-file mock) added as a new `.claude/launch.json` entry,
`nwl-site-vercel-dev` - by directly setting `pageMode`/`currentManager` and re-calling
`renderPicks()` in the browser console rather than actually logging in, since a real login on
this dev server hits the same production database and claims a real manager's account (sets
their password) - confirmed the saved-bar renders first-child in saved mode and the submit-bar
renders last-child in editing mode.

**Follow-up bug fix, same session**: `pageMode` (which drives the saved-vs-editing view) was being
decided from *all* of a manager's picks ever (`Object.keys(myPicks).length`), not just the
currently open batch - so a manager who'd already submitted the (now-archived) Draft questions but
hadn't touched the new Preseason batch yet landed straight in the read-only "saved" view for
Preseason too, with nothing actually saved there and no obvious way in without noticing the Edit
button. Per explicit correction: only submitting the *current* open batch should ever produce the
"saved" view - a brand new batch should always start open and editable, no Edit click required.
Replaced the inline check with `computePageMode()`, which only looks at whether `myPicks` has an
entry among the currently-unlocked question IDs. Verified against real production data (via the
same `vercel dev` local preview, state injected directly rather than a real login for the same
account-claiming reason as above): a manager with a Draft-only pick history now correctly gets
`pageMode: 'editing'` for the open Preseason batch; a manager who's also picked something in the
open batch correctly gets `'saved'` with the Edit bar on top.

### Week 3 weekly props (added Week 1/2 catch-up session - first weekly props ever entered)

Weekly props existed only as a design/description in the (no-longer-in-repo) league flier before
this - never as real DB rows, unlike the draft-night batch (`week: 0`) and season-long batch
(`week: -1`), which were both already live. Inserted via a new one-off script,
`scripts/seed_pickem_week3_props.js` (removed Dec 2026, in git history; weekly props now go through `data/season_2026/pickem_props_pending.json`) (same pattern as `seed_pickem_season_props.js`), as question
IDs 29-35, `week = 3`, `points = 1` (the draft-day baseline - no weekly-tier value had been
established yet; adjust in `pickem-admin.html` if Hunter wants weekly props worth more/less),
`published = true` (live immediately, since these lock at Week 3's real Thursday-night kickoff -
2026-09-25T00:15:00Z / 2026-09-24 8:15 PM ET, Falcons @ Packers, pulled from ESPN's public
scoreboard API - and there wasn't time to wait for a review round before that).

Grounded in real data rather than invented lines: this season's own Week 1/2 scoring pattern
(highest scores 165.56/138.86, closest margins 13.94/11.94) and Week 3's own computed matchup
lines already sitting in `matchups.json` (real ESPN starting-lineup projections, not a guess) -
e.g. the "total combined points" prop's 1223.5 line is just the sum of that week's 6 game
over/unders, and the spread-cover / game-total props reference the actual biggest spread
(Ainsworth -25 over Stover) and biggest total (Goetz/Prodahl, 211.5) on the board that week. All
7 are objectively gradable from `matchups.json` once Week 3 finishes - nothing here needs a
subjective call the way a couple of the season-long props do.

### "Season II" props (added later follow-up - a second season-long batch)

Only 3 of 12 managers ever submitted picks for the original season-long batch (`week: -1`,
locked at Week 1 kickoff before anyone had real data). Per explicit request ("since only 3 people
submitted season long picks, I need to create some new ones that include what we have learned"),
added a second batch - `week: -2` (a new bucket, distinct from both Draft Day and the original
season-long batch) via `scripts/seed_pickem_season_v2_props.js`, question IDs 36-45, `points = 3`
(matching the original season-long tier), `published = true`. Displayed as tab label **"Season
II"** - `weekLabel()`/`weekSortKey()` in `pickem.js` now handle `week === -2` (sorts
chronologically between Week 3 and Week 4); bumped `pickem.js?v=7` on `pages/pickem.html` per the
site's cache-busting convention.

**Two follow-up corrections, same session, both applied as direct DB updates (and synced back
into the seed script so it matches what's actually live):**
- **Lock time** moved from the original Week 4 TNF kickoff guess to the explicitly requested
  `2026-09-27T13:00:00-04:00` (this Sunday, 1 PM ET) - all 10 rows updated in one `UPDATE ...
  WHERE week = -2`.
- **FAAB total-spend line (id 43) raised** - the original `Over/Under 1099.5` was anchored to
  this year's unusually slow early pace, which per explicit feedback was "way too low" as a
  full-season expectation. Corrected to `Over/Under 2069.5`, the actual 3-year full-season average
  ($1892 in 2025, $2251 in 2024, $2065 in 2023).
- **id 44 replaced entirely** - the original "which manager spends the most total FAAB" `pick_manager`
  prop was flagged as broken by design: this league runs a $200 per-manager FAAB cap, and multiple
  managers hitting that ceiling is a real, common outcome (confirmed against history: 5 managers
  hit/exceeded $200 in 2022, 5 in 2024, only 2 in 2023 and 2 in 2025) - a single-winner pick
  doesn't work against a field that often ties at the top. Replaced with an `over_under` asking how
  many managers will hit the $200 cap this season, line `Over/Under 3.5` (the historical average
  across those same four seasons).

Every line is grounded in this session's real Week 1-2 findings rather than a blind guess -
Ainsworth's record-pace start vs. the all-time single-season scoring record (1764.9, Goetz 2018),
whether one of the three real 2-0 starters (Ainsworth/Glaser/Larson) wins it all (historically
only 4 of 37 2-0 starts have), Ainsworth-vs-Glaser head to head, Larson's easiest-in-the-league
strength of schedule, Zogg's record-blowout-loss-to-playoffs arc, the real QB waiver spending
spike (37.5% of FAAB vs. a 12.4% historical share) and whether it holds, Tyler Shough's real
5-bidder waiver war finishing top-12, the corrected total-league-FAAB line, the corrected
$200-cap-hits line, and whether an even bigger blowout than Ainsworth's Week 1 record beats it
later this season. Verified via direct DB query
(same as every other pick'em change this session) rather than a live page load - `pages/pickem.html`
needs the Vercel `/api/*` routes, which a plain `python3 -m http.server` can't serve, and no
`vercel dev` instance was already running - confirmed all 10 rows exist with correct
type/points/published/lock_at instead.

**Batch labels renamed (same-day follow-up)**: per explicit request, the original season-long
batch's tab label changed from "Preseason" to **"Season I"** (pairing it visually with "Season
II") - one-line change in `weekLabel()` in `pickem.js` (`week === -1` case), no other files
referenced the old "Preseason" string. Bumped `pickem.js?v=8`. Final batch label set: Draft
(week 0), Season I (week -1), Season II (week -2), Week N (1+).

**Archived batches split into their own row, fixed display order (later follow-up)**: per explicit
request, historical (fully-locked) batches no longer sit in the same tab row as This Week/
Leaderboard - `buildTabs()` in `pickem.js` now renders those two into `#tabRow` only, and every
archived batch into a new `#archiveTabSection` (added to `pages/pickem.html`) under a small
"Past Batches" label (reusing the site's existing `.nav-group-label` visual pattern, scoped
locally as `.tab-row-label` since this page doesn't use `renderNav()`'s grouped nav). Click
handling is unchanged (`document.querySelectorAll('.tab-btn')` still finds buttons in both
containers). Also fixed the archive order itself: `weekSortKey()` previously sorted by actual
lock time, which put Season II (locks well into the season) awkwardly between Week 3 and Week 4
in the row; per explicit request the order is now always fixed regardless of lock time - Draft,
Season I, Season II, then Week 1/2/3/... (`weekSortKey` returns -3/-2/-1 for the three special
buckets, the raw week number otherwise). Bumped `pickem.js?v=9`. Verified via a mock-data
`buildTabs()` call in-browser (real login isn't available outside `vercel dev`) - correct order
and two-row layout confirmed by screenshot.

### mock-draft.html ✅ (archived from nav - see "Trade Tools" section below)
**Archived this session**: the real 2026 draft finished, so this tool no longer has a public entry
point — dropped from `NWL_IN_SEASON_PAGES` in `shared.js` and its homepage hero CTA
(`index.html`) removed. The page itself, and the `NWL_MOCK_DRAFT_PAGE` const that still points to
it, are untouched — still fully functional if visited directly by URL, ready to resurface (just
add it back into `NWL_IN_SEASON_PAGES`) next preseason.

Standalone 15-round, 12-team snake mock draft simulator against 11 CPU-controlled managers modeled on real NWL draft history (position mix, QB/TE timing, rookie appetite), plus a novelty Head Coach category (draft an NFL team, scored on projected wins/losses — a made-up category, not part of the real NWL format). Fully folded into the site's shared nav/CSS/fonts (`../assets/css/style.css`, `shared.js`'s `renderNav()`) rather than carrying its own separate theme, which it originally did — its CSS variable names collided with the shared palette, so its `:root` tokens are now aliased onto the site's real tokens instead of redefining them.

Player pool: 444 skill-position players (QB/RB/WR/TE), imported from ESPN's public 2026 season projections guide — up from an original ~251-player board. Existing players' real ADP was left untouched as the primary draft-order signal (the CPU engine's pick logic never actually reads projected points, only ADP, so refreshing points broadly carried no behavior risk); new additions get an ADP slot interpolated against same-position neighbors already anchored to real ADP. Every skill-position 2026 rookie is cross-checked against the actual NFL draft class and flagged with a rookie chip. Setup screen lets you customize any CPU manager's tendencies — draft style (aggression), rookie preference, and positional favorability (RB/WR/QB/TE, shown as Low/Medium/High against each manager's real historical %, plus round-1/2 RB/WR locks) — for that mock only. QB/TE draft timing is no longer a separate editable round-floor; it now falls out of positional favorability plus real player value, matching how the CPU engine itself works (see the tool's own HANDOFF.md for why the old round-floor gate was removed). Roster requirement — exactly one Head Coach — is structurally enforced for CPU teams and, as of this pass, hard-enforced for the user's own manual picks too (Draft button disables on anything that wouldn't fill a still-open mandatory slot once your remaining picks run out of slack to spare).

This tool has its own, much more detailed handoff document (every design decision, known-issues-fixed history, verification methodology) at `~/Documents/Fantasy Football/NWL/2026/Mock Draft/HANDOFF.md` — read that before making further changes to the draft engine itself; this entry is just the site-integration summary.

**Added in earlier sessions**: (1) expandable per-pick grades on the Grades tab — click any team's row to see a pick-by-pick breakdown (value grade vs. ADP, points contribution to the team's starter total); (2) a pre-draft "Draft strategy" selector (Robust RB / Zero RB / Anchor RB / Value-Based Drafting / Streaming QB-TE) that biases the Recommended-pick card and the user's own Sim-to-End picks toward that philosophy — scoped so it never touches any CPU manager's scoring. See the tool's own HANDOFF.md for the full engine-level writeup.

**Added this session**: hypothetical "upside" (points-over-replacement plus rookie/breakout bonus) now applies to every roster player, not just bench, and is folded directly into the overall team grade (20% weight, rebalanced from the original 80/20 points/value split to 65/15/20) instead of being shown as a separate per-pick letter grade — per explicit user feedback that upside should count everywhere but doesn't need its own badge. Per-pick rows in the Grades tab detail now put the ADP-value letter grade right next to the player name and dropped the roster-slot label (position badge stayed); starter rows also call out breakout/value commentary inline, picked from a few varied phrasings rather than one fixed repeated string.

**Also this session**: the setup screen's claim that Zogg (the site owner's own manager identity) had "no history to lean on" turned out to be false — `data/draft_picks.json` has 213 real recorded picks for Zogg, same as most other managers. Zogg's mock-draft tendency profile was a placeholder averaged from the other 11 managers; it's now computed from Zogg's own real 2022-2025 draft history the same way the other 11 profiles were built (see the tool's own HANDOFF.md for the full methodology writeup). The setup screen also no longer pre-selects any manager by default — a placeholder forces an explicit "Select your manager…" choice before "Start Draft" enables. The "Customize CPU manager tendencies" card now starts collapsed (just the header + chevron) and expands on click — it's an optional, rarely-needed step that doesn't need to greet every visitor in full.

**Added this session**: (3) both roster views (My Team, All Teams) now show each player's draft pick number (`R{round}.{pick-in-round}`, via a new `pickLabel()` helper reused from the Grades tab's own format); (4) on mobile, the Grades tab's projected-points number moved from wrapping onto its own line below the team name to sitting at the upper-right next to it (abbreviated to a bare number at that width — the full "proj pts (starters)" wording still shows on desktop); (5) the breakout (`bo`) tag list was expanded from 27 to 52 names by cross-referencing real "2026 fantasy football sleepers and breakouts" coverage (ESPN, Yardbarker, DraftSharks, CBS/SI) against the embedded player pool — see the tool's own HANDOFF.md for the sourced name list.

**Added this session — new ADP/pts re-sync method, and a full refresh run**: the player pool's `adp` and `pts` fields for all 444 players were refreshed from a live ESPN API call rather than the old one-time manual Value Board extraction. The page at `https://fantasy.espn.com/football/players/projections?leagueFormatId=1` is powered by a public, unauthenticated JSON endpoint: `GET https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/2026/segments/0/leaguedefaults/3?view=kona_player_info` with header `x-fantasy-filter: {"players":{"limit":700,"sortDraftRanks":{"sortPriority":100,"sortAsc":true,"value":"STANDARD"},"filterStatsForSourceIds":{"value":[1]},"filterStatsForSplitTypeIds":{"value":[0]}}}` — no login required, callable directly from a browser tab. `segments/0/leaguedefaults/{1|3}` selects scoring format (`1`=Standard/Non-PPR, `3`=PPR — confirmed PPR is what this pool has always used, since Gibbs' PPR appliedTotal of 365.09 matched the pool's pre-existing `pts:365.0` almost exactly). Each player record has `player.ownership.averageDraftPosition` (real crowd ADP) and, in `player.stats[]`, a `{seasonId:2026, statSourceId:1, statSplitTypeId:0}` entry whose `appliedTotal` is the projected season point total. Matched to the pool by `(name, position)`, not list order — a handful of ESPN naming variants needed manual aliasing (e.g. pool's "Kyle T. Williams" → ESPN's "Kyle Williams", "Marquise Brown" → "Hollywood Brown", "Josh Palmer" → "Joshua Palmer", "Erick All" → "Erick All Jr."). All 444 players matched cleanly; deep bench players past ESPN's real-ADP coverage (~rank 200+) share a filler ADP (~170) which was tie-broken using ESPN's own `draftRanksByRankType.STANDARD.rank` so every player still gets a unique sortable `adp`. Verified with a full 180-pick sim-to-end run (no console errors, roster/Head Coach requirements still enforced) before shipping. Same refresh applied to the standalone `~/Documents/Fantasy Football/NWL/2026/Mock Draft/nwl_2026_mock_draft.html` copy (251 players) to keep the two files at parity. This replaces the "Reproducing / extending" section's old guidance in the tool's own HANDOFF.md to re-scrape the Value Board — future ADP refreshes should hit this API directly instead.

**Added this session — split "pick logic" ADP from "display order"**: per explicit follow-up feedback, the Available Players board's row order no longer strictly follows the numeric `adp` field — ESPN's own list order (`draftRanksByRankType.STANDARD.rank` from the same API call, e.g. Derrick Henry ranked 10th despite a worse raw ADP of 20.38 than Justin Jefferson's 11.86) doesn't perfectly match a pure ADP sort, since ESPN's rank folds in some expert-consensus judgment beyond crowd ADP alone. Each player now carries a second field, `dr` (display rank, added alongside `adp`/`pts` in the same ESPN-matched refresh), and the "Sort: ADP" button in the Available Players table sorts by `dr` — falling back to `adp` if `dr` is ever missing. Every CPU/engine calculation that reads ADP (`scorePlayer`'s reach math, the Grades tab's value grading, `pickForTeam`) is untouched and still reads `p.adp` directly; only the one display-sort comparator (`pages/mock-draft.html`'s `renderAvailable`, and the equivalent in the standalone copy) changed. Coaches (HC) aren't real ESPN players, so their `dr` was just set equal to their existing hand-tuned `adp` to keep their interleaved position in the board unchanged.

**Added this session — Flex filter, ADP fully hidden from the UI, pick-grade rebalance**: (1) a new "Flex" position-filter tab (alongside All/QB/RB/WR/TE/HC) shows RB+WR+TE together, matching the roster's own FLEX slot eligibility. (2) The Available Players table's "ADP" column is now labeled "Rank" and shows `p.dr` (the same ESPN display-rank field the row order already uses) instead of the raw `adp` number — since `dr` is a fixed per-player property, it reads identically whether filtered to one position or shown unfiltered, and doesn't renumber under a filter. The "Sort: ADP" tab is now labeled "Sort: Rank" to match. Real ADP is still read internally everywhere it always was (`scorePlayer`'s reach math, CPU pick logic, grading) — only the visible column/button text changed, per explicit instruction not to surface raw ADP to users. (3) The Grades tab's per-pick "vs ADP" reach number was displaying full floating-point precision (e.g. `-1.2799999999999994`) once `adp` became a decimal this session — capped to `.toFixed(1)`. (4) The per-pick letter grade (`computePickGrades`) previously graded a pick 100% on ADP reach alone, which could hand an A+ to a mediocre bench player who merely fell a long way past ADP. It's now a blend — 75% "how good is this player" (position-adjusted points-over-replacement, the same signal as `upsideScore`'s `vbd`) and 25% real ADP value as a smaller adjustment — verified post-change: Amon-Ra St. Brown (elite production, barely any ADP slide) now grades A, while Cooper Kupp (fell ~31 picks past ADP, but low remaining points) only grades D-. The team-level `computeGrades` weighting (65% points / 15% ADP value / 20% upside) was already quality-dominant and wasn't touched. Applied to `pages/mock-draft.html`; the Flex filter and Rank-column changes were also ported to the standalone `~/Documents/Fantasy Football/NWL/2026/Mock Draft/nwl_2026_mock_draft.html` copy, but that file has no per-pick Grades-tab breakdown to rebalance (it was never built there).

**Added this session — round-weighted grades, and tendency accuracy fixes** (per explicit user feedback: the overall grade shouldn't weigh the final couple rounds as heavily as early/mid rounds, and a report that Glaser — historically an RB-round-1 lock — got drafted a WR in round 1, which real league history says has happened once in 13 years):
1. **Round-weighted grading**: `computeGrades`'s `avgValue`/`avgUpside` previously averaged every drafted player's ADP-value/upside equally, round 1 through round 15 — a round-15 flier moved the grade as much as an early value pick. Added `GRADE_ROUND_WEIGHT` (full weight rounds 1-9, tapering 0.9→0.2 across rounds 10-15) and switched both signals to a weighted average by `roundOf(p.draftedAt)`. `totalPts` (starters only) was untouched. Ported the same weighting to the standalone `nwl_2026_mock_draft.html` copy's simpler single-`avgValue` `computeGrades`.
2. **Tendency-flag accuracy audit**: cross-checked every `rb1`/`wr1`/`rb2` "always this position" flag in the embedded `managers` profile data against real `data/draft_picks.json`, filtered to the same 2022-2025 window the `mix%` numbers are built from (the methodology confirmed in the "Zogg's no history claim" entry above). Found two flags that didn't hold up to a strict "unanimous 4-for-4" standard: Conlin's `rb1` (real: RB,RB,WR,RB — 3/4) and Goetz's `rb1` (real: RB,WR,WR,WR — 1/4, already flagged as a known-but-unfixed bug in the tool's own HANDOFF.md). Also found Glaser's `rb2` didn't hold up (real round-2: RB,RB,WR,RB — 3/4) even though Glaser's `rb1` does check out (RB all 4 years). Removed the three bad flags and reworded Conlin's/Goetz's setup-screen `tag`/`note` text to match (their notes already described the real, non-unanimous split — only the flags themselves were wrong). Stover's `wr1` and Pfaffinger's `rb2` were re-verified and left alone (both genuinely 4-for-4).
3. **Gate strength**: even with the correct flag, the round-1 lock (`gate *= 2.0`) wasn't strong enough — a locked manager's own mix% could still lose to a much higher sibling-position mix% (Glaser: WR mix 45.9 vs RB mix 27.9), so the CPU still had Glaser drafting WR in round 1 close to half the time. Extracted `scorePlayer`/`pickForTeam`/`openNeeds` into a headless Node harness (byte-matched against the shipped file, same verification method the tool's own HANDOFF.md already uses) and ran 400-500 simulated drafts to tune two changes: the round-1 lock multiplier went from `2.0` to `3.5`, and a new symmetric suppression (`gate /= 2.5`) was added on the *sibling* position for a locked manager in round 1 (e.g. Glaser's WR gate now also gets divided down, not just his RB gate boosted up). Verified: Glaser's round-1 RB rate rose from ~58% to ~95% (Stover's WR rate rose from ~88% to ~100%), with zero roster-completion overflow across every simulated draft — historical tendency is still a lean, not an absolute rule, matching this tool's own explicitly-stated design philosophy from an earlier session.

Items 2 and 3 were also ported to the standalone `nwl_2026_mock_draft.html` copy — it turned out to carry the identical `rb1`/`wr1`/`rb2` gate logic and the same Conlin/Goetz `rb1` bugs (initially assumed it didn't, since it has no per-pick Grades-tab breakdown; that assumption was wrong and caught by grepping the file before shipping). Its Glaser profile never had an `rb2` flag to begin with, so only the Conlin/Goetz fix and the gate-strength change applied there.

Verified live in-browser (local `python3 -m http.server`, since `fetch()` needs a real server): ran a full "Sim to End" draft (Zogg as user), zero console errors, Glaser drafted Christian McCaffrey (RB) round 1 in that run, and the Grades tab rendered a sane 12-team ranking with the new round-weighted value/upside numbers.

---

## Data Asset — `data/nfl_position_finishes.json`

Added this session: real-NFL season-long fantasy leaderboards (half-PPR scoring), QB/RB/WR/TE,
2013-2025, scraped from fantasydata.com (52 season/position queries, capped at each query's
free-tier 100-row limit — QB pools naturally come in under that, ~68-86/season; RB/WR/TE hit the
100 cap every season). Each row: `SEASON`, `QUERY_POS`, `rank` (numeric finish rank within that
season+position), `PosRank` (e.g. `"QB1"`, `"WR23"`), `player`, `team`, `pos`, `gp`, plus
position-specific passing/rushing/receiving/fumbles stat columns (blank fields dropped per-row to
keep the file smaller — 1.6MB). This is a flat leaderboard, not tied to our league's draft/roster
data — intended for evaluating potential draft picks and waiver targets against real historical
NFL performance at a position.

**Note:** `data/draft_grades.json` already computes an equivalent `position_finish_rank` per pick,
sourced from nflverse instead (see `scripts/build_draft_grades.py`) — that one is scoped to only
the players our league actually drafted, uncapped (full NFL pool, not top-100). This new file
covers the full historical leaderboard regardless of whether we drafted the player, which
`draft_grades.json` doesn't.

**One-off analysis run this session** (not yet built into a page): average `PosRank` of each
manager's drafted QBs, joining `draft_picks.json` (248 total QB picks) against this file by
player name (suffix-stripped: Jr./Sr./II/III/IV) + season. 246/248 matched; the 2 misses (Andrew
Luck's injury-lost 2017, Jake Rudock's 2018 backup year) are real non-finishers, scored past that
season's worst-ranked QB rather than dropped. Result, best (lowest avg PosRank) to worst:
Muenchow 10.18, Conlin 12.26, Goetz 14.14, Ainsworth 14.50, Larson 15.00, Prodahl 15.16,
Stover 16.17, Hagan 16.50, Pfaffinger 16.74, Zogg 16.90, Palaia 18.17, Glaser 18.22, Stowe 20.67
(n = number of QBs each manager has drafted, ranges 6-24). Only reported in chat so far — if this
should become a permanent stat (e.g. a new column on the Managers page or Draft page), it needs
an actual UI decision from Hunter on where it lives; the join logic above is ready to reuse.
