"""Read-only HTTP clients; no order or account endpoints."""
import os
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from concurrent.futures import ThreadPoolExecutor
import pytz
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ET = pytz.timezone("America/New_York")
ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
KALSHI = "https://external-api.kalshi.com/trade-api/v2"
BDL = "https://api.balldontlie.io/nba/v1/games"
SERIES = ("KXNBASPREAD", "KXNBATOTAL")
ALIASES = {"GS":"GSW","NY":"NYK","NO":"NOP","SA":"SAS","UTAH":"UTA","WSH":"WAS","PHO":"PHX","BKN":"BKN"}

def now_et():
    return datetime.now(ET)

def get_json(url, params, headers=None):
    with requests.Session() as session:
        retry = Retry(total=2, backoff_factor=1, status_forcelist=(429,500,502,503,504),
                      allowed_methods=("GET",), respect_retry_after_header=False)
        session.mount("https://", HTTPAdapter(max_retries=retry))
        response = session.get(url, params=params, headers=headers, timeout=(5,18))
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        return data

def team_code(code):
    return ALIASES.get(code.upper(), code.upper())

def parse_espn(event):
    competition = event["competitions"][0]
    teams = {c["homeAway"]:c for c in competition["competitors"]}
    home, away = teams["home"], teams["away"]
    start = datetime.fromisoformat(event["date"].replace("Z","+00:00")).astimezone(ET)
    status = event["status"]["type"]
    # Only an explicitly completed final, not a scheduled zero score.
    final = status.get("completed") is True and status.get("name") in ("STATUS_FINAL","STATUS_FINAL_OVERTIME")
    return {"id":str(event["id"]), "date":start.date().isoformat(), "start":start.isoformat(),
            "home":home["team"]["displayName"], "away":away["team"]["displayName"],
            "home_code":team_code(home["team"]["abbreviation"]), "away_code":team_code(away["team"]["abbreviation"]),
            "home_score":int(home["score"]) if final else None, "away_score":int(away["score"]) if final else None,
            "final":final, "status":status.get("description",status.get("name","Unknown")), "source":"ESPN"}

def espn_games(day):
    response = get_json(ESPN, {"dates":day.strftime("%Y%m%d")})
    if not isinstance(response.get("events"),list):
        raise ValueError("ESPN response missing events")
    games = [parse_espn(e) for e in response["events"]]
    return [g for g in games if g["date"] == day.isoformat()]

def kalshi_series(series,start_day,end_day):
    # Date window based on closing times; includes several days of contract expiration padding.
    p={"series_ticker":series,"min_close_ts":int(ET.localize(datetime.combine(start_day,datetime.min.time())).timestamp()),
       "max_close_ts":int(ET.localize(datetime.combine(end_day+timedelta(days=7),datetime.min.time())).timestamp()),"limit":1000}
    rows={}
    seen=set()
    for _ in range(20):
        d=get_json(KALSHI+"/markets",p)
        if not isinstance(d.get("markets"),list):
            raise ValueError("Kalshi response missing markets")
        for m in d["markets"]:
            rows[m["ticker"]]=m
        cursor=d.get("cursor")
        if not cursor:
            return list(rows.values())
        if cursor in seen:
            raise RuntimeError("Kalshi repeated pagination cursor")
        seen.add(cursor)
        p["cursor"]=cursor
    raise RuntimeError("Kalshi pagination safety limit reached")

def bdl_games(day):
    key=os.environ.get("BALLDONTLIE_API_KEY")
    if not key:
        return None
    p={"dates[]":day.isoformat(),"per_page":100}
    rows=[]
    seen=set()
    for _ in range(10):
        d=get_json(BDL,p,{"Authorization":key})
        rows.extend(d["data"])
        c=d.get("meta",{}).get("next_cursor")
        if c is None:return rows
        if c in seen:raise RuntimeError("BALLDONTLIE repeated cursor")
        seen.add(c);p["cursor"]=c
    raise RuntimeError("BALLDONTLIE pagination limit")

def event_tickers(game):
    d=datetime.strptime(game["date"],"%Y-%m-%d").strftime("%y%b%d").upper()
    suffix=d+game["away_code"]+game["home_code"]
    return {s:s+"-"+suffix for s in SERIES}

def dec(x):
    try:
        d=Decimal(str(x));return d if d.is_finite() else None
    except (InvalidOperation,ValueError,TypeError):return None
