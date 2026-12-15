"""Playoff-team profiles and historical comparisons (read-only; writes data/season_2026/playoff_comps.json).

For every NWL playoff team (final_finish <= 6, 2013-2025) and the 2026 playoff field, builds regular-season profiles:
scoring (ppg and points against vs. that season's league average), how wins happened (margins, era-adjusted as a
share of the season's average team score), strength of schedule (opponents' scoring and win rate), luck (wins minus
all-play expected wins) and personnel (draft capital by position, rounds 1-4). Each 2026 team is matched to the closest
historical playoff team by a weighted z-score distance. Run: python3 scripts/playoff_comps.py
"""
import json, math, statistics as st, collections
from pathlib import Path
D = Path(__file__).resolve().parent.parent / "data"
J = lambda p: json.load(open(D / p))

ws = J("weekly_scores.json"); mr = J("matchup_results.json"); tsr = J("team_seasons_regular.json")
picks = J("draft_picks.json"); g26 = J("season_2026/draft_grades_2026.json")
reg = collections.defaultdict(set)
for r in ws:
    if r["game_type"] == "regular": reg[r["season"]].add(int(r["week"]))
reg["2026"] = set(range(1, 15))

games = collections.defaultdict(list)  # (season, mgr) -> [(week, pts, opp_pts, opp)]
for m in mr:
    s, w = m["season"], int(m["week"])
    if w not in reg.get(s, ()): continue
    a, b = float(m["winning_score"]), float(m["losing_score"])
    games[(s, m["winner"])].append((w, a, b, m["loser"])); games[(s, m["loser"])].append((w, b, a, m["winner"]))
# 2026 from matchups.json (regular season, finished)
for wk in J("season_2026/matchups.json"):
    if wk["week"] in reg["2026"]:
        for g in wk["games"]:
            if g["winner"] not in ("HOME", "AWAY"): continue
            h, a = g["home_manager"], g["away_manager"]
            games[("2026", h)].append((wk["week"], g["home_score"], g["away_score"], a)); games[("2026", a)].append((wk["week"], g["away_score"], g["home_score"], h))

seasons = sorted({s for s, _ in games})
teams = {}
for s in seasons:
    mg = [m for (ss, m) in games if ss == s]
    allg = [x for m in mg for x in games[(s, m)]]
    lg = sum(x[1] for x in allg) / len(allg)
    stats = {}
    for m in mg:
        gs = games[(s, m)]; n = len(gs)
        wins = [x for x in gs if x[1] > x[2]]; losses = [x for x in gs if x[1] < x[2]]
        stats[m] = dict(n=n, w=len(wins), l=len(losses), pf=sum(x[1] for x in gs) / n, pa=sum(x[2] for x in gs) / n)
    for m in mg:
        gs = games[(s, m)]; n = stats[m]["n"]
        wins = [x for x in gs if x[1] > x[2]]; losses = [x for x in gs if x[1] < x[2]]
        # all-play expectation
        ap = 0
        for w, p, o, opp in gs:
            week_scores = [x[1] for mm in mg for x in games[(s, mm)] if x[0] == w and mm != m]
            ap += sum(1 for sc in week_scores if p > sc) / max(1, len(week_scores))
        opps = [x[3] for x in gs]
        # same method as the site's power-rankings SOS: each opponent's scoring average leaving out their games against this team
        def _oth(o):
            xs = [x[1] for x in games[(s, o)] if x[3] != m]
            return sum(xs) / len(xs) if xs else stats[o]["pf"]
        opp_pf = sum(_oth(o) for o in opps) / n
        opp_wp = sum((stats[o]["w"] / stats[o]["n"]) for o in opps) / n
        close = sum(1 for x in wins if (x[1] - x[2]) / lg < 0.09)
        row = dict(season=s, manager=m, games=n, wins=len(wins), losses=len(losses),
                   ppg=round(stats[m]["pf"], 1), pa=round(stats[m]["pa"], 1), league_ppg=round(lg, 1),
                   ppg_z=(stats[m]["pf"] - lg) / lg, pa_z=(stats[m]["pa"] - lg) / lg,
                   win_margin=(sum(x[1] - x[2] for x in wins) / len(wins) / lg) if wins else 0,
                   loss_margin=(sum(x[2] - x[1] for x in losses) / len(losses) / lg) if losses else 0,
                   close_win_share=close / len(wins) if wins else 0, close_wins=close,
                   close_losses=sum(1 for x in losses if (x[2] - x[1]) / lg < 0.09),
                   big_wins=sum(1 for x in wins if (x[1] - x[2]) / lg >= 0.25),
                   opp_pf_z=(opp_pf - lg) / lg, opp_win_pct=opp_wp, luck=len(wins) - ap,
                   avg_win_pts=(sum(x[1] - x[2] for x in wins) / len(wins)) if wins else 0)
        teams[(s, m)] = row
