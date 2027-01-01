"""Best-effort failure stamp for announcement check freshness line.
Secret from env only; never fails the workflow."""
import os, sys
sys.path.insert(0, ".")
if not os.getenv("DATABASE_URL"):
    print("DATABASE_URL secret not set - failure stamp skipped"); raise SystemExit(0)
try:
    from psx_app.services.announcements_db import record_check_failure
    print("announcement check failure stamp", record_check_failure())
except Exception as exc:
    print("failure stamp could not be written:", type(exc).__name__)
