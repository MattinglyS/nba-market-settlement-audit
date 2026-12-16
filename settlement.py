"""Auditable independent grade; Kalshi remains authoritative."""
import re
from decimal import Decimal
from providers import event_tickers, dec

def grade_market(game, market):
    expected=event_tickers(game)
    event=market.get("event_ticker","")
    matched_series=next((s for s,v in expected.items() if v==event),None)
    if not matched_series:return None
    ticker=market["ticker"]
    if not ticker.startswith(event+"-"):return None
    strike=dec(market.get("floor_strike"))
    title=market.get("title","")
    subtitle=market.get("yes_sub_title","")
    primary=market.get("rules_primary","")
    kind="Spread" if matched_series=="KXNBASPREAD" else "Total"
    supported=False
    side=None
    # Require exact observed full-game threshold forms, not arbitrary props or exotic rules.
    if kind=="Spread":
        m=re.fullmatch(r"(.+) wins by over (\d+(?:\.\d+)?) points?",title,re.I)
        token=ticker[len(event)+1:]
        s=re.fullmatch(r"([A-Z]{2,4})(\d+)",token)
        if m and s and strike is not None and dec(m[2])==strike and market.get("strike_type")=="greater":
            side=s[1]
            matching_team=game["home"] if side==game["home_code"] else game["away"] if side==game["away_code"] else ""
            # Title name must identify the same team as ticker code.
            name=m[1].lower().strip()
            explicit_alias={"LAC":{"los angeles c","la clippers"},"LAL":{"los angeles l","la lakers"}}
            supported=bool(matching_team and (name in matching_team.lower() or name in explicit_alias.get(side,set())) and "wins by more than" in primary.lower() and "game originally scheduled" in primary.lower())
    else:
        m=re.fullmatch(r"Full Game: Over (\d+(?:\.\d+)?) points scored",title,re.I)
        supported=bool(m and strike is not None and dec(m[1])==strike and market.get("strike_type")=="greater" and "total points are scored" in primary.lower() and "game originally scheduled" in primary.lower())
    official=market.get("result","").lower()
    value=dec(market.get("settlement_value_dollars"))
    # Fair-price/void/non-binary settlements are intentionally not treated as mismatches.
    nonbinary=(official not in ("","yes","no")) or (value is not None and value not in (Decimal(0),Decimal(1)))
    independent=None
    if supported and game["final"] and not nonbinary:
        hs,aws=game["home_score"],game["away_score"]
        measurement=(hs+aws if kind=="Total" else hs-aws if side==game["home_code"] else aws-hs)
        independent="yes" if Decimal(measurement)>strike else "no"
    # Only compare when exchange reports a binary outcome.
    if nonbinary: audit="Non-binary / review"
    elif not supported:audit="Unsupported / review"
    elif independent is None:audit="Awaiting final score"
    elif official not in ("yes","no"):audit="Awaiting Kalshi result"
    else:audit="Match" if independent==official else "Mismatch"
    return {"ticker":ticker,"event_ticker":event,"game_id":game["id"],"kind":kind,"title":title,
            "strike":str(strike) if strike is not None else None,
            "side":side,"status":market.get("status",""),"official":official or None,
            "independent":independent,"audit":audit,"bid":market.get("yes_bid_dollars"),
            "ask":market.get("yes_ask_dollars"),"rules":primary}
