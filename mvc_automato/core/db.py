
import os, sqlite3, datetime, re
from contextlib import contextmanager

DATA_DIR = os.path.join("data")
AUTO_DIR = os.path.join(DATA_DIR, "automata")
MAIN_DB = os.path.join(DATA_DIR, "main.db")

os.makedirs(AUTO_DIR, exist_ok=True)

@contextmanager
def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def ensure_main_schema():
    os.makedirs(DATA_DIR, exist_ok=True)
    with connect(MAIN_DB) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS automaton (
          id INTEGER PRIMARY KEY,
          name TEXT NOT NULL,
          slug TEXT UNIQUE NOT NULL,
          script_path TEXT NOT NULL,
          type TEXT NOT NULL CHECK (type IN ('dfa','nfa')),
          created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS run (
          id INTEGER PRIMARY KEY,
          automaton_id INTEGER NOT NULL REFERENCES automaton(id) ON DELETE CASCADE,
          input_file TEXT NOT NULL,
          run_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS word (
          id INTEGER PRIMARY KEY,
          text TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS result (
          id INTEGER PRIMARY KEY,
          run_id INTEGER NOT NULL REFERENCES run(id) ON DELETE CASCADE,
          word_id INTEGER NOT NULL REFERENCES word(id) ON DELETE CASCADE,
          accepted INTEGER NOT NULL CHECK (accepted IN (0,1)),
          trace_json TEXT
        );
        """)
    return MAIN_DB

def slugify(name: str) -> str:
    return re.sub(r'[^a-z0-9]+','-', name.lower()).strip('-')

def get_automaton_db(slug: str) -> str:
    return os.path.join(AUTO_DIR, f"{slug}.db")

def ensure_automaton_schema(slug: str):
    path = get_automaton_db(slug)
    with connect(path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS result (
          id INTEGER PRIMARY KEY,
          run_id INTEGER NOT NULL,
          word TEXT NOT NULL,
          accepted INTEGER NOT NULL CHECK (accepted IN (0,1)),
          trace_json TEXT,
          run_at TEXT NOT NULL
        );
        """)
    return path

def upsert_automaton(meta):
    ensure_main_schema()
    now = datetime.datetime.utcnow().isoformat()
    name = meta["name"]
    slug = slugify(name)
    with connect(MAIN_DB) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO automaton(name, slug, script_path, type, created_at) VALUES(?,?,?,?,?)",
            (name, slug, meta["script_path"], meta["type"], now)
        )
        conn.execute(
            "UPDATE automaton SET script_path=?, type=? WHERE slug=?",
            (meta["script_path"], meta["type"], slug)
        )
        row = conn.execute("SELECT id FROM automaton WHERE slug=?", (slug,)).fetchone()
    ensure_automaton_schema(slug)
    return {"id": row[0], "slug": slug}
