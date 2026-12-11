#!/usr/bin/env python3
"""
Pulls this week's matchups + standings from the NWL's private ESPN Fantasy Football
league and writes them into data/season_2026/. Run this once a week during the season
(or anytime you want a fresher snapshot - it's safe to re-run, it just overwrites the
current week's entry).

Setup (one-time):
  1. Copy scripts/espn_credentials.example.json to scripts/espn_credentials.json
  2. Fill in espn_s2 and swid - see "How to get your ESPN cookies" below.
  3. Run: python3 scripts/fetch_espn_week.py --map-teams
     This prints every team ESPN has on file so you can fill in scripts/espn_team_map.json
     (maps ESPN team ID -> the manager name used everywhere else on the site).
  4. Run: python3 scripts/fetch_espn_week.py
     Pulls the current week and writes matchups.json + standings.json (facts, no review needed).
     Also computes a power_rankings.json draft (see POWER_WEIGHTS below for the methodology -
     record + scoring + expected wins + recent form, all data-driven, no opinion) and a blank
     commentary.json stub. Both are written with "published": false - review/edit the blurbs and
     the recap text, then flip that flag to true. Nothing here auto-publishes.

How to get your ESPN cookies (private leagues only):
  1. Log into your league at fantasy.espn.com in a normal browser tab.
  2. Open DevTools (F12 or Cmd+Opt+I) -> Application/Storage tab -> Cookies -> espn.com.
  3. Copy the value of "espn_s2" (a long string) and "SWID" (looks like {XXXXXXXX-XXXX-...}).
  4. Paste both into scripts/espn_credentials.json. Keep the curly braces on SWID.
  These cookies are tied to your ESPN login session and can expire - if the script starts
  getting 401s again, just repeat these steps to get fresh values.

Never commit or share espn_credentials.json - it's your personal login session.
"""
import argparse
import json
import math
import ssl
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SITE_DIR = SCRIPT_DIR.parent
CREDENTIALS_PATH = SCRIPT_DIR / "espn_credentials.json"
TEAM_MAP_PATH = SCRIPT_DIR / "espn_team_map.json"

DEFAULT_LEAGUE_ID = 39276
API_HOST = "https://lm-api-reads.fantasy.espn.com"

# Power ranking composite weights - must sum to 1. Tune these here; nothing else needs to change.
POWER_WEIGHTS = {
    "expected_win_pct": 0.40,  # "all-play" luck-adjusted record (see compute_power_rankings)
    "win_pct": 0.30,        # season record
    "avg_points": 0.20,     # season scoring average, normalized against the field
    "recent_form": 0.10,    # blended recent win% + recent scoring, last 3 games (fewer early in the season)
}
ROLLING_WINDOW = 3

try:
    import certifi
    SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    print("ERROR: the 'certifi' package is required (fixes a common macOS SSL certificate issue).")
    print("Run: python3 -m pip install certifi")
    sys.exit(1)


def load_credentials():
    if not CREDENTIALS_PATH.exists():
        print(f"ERROR: {CREDENTIALS_PATH} not found.")
        print("Copy espn_credentials.example.json to espn_credentials.json and fill in your cookies.")
        print("See the docstring at the top of this script for how to get them.")
        sys.exit(1)
    with open(CREDENTIALS_PATH) as f:
        creds = json.load(f)
    if "paste-your" in creds.get("espn_s2", "") or "paste-your" in creds.get("swid", ""):
        print(f"ERROR: {CREDENTIALS_PATH} still has placeholder values - fill in your real cookies first.")
        sys.exit(1)
    return creds


def cookie_header(creds):
    """ESPN login cookie, or None when the cookies are blank (the league is public, so most reads work without them)."""
    if creds and creds.get("espn_s2") and creds.get("swid"):
        return f"espn_s2={creds['espn_s2']}; SWID={creds['swid']}"
    return None


