import os
import sqlite3
from contextlib import closing
from pathlib import Path

try:
    import mysql.connector
except ImportError:
    mysql = None

from .config import MYSQL_CONFIG, DEMO_JOBS

LOCAL_DB = Path(__file__).resolve().parent.parent / "database" / "local_jobs.sqlite3"


def get_connection():
    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed")
    return mysql.connector.connect(**MYSQL_CONFIG)


def _mysql_if_available():
    mode = os.getenv("DB_BACKEND", "auto").strip().lower()
    if mode not in {"auto", "sqlite", "mysql"}:
        raise ValueError("DB_BACKEND must be auto, sqlite or mysql")
    if mode == "sqlite" or (mode == "auto" and "MYSQL_PASSWORD" not in os.environ):
        return None
    conn = None
    try:
        conn = get_connection()
        with closing(conn.cursor()) as cur:
            cur.execute("SELECT id,title,company,location,description,skills FROM jobs LIMIT 0")
            cur.fetchall()
        return conn
    except Exception:
        if conn is not None:
            conn.close()
        if mode == "mysql":
            raise
        return None


def _local_connection():
    LOCAL_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(LOCAL_DB), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL, company TEXT NOT NULL,
                location TEXT NOT NULL, description TEXT NOT NULL,
                skills TEXT NOT NULL
            )""")
            conn.execute("CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY)")
            if conn.execute("INSERT OR IGNORE INTO app_meta(key) VALUES ('demo_seeded')").rowcount:
                conn.executemany(
                    "INSERT INTO jobs(title,company,location,description,skills) VALUES(?,?,?,?,?)",
                    [(j["title"], j["company"], j["location"], j["description"], ",".join(j["skills"])) for j in DEMO_JOBS],
                )
        return conn
    except Exception:
        conn.close()
        raise


def database_backend():
    conn = _mysql_if_available()
    if conn is not None:
        conn.close()
        return "MySQL"
    return "SQLite (local)"


def get_jobs():
    conn = _mysql_if_available()
    if conn is not None:
        with closing(conn), closing(conn.cursor(dictionary=True)) as cur:
            cur.execute("SELECT id,title,company,location,description,skills FROM jobs ORDER BY id")
            rows = cur.fetchall()
    else:
        with closing(_local_connection()) as local:
            rows = [dict(r) for r in local.execute("SELECT id,title,company,location,description,skills FROM jobs ORDER BY id")]
    for r in rows:
        r["skills"] = [x.strip().lower() for x in (r["skills"] or "").split(",") if x.strip()]
    return rows


def save_job(title, company, location, description, skills):
    values = tuple(str(v).strip() for v in (title, company, location, description))
    if not all(values):
        raise ValueError("Please fill in the job title, company, location and description.")
    values += (",".join(str(x).strip().lower() for x in skills if str(x).strip()),)
    conn = _mysql_if_available()
    if conn is not None:
        with closing(conn), closing(conn.cursor()) as cur:
            cur.execute("INSERT INTO jobs(title,company,location,description,skills) VALUES(%s,%s,%s,%s,%s)", values)
            conn.commit()
        return "MySQL"
    with closing(_local_connection()) as local:
        with local:
            local.execute("INSERT INTO jobs(title,company,location,description,skills) VALUES(?,?,?,?,?)", values)
    return "SQLite (local)"
