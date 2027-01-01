"""Sync announcement rows to Aiven Postgres. Secret from env only.
Skips gracefully if DATABASE_URL secret not configured in GitHub."""
import os, sys
sys.path.insert(0, ".")
if not os.getenv("DATABASE_URL"):
    print("DATABASE_URL secret not set - DB sync skipped, baked fallback remains"); raise SystemExit(0)
from psx_app.services.announcements_db import sync_baked, record_check_success
b = sync_baked()
print("announcements DB added", b["added"], "counts", b["counts"])

record_check_success(b["added"], b["counts"])
print("announcement check success stamp written")