def fetch_league_raw(league_id, season, views, creds, extra_query=""):
    path = f"/apis/v3/games/ffl/seasons/{season}/segments/0/leagues/{league_id}"
    query = "&".join(f"view={v}" for v in views) + (f"&{extra_query}" if extra_query else "")
    url = f"{API_HOST}{path}?{query}"
    def _get(cookie):
        req = urllib.request.Request(url)
        if cookie:
            req.add_header("Cookie", cookie)
        req.add_header("Accept", "application/json")
        with urllib.request.urlopen(req, context=SSL_CONTEXT) as resp:
            return json.loads(resp.read())
    try:
        try:
            return _get(cookie_header(creds))
        except urllib.error.HTTPError as e:
            if e.code != 401 or not cookie_header(creds):
                raise
            # Cookies expired: the league is public now, so retry without them (current-season data is identical).
            print("WARNING: ESPN login cookies rejected (401); using the public league view instead. "
                  "Trade-feed detection and past seasons need fresh cookies.")
            return _get(None)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            print("ERROR: 401 Unauthorized. The league is not publicly viewable and the espn_s2/SWID cookies are missing, wrong, or expired.")
            print("Re-fetch them from your browser (see this script's docstring) and try again.")
        else:
            print(f"ERROR: ESPN API returned {e.code}")
            print(e.read().decode(errors="replace")[:500])
        sys.exit(1)


def load_team_map():
    if not TEAM_MAP_PATH.exists():
        return {}
    with open(TEAM_MAP_PATH) as f:
        return json.load(f)


def cmd_map_teams(args, creds):
    data = fetch_league_raw(args.league_id, args.season, ["mTeam"], creds)
    teams = data.get("teams", [])
    print(f"\nFound {len(teams)} teams in league {args.league_id} ({args.season}):\n")
    existing = load_team_map()
    template = {}
    for t in teams:
        team_id = str(t["id"])
        name = f"{t.get('location', '')} {t.get('nickname', '')}".strip() or t.get("name", f"Team {team_id}")
        owner_hint = ""
        if t.get("owners"):
            owner_hint = f" (owner id: {t['owners'][0]})"
        print(f"  ESPN team {team_id}: \"{name}\"{owner_hint}")
        template[team_id] = existing.get(team_id, "FILL_IN_MANAGER_NAME")
    with open(TEAM_MAP_PATH, "w") as f:
        json.dump(template, f, indent=2)
    print(f"\nWrote {TEAM_MAP_PATH} - open it and replace FILL_IN_MANAGER_NAME with the")
    print("matching manager name from data/managers.json for each team, then re-run without --map-teams.")


def resolve_manager(team_id, team_map):
    name = team_map.get(str(team_id))
    if not name or name == "FILL_IN_MANAGER_NAME":
        return f"UNMAPPED_TEAM_{team_id}"
    return name


def _normalize(values):
    """Min-max scale a dict of {key: value} to {key: 0..1}. Flat fields (all equal) map to 0.5."""
    lo, hi = min(values.values()), max(values.values())
    if hi == lo:
        return {k: 0.5 for k in values}
    return {k: (v - lo) / (hi - lo) for k, v in values.items()}


