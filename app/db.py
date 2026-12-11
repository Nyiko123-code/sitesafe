import sqlite3, json, config
SCHEMA="""
CREATE TABLE IF NOT EXISTS elements(code TEXT PRIMARY KEY,type TEXT,location TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS calcs(id INTEGER PRIMARY KEY AUTOINCREMENT,element TEXT,inputs TEXT,results TEXT,sf REAL,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS findings(id INTEGER PRIMARY KEY AUTOINCREMENT,no TEXT UNIQUE,element TEXT,element_type TEXT,types TEXT,width_mm REAL,length_mm REAL,
 orientation TEXT,growing INTEGER,sf REAL,risk TEXT,action TEXT,status TEXT DEFAULT 'Open',inspector TEXT,reg_no TEXT,weather TEXT,load TEXT,notes TEXT,
 lat REAL,lon REAL,assigned_to TEXT,deadline TEXT,photo TEXT,annotated TEXT,after_photo TEXT,signature TEXT,detections TEXT,source TEXT,created TEXT,closed TEXT);
CREATE TABLE IF NOT EXISTS checklists(name TEXT PRIMARY KEY,ticks TEXT,signed_by TEXT,project TEXT,updated TEXT DEFAULT CURRENT_TIMESTAMP);
"""
def conn():
    c=sqlite3.connect(config.DB_PATH); c.row_factory=sqlite3.Row; return c
def init_db():
    with conn() as c:
        c.executescript(SCHEMA)
        if "audio" not in [r[1] for r in c.execute("PRAGMA table_info(findings)")]:
            c.execute("ALTER TABLE findings ADD COLUMN audio TEXT")
def q(sql,args=(),one=False):
    with conn() as c:
        rows=[dict(r) for r in c.execute(sql,args).fetchall()]
    return (rows[0] if rows else None) if one else rows
def x(sql,args=()):
    with conn() as c:
        cur=c.execute(sql,args); return cur.lastrowid
def finding_out(r):
    if not r: return r
    for k in("types","detections"): r[k]=json.loads(r[k]) if r.get(k) else []
    r.pop("signature",None) if False else None
    return r
