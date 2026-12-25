"""Create Phase 3 tables in the configured SQLite database after Phase 2 migration."""
from sanity_app.database import Base, engine
from sanity_app import models  # noqa: F401 - registers all ORM tables
Base.metadata.create_all(bind=engine)
print('Phase 3 tables are present. Existing application registry and Phase 2 tables were not dropped.')
