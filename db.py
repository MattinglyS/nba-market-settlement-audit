import json, sqlite3
from pathlib import Path
DB_PATH=Path(__file__).with_name("settlement_live.db")
def conn():
    c=sqlite3.connect(DB_PATH,timeout=15)
    c.row_factory=sqlite3.Row
    return c
def init():
    with conn() as c:
        c.executescript("""CREATE TABLE IF NOT EXISTS games(id TEXT PRIMARY KEY, day TEXT, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS markets(ticker TEXT PRIMARY KEY, game_id TEXT, payload TEXT NOT NULL, retrieved_at TEXT);
CREATE TABLE IF NOT EXISTS sync_runs(id INTEGER PRIMARY KEY, retrieved_at TEXT, payload TEXT NOT NULL);""")
def save(games,markets,report):
    with conn() as c:
        c.executemany("INSERT INTO games VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET day=excluded.day,payload=excluded.payload",[(g["id"],g["date"],json.dumps(g)) for g in games])
        c.executemany("INSERT INTO markets VALUES(?,?,?,?) ON CONFLICT(ticker) DO UPDATE SET payload=excluded.payload,game_id=excluded.game_id,retrieved_at=excluded.retrieved_at",[(m["ticker"],m["game_id"],json.dumps(m),report["time"]) for m in markets])
        c.execute("INSERT INTO sync_runs(retrieved_at,payload) VALUES(?,?)",(report["time"],json.dumps(report)))
def snapshot(start,end):
    with conn() as c:
        games=[json.loads(r[0]) for r in c.execute("SELECT payload FROM games WHERE day BETWEEN ? AND ? ORDER BY day DESC, id",(start,end))]
        markets=[]
        for row in c.execute("SELECT m.payload,m.retrieved_at FROM markets m JOIN games g ON m.game_id=g.id WHERE g.day BETWEEN ? AND ? ORDER BY m.ticker",(start,end)):
            m=json.loads(row[0]);m["retrieved_at"]=row[1];markets.append(m)
        r=c.execute("SELECT payload FROM sync_runs ORDER BY id DESC LIMIT 1").fetchone()
        return {"games":games,"markets":markets,"report":json.loads(r[0]) if r else None}
