"""One-time additive migration for an existing existing SQLite database."""
import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("DATABASE_URL", "sqlite:///./sanity_go_nogo.db")
if not url.startswith("sqlite:///"):
    raise SystemExit("DATABASE_URL is not SQLite. Use sql/phase2_migration.sql for SQL Server.")
raw = url.replace("sqlite:///", "", 1).split("?", 1)[0]
db_path = Path(raw)
if not db_path.exists():
    raise SystemExit(f"Database not found: {db_path}. Start the API once to create it, or check DATABASE_URL.")

con = sqlite3.connect(db_path)
try:
    def add_column(table, name, definition):
        columns = [row[1] for row in con.execute(f"PRAGMA table_info({table})")]
        if name not in columns:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
    add_column("test_suites", "module_name", "TEXT NOT NULL DEFAULT 'General'")
    add_column("test_cases", "source_type", "TEXT NOT NULL DEFAULT 'VISUAL'")
    add_column("test_cases", "python_code", "TEXT")
    add_column("test_results", "module_name", "TEXT")
    add_column("test_results", "test_case_id", "INTEGER")
    con.execute("""CREATE TABLE IF NOT EXISTS test_steps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_case_id INTEGER NOT NULL REFERENCES test_cases(id),
        step_order INTEGER NOT NULL,
        action TEXT NOT NULL,
        configuration JSON NOT NULL
    )""")
    con.commit()
    print(f"Phase 2 SQLite migration complete: {db_path}")
finally:
    con.close()