# rank PF/PA within season
for s in seasons:
    grp = [t for k, t in teams.items() if k[0] == s]
    for t in grp:
        t["pf_rank"] = 1 + sum(1 for o in grp if o["ppg"] > t["ppg"]); t["pa_rank"] = 1 + sum(1 for o in grp if o["pa"] < t["pa"])
        t["sos_rank"] = 1 + sum(1 for o in grp if o["opp_pf_z"] > t["opp_pf_z"])  # 1 = toughest

# personnel: draft capital rounds 1-4 by position
pers = collections.defaultdict(lambda: collections.Counter())
for p in picks:
    if int(p["round"]) <= 4: pers[(p["season"], p["manager"])][p["position"]] += 1
for m in g26["managers"]:
    for p in m["picks"]:
        if p["round"] <= 4: pers[("2026", m["manager"])][p["position"]] += 1
for k, t in teams.items():
    c = pers[k]; tot = sum(c[x] for x in ("QB", "RB", "WR", "TE")) or 1
    t["early"] = {x: c[x] for x in ("QB", "RB", "WR", "TE", "HC")}
    t["rb_share"] = c["RB"] / tot; t["wr_share"] = c["WR"] / tot; t["qb_early"] = c["QB"]; t["te_early"] = c["TE"]

# in-season starter points by position (2022+), for descriptions
pw = J("player_weeks.json"); pl = pw["players"]
for s, sd in pw["seasons"].items():
    tm = sd["team_map"]; wk = sd["weeks"]
    agg = collections.defaultdict(lambda: collections.Counter())
    for w, rows in wk.items():
        if int(w) not in reg.get(s, ()): continue
        for r in rows:
            mgr = tm.get(str(r[0])) if not isinstance(r[0], str) or r[0].isdigit() else r[0]
            if r[2] in ("B", "IR", "BE"): continue
            pos = pl.get(str(r[1]), [None, "?"])[1]
            agg[mgr][pos] += r[3]
    for m, c in agg.items():
        if (s, m) in teams:
            tot = sum(c.values()) or 1
            teams[(s, m)]["start_share"] = {k: round(v / tot, 3) for k, v in c.items()}

field = [k for k, t in teams.items() if k[0] != "2026" and any(r["season"] == k[0] and r["manager"] == k[1] and int(r["final_finish"]) <= 6 for r in tsr)]
fin = {(r["season"], r["manager"]): int(r["final_finish"]) for r in tsr}
for k in field: teams[k]["final_finish"] = fin[k]

# 2026 playoff field (seeds from the final standings)
stn = J("season_2026/standings.json")["standings"]
div = J("season_2026/schedule.json")["divisions"]
win = {d: max((t for t in stn if t["division"] == d), key=lambda t: (t["wins"], t["points_for"])) for d in ("Gold", "Silver", "Bronze")}
dw = sorted(win.values(), key=lambda t: (-t["wins"], -t["points_for"]))
rest = sorted((t for t in stn if t not in dw), key=lambda t: (-t["wins"], -t["points_for"]))[:3]
seed = {t["manager"]: i + 1 for i, t in enumerate(dw + rest)}
cur = [("2026", m) for m in seed]

FEATS = [("ppg_z", 1.0), ("pa_z", 1.0), ("win_margin", 1.0), ("close_win_share", 1.0), ("opp_pf_z", 0.8), ("opp_win_pct", 0.8),
         ("luck", 0.6), ("rb_share", 0.5), ("wr_share", 0.5), ("qb_early", 0.4), ("te_early", 0.3)]
sd = {f: (st.pstdev([teams[k][f] for k in field]) or 1) for f, _ in FEATS}
def dist(a, b): return math.sqrt(sum(w * ((teams[a][f] - teams[b][f]) / sd[f]) ** 2 for f, w in FEATS))
out = {}
for k in cur:
    ranked = sorted(((dist(k, h), h) for h in field))
    out[k[1]] = dict(seed=seed[k[1]], profile=teams[k], comps=[dict(season=h[0], manager=h[1], distance=round(d, 2), profile=teams[h]) for d, h in ranked[:3]])
json.dump(dict(method=[f for f, _ in FEATS], teams=out), open(D / "season_2026" / "playoff_comps.json", "w"), indent=1, default=lambda x: round(x, 4))
fmt = lambda t: f"{t['season']} {t['manager']:<10} {t['wins']}-{t['losses']} ppg {t['ppg']} (z {t['ppg_z']:+.2f}) pa {t['pa']} (z {t['pa_z']:+.2f}) winM {t['win_margin']:.2f} close {t['close_wins']}/{t['wins']} bigW {t['big_wins']} lossM {t['loss_margin']:.2f} cL {t['close_losses']} sos_pf {t['opp_pf_z']:+.3f} sosRk {t['sos_rank']} oppW% {t['opp_win_pct']:.2f} luck {t['luck']:+.1f} early {t['early']} fin {t.get('final_finish','-')}"
for m, v in sorted(out.items(), key=lambda kv: kv[1]["seed"]):
    print(f"\n#{v['seed']} {fmt(v['profile'])}  startshare {v['profile'].get('start_share')}")
    for c in v["comps"]: print(f"    d={c['distance']}: {fmt(c['profile'])}")