def compute_power_rankings(schedule, week, team_map, prev_rankings):
    """
    Composite power score per manager, blending (see POWER_WEIGHTS):
      - win_pct: actual season record (ties = 0.5 win)
      - avg_points: season PPG, normalized against the field
      - expected_win_pct: "all-play" record - each week, a team's score is compared against
        every other team's score that same week (not just their real opponent). Beating a
        lower score = 1 expected win, tying = 0.5. This is the standard luck-adjusted record:
        a team with a great record but low expected wins has been winning close/lucky; a team
        with a poor record but high expected wins has just run into the league's best scores.
      - recent_form: win% + normalized PPG over the last ROLLING_WINDOW games (fewer early in
        the season), so a current hot streak can boost a team independent of their full-season
        record.
    Also computes (for display only, not part of the composite score) a strength-of-schedule
    rank: each manager's opponents' own season PPG (excluding their games against that manager),
    averaged and ranked 1 (toughest) to N (easiest) against the field - opponents played so far.
    remaining_sos_rank does the same for the unplayed regular-season schedule, rating each future
    opponent by their full season PPG to date.
    Returns a list of per-manager dicts (rank/manager/trend/delta plus the display stats used by
    season-2026.html's stacked bullet list), sorted best to worst.
    """
    played = [m for m in schedule if m.get("matchupPeriodId", 0) <= week and m.get("winner") not in (None, "UNDECIDED")]

    by_week = {}  # week -> [(manager, score), ...]
    results = {}  # manager -> [(week, own_score, win_fraction), ...] in week order
    opponents = {}  # manager -> [(week, opponent_manager), ...] (byes excluded - no opponent to weigh)
    for m in played:
        wk = m["matchupPeriodId"]
        home, away = m.get("home", {}), m.get("away", {})
        home_mgr = resolve_manager(home.get("teamId"), team_map)
        home_score = home.get("totalPoints", 0)
        by_week.setdefault(wk, []).append((home_mgr, home_score))
        results.setdefault(home_mgr, [])
        opponents.setdefault(home_mgr, [])
        if away:
            away_mgr = resolve_manager(away.get("teamId"), team_map)
            away_score = away.get("totalPoints", 0)
            by_week.setdefault(wk, []).append((away_mgr, away_score))
            results.setdefault(away_mgr, [])
            opponents.setdefault(away_mgr, [])
            if m["winner"] == "HOME":
                home_win, away_win = 1, 0
            elif m["winner"] == "AWAY":
                home_win, away_win = 0, 1
            else:
                home_win, away_win = 0.5, 0.5
            results[home_mgr].append((wk, home_score, home_win))
            results[away_mgr].append((wk, away_score, away_win))
            opponents[home_mgr].append((wk, away_mgr))
            opponents[away_mgr].append((wk, home_mgr))
        else:
            results[home_mgr].append((wk, home_score, 1))  # bye counts as a win, matches ESPN's own treatment

    managers = list(results.keys())
    if not managers:
        return []

    win_pct, avg_points, expected_win_pct, recent_form_raw = {}, {}, {}, {}
    for mgr in managers:
        games = results[mgr]
        games_played = len(games)
        win_pct[mgr] = sum(w for _, _, w in games) / games_played
        avg_points[mgr] = sum(s for _, s, _ in games) / games_played

        expected_wins = 0
        for wk, score, _ in games:
            field = by_week[wk]
            n_opp = len(field) - 1
            if n_opp <= 0:
                expected_wins += 1  # only team that played that week - can't compare, don't penalize
                continue
            beaten = sum(1 for m2, s2 in field if m2 != mgr and s2 < score)
            tied = sum(1 for m2, s2 in field if m2 != mgr and s2 == score)
            expected_wins += (beaten + 0.5 * tied) / n_opp
        expected_win_pct[mgr] = expected_wins / games_played

        recent = games[-ROLLING_WINDOW:]
        recent_win = sum(w for _, _, w in recent) / len(recent)
        recent_pts = sum(s for _, s, _ in recent) / len(recent)
        recent_form_raw[mgr] = {"win": recent_win, "pts": recent_pts}

    norm_avg_points = _normalize(avg_points)
    norm_recent_pts = _normalize({m: v["pts"] for m, v in recent_form_raw.items()})
    recent_form = {m: (recent_form_raw[m]["win"] + norm_recent_pts[m]) / 2 for m in managers}

    # Strength of schedule: each manager's opponents' own season PPG, averaged - then ranked
    # 1 (toughest slate) to N (easiest) against the field. Display-only, not part of composite.
    # Each opponent's PPG leaves out their game(s) against this manager - otherwise SoS partly
    # just re-measures this manager's own points against (a third of it after 3 weeks). Falls
    # back to the full PPG when the head-to-head is the opponent's only game (e.g. week 1).
    sos_value = {}
    for mgr in managers:
        opp_ratings = []
        for _, opp in opponents.get(mgr, []):
            h2h_weeks = {w for w, o in opponents[opp] if o == mgr}
            other = [s for w, s, _ in results[opp] if w not in h2h_weeks]
            opp_ratings.append(sum(other) / len(other) if other else avg_points[opp])
        sos_value[mgr] = (sum(opp_ratings) / len(opp_ratings)) if opp_ratings else 0
    sos_rank = {m: i + 1 for i, m in enumerate(sorted(managers, key=lambda m: sos_value[m], reverse=True))}

    # Remaining strength of schedule: the regular-season games not yet played, each future
    # opponent rated by their full season PPG so far, averaged and ranked 1 (hardest) to N
    # (easiest). Display-only like sos_rank. None once a manager has no regular-season games left.
    played_ids = {id(m) for m in played}
    remaining_opps = {mgr: [] for mgr in managers}
    for m in schedule:
        if id(m) in played_ids or m.get("playoffTierType", "NONE") != "NONE" or not m.get("away"):
            continue
        home_mgr = resolve_manager(m["home"].get("teamId"), team_map)
        away_mgr = resolve_manager(m["away"].get("teamId"), team_map)
        if home_mgr in remaining_opps and away_mgr in avg_points:
            remaining_opps[home_mgr].append(away_mgr)
        if away_mgr in remaining_opps and home_mgr in avg_points:
            remaining_opps[away_mgr].append(home_mgr)
    rem_value = {m: sum(avg_points[o] for o in opps) / len(opps) for m, opps in remaining_opps.items() if opps}
    rem_sos_rank = {m: i + 1 for i, m in enumerate(sorted(rem_value, key=lambda m: rem_value[m], reverse=True))}

    composite = {}
    for mgr in managers:
        composite[mgr] = (
            POWER_WEIGHTS["win_pct"] * win_pct[mgr]
            + POWER_WEIGHTS["avg_points"] * norm_avg_points[mgr]
            + POWER_WEIGHTS["expected_win_pct"] * expected_win_pct[mgr]
            + POWER_WEIGHTS["recent_form"] * recent_form[mgr]
        )

    ranked = sorted(managers, key=lambda m: composite[m], reverse=True)

    prev_rank_by_manager = {}
    prev_streak_by_manager = {}
    if prev_rankings:
        for r in prev_rankings.get("rankings", []):
            prev_rank_by_manager[r["manager"]] = r["rank"]
            prev_streak_by_manager[r["manager"]] = r.get("rank_streak", 1)

    output = []
    for i, mgr in enumerate(ranked):
        rank = i + 1
        prev_rank = prev_rank_by_manager.get(mgr)
        # delta = spots moved, positive = up (e.g. prev_rank 5 -> rank 2 is +3). 0 (not None) when
        # there's no prior week to compare against, so the front end can treat "no history" the
        # same as "no movement" without a separate null check.
        delta = (prev_rank - rank) if prev_rank is not None else 0
        if delta > 0:
            trend = "up"
        elif delta < 0:
            trend = "down"
        else:
            trend = "same"

        # rank_streak = consecutive published weeks (including this one) at this exact rank -
        # carries forward from the prior week's own streak when the rank hasn't moved, resets to
        # 1 the moment it does (or on a manager's first-ever ranked week).
        rank_streak = prev_streak_by_manager.get(mgr, 0) + 1 if trend == "same" else 1

        games_played = len(results[mgr])
        wins_actual = sum(w for _, _, w in results[mgr])
        recent_n = len(results[mgr][-ROLLING_WINDOW:])
        recent_wins = recent_form_raw[mgr]["win"] * recent_n

        output.append({
            "rank": rank,
            "manager": mgr,
            "trend": trend,
            "delta": delta,
            "rank_streak": rank_streak,
            # Display stats for season-2026.html's stacked bullet list (see renderPower there) -
            # record strings use :g (not a fixed decimal count) so a whole-number record reads
            # "2-0" while a tie-affected one still shows "1.5-0.5" rather than hiding it.
            "record_actual": f"{wins_actual:g}-{games_played - wins_actual:g}",
            "expected_wins": round(expected_win_pct[mgr] * games_played, 1),
            "ppg": round(avg_points[mgr], 1),
            "recent_games": recent_n,
            "recent_record": f"{recent_wins:g}-{recent_n - recent_wins:g}",
            "recent_ppg": round(recent_form_raw[mgr]["pts"], 1),
            "sos_rank": sos_rank[mgr],
            "sos_total": len(managers),
            "remaining_sos_rank": rem_sos_rank.get(mgr),
            "remaining_games": len(remaining_opps.get(mgr, [])),
        })

    return output


