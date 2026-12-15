import json
D='/home/claude/nwl_site/data/season_2026/'
C=json.load(open(D+'playoff_comps.json'))['teams']
sim={'Ainsworth':33.5,'Goetz':20.1,'Larson':19.2,'Stover':12.3,'Glaser':8.6,'Prodahl':6.3}
fin_name={1:'Champion',2:'Runner-up',3:'3rd place',4:'4th place',5:'5th place',6:'6th place'}
def ordn(n): return f"{n}{'th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
def sos(r):
    if r<=4: return f"{ordn(r)}-toughest"
    e=13-r
    if e==1: return "easiest"
    return f"{ordn(e)}-easiest" if e<=4 else f"{ordn(r)}-toughest"
def pa(r): return f"{ordn(r)}-fewest PA" if r<=6 else f"{ordn(13-r)}-most PA"
def build(t):
    e=t['early'];mix=', '.join(f"{n} {p}" for p,n in e.items() if n and p!='HC') or 'no skill picks'
    ss=t.get('start_share')
    return mix,ss
def col(t,is26):
    mix,ss=build(t)
    return {'Record':f"{t['wins']}-{t['losses']}",
     'Scoring':f"{ordn(t['pf_rank'])} PF<br>{pa(t['pa_rank'])}",
     'Wins':f"{t['close_wins']} of {t['wins']} under 9<br>{t['big_wins']} by 25+, avg {t['avg_win_pts']:.0f}",
     'Schedule':f"{sos(t['sos_rank'])}<br>opp. win% {t['opp_win_pct']*100:.0f}",
     'Luck':f"{t['luck']:+.1f} wins<br>vs. all-play",
     'Build':mix+('' if not ss else f"<br>starters {round(ss.get('RB',0)*100)}% RB, {round(ss.get('WR',0)*100)}% WR"),
     'Finish':'Pending' if is26 else fin_name[t['final_finish']]}
def tbl(mgr):
    v=C[mgr];c=v['comps'][0];p=v['profile'];q=c['profile']
    a=col(p,True);b=col(q,False)
    rows=[{'k':k,'a':a[k],'b':b[k]} for k in ['Record','Scoring','Wins','Schedule','Luck','Build','Finish']]
    rows[-1]['_hl']=True
    return {'id':f'comp-{mgr.lower()}','type':'table','wrap':True,'title':f"{mgr} vs. {c['season']} {c['manager']}",
      'columns':[{'key':'k','label':''},{'key':'a','label':f"2026 {mgr}"},{'key':'b','label':f"{c['season']} {c['manager']}"}],
      'rows':rows,'note':f"Match score {c['distance']} (lower is closer). Close win = margin under 9 points; big win = 25 or more."}
mgrs=['Ainsworth','Larson','Goetz','Stover','Glaser','Prodahl']
V=[]
V.append({'id':'field','type':'table','title':'The field','columns':[{'key':'seed','label':'#','num':True},{'key':'m','label':'Team','manager':True},{'key':'rec','label':'Record'},{'key':'pf','label':'PF'},{'key':'pa','label':'PA'},{'key':'odds','label':'Title','num':True}],
 'rows':[{'seed':C[m]['seed'],'m':m,'rec':f"{C[m]['profile']['wins']}-{C[m]['profile']['losses']}",'pf':ordn(C[m]['profile']['pf_rank']),'pa':ordn(C[m]['profile']['pa_rank']),'odds':f"{sim[m]}%",'_top':C[m]['seed']==3} for m in sorted(mgrs,key=lambda m:C[m]['seed'])],
 'note':"PA rank 1st = fewest points allowed. Title odds from the site's playoff simulator (re-seeding after the first round)."})
V.append({'id':'odds','type':'bar','title':'Championship odds','bars':[{'manager':m,'label':f"#{C[m]['seed']} seed",'value':sim[m],'display':f"{sim[m]}%"} for m in sorted(mgrs,key=lambda m:-sim[m])]})
V.append({'id':'base','type':'table','title':'What 13 playoffs say','columns':[{'key':'s','label':'Signal'},{'key':'h','label':'Titles'},{'key':'n','label':'2026'}],
 'rows':[{'s':'Top-two record','h':'8 of 13','n':'Ainsworth, Larson'},{'s':'Points-for leader','h':'6 of 13','n':'Goetz'},{'s':'11+ wins','h':'3 of 9','n':'Ainsworth, Larson'},{'s':'.500 or worse','h':'2 of 11','n':'Prodahl (7-7)'}],
 'note':"Top-two record ranks by wins, then points for, among all 12 teams. Every points-for leader since 2013 made the playoffs."})
