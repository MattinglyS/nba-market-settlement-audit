import unittest
from datetime import date
from unittest.mock import patch
from providers import event_tickers, parse_espn, kalshi_series
from settlement import grade_market
class TestSettlement(unittest.TestCase):
    def setUp(self):
        self.game=dict(id="a",date="2026-12-16",home="Los Angeles Clippers",away="New York Knicks",home_code="LAC",away_code="NYK",final=True,home_score=110,away_score=108)
    def market(self,kind="spread",side="LAC",strike=5.5,result="no",value="0.0000"):
        key="KXNBASPREAD" if kind=="spread" else "KXNBATOTAL"
        e=event_tickers(self.game)[key]
        title=f"Los Angeles C wins by over {strike} points" if kind=="spread" else f"Full Game: Over {strike} points scored"
        if kind=="spread" and side=="NYK":title=f"New York wins by over {strike} points"
        rules=f"If the team wins by more than {strike} points in the game originally scheduled, then Yes." if kind=="spread" else f"If over {strike} total points are scored in the game originally scheduled, then Yes."
        return dict(ticker=e+"-"+(side+str(int(strike+1)) if kind=="spread" else str(int(strike+1))),event_ticker=e,title=title,floor_strike=strike,strike_type="greater",rules_primary=rules,result=result,settlement_value_dollars=value)
    def test_spread_miss(self):self.assertEqual(grade_market(self.game,self.market())["audit"],"Match")
    def test_spread_cover(self):self.assertEqual(grade_market(self.game,self.market(strike=1.5,result="yes",value="1"))["independent"],"yes")
    def test_away(self):self.assertEqual(grade_market(self.game,self.market(side="NYK",strike=1.5))["independent"],"no")
    def test_total(self):self.assertEqual(grade_market(self.game,self.market(kind="total",strike=217.5,result="yes",value="1"))["audit"],"Match")
    def test_strict_threshold(self):self.assertEqual(grade_market(self.game,self.market(kind="total",strike=218))["independent"],"no")
    def test_mismatch(self):self.assertEqual(grade_market(self.game,self.market(result="yes",value="1"))["audit"],"Mismatch")
    def test_fair(self):self.assertEqual(grade_market(self.game,self.market(value="0.5"))["audit"],"Non-binary / review")
    def test_pending(self):
        self.game["final"]=False
        self.assertEqual(grade_market(self.game,self.market(result="",value=None))["audit"],"Awaiting final score")
    def test_wrong_event(self):
        m=self.market();m["event_ticker"]="KXNBASPREAD-26DEC15NYKLAC"
        self.assertIsNone(grade_market(self.game,m))
    def test_unsupported(self):
        m=self.market();m["title"]="First quarter total"
        self.assertEqual(grade_market(self.game,m)["audit"],"Unsupported / review")
    def test_bad_team(self):
        m=self.market();m["title"]="Boston wins by over 5.5 points"
        self.assertEqual(grade_market(self.game,m)["audit"],"Unsupported / review")
    @patch("providers.get_json")
    def test_pagination(self,get):
        get.side_effect=[{"markets":[{"ticker":"A"}],"cursor":"a"},{"markets":[{"ticker":"A"},{"ticker":"B"}],"cursor":""}]
        self.assertEqual([x["ticker"] for x in kalshi_series("KXNBASPREAD",date(2026,12,14),date(2026,12,16))],["A","B"])
if __name__=="__main__":unittest.main()