def starting_slots(lineup_slot_counts):
    """ESPN rosterSettings.lineupSlotCounts -> flat list of starting slot ids (bench/IR dropped),
    single-position slots first so optimal_lineup's search prunes faster (order doesn't change the
    optimum, only speed)."""
    slots = []
    for sid, n in sorted((int(k), v) for k, v in lineup_slot_counts.items()):
        if sid not in (20, 21):
            slots += [sid] * n
    slots.sort(key=lambda s: (s in (5, 23), s))
    return slots


def optimal_lineup(players, slots, locked=()):
    """players: tuple of (points, eligible_slots_tuple, name). Exact max-weight fill of `slots`
    (a list of slot ids, duplicates allowed) via memoized search - rosters are ~16 players and
    ~9 slots, so this is instant. A slot with no eligible player left stays empty (0).
    locked: (slot_id, player_index) pairs pinned in place first (mid-game injuries)."""
    slots = list(slots)
    pinned = []
    used0 = 0
    for slot_id, j in locked:
        if slot_id in slots:
            slots.remove(slot_id)
            pinned.append((slot_id, players[j][2], players[j][0]))
            used0 |= 1 << j
    slots = tuple(slots)

    @lru_cache(None)
    def go(i, used):
        if i == len(slots):
            return 0.0, ()
        best = None
        for j, (pts, elig, name) in enumerate(players):
            if used >> j & 1 or slots[i] not in elig:
                continue
            sub_pts, sub = go(i + 1, used | 1 << j)
            if best is None or sub_pts + pts > best[0]:
                best = (sub_pts + pts, ((slots[i], name, pts),) + sub)
        return best if best is not None else go(i + 1, used)
    rest_pts, rest = go(0, used0)
    return rest_pts + sum(p for _, _, p in pinned), tuple(pinned) + rest


