try:
    import mysql.connector
    from mysql.connector import Error
except ImportError:  # MySQL is optional for demo/local mode
    mysql = None
    Error = Exception

from .config import MYSQL_CONFIG, DEMO_JOBS


def get_connection():
    if mysql is None:
        raise RuntimeError("mysql-connector-python is not installed")
    return mysql.connector.connect(**MYSQL_CONFIG)


def get_jobs():
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id,title,company,location,description,skills FROM jobs ORDER BY id")
        rows = cur.fetchall()
        cur.close()
        conn.close()
        for r in rows:
            r["skills"] = [x.strip().lower() for x in (r["skills"] or "").split(",") if x.strip()]
        return rows
    except Exception:
        return DEMO_JOBS


def save_job(title, company, location, description, skills):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO jobs(title,company,location,description,skills) VALUES(%s,%s,%s,%s,%s)",
        (title, company, location, description, ",".join(skills)),
    )
    conn.commit()
    cur.close()
    conn.close()
