from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import os
import db
from providers import now_et, espn_games, kalshi_series, bdl_games, event_tickers, team_code, SERIES
from settlement import grade_market
LOCK=Lock()

def refresh(days=3):
    if not LOCK.acquire(blocking=False):return {"busy":True}
    try:
        db.init()
        today=now_et().date()
        dates=[today-timedelta(days=i) for i in range(days)]
        time=now_et().isoformat()
        report={"time":time,"sources":{},"errors":[]}
        games=[]
        for day in dates:
            try:
                fetched=espn_games(day)
                for game in fetched:game["score_fetched_at"]=time
                games.extend(fetched);report["sources"]["ESPN "+str(day)]="OK"
            except Exception as e: report["sources"]["ESPN "+str(day)]="Error";report["errors"].append(f"ESPN {day}: {type(e).__name__}")
        existing=db.snapshot(str(dates[-1]),str(today))["games"]
        # Keep last-known game metadata to show cached rows on a source outage.
        lookup={g["id"]:g for g in existing}
        lookup.update({g["id"]:g for g in games})
        games=list(lookup.values())
        if os.getenv("BALLDONTLIE_API_KEY"):
            for day in dates:
                try:
                    rows=bdl_games(day); report["sources"]["BALLDONTLIE "+str(day)]="OK"
                    keyed={(team_code(x["visitor_team"]["abbreviation"]),team_code(x["home_team"]["abbreviation"])):x for x in rows}
                    for g in games:
                        if g["date"]!=str(day):continue
                        b=keyed.get((g["away_code"],g["home_code"]))
                        if b and g["final"] and b.get("status")=="Final":
                            g["crosscheck"]="Match" if (g["away_score"],g["home_score"])==(b["visitor_team_score"],b["home_team_score"]) else "Mismatch"
                except Exception as e:report["sources"]["BALLDONTLIE "+str(day)]="Error";report["errors"].append(f"BALLDONTLIE {day}: {type(e).__name__}")
        else:report["sources"]["BALLDONTLIE"]="Not configured (optional)"
        events={event:g for g in games for event in event_tickers(g).values()}
        matched=[]
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures={s:pool.submit(kalshi_series,s,dates[-1]-timedelta(days=2),today) for s in SERIES}
            for series,future in futures.items():
                try:
                    rows=future.result();report["sources"][series]="OK"
                    for m in rows:
                        game=events.get(m.get("event_ticker"))
                        if game:
                            graded=grade_market(game,m)
                            if graded:matched.append(graded)
                except Exception as e:report["sources"][series]="Error";report["errors"].append(f"{series}: {type(e).__name__}")
        report.update(games=len(games),matched_markets=len(matched),unmatched_games=len(set(g["id"] for g in games)-{m["game_id"] for m in matched}))
        db.save(games,matched,report)
        return report
    finally:LOCK.release()

if __name__=="__main__":
    import json
    print(json.dumps(refresh(),indent=2))