def fetch_projected_points(league_id, season, week, creds, slots):
    """
    Each team's BEST POSSIBLE projected lineup for the week, not whatever lineup is set right now -
    early in the week managers haven't moved bye-week/injured starters yet, and a stale lineup
    (e.g. two starters on bye and an empty Head Coach slot) makes ESPN's own projection and the
    resulting spread meaningless. Uses ESPN's weekly projections (statSourceId 1 = projected,
    statSplitTypeId 1 = that single scoring period) for every non-IR roster player, fills `slots`
    (see starting_slots) with optimal_lineup, and returns {team_id: projected_points}. Players ESPN
    hasn't projected (bye weeks, OUT) count as 0, so they never make the optimal lineup.

    A starting slot the roster can't cover (every eligible player is projected at 0 - on bye or OUT -
    or there's no eligible player at all) is filled with the best-projected available free agent for that slot,
    since that's who the manager would pick up. Rostered backups always come first, however low their
    projection. Each team picks independently, so two teams can lean on the same free agent.
    """
    path = f"/apis/v3/games/ffl/seasons/{season}/segments/0/leagues/{league_id}"
    url = f"{API_HOST}{path}?view=mRoster&scoringPeriodId={week}"
    req = urllib.request.Request(url)
    if cookie_header(creds):
        req.add_header("Cookie", cookie_header(creds))
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, context=SSL_CONTEXT) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError:
        return {}  # projections are a nice-to-have; don't hard-fail the whole fetch over them

    def week_proj(player):
        for s in player.get("stats", []):
            if (s.get("scoringPeriodId") == week and s.get("seasonId") == season
                    and s.get("statSourceId") == 1 and s.get("statSplitTypeId") == 1):
                return round(s.get("appliedTotal", 0.0), 2)
        return 0.0

    free_agents = fetch_free_agent_projections(league_id, season, week, creds, slots, week_proj)
    projected = {}
    for t in data.get("teams", []):
        pool = []
        for entry in t.get("roster", {}).get("entries", []):
            if entry.get("lineupSlotId") == 21:  # IR can't be started
                continue
            player = entry.get("playerPoolEntry", {}).get("player", {})
            pool.append((week_proj(player), tuple(player.get("eligibleSlots", [])), player.get("fullName", "")))
        total, lineup = optimal_lineup(tuple(pool), tuple(slots))
        # A player projected at exactly 0 is on bye/OUT; a negative projection (a Head Coach expected to
        # lose) is still a real start, so it isn't replaced.
        filled = {(slot, name) for slot, name, pts in lineup if pts != 0}
        uncovered = list(slots)
        for slot, name in filled:
            uncovered.remove(slot)
        used = set()
        for slot in uncovered:
            fa = next((f for f in free_agents if slot in f[1] and f[2] not in used), None)
            if fa:
                used.add(fa[2])
                total += fa[0]
                print(f"  projected line: team {t['id']} has no {SLOT_NAMES.get(slot, slot)} to start, using free agent {fa[2]} ({fa[0]})")
        projected[t["id"]] = round(total, 1)
    return projected


SLOT_NAMES = {0: "QB", 2: "RB", 4: "WR", 6: "TE", 5: "WR/TE", 19: "HC", 23: "FLEX"}