for m in mgrs: V.append(tbl(m))
B={}
B['intro']="Regular season over. Ainsworth and Larson have the byes; Goetz plays Prodahl and Stover plays Glaser in Week 15, then the survivors re-seed (the #1 seed plays the lowest remaining seed). For each of the six, I found the closest of the 78 playoff teams since 2013: how they won their games, the kind of roster they built, how hard their schedule was, and where that team finished."
body=f"""{B['intro']}

{{{{visual:field}}}}

{{{{visual:odds}}}}

## What history says

Eight of 13 champions came from the top two records and six of 13 came from the points-for leader. That favors Ainsworth, Larson and Goetz. The warning label is Prodahl: two teams at .500 or worse have won the title (Conlin 2020, Zogg 2024), and Prodahl himself was 7-7 in 2024 and finished 6th.

{{{{visual:base}}}}

## How the matches were made

Each of the six was compared with every prior playoff team on points for and against (relative to the league average that season), average win margin, share of wins that were close, schedule difficulty, luck, and what they drafted in rounds 1-4. Margins are shown as raw points, but the matching is era-adjusted.

## #1 Ainsworth: 2020 Palaia

Ainsworth wins by a lot: six wins by 25-plus, the same as Palaia in 2020, and he has the 4th-easiest schedule in the league. Palaia also went 11-2 with a top-two offense and the league's best defense, then finished 2nd behind a 6-7 Conlin team. Both built around two RBs and two WRs early, and Ainsworth's 11-3 came with +2.4 wins of luck.

{{{{visual:comp-ainsworth}}}}

## #2 Larson: 2021 Prodahl

Larson has the fewest points allowed in the league and only the 5th-best offense, which is the 2021 Prodahl profile almost exactly (10-4, best defense, 6th-best offense, +2.9 luck). That team finished 3rd. Larson is +3.5 wins ahead of his all-play record, the most in the field, and he went 2-12 last year.

{{{{visual:comp-larson}}}}

## #3 Goetz: 2024 Zogg

Goetz has the most points in the league, the 2nd-most points allowed, the easiest schedule in the league and only one win by fewer than 9. That is almost a copy of 2024 Zogg: 7-7, the same points-for rank, the easiest schedule in the league, one close win, and negative luck. Zogg won the championship. The second match, 2022 Palaia (10-4, 2nd-best offense), finished 2nd. Goetz won Week 14 without Jahmyr Gibbs, who sat out with an ankle injury, and Chuba Hubbard keeps the backfield strong.

{{{{visual:comp-goetz}}}}

## #4 Stover: 2021 Larson

Stover's wins are blowouts, not squeakers: six by 25-plus and 3rd in both points for and against. The 2021 Larson comp (8-6, 4th/4th) finished 6th, which is the risk of a wild-card team that looks good but has no bye. Stover's core is Josh Allen, Tony Pollard, Josh Jacobs and George Kittle, with no injury flags among his top players.

{{{{visual:comp-stover}}}}

## #5 Glaser: 2020 Goetz

Glaser lives on his top WR: Jaxon Smith-Njigba produced about a fifth of his starter points. His closest match is 2020 Goetz (7-6, 2 RBs and 2 WRs drafted early), who finished 3rd. The difference is the schedule: Glaser's 9-5 came against the 2nd-easiest schedule in the league, while Goetz faced the 4th-toughest. Trevor Lawrence is questionable.

{{{{visual:comp-glaser}}}}

## #6 Prodahl: 2025 Hagan

Prodahl is the only playoff team without a winning record, and the closest comp is last year's Hagan, who went 8-6, won only 2 games by 25-plus, and finished 3rd. Prodahl is a WR-first build (3 early WRs). His best argument: the Week 15 projection favors him over Goetz by 8.4.

{{{{visual:comp-prodahl}}}}

## What it adds up to

Five of the six closest matches did not win the title. The exception is the one for Goetz: 2024 Zogg won it as a 7-7 points leader with the easiest schedule. Four of the last five champions led the league in points, and that is Goetz.

Wild-card round: Stover is projected 109.8-103.2 over Glaser, and Prodahl is projected 115.6-107.2 over Goetz."""
print(len(body))
e={'week':15,'published':False,'title':'Playoff Preview: Six Teams and Their Closest Historical Match','body':body,'visuals':V}
c=json.load(open(D+'commentary.json'))
c=[x for x in c if x['week']!=15]+[e]
c.sort(key=lambda x:x['week'])
json.dump(c,open(D+'commentary.json','w'),indent=2,ensure_ascii=False)