def fetch_free_agent_projections(league_id, season, week, creds, slots, week_proj, limit=300):
    """Available players (free agents + waivers) at the starting positions, as (projected points,
    eligible slots, name) sorted best first, for filling bye-week holes in fetch_projected_points."""
    path = f"/apis/v3/games/ffl/seasons/{season}/segments/0/leagues/{league_id}"
    url = f"{API_HOST}{path}?view=kona_player_info&scoringPeriodId={week}"
    flt = {"players": {"filterStatus": {"value": ["FREEAGENT", "WAIVERS"]},
                       "filterSlotIds": {"value": sorted({s for s in slots if s in (0, 2, 4, 6, 19)})}, "limit": limit,
                       "sortPercOwned": {"sortPriority": 1, "sortAsc": False}}}
    req = urllib.request.Request(url)
    if cookie_header(creds):
        req.add_header("Cookie", cookie_header(creds))
    req.add_header("Accept", "application/json")
    req.add_header("x-fantasy-filter", json.dumps(flt))
    try:
        with urllib.request.urlopen(req, context=SSL_CONTEXT) as resp:
            players = json.loads(resp.read()).get("players", [])
    except urllib.error.HTTPError:
        return []
    out = []
    for p in players:
        pl = p.get("player", {})
        pts = week_proj(pl)
        if pts > 0:
            out.append((pts, tuple(pl.get("eligibleSlots", [])), pl.get("fullName", "")))
    return sorted(out, key=lambda f: -f[0])


def _round_half(x):
    return round(x * 2) / 2


def cmd_fetch_week(args, creds):
    team_map = load_team_map()
    if not team_map:
        print("No scripts/espn_team_map.json found. Run with --map-teams first.")
        sys.exit(1)

    data = fetch_league_raw(args.league_id, args.season, ["mMatchupScore", "mTeam", "mScoreboard", "mSettings"], creds)

    current_week = data.get("scoringPeriodId")
    week = args.week or current_week
    if not week:
        print("ERROR: could not auto-detect the current week, and none was given via --week.")
        sys.exit(1)

    teams_by_id = {t["id"]: t for t in data.get("teams", [])}
    division_by_id = {d["id"]: d["name"] for d in data.get("settings", {}).get("scheduleSettings", {}).get("divisions", [])}
    # Live projections only make sense for the current week - past weeks are already decided, and
    # future weeks haven't got games loaded yet, so don't waste a call fetching them.
    slots = starting_slots(data.get("settings", {}).get("rosterSettings", {}).get("lineupSlotCounts", {}))
    projected_by_team = fetch_projected_points(args.league_id, args.season, current_week, creds, slots) if current_week else {}
    # Live scores for the week in progress: ESPN leaves totalPoints at 0 until a week is final and keeps
    # the running score in totalPointsLive, which it only returns when asked for that scoring period.
    live_by_team = {}
    if current_week:
        live = fetch_league_raw(args.league_id, args.season, ["mMatchupScore", "mScoreboard"], creds, f"scoringPeriodId={current_week}")
        for m in live.get("schedule", []):
            if m.get("matchupPeriodId") == current_week:
                for side in ("home", "away"):
                    if side in m and m[side].get("totalPointsLive") is not None:
                        live_by_team[m[side]["teamId"]] = round(m[side]["totalPointsLive"], 2)
    def score_of(m, side):
        t = m.get(side) or {}
        pts = t.get("totalPoints", 0)
        if m.get("matchupPeriodId") == current_week and m.get("winner") == "UNDECIDED" and not pts:
            pts = live_by_team.get(t.get("teamId"), pts)
        return pts

    # ---- Matchups ----
    # Rebuild EVERY played-or-current week's entry from the schedule ESPN just returned, not just
    # the "current" week - ESPN's mMatchupScore view returns the full season schedule (final
    # scores included) in one response, so this is free. Only filtering to the current week here
    # was the bug that froze past weeks at 0-0/UNDECIDED forever once ESPN's scoringPeriodId moved
    # on: a week's matchups.json entry would only ever be written while that week was "current",
    # so the win never landed for the earlier week's actual final score once the next week began.
    matchups_path = SITE_DIR / "data" / "season_2026" / "matchups.json"
    all_matchups = _load_json_list(matchups_path)
    periods = sorted(set(
        m.get("matchupPeriodId") for m in data.get("schedule", [])
        if m.get("matchupPeriodId") is not None and (not current_week or m["matchupPeriodId"] <= current_week)
    ))
    for wk in periods:
        wk_matchups = []
        for m in data.get("schedule", []):
            if m.get("matchupPeriodId") != wk:
                continue
            home = m.get("home", {})
            away = m.get("away", {})
            is_current = (wk == current_week)
            home_proj = projected_by_team.get(home.get("teamId")) if is_current else None
            away_proj = projected_by_team.get(away.get("teamId")) if (away and is_current) else None

            line = None
            if away and home_proj is not None and away_proj is not None:
                diff = home_proj - away_proj
                favorite = resolve_manager(home.get("teamId"), team_map) if diff >= 0 else resolve_manager(away.get("teamId"), team_map)
                line = {
                    "favorite": favorite,
                    "spread": _round_half(abs(diff)),
                    "over_under": _round_half(home_proj + away_proj),
                }

            wk_matchups.append({
                "home_manager": resolve_manager(home.get("teamId"), team_map),
                "home_score": score_of(m, "home"),
                "home_projected": home_proj,
                "away_manager": resolve_manager(away.get("teamId"), team_map) if away else None,
                "away_score": score_of(m, "away") if away else None,
                "away_projected": away_proj,
                "winner": m.get("winner"),  # HOME / AWAY / UNDECIDED / TIE
                "line": line,
            })
        all_matchups = [w for w in all_matchups if w.get("week") != wk]
        all_matchups.append({
            "week": wk,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "games": wk_matchups,
        })

    all_matchups.sort(key=lambda w: w["week"])
    _write_json(matchups_path, all_matchups)
    print(f"Wrote matchups for weeks {periods} -> {matchups_path}")

    # ---- Standings ----
    standings = []
    for t in data.get("teams", []):
        record = t.get("record", {}).get("overall", {})
        standings.append({
            "manager": resolve_manager(t["id"], team_map),
            "division": division_by_id.get(t.get("divisionId"), "Unknown"),
            "wins": record.get("wins", 0),
            "losses": record.get("losses", 0),
            "ties": record.get("ties", 0),
            "points_for": round(record.get("pointsFor", 0), 1),
            "points_against": round(record.get("pointsAgainst", 0), 1),
            "streak_type": record.get("streakType"),
            "streak_length": record.get("streakLength"),
        })
    standings.sort(key=lambda s: (-s["wins"], -s["points_for"]))

    standings_path = SITE_DIR / "data" / "season_2026" / "standings.json"
    _write_json(standings_path, {
        "week": week,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "standings": standings,
    })
    print(f"Wrote standings as of week {week} -> {standings_path}")

    # ---- Full regular-season schedule + playoff format (for the Playoff Odds simulator and the
    # matchup previews, which need every future week; matchups.json only holds played/current weeks) ----
    sched_settings = data.get("settings", {}).get("scheduleSettings", {})
    reg_weeks = sched_settings.get("matchupPeriodCount") or 14
    po_teams = sched_settings.get("playoffTeamCount") or 6
    rounds = math.ceil(math.log2(max(2, po_teams)))
    po_len = sched_settings.get("playoffMatchupPeriodLength") or 1
    schedule_rows = []
    for m in data.get("schedule", []):
        wk = m.get("matchupPeriodId")
        if not wk or wk > reg_weeks or not m.get("away"):
            continue
        schedule_rows.append({
            "week": wk,
            "home": resolve_manager(m["home"].get("teamId"), team_map),
            "away": resolve_manager(m["away"].get("teamId"), team_map),
            "home_score": m["home"].get("totalPoints", 0),
            "away_score": m["away"].get("totalPoints", 0),
            "winner": m.get("winner"),  # HOME / AWAY / TIE / UNDECIDED
        })
    schedule_rows.sort(key=lambda r: (r["week"], r["home"]))
    _write_json(SITE_DIR / "data" / "season_2026" / "schedule.json", {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "current_week": current_week,
        "regular_season_weeks": reg_weeks,
        "playoff_teams": po_teams,
        "playoff_weeks": list(range(reg_weeks + 1, reg_weeks + 1 + rounds * po_len)),
        "bye_seeds": 2 ** rounds - po_teams,  # 6 teams in an 8-slot bracket = top 2 seeds get a bye
        # NWL seeding (confirmed by Hunter): division winners take seeds 1-3 by record, then wild cards
        # by record; total points break ties (ESPN playoffSeedingRule).
        "seeding": {"division_winners_first": True, "tiebreak": sched_settings.get("playoffSeedingRule", "TOTAL_POINTS_SCORED")},
        "divisions": {s["manager"]: s["division"] for s in standings},
        "games": schedule_rows,
    })
    print(f"Wrote {len(schedule_rows)} regular-season games -> data/season_2026/schedule.json")

    # ---- Shotgun counter (zero / negative starters per completed week) ----
    try:
        fetch_zero_starts(args.league_id, args.season, schedule_rows, creds, team_map)
    except Exception as e:  # noqa: BLE001 - never let this break the main pull
        print(f"WARNING: shotgun counter not updated: {e}")

    # ---- Power rankings (computed draft) / commentary stub (editorial - blurbs are factual,
    # never opinion; still requires Hunter's review before publishing) ----
    power_path = SITE_DIR / "data" / "season_2026" / "power_rankings.json"
    existing_power = _load_json_list(power_path)
    prior_weeks = [e for e in existing_power if e["week"] < week]
    prev_entry = max(prior_weeks, key=lambda e: e["week"]) if prior_weeks else None

    computed_rankings = compute_power_rankings(data.get("schedule", []), week, team_map, prev_entry)
    _ensure_stub(power_path, week, {
        "week": week,
        "published": False,
        "rankings": computed_rankings,
    })
    _ensure_stub(SITE_DIR / "data" / "season_2026" / "commentary.json", week, {
        "week": week,
        "published": False,
        "title": "",
        "body": "",
    })
    print("Power rankings are computed (see POWER_WEIGHTS at the top of this script to tune the "
          "methodology) and commentary is a blank stub - both are published: false until you "
          "review/edit them and flip that flag to true.")


def fetch_zero_starts(league_id, season, schedule_rows, creds, team_map):
    """Shotgun counter data (2026 Hub Standings tab): every non-Head-Coach starter who scored 0 or less in a
    completed week. League lingo (Hunter): a zero is a "shotgun", a negative is a "snorkel", and two zeros in
    one week is a "double barrel". Starters hurt during their game still count but are flagged `hurt` (same
    play-by-play detection as compute_best_ball.py). Completed weeks are kept as they are, except the latest
    one, which is refetched each run to pick up stat corrections."""
    import compute_best_ball as cbb  # lazy: it imports this module
    path = SITE_DIR / "data" / "season_2026" / "zero_starts.json"
    data = json.loads(path.read_text()) if path.exists() else {"weeks": {}}
    done = sorted({r["week"] for r in schedule_rows} - {r["week"] for r in schedule_rows if r["winner"] == "UNDECIDED"})
    if not done:
        return
    for wk in done:
        if str(wk) in data["weeks"] and wk != done[-1]:
            continue
        box = fetch_league_raw(league_id, season, ["mMatchupScore", "mBoxscore"], creds, f"scoringPeriodId={wk}")
        try:
            hurt = cbb.injured_out(season, wk)
        except Exception as e:  # noqa: BLE001 - injury flags are a nice-to-have
            print(f"  (couldn't check mid-game injuries for week {wk}: {e})")
            hurt = set()
        rows = []
        for m in box.get("schedule", []):
            if m.get("matchupPeriodId") != wk:
                continue
            for side in ("home", "away"):
                if side not in m:
                    continue
                mgr = resolve_manager(m[side]["teamId"], team_map)
                for e in (m[side].get("rosterForCurrentScoringPeriod") or {}).get("entries", []):
                    slot, pl = e["lineupSlotId"], e["playerPoolEntry"]["player"]
                    if slot in (cbb.BENCH, cbb.IR, cbb.HC) or pl.get("id", 0) < 0:
                        continue
                    pts = round(e["playerPoolEntry"].get("appliedStatTotal") or 0, 2)
                    if pts <= 0:
                        team = cbb.PRO_TEAM_ABBR.get(pl.get("proTeamId"))
                        rows.append({"manager": mgr, "player": pl.get("fullName"), "team": team, "points": pts,
                                     "hurt": bool(team and cbb._short_key(team, pl.get("fullName", "")) in hurt)})
        data["weeks"][str(wk)] = rows
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    data["through_week"] = done[-1]
    _write_json(path, data)
    print(f"Wrote zero starts through week {done[-1]} -> data/season_2026/zero_starts.json")


def _load_json_list(path):
    if not path.exists():
        return []
    with open(path) as f:
        return json.load(f)


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)


def _ensure_stub(path, week, stub):
    entries = _load_json_list(path)
    if any(e.get("week") == week for e in entries):
        return  # don't clobber an entry that's already being edited
    entries.append(stub)
    entries.sort(key=lambda e: e["week"])
    _write_json(path, entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--league-id", type=int, default=DEFAULT_LEAGUE_ID)
    parser.add_argument("--season", type=int, default=datetime.now().year)
    parser.add_argument("--week", type=int, default=None, help="Defaults to ESPN's current scoring period")
    parser.add_argument("--map-teams", action="store_true", help="Print/update the ESPN team ID -> manager mapping and exit")
    args = parser.parse_args()

    creds = load_credentials()
    if args.map_teams:
        cmd_map_teams(args, creds)
    else:
        cmd_fetch_week(args, creds)


if __name__ == "__main__":
    main()
