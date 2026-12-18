import json
import re
import shutil
import time
import urllib.request
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from psx_app.security import install_request_safety, MUTATION_LOCK
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from psx_app.database.availability import DatabaseUnavailable, readiness, http_read_diagnostic
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from psx_app.config import APP_ROOT, AUTHORIZED_ACCOUNTS, CORE_36_TICKERS, DATA_ROOT, DB_PATH, DOCS_DIR, SKILLS_DIR
from psx_app.database.repository import Repository
from psx_app.database.schema import init_db, get_connection
from psx_app.services.account_service import AccountService
from psx_app.services.broker_statement_service import BrokerStatementService
from psx_app.services.backup_service import BackupService
from psx_app.services.export_service import ExportService
from psx_app.services.futures_service import FuturesService
from psx_app.services.import_orchestrator import ImportOrchestrator
from psx_app.services.intelligence_service import IntelligenceService
from psx_app.services.migration_service import MigrationService
from psx_app.services.reconciliation_service import ReconciliationService
from psx_app.services.technical_service import TechnicalService
from psx_app.services.top5_service import Top5Service
from psx_app.services.cloud_sync_service import CloudSyncService
from psx_app.services.date_repair_service import DateRepairService
from psx_app.services.freshness_service import check_cloud_freshness

# Fast in-memory cache invalidated automatically on any data commit, settings update, or backup restore
_API_CACHE: Dict[str, Any] = {}
_READ_FRESHNESS: Dict[str, Any] = {}


def invalidate_api_cache() -> None:
    _API_CACHE.clear()


@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    from psx_app.database.turso import enabled
    try:
        remote_backend = enabled()
    except RuntimeError:
        # Misconfiguration is reported through the same safe API diagnostics.
        yield
        return
    if remote_backend:
        # Remote I/O belongs in request worker threads, not in ASGI startup.
        # A remote outage must not kill the static app or Vercel handler import.
        # Every database API remains fail-closed behind the readiness gate.
        yield
        return
    startup_pull = CloudSyncService(DB_PATH).pull_latest_db_on_startup()
    init_db(DB_PATH)
    mig = MigrationService(DB_PATH, DATA_ROOT)
    mig.run_initial_migration(force=False)
    from psx_app.services.commission_repair import ensure_repaired
    ensure_repaired(DB_PATH)
    cloud = CloudSyncService(DB_PATH)
    base = cloud.base_state()
    if startup_pull.get("pulled") and base.get("initialized") and not base.get("pending"):
        _READ_FRESHNESS.update(at=time.monotonic(), result={"status":"CURRENT", "changed":False, "snapshot_id":base.get("blob")})
    # Analytics load on demand; never block cold-start readiness on all tickers.
    yield


app = FastAPI(
    title="PSX Trading Intelligence Dashboard",
    description="PostgreSQL / Legacy Turso / Local Development Pakistan Stock Exchange Trading, Futures, Volume Register & Technical Intelligence Platform",
    version="1.3.149",
    lifespan=lifespan,
)

from psx_app.upgrade_routes import router as upgrade_router
app.include_router(upgrade_router)

app.add_middleware(GZipMiddleware, minimum_size=1000)
install_request_safety(app)

@app.middleware("http")
async def serialize_mutations(request: Request, call_next):
    guarded = request.method == "POST" and request.url.path in {
        "/api/import/commit", "/api/imports/commit", "/api/imports/delete-batch", "/api/settings", "/api/backups/restore",
        "/api/v139/reference/commit", "/api/v139/forecasts/record", "/api/v139/forecasts/evaluate",
        "/api/admin/date-normalization/apply", "/api/cloud-sync/sync-now", "/api/cloud-sync/reload"
    }
    if not guarded:
        return await call_next(request)
    async with MUTATION_LOCK:
        if request.url.path != "/api/cloud-sync/reload":
            try:
                request.state.verified_cloud_base = await run_in_threadpool(CloudSyncService(DB_PATH).assert_current_base)
            except Exception as exc:
                from fastapi.responses import JSONResponse
                return JSONResponse({"detail": str(exc)}, status_code=409)
        return await call_next(request)


@app.exception_handler(DatabaseUnavailable)
async def database_unavailable_handler(request: Request, exc: DatabaseUnavailable):
    # No automatic write retry: a lost acknowledgement is not proof of rollback.
    return JSONResponse(exc.payload(), status_code=503, headers={"Retry-After": "10", "Cache-Control": "no-store"})


# ------------------------------------------------------------------
# Request Models
# ------------------------------------------------------------------
class CommitBatchRequest(BaseModel):
    batch_uuid: str
    allow_revisions: bool = True


class DeleteBatchRequest(BaseModel):
    batch_uuid: str
    confirm: bool = False


class ChunkedUploadEntry(BaseModel):
    upload_id: str
    name: str
    total_chunks: int


class ChunkedStageRequest(BaseModel):
    uploads: List[ChunkedUploadEntry]


class UpdateSettingsRequest(BaseModel):
    updates: Dict[str, Any]
    notes: str = "Updated via Settings UI"


class CreateBackupRequest(BaseModel):
    label: str = "manual_ui"
    include_raw_archive: bool = False


class RestoreBackupRequest(BaseModel):
    zip_filename: str


# ------------------------------------------------------------------
# 1. Overview & System Status Endpoints
# ------------------------------------------------------------------
@app.get("/api/health")
def api_health(diagnose: bool = Query(False)):
    try:
        readiness.check()
        integrity = BackupService(DB_PATH).run_integrity_check()
        return {"status": "ok", "app": "PSX Trading Intelligence Dashboard",
                "version": "1.3.149", "db_integrity": integrity}
    except DatabaseUnavailable as exc:
        payload = {"status": "database_unavailable", "app": "PSX Trading Intelligence Dashboard",
                   "version": "1.3.149", "db_integrity": {"ok": False, "check_type": "connectivity"}, **exc.payload()}
        if diagnose:
            payload["read_only_diagnostic"] = http_read_diagnostic()
        return JSONResponse(payload, status_code=503, headers={"Retry-After": "10", "Cache-Control": "no-store"})


# ------------------------------------------------------------------
# Live crude oil ticker (Brent + WTI), v1.3.146
# Free source, no API key: Yahoo Finance chart API (delayed futures
# quotes). Cached 60s server-side; on failure returns last cached
# values or nulls — never fabricated prices.
# ------------------------------------------------------------------
_OIL_TICKER_CACHE: Dict[str, Any] = {}
_OIL_SYMBOLS = {"brent": "BZ=F", "wti": "CL=F"}


def _parse_oil_quote(payload: Any) -> Optional[Dict[str, Any]]:
    try:
        meta = payload["chart"]["result"][0]["meta"]
        price = float(meta["regularMarketPrice"])
        prev = float(meta.get("previousClose") or meta.get("chartPreviousClose"))
        if price <= 0 or prev <= 0:
            return None
        return {"price": round(price, 2), "prev_close": round(prev, 2),
                "change": round(price - prev, 2),
                "change_pct": round((price - prev) / prev * 100, 2),
                "time": meta.get("regularMarketTime")}
    except Exception:
        return None


def _fetch_oil_quote(symbol: str) -> Optional[Dict[str, Any]]:
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.request.quote(symbol) + "?interval=1m&range=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=6) as resp:
        return _parse_oil_quote(json.loads(resp.read().decode("utf-8")))


@app.get("/api/oil-ticker")
def api_oil_ticker():
    now = time.monotonic()
    cached = _OIL_TICKER_CACHE.get("result")
    if cached and now - _OIL_TICKER_CACHE.get("at", 0) < 60:
        return cached
    result: Dict[str, Any] = {"brent": None, "wti": None, "delayed": True,
                              "source": "Yahoo Finance (delayed)",
                              "as_of": datetime.now(timezone.utc).isoformat()}
    for key, symbol in _OIL_SYMBOLS.items():
        try:
            result[key] = _fetch_oil_quote(symbol)
        except Exception:
            result[key] = None
    if result["brent"] is None and result["wti"] is None and cached:
        return {**cached, "stale": True}
    _OIL_TICKER_CACHE.update(at=now, result=result)
    return result


# ------------------------------------------------------------------
# Live PSX ticker (KSE-100 / KSE-30 / All Share + Regular volume &
# value), v1.3.149. Free source, no API key: PSX DPS public pages
# (server-rendered, delayed a few minutes, "As of" stamped).
# Cached 60s server-side; on failure returns last cached values or
# nulls — never fabricated figures. Outside market hours the pages
# keep showing the last close with its date/time.
# ------------------------------------------------------------------
_PSX_TICKER_CACHE: Dict[str, Any] = {}
_PSX_INDEX_CODES = {"kse100": "KSE100", "kse30": "KSE30", "allshare": "ALLSHR"}


def _parse_psx_indices(html: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {"kse100": None, "kse30": None, "allshare": None,
                           "as_of_text": None}
    m = re.search(r"As of\s+([A-Z][a-z]{2} \d{1,2}, \d{4} \d{1,2}:\d{2} [AP]M)", html)
    if m:
        out["as_of_text"] = m.group(1)
    for key, code in _PSX_INDEX_CODES.items():
        row = re.search(r'data-code="%s".*?</tr>' % code, html, re.S)
        if not row:
            continue
        vals = re.findall(r'data-order="(-?[\d.]+)"', row.group(0))
        if len(vals) < 5:
            continue
        try:
            high, low, current, change, pct = (float(v) for v in vals[:5])
        except ValueError:
            continue
        if current <= 0:
            continue
        out[key] = {"level": round(current, 2), "change": round(change, 2),
                    "change_pct": round(pct, 2),
                    "high": round(high, 2), "low": round(low, 2)}
    return out


def _parse_psx_market(html: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {"state": None, "volume": None, "value": None}
    slide = re.search(r'data-key="REG".*?(?=data-key="SHARIAH"|$)', html, re.S)
    if not slide:
        return out
    seg = slide.group(0)
    for label, key in (("State", "state"), ("Volume", "volume"), ("Value", "value")):
        m = re.search(r'stat__label">%s</div><div>([^<]+)</div>' % label, seg)
        if not m:
            continue
        raw = m.group(1).strip()
        if key == "state":
            out[key] = raw or None
        else:
            try:
                num = float(raw.replace(",", ""))
            except ValueError:
                continue
            out[key] = int(num) if key == "volume" else round(num, 2)
    return out


_PSX_BROWSER_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Safari/537.36"),
    "Accept": ("text/html,application/xhtml+xml,application/xml;"
               "q=0.9,image/avif,image/webp,*/*;q=0.8"),
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://dps.psx.com.pk/",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Upgrade-Insecure-Requests": "1",
}


def _fetch_psx_page(url: str, referer: str = "https://dps.psx.com.pk/") -> str:
    headers = {**_PSX_BROWSER_HEADERS, "Referer": referer}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.read().decode("utf-8", "ignore")


def _parse_psx_main_site(html: str) -> Dict[str, Any]:
    """Fallback: www.psx.com.pk/psx/market-summary indices carousel.

    Each slide: <div class="item indices-single"> ... <h3>KSE100</h3>
    <h4>168920.30</h4> ... <h5>20.86</h5> <h6>(0.01%)</h6> ...
    plus a summary table with Status / Volume / Value.
    """
    out: Dict[str, Any] = {"kse100": None, "kse30": None, "allshare": None,
                           "state": None, "volume": None, "value": None,
                           "as_of_text": None}
    codes = {"KSE100": "kse100", "KSE30": "kse30", "ALLSHR": "allshare"}
    for m in re.finditer(
            r'indices-single">\s*<div[^>]*>\s*<h3>([A-Z0-9]+)</h3>\s*'
            r'<h4>([\d,]+\.\d+)</h4>.*?<h5[^>]*>(-?[\d,]+\.\d+)</h5>\s*'
            r'<h6[^>]*>\((-?[\d.]+)%\)</h6>', html, re.S):
        key = codes.get(m.group(1))
        if not key:
            continue
        try:
            level = float(m.group(2).replace(",", ""))
            change = float(m.group(3).replace(",", ""))
            pct = float(m.group(4))
        except ValueError:
            continue
        if level <= 0:
            continue
        out[key] = {"level": round(level, 2), "change": round(change, 2),
                    "change_pct": round(pct, 2), "high": None, "low": None}
    text = re.sub(r"<[^>]+>", " ", html)
    m = re.search(r"Status:\s*(Open|Closed|Pre-Open|Suspended)", text)
    if m:
        out["state"] = m.group(1)
    m = re.search(r"Volume:\s*([\d,]+)\s+Value:\s*([\d,]+)", text)
    if m:
        out["volume"] = int(m.group(1).replace(",", ""))
        out["value"] = round(float(m.group(2).replace(",", "")), 2)
    return out


def _parse_pucho_kse100(html: str) -> Dict[str, Any]:
    """Fallback 3: pucho.pk homepage embeds a stockMarket JSON summary
    (source: PSX DPS, ~8 min delayed, timestamped). PSX's own sites
    block Vercel datacenter IPs (v1.3.147/148 returned all nulls);
    pucho.pk is a public aggregator page that does not. KSE-100 only.
    """
    out: Dict[str, Any] = {"kse100": None, "kse30": None, "allshare": None,
                           "state": None, "volume": None, "value": None,
                           "as_of_text": None}
    text = html.replace('\\"', '"')
    seg = re.search(r'"stockMarket":\{"source".*?"summary":\{(.*?)\},"crude|'
                    r'"stockMarket":\{"source".*?"summary":\{(.*?)"closeHistory"',
                    text, re.S)
    if not seg:
        seg = re.search(r'"summary":\{"lowIndex".*?"closeHistory"', text, re.S)
        if not seg:
            return out
        chunk = seg.group(0)
    else:
        chunk = seg.group(1) or seg.group(2) or ""
    spark = re.search(r'"sparkline":\[([\d.,]+)\]', chunk)
    change = re.search(r'"changePoints":(-?[\d.]+)', chunk)
    pct = re.search(r'"dailyChange":\{[^}]*"percent":(-?[\d.]+)', chunk)
    high = re.search(r'"highIndex":([\d.]+)', chunk)
    low = re.search(r'"lowIndex":([\d.]+)', chunk)
    if not spark or not change:
        return out
    try:
        level = float(spark.group(1).split(",")[-1])
        chg = float(change.group(1))
        pctv = float(pct.group(1)) if pct else (
            round(chg / (level - chg) * 100, 2) if level != chg else 0.0)
    except ValueError:
        return out
    if level <= 0:
        return out
    out["kse100"] = {"level": round(level, 2), "change": round(chg, 2),
                     "change_pct": round(pctv, 2),
                     "high": round(float(high.group(1)), 2) if high else None,
                     "low": round(float(low.group(1)), 2) if low else None}
    ts = re.search(r'"lastTickAt":"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})', text)
    if ts:
        try:
            dt = datetime.fromisoformat(ts.group(1)).replace(
                tzinfo=timezone.utc).astimezone(
                timezone(timedelta(hours=5)))
            out["as_of_text"] = dt.strftime("%b %d, %Y %I:%M %p").replace(
                " 0", " ", 1)
        except Exception:
            pass
    return out


def _parse_te_kse100(html: str) -> Dict[str, Any]:
    """Fallback 4: TradingEconomics KSE100 page (rounded level,
    % vs previous session in meta description). Last resort only."""
    out: Dict[str, Any] = {"kse100": None, "kse30": None, "allshare": None,
                           "state": None, "volume": None, "value": None,
                           "as_of_text": None}
    m = re.search(r"KSE 100, (?:fell|rose|gained|lost|increased|decreased)"
                  r" to ([\d,]+) points on ([A-Za-z]+ \d{1,2}, \d{4}), "
                  r"(?:losing|gaining) ([\d.]+)%", html)
    if not m:
        return out
    try:
        level = float(m.group(1).replace(",", ""))
        pct = float(m.group(3))
    except ValueError:
        return out
    if level <= 0:
        return out
    if "losing" in m.group(0) or "fell" in m.group(0):
        pct = -pct
    prev = level / (1 + pct / 100) if pct != -100 else level
    out["kse100"] = {"level": round(level, 2),
                     "change": round(level - prev, 2),
                     "change_pct": round(pct, 2),
                     "high": None, "low": None}
    out["as_of_text"] = m.group(2)
    return out


@app.get("/api/psx-ticker")
def api_psx_ticker():
    now = time.monotonic()
    cached = _PSX_TICKER_CACHE.get("result")
    if cached and now - _PSX_TICKER_CACHE.get("at", 0) < 60:
        return cached
    result: Dict[str, Any] = {"kse100": None, "kse30": None, "allshare": None,
                              "state": None, "volume": None, "value": None,
                              "as_of_text": None, "delayed": True,
                              "source": None,
                              "as_of": datetime.now(timezone.utc).isoformat()}
    # Source 1: PSX DPS (indices + home for volume/value/state).
    try:
        result.update(_parse_psx_indices(
            _fetch_psx_page("https://dps.psx.com.pk/indices")))
        if result["kse100"] is not None:
            result["source"] = "PSX DPS (delayed)"
    except Exception:
        pass
    if result["kse100"] is not None:
        try:
            result.update(_parse_psx_market(
                _fetch_psx_page("https://dps.psx.com.pk/")))
        except Exception:
            pass
    # Source 2 (fallback): PSX main site market summary. DPS appears to
    # block some datacenter IPs (Vercel returned all nulls in v1.3.149).
    if result["kse100"] is None:
        try:
            parsed = _parse_psx_main_site(_fetch_psx_page(
                "https://www.psx.com.pk/psx/market-summary",
                referer="https://www.psx.com.pk/"))
            if parsed["kse100"] is not None:
                result.update(parsed)
                result["source"] = "PSX main site (delayed)"
        except Exception:
            pass
    # Source 3: pucho.pk aggregator (KSE-100, ~8 min delayed) — PSX
    # sites block Vercel IPs, aggregator pages do not.
    if result["kse100"] is None:
        try:
            parsed = _parse_pucho_kse100(_fetch_psx_page(
                "https://pucho.pk/", referer="https://pucho.pk/"))
            if parsed["kse100"] is not None:
                result.update(parsed)
                result["source"] = "Pucho.pk via PSX DPS (delayed)"
        except Exception:
            pass
    # Source 4: TradingEconomics (rounded, last resort).
    if result["kse100"] is None:
        try:
            parsed = _parse_te_kse100(_fetch_psx_page(
                "https://tradingeconomics.com/pakistan/stock-market",
                referer="https://tradingeconomics.com/"))
            if parsed["kse100"] is not None:
                result.update(parsed)
                result["source"] = "TradingEconomics (delayed)"
        except Exception:
            pass
    if result["kse100"] is None and cached:
        return {**cached, "stale": True}
    _PSX_TICKER_CACHE.update(at=now, result=result)
    return result


@app.get("/api/system/freshness")
async def api_system_freshness(force: bool = Query(False)):
    # One shared verification per worker/30 seconds; never a GitHub call per row or tab.
    async with MUTATION_LOCK:
        now = time.monotonic()
        if not force and not CloudSyncService(DB_PATH).base_state().get("pending") and _READ_FRESHNESS and now - _READ_FRESHNESS.get("at", 0) < 30:
            return {**_READ_FRESHNESS["result"], "changed": False, "version": "1.3.149"}
        result = await run_in_threadpool(check_cloud_freshness, DB_PATH)
        # First observation establishes the baseline; it cannot by itself prove
        # a change. On a cold worker _READ_FRESHNESS holds no snapshot id, so
        # comparing None against the real id used to report changed: true on
        # every fresh worker (v1.3.85). Only a known previous id that differs
        # is a change. A change the freshness service itself verified (it
        # pulled a new snapshot) is left untouched so the cache still clears.
        previous_snapshot_id = _READ_FRESHNESS.get("result", {}).get("snapshot_id")
        if result.get("snapshot_id") and previous_snapshot_id and previous_snapshot_id != result["snapshot_id"]:
            result["changed"] = True
        if result.get("changed"):
            from psx_app.database.turso import enabled
            if not enabled():
                await run_in_threadpool(init_db, DB_PATH)
            invalidate_api_cache()
        _READ_FRESHNESS.update(at=time.monotonic(), result=result)
        return {**result, "version": "1.3.149"}


@app.middleware("http")
async def verify_data_read_worker(request: Request, call_next):
    # Requests can land on different warm instances. Verify the instance that
    # actually serves the read, not just the one that answered the UI heartbeat.
    path = request.url.path
    if request.method == "GET" and path.startswith("/api/") and path not in {
        "/api/health", "/api/system/freshness", "/api/oil-ticker", "/api/psx-ticker"
    }:
        result = await api_system_freshness(force=False)
        response = await call_next(request)
        response.headers["X-PSX-Freshness"] = result["status"]
        response.headers["Cache-Control"] = "no-store"
        return response
    return await call_next(request)


# Registered after freshness middleware so this gate executes BEFORE it.
@app.middleware("http")
async def guard_database_availability(request: Request, call_next):
    if not request.url.path.startswith("/api/") or request.url.path == "/api/health":
        return await call_next(request)
    try:
        await run_in_threadpool(readiness.check)
        from psx_app.database.turso import backend_name
        if backend_name() in ('postgres', 'turso'):
            from psx_app.services.commission_repair import ensure_repaired
            try:
                await run_in_threadpool(ensure_repaired)
            except Exception as exc:
                from psx_app.database.availability import safe_failure
                raise safe_failure(exc, 'commission_repair') from None
        return await call_next(request)
    except DatabaseUnavailable as exc:
        return JSONResponse(exc.payload(), status_code=503, headers={"Retry-After": "10", "Cache-Control": "no-store"})


@app.get("/api/data-dates")
def api_data_dates():
    if "data-dates" in _API_CACHE:
        return _API_CACHE["data-dates"]
    tables = {"cash": "equity_ohlcv", "futures": "futures_ohlcv", "top5": "top5_volume_records", "index": "index_ohlcv"}
    with get_connection(DB_PATH) as conn:
        dates = {key: conn.execute(f"SELECT MAX(trade_date) FROM {table}").fetchone()[0] for key, table in tables.items()}
        for account in AUTHORIZED_ACCOUNTS:
            dates["acc" + account] = conn.execute("SELECT MAX(trade_date) FROM account_daily_symbol_summary WHERE account_id=?", (account,)).fetchone()[0]
    dates["latest"] = max((d for d in dates.values() if d), default=None)
    _API_CACHE["data-dates"] = dates
    return dates


@app.get("/api/overview")
def api_overview(brief: bool = False) -> Dict[str, Any]:
    cache_key = "overview:brief" if brief else "overview"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]

    repo = Repository(DB_PATH)
    acc_svc = AccountService(DB_PATH)
    top5_svc = Top5Service(DB_PATH)
    fut_svc = FuturesService(DB_PATH)
    tech_svc = TechnicalService(DB_PATH)
    intel_svc = IntelligenceService(DB_PATH)

    sys_ov = repo.get_system_overview()
    acc_91404 = acc_svc.get_account_report("91404")["dashboard"]
    acc_91269 = acc_svc.get_account_report("91269")["dashboard"]
    if brief:
        res = {"system": sys_ov, "account_91404": acc_91404, "account_91269": acc_91269}
        _API_CACHE[cache_key] = res
        return res
    top5_latest = top5_svc.get_register(
        start_date=sys_ov["top5"]["max_date"],
        end_date=sys_ov["top5"]["max_date"],
    )
    fut_latest = fut_svc.get_comparison_rows("monthly_comparison", days=30)
    tech_core = tech_svc.get_universe_summary(scope="core36")
    ideas_preview = intel_svc.generate_trading_ideas(scope_or_sector="CORE36", limit=5)

    res = {
        "system": sys_ov,
        "account_91404": acc_91404,
        "account_91269": acc_91269,
        "top5_latest_date": sys_ov["top5"]["max_date"],
        "top5_latest_blocks": top5_latest["date_blocks"][:8],
        "futures_highlights": {
            "selected_date": fut_latest["selected_date"],
            "contracts_compared": fut_latest["rows_count"],
            "lowest_annualized": fut_latest["rows"][:5],
            "highest_annualized": list(reversed(fut_latest["rows"][-5:])) if fut_latest["rows"] else [],
        },
        "technical_core36": {
            "count": tech_core["count"],
            "signal_counts": tech_core["signal_counts"],
            "top_bullish": sorted(tech_core["items"], key=lambda x: x["signal"]["score"], reverse=True)[:6],
            "top_bearish": sorted(tech_core["items"], key=lambda x: x["signal"]["score"])[:6],
        },
        "trading_ideas_default": ideas_preview,
    }
    _API_CACHE["overview"] = res
    return res


# ------------------------------------------------------------------
# New Intelligence Cards Endpoints (Trading Ideas Generator & Automated Technical Analyst)
# ------------------------------------------------------------------
@app.get("/api/intelligence/filters")
def api_intelligence_filters() -> Dict[str, Any]:
    svc = IntelligenceService(DB_PATH)
    return svc.get_available_sectors_and_filters()


@app.get("/api/intelligence/trading-ideas")
def api_trading_ideas(
    scope_or_sector: str = Query("CORE36", max_length=150),
    direction: str = Query("ALL", pattern="^(ALL|LONG|SHORT)$"),
    query: str = Query("", max_length=150),
    limit: int = Query(5, ge=1, le=5),
) -> Dict[str, Any]:
    cache_key = f"ideas:{scope_or_sector}:{direction}:{query}:{limit}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = IntelligenceService(DB_PATH)
    res = svc.generate_trading_ideas(
        scope_or_sector=scope_or_sector,
        direction_filter=direction,
        custom_query=query,
        limit=limit,
    )
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/intelligence/automated-analyst/{symbol}")
def api_automated_analyst(
    symbol: str,
    action: str = Query("Evaluate Buy / Hold / Sell"),
) -> Dict[str, Any]:
    cache_key = f"analyst:{symbol.upper()}:{action}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = IntelligenceService(DB_PATH)
    res = svc.run_automated_technical_analyst(symbol=symbol, intended_action=action)
    if res.get('latest'):
        from psx_app.services.plain_language import analysis_guide
        from psx_app.services.forecast_ledger import execution_contract
        res['action_guide'] = analysis_guide(res['latest'], execution_contract(res['latest']), res)
    _API_CACHE[cache_key] = res
    return res


# ------------------------------------------------------------------
# 2. Import & Update Center Endpoints
# ------------------------------------------------------------------
@app.post("/api/imports/stage")
async def api_stage_imports(files: List[UploadFile] = File(...)) -> Dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")
    payload = []
    for f in files:
        content = await f.read()
        payload.append((f.filename or "upload.txt", content))
    orch = ImportOrchestrator(DB_PATH, DATA_ROOT)
    return orch.stage_uploaded_files(payload, source_label="Manual UI Upload")


# ------------------------------------------------------------------
# Chunked upload (bypasses Vercel's ~4.5 MB per-request body limit):
# the browser slices large files into small pieces that are written to a
# temporary chunk directory, then reassembled and staged server-side.
# ------------------------------------------------------------------
_CHUNK_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{8,80}$")
_MAX_CHUNK_BYTES = 4 * 1024 * 1024  # individual chunk must stay under the platform body limit
_MAX_ASSEMBLED_BYTES = 512 * 1024 * 1024


def _chunk_dir(upload_id: str) -> Path:
    return DATA_ROOT / "data" / "staging" / "_chunks" / upload_id


def _sweep_stale_chunks(max_age_seconds: int = 3 * 3600) -> None:
    base = DATA_ROOT / "data" / "staging" / "_chunks"
    if not base.exists():
        return
    now = datetime.now(timezone.utc).timestamp()
    for d in base.iterdir():
        try:
            if d.is_dir() and now - d.stat().st_mtime > max_age_seconds:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


@app.post("/api/imports/upload-chunk")
async def api_upload_chunk(request: Request) -> Dict[str, Any]:
    upload_id = (request.query_params.get("upload_id") or "").strip()
    name = Path(request.query_params.get("name") or "").name
    try:
        idx = int(request.query_params.get("idx", "-1"))
        total = int(request.query_params.get("total", "0"))
    except ValueError:
        raise HTTPException(status_code=400, detail="idx/total must be integers.")
    if not _CHUNK_ID_RE.match(upload_id):
        raise HTTPException(status_code=400, detail="Invalid upload_id.")
    if not name:
        raise HTTPException(status_code=400, detail="Missing file name.")
    if total < 1 or total > 2000 or idx < 0 or idx >= total:
        raise HTTPException(status_code=400, detail="Invalid chunk coordinates (idx/total).")
    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="Empty chunk body.")
    if len(body) > _MAX_CHUNK_BYTES:
        raise HTTPException(status_code=413, detail=f"Chunk exceeds {_MAX_CHUNK_BYTES} bytes; the browser should slice smaller.")
    from psx_app.database.turso import enabled
    if enabled():
        from psx_app.services.remote_staging import put
        await run_in_threadpool(put, f'chunk:{upload_id}:{idx}', body)
        return {"stored": True, "idx": idx, "total": total, "name": name, "storage": "remote"}
    d = _chunk_dir(upload_id)
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{idx:06d}.part").write_bytes(body)
    meta = {"name": name, "total": total, "updated_at": datetime.now(timezone.utc).isoformat()}
    (d / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return {"stored": True, "idx": idx, "total": total, "name": name}


@app.post("/api/imports/stage-chunked")
def api_stage_chunked(req: ChunkedStageRequest) -> Dict[str, Any]:
    if not req.uploads:
        raise HTTPException(status_code=400, detail="No uploads provided.")
    from psx_app.database.turso import enabled
    if enabled():
        from psx_app.services.remote_staging import get, delete, sweep
        sweep()
        payload, scopes = [], []
        aggregate_size = 0
        for entry in req.uploads:
            if not _CHUNK_ID_RE.match(entry.upload_id) or not 1 <= entry.total_chunks <= 2000:
                raise HTTPException(400, "Invalid upload coordinates.")
            name = Path(entry.name).name
            if not name:
                raise HTTPException(400, "Missing file name.")
            parts, missing = [], []
            for idx in range(entry.total_chunks):
                scope = f'chunk:{entry.upload_id}:{idx}'
                try:
                    data = get(scope)
                except FileNotFoundError:
                    missing.append(idx)
                    continue
                aggregate_size += len(data)
                if aggregate_size > 150 * 1024 * 1024:
                    raise HTTPException(413, "Upload batch exceeds the 150 MB processing limit; split it.")
                parts.append(data)
                scopes.append(scope)
            if missing:
                raise HTTPException(409, detail={"message": "Some upload chunks are missing; retry them.", "uploads": [{"name": name, "upload_id": entry.upload_id, "missing": missing[:50]}]})
            payload.append((name, b''.join(parts)))
        result = ImportOrchestrator(DB_PATH, DATA_ROOT).stage_uploaded_files(payload, source_label="Manual UI Upload")
        for scope in scopes:
            delete(scope)
        return result
    _sweep_stale_chunks()
    payload = []
    missing_report: List[Dict[str, Any]] = []
    completed_dirs = []
    for entry in req.uploads:
        if not _CHUNK_ID_RE.match(entry.upload_id):
            raise HTTPException(status_code=400, detail=f"Invalid upload_id '{entry.upload_id}'.")
        name = Path(entry.name).name
        if not name:
            raise HTTPException(status_code=400, detail="Missing file name in uploads entry.")
        d = _chunk_dir(entry.upload_id)
        parts = sorted(d.glob("*.part")) if d.exists() else []
        have = {int(p.stem) for p in parts}
        total = entry.total_chunks
        missing = sorted(set(range(total)) - have)
        if missing:
            missing_report.append({"name": name, "upload_id": entry.upload_id, "missing": missing[:50]})
            continue
        total_size = sum(p.stat().st_size for p in parts)
        if total_size > _MAX_ASSEMBLED_BYTES:
            shutil.rmtree(d, ignore_errors=True)
            raise HTTPException(status_code=413, detail=f"Assembled file '{name}' exceeds {_MAX_ASSEMBLED_BYTES // (1024*1024)} MB limit.")
        assembled = b"".join((d / f"{i:06d}.part").read_bytes() for i in range(total))
        payload.append((name, assembled))
        completed_dirs.append(d)
    if missing_report:
        # 409 Conflict: client should re-upload the missing chunk indexes, then retry.
        raise HTTPException(status_code=409, detail={"message": "Some chunks are missing on this server instance. Re-upload the missing indexes and retry.", "uploads": missing_report})
    orch = ImportOrchestrator(DB_PATH, DATA_ROOT)
    result = orch.stage_uploaded_files(payload, source_label="Manual UI Upload")
    for directory in completed_dirs:
        shutil.rmtree(directory, ignore_errors=True)
    return result


@app.post("/api/imports/commit")
def api_commit_imports(req: CommitBatchRequest, request: Request) -> Dict[str, Any]:
    orch = ImportOrchestrator(DB_PATH, DATA_ROOT)
    try:
        cloud = CloudSyncService(DB_PATH)
        with get_connection(DB_PATH) as conn:
            batch = conn.execute("SELECT status FROM import_batches WHERE batch_uuid=?", (req.batch_uuid,)).fetchone()
        # Persist the pending marker BEFORE any write; preserve it on partial failures.
        if batch and batch[0] != "COMMITTED":
            cloud.mark_pending()
        res = orch.commit_staged_batch(req.batch_uuid, allow_revisions=req.allow_revisions)
        invalidate_api_cache()
        # Data commit must remain successful even if bounded forecast reconciliation fails.
        try:
            from psx_app.services.forecast_ledger import ForecastLedger
            res["forecast_reconciliation"] = ForecastLedger(DB_PATH).reconcile()
        except Exception:
            res["forecast_reconciliation"] = {"status":"RETRY_REQUIRED", "note":"Import is committed. Use Forecasts & Results to retry evaluation."}
        cloud = CloudSyncService(DB_PATH)
        if res.get("status") != "ALREADY_COMMITTED" or cloud.base_state().get("pending"):
            cloud.mark_pending()
            res["cloud_sync"] = cloud.push_db_after_update(f"Import commit {req.batch_uuid[:8]}", checked_base=getattr(request.state, "verified_cloud_base", None))
        else:
            res["cloud_status"] = cloud.get_status()
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/imports/discard")
def api_discard_staged_batch(req: CommitBatchRequest) -> Dict[str, Any]:
    """Discard a STAGED or FAILED batch (safe cleanup of in-memory-only staging leftovers).
    COMMITTED batches are NEVER deleted — canonical data always stays intact."""
    from psx_app.database.schema import get_connection
    with get_connection(DB_PATH) as c:
        row = c.execute(
            "SELECT id, status FROM import_batches WHERE batch_uuid = ?",
            (req.batch_uuid,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Batch '{req.batch_uuid}' not found.")
        if row["status"] == "COMMITTED":
            raise HTTPException(status_code=400, detail="Committed batches cannot be discarded (canonical data is protected).")
        now = datetime.now(timezone.utc).isoformat()
        from psx_app.database.turso import enabled
        if enabled():
            c.execute('DELETE FROM psx_blob_parts WHERE scope=?', ('stage:' + req.batch_uuid,))
        c.execute("UPDATE import_batches SET status = 'DISCARDED' WHERE batch_uuid = ?", (req.batch_uuid,))
        c.execute(
            "INSERT INTO audit_events (event_type, actor, details_json, created_at) VALUES ('BATCH_DISCARDED', 'local_user', ?, ?)",
            (json.dumps({"batch_uuid": req.batch_uuid, "previous_status": row["status"]}), now),
        )
        c.commit()
    invalidate_api_cache()
    return {"discarded": True, "batch_uuid": req.batch_uuid, "previous_status": row["status"]}


@app.post("/api/imports/delete-batch")
def api_delete_import_batch(req: DeleteBatchRequest, request: Request) -> Dict[str, Any]:
    """Delete a COMMITTED import batch and every canonical row it inserted.
    Two-step: confirm=False previews the row counts per table and refuses
    when the batch is not deletable; confirm=True deletes. Only COMMITTED
    batches within 48 hours of commit. See
    ImportOrchestrator.delete_committed_batch."""
    orch = ImportOrchestrator(DB_PATH, DATA_ROOT)
    try:
        res = orch.delete_committed_batch(req.batch_uuid, confirm=req.confirm)
        if res.get("status") == "DELETED":
            invalidate_api_cache()
            cloud = CloudSyncService(DB_PATH)
            cloud.mark_pending()
            res["cloud_sync"] = cloud.push_db_after_update(
                f"Import batch delete {req.batch_uuid[:8]}",
                checked_base=getattr(request.state, "verified_cloud_base", None),
            )
        return res
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/imports/history")
def api_imports_history() -> Dict[str, Any]:
    repo = Repository(DB_PATH)
    ov = repo.get_system_overview()
    enriched = []
    from psx_app.database.schema import get_connection
    with get_connection(DB_PATH) as c:
        staging_dir = DATA_ROOT / "data" / "staging"
        for b in ov["recent_batches"]:
            item = dict(b)
            filenames = []
            try:
                sj = json.loads(item.get("summary_json") or "{}")
                filenames = [f.get("filename") for f in sj.get("files", []) if f.get("filename")]
            except Exception:
                filenames = []
            item["filenames"] = filenames
            buuid = item.get("batch_uuid") or ""
            from psx_app.database.turso import enabled
            if enabled():
                present = c.execute('SELECT 1 FROM psx_blob_parts WHERE scope=? LIMIT 1', ('stage:' + buuid,)).fetchone()
                item['staged_resumable'] = item.get('status') in ('STAGED', 'FAILED') and bool(present)
            else:
                item["staged_resumable"] = bool(item.get("status") == "STAGED" and (staging_dir / buuid / "manifest.json").exists())
            if item.get("status") == "DISCARDED":
                continue
            enriched.append(item)
    return {
        "batches": enriched,
        "cloud_sync": CloudSyncService(DB_PATH).get_status(),
    }


# ------------------------------------------------------------------
# 3. Module A — Top 5 Volume & Rate Register Endpoints
# ------------------------------------------------------------------
@app.get("/api/top5/register")
def api_top5_register(
    ticker: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
) -> Dict[str, Any]:
    cache_key = f"top5_reg:{ticker}:{start_date}:{end_date}:{search}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = Top5Service(DB_PATH)
    res = svc.get_register(ticker=ticker, start_date=start_date, end_date=end_date, search=search)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/top5/accumulated/{ticker}")
def api_top5_accumulated(ticker: str, start_date: str = Query("2026-08-12")) -> Dict[str, Any]:
    svc = Top5Service(DB_PATH)
    return svc.get_accumulated(ticker, start_date)


@app.get("/api/top5/trend/{ticker}")
def api_top5_trend(ticker: str) -> Dict[str, Any]:
    cache_key = f"top5_trend:{ticker.upper()}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = Top5Service(DB_PATH)
    res = svc.get_ticker_trend(ticker)
    _API_CACHE[cache_key] = res
    return res


# ------------------------------------------------------------------
# 4 & 5. Module B — Account 91404 & 91269 Endpoints
# ------------------------------------------------------------------
@app.get("/api/accounts/{account_id}")
def api_account_report(account_id: str, selected_date: Optional[str] = Query(None)) -> Dict[str, Any]:
    if account_id not in AUTHORIZED_ACCOUNTS:
        raise HTTPException(
            status_code=400,
            detail=f"Account {account_id} is not an authorized primary account ({AUTHORIZED_ACCOUNTS}).",
        )
    cache_key = f"acc:{account_id}:{selected_date}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = AccountService(DB_PATH)
    res = svc.get_account_report(account_id, selected_date=selected_date)
    _API_CACHE[cache_key] = res
    return res


# ------------------------------------------------------------------
# Broker Statements (v1.3.85) — Sherman statement PDFs imported through
# the Import & Update Center land in broker_statements; the Broker
# Statement tab reads them here, so a new statement date appears with
# no redeploy and no version bump. The 10 verified 1-7 Dec 2026
# statements are seeded from the bundled reference file on first read.
# ------------------------------------------------------------------
@app.get("/api/broker-statements")
def api_broker_statements() -> Dict[str, Any]:
    cache_key = "broker-statements"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    res = BrokerStatementService(DB_PATH).list_statements()
    _API_CACHE[cache_key] = res
    return res


# ------------------------------------------------------------------
# 6. Module C — Futures Comparison & Annualized Analysis Endpoints
# ------------------------------------------------------------------
@app.get("/api/futures/last-data")
def api_futures_last_data() -> Dict[str, Any]:
    # Revision-keyed shared cache; no process cache that could pin an older date.
    return FuturesService(DB_PATH).get_last_data()


@app.get("/api/futures/metadata")
def api_futures_metadata(apply_rolling: bool = Query(True)) -> Dict[str, Any]:
    cache_key = f"fut_meta:{apply_rolling}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = FuturesService(DB_PATH)
    res = svc.get_metadata(apply_rolling=apply_rolling)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/futures/comparison")
def api_futures_comparison(
    view_mode: str = Query("monthly_comparison"),
    selected_date: Optional[str] = Query(None),
    contract_month: Optional[str] = Query(None),
    base_symbol: Optional[str] = Query(None),
    days: int = Query(30),
    apply_rolling: bool = Query(True),
) -> Dict[str, Any]:
    cache_key = f"fut_comp:{view_mode}:{selected_date}:{contract_month}:{base_symbol}:{days}:{apply_rolling}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = FuturesService(DB_PATH)
    res = svc.get_comparison_rows(
        view_name=view_mode,
        selected_date=selected_date,
        contract_month=contract_month,
        base_symbol=base_symbol,
        days=days,
        apply_rolling=apply_rolling,
    )
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/futures/symbol-summary")
def api_futures_symbol_summary(
    contract_symbol: Optional[str] = Query(None),
    apply_rolling: bool = Query(True),
) -> Dict[str, Any]:
    cache_key = f"fut_sym:{contract_symbol}:{apply_rolling}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = FuturesService(DB_PATH)
    res = svc.get_future_symbol_summary(contract_symbol=contract_symbol, apply_rolling=apply_rolling)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/futures/date-summary")
def api_futures_date_summary(
    selected_date: Optional[str] = Query(None),
    apply_rolling: bool = Query(True),
) -> Dict[str, Any]:
    cache_key = f"fut_date:{selected_date}:{apply_rolling}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = FuturesService(DB_PATH)
    res = svc.get_date_summary(selected_date=selected_date, apply_rolling=apply_rolling)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/futures/rolling-window-preview")
def api_futures_rolling_preview(months: int = Query(2)) -> Dict[str, Any]:
    svc = FuturesService(DB_PATH)
    return svc.preview_rolling_window_cleanup(months=months)


# ------------------------------------------------------------------
# 7. Module D — Technical Analysis & 36-Ticker Dashboard Endpoints
# ------------------------------------------------------------------
@app.get("/api/technical/universe")
def api_technical_universe(
    scope: str = Query("core36"),
    search: Optional[str] = Query(None),
    signal_filter: Optional[str] = Query(None),
) -> Dict[str, Any]:
    cache_key = f"tech_uni:{scope}:{search}:{signal_filter}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = TechnicalService(DB_PATH)
    res = svc.get_universe_summary(scope=scope, search=search, signal_filter=signal_filter)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/technical/muse-forecast")
def api_technical_muse_forecast(
    scope: str = Query("core36"),
    search: Optional[str] = Query(None),
    signal_filter: Optional[str] = Query(None),
) -> Dict[str, Any]:
    cache_key = f"tech_muse:{scope}:{search}:{signal_filter}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = TechnicalService(DB_PATH)
    res = svc.get_muse_forecast(scope=scope, search=search, signal_filter=signal_filter)
    _API_CACHE[cache_key] = res
    return res


@app.get("/api/technical/validation/{symbol}")
def api_technical_validation(
    symbol: str,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    horizon: int = Query(10, ge=1, le=60),
    fees_bps: float = Query(10.0, ge=0, le=200),
    slippage_bps: float = Query(10.0, ge=0, le=200),
    min_rr: float = Query(1.5, ge=0, le=10),
) -> Dict[str, Any]:
    # Explicit opt-in read-only audit; never executes during normal page loading.
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,24}", symbol):
        raise HTTPException(status_code=400, detail="Invalid symbol.")
    from psx_app.services.historical_validation import HistoricalValidationService
    try:
        return HistoricalValidationService(DB_PATH).run(symbol, start=start, end=end,
            horizon=horizon, fees_bps=fees_bps, slippage_bps=slippage_bps, min_rr=min_rr)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@app.get("/api/technical/ticker/{symbol}")
def api_technical_ticker(symbol: str, tail_bars: int = Query(120)) -> Dict[str, Any]:
    cache_key = f"tech_tkr:{symbol.upper()}:{tail_bars}"
    if cache_key in _API_CACHE:
        return _API_CACHE[cache_key]
    svc = TechnicalService(DB_PATH)
    res = svc.get_ticker_analysis(symbol, tail_bars=tail_bars)
    _API_CACHE[cache_key] = res
    return res


# ------------------------------------------------------------------
# 8. Data Quality & Reconciliation Endpoints
# ------------------------------------------------------------------
@app.get("/api/reconciliation")
def api_reconciliation() -> Dict[str, Any]:
    if "reconciliation" in _API_CACHE:
        return _API_CACHE["reconciliation"]
    svc = ReconciliationService(DB_PATH)
    res = {
        "data_quality": svc.get_data_quality_report(),
        "legacy_reconciliation": svc.reconcile_against_legacy_workbooks(),
    }
    _API_CACHE["reconciliation"] = res
    return res


# ------------------------------------------------------------------
# 9. Exports, Documentation & Verified Skills Endpoints
# ------------------------------------------------------------------
def _parse_sheet_filters(value):
    if not value:
        return None
    try:
        data = json.loads(value)
        if not isinstance(data, dict) or len(value) > 10000:
            raise ValueError("Invalid filter map")
        allowed = {"monthly_comparison", "month_filter", "symbol_filter", "annualized_comparison", "date_filter", "future_symbol_summary", "date_summary", "apply_rolling"}
        if set(data) - allowed:
            raise ValueError("Unknown sheet")
        for key, item in data.items():
            if key == "apply_rolling":
                if not isinstance(item, bool): raise ValueError("Rolling option must be boolean")
                continue
            if not isinstance(item, dict): raise ValueError("Sheet filters must be objects")
            for name, val in item.items():
                if name == "days":
                    if isinstance(val, bool) or not isinstance(val, int) or not 1 <= val <= 365: raise ValueError("Days must be 1–365")
                elif name == "selected_date":
                    if val and val != "ALL": datetime.strptime(val, "%Y-%m-%d")
                elif name in ("contract_month", "base_symbol", "contract_symbol"):
                    if val and not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", val): raise ValueError("Invalid symbol")
                else: raise ValueError("Unknown filter")
        return data
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, detail=f"Invalid workbook filters: {exc}")


import threading
import functools
_EXPORT_LOCK = threading.RLock()

def serialized_export(func):
    @functools.wraps(func)
    def locked(*args, **kwargs):
        with _EXPORT_LOCK:
            return func(*args, **kwargs)
    return locked

@app.get("/api/exports/generate/{target}")
@serialized_export
def api_generate_export(
    target: str,
    selected_date: Optional[str] = Query(None),
    selected_contract: Optional[str] = Query(None),
    selected_symbol: Optional[str] = Query(None),
    days: int = Query(30, ge=1, le=365),
    sheet_filters: Optional[str] = Query(None),
) -> FileResponse:
    exp = ExportService(DB_PATH, DATA_ROOT)
    t = target.lower()
    if t == "top5_xlsx":
        path = exp.export_top5_workbook()
    elif t == "account_91404_xlsx":
        path = exp.export_account_workbook("91404")
    elif t == "account_91269_xlsx":
        path = exp.export_account_workbook("91269")
    elif t == "futures_xlsx":
        path = exp.export_futures_workbook(
            selected_date=selected_date,
            selected_contract=selected_contract,
            selected_symbol=selected_symbol,
            days=days,
            sheet_filters=_parse_sheet_filters(sheet_filters),
        )
    elif t == "technical_xlsx":
        path = exp.export_technical_workbook()
    elif t in ("csv_top5", "csv_91404", "csv_91269", "csv_futures", "csv_equity"):
        mod = t.replace("csv_", "")
        path = exp.export_csv_extract(mod)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown export target '{target}'.")

    media = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if path.suffix == ".xlsx"
        else "text/csv"
    )
    import uuid
    unique_path = path.with_name(f"{path.stem}_{uuid.uuid4().hex}{path.suffix}")
    shutil.copy2(path, unique_path)
    from starlette.background import BackgroundTask
    return FileResponse(path=str(unique_path), filename=path.name, media_type=media,
                        background=BackgroundTask(unique_path.unlink, missing_ok=True))


@app.get("/api/docs")
def api_list_docs() -> Dict[str, Any]:
    docs_list = []
    readme_p = APP_ROOT.parent / "README.md"
    if readme_p.exists():
        docs_list.insert(0, {"name": "README.md", "size_bytes": readme_p.stat().st_size})
    skills_cat = []
    cat_p = SKILLS_DIR / "catalog.json"
    if cat_p.exists():
        skills_cat = json.loads(cat_p.read_text(encoding="utf-8")).get("skills", [])
    return {"docs": docs_list, "skills": skills_cat}


@app.get("/api/docs/{doc_name}")
def api_get_doc(doc_name: str) -> Dict[str, Any]:
    safe_name = Path(doc_name).name
    if safe_name != "README.md":
        raise HTTPException(status_code=404, detail="Document not found.")
    p = APP_ROOT.parent / "README.md"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"name": safe_name, "content": p.read_text(encoding="utf-8")}


# ------------------------------------------------------------------
# 10. Settings & Backup Endpoints
# ------------------------------------------------------------------
@app.get("/api/settings")
def api_get_settings() -> Dict[str, Any]:
    repo = Repository(DB_PATH)
    b_svc = BackupService(DB_PATH, DATA_ROOT)
    return {
        "settings": repo.get_settings(),
        "rule_versions": repo.get_rule_versions(),
        "backups": b_svc.list_backups(),
        "db_integrity": b_svc.run_integrity_check(),
        "cloud_sync": CloudSyncService(DB_PATH).get_status(),
    }


@app.post("/api/settings")
def api_update_settings(req: UpdateSettingsRequest) -> Dict[str, Any]:
    import math
    limits = {"sst_rate": (0, 1),
              "futures_default_days": (1, 365), "futures_rolling_retention_months": (1, 24)}
    for key, value in req.updates.items():
        if key not in limits or isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
            raise HTTPException(422, detail=f"Unsupported or non-numeric setting: {key}")
        low, high = limits[key]
        if not low <= value <= high or (key.startswith("futures_") and int(value) != value):
            raise HTTPException(422, detail=f"{key} must be between {low} and {high}; futures settings must be integers.")
    repo = Repository(DB_PATH)
    combined = {**repo.get_settings(), **req.updates}
    CloudSyncService(DB_PATH).mark_pending()
    updated = repo.update_settings(req.updates, notes=req.notes)
    invalidate_api_cache()
    sync_res = CloudSyncService(DB_PATH).push_db_after_update("Settings updated")
    return {
        "settings": updated,
        "rule_versions": repo.get_rule_versions(),
        "cloud_sync": sync_res,
    }


@app.post("/api/cloud-sync/sync-now")
def api_cloud_sync_now() -> Dict[str, Any]:
    return CloudSyncService(DB_PATH).push_db_after_update("Manual cloud sync snapshot")


@app.get("/api/cloud-sync/download-snapshot")
def api_download_cloud_snapshot() -> FileResponse:
    from psx_app.database.turso import enabled
    if enabled():
        raise HTTPException(409, "Use PostgreSQL export tools for your USB backup; full-database serverless snapshots are disabled.")
    gz_path = CloudSyncService(DB_PATH).create_local_gzip_snapshot()
    return FileResponse(path=str(gz_path), filename="latest_cloud_sync.db.gz", media_type="application/gzip")


@app.post("/api/backups/create")
def api_create_backup(req: CreateBackupRequest) -> Dict[str, Any]:
    from psx_app.database.turso import enabled
    if enabled():
        raise HTTPException(409, "Use a database export for your USB backup. No full database copy is made on Vercel.")
    b_svc = BackupService(DB_PATH, DATA_ROOT)
    created = b_svc.create_backup(label=req.label, include_raw_archive=req.include_raw_archive)
    return {"created": created, "backups": b_svc.list_backups()}


@app.post("/api/backups/restore")
def api_restore_backup(req: RestoreBackupRequest) -> Dict[str, Any]:
    b_svc = BackupService(DB_PATH, DATA_ROOT)
    try:
        CloudSyncService(DB_PATH).mark_pending()
        res = b_svc.restore_backup(req.zip_filename)
        from psx_app.services.commission_repair import repair
        repair(DB_PATH)
        invalidate_api_cache()
        res["cloud_sync"] = CloudSyncService(DB_PATH).push_db_after_update("Backup restored")
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/backups/download/{zip_filename}")
def api_download_backup(zip_filename: str) -> FileResponse:
    b_svc = BackupService(DB_PATH, DATA_ROOT)
    p = b_svc.backups_dir / Path(zip_filename).name
    if not p.exists() or not p.name.startswith("psx_backup_") or p.suffix != ".zip":
        raise HTTPException(status_code=404, detail="Backup file not found.")
    return FileResponse(path=str(p), filename=p.name, media_type="application/zip")


# ---------------------------------------------------------------------------
# Date Normalization & Integrity (day/month swap repair)
# ---------------------------------------------------------------------------
@app.post("/api/admin/date-normalization/plan")
def api_date_normalization_plan() -> Dict[str, Any]:
    from psx_app.database.turso import enabled
    if enabled():
        raise HTTPException(409, "Full-history heuristic maintenance scans are disabled in remote mode. Download an independent backup for offline maintenance.")
    svc = DateRepairService(DB_PATH, DATA_ROOT)
    try:
        return svc.plan()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


class DateRepairApplyRequest(BaseModel):
    confirm: bool = False
    plan_token: Optional[str] = None


@app.post("/api/admin/date-normalization/apply")
def api_date_normalization_apply(req: DateRepairApplyRequest) -> Dict[str, Any]:
    if not req.confirm:
        raise HTTPException(status_code=400, detail="confirm=true is required to apply the repair.")
    if not req.plan_token:
        raise HTTPException(400, detail="Run Scan and review the dry-run plan first; plan_token is required.")
    from psx_app.database.turso import enabled
    if enabled():
        raise HTTPException(409, "Bulk heuristic date repair requires an independent backup and maintenance workflow; it is disabled in remote mode. Source-verified import date protection remains enabled.")
    svc = DateRepairService(DB_PATH, DATA_ROOT)
    try:
        result = svc.apply(expected_plan_token=req.plan_token)
        CloudSyncService(DB_PATH).mark_pending()
        invalidate_api_cache()
        try:
            result["cloud_sync"] = CloudSyncService(DB_PATH).push_db_after_update("Date normalization repair")
        except Exception as e:
            result["cloud_sync"] = {"status": "SKIPPED", "message": str(e)}
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/system/status")
def api_system_status():
    from psx_app.services.data_guard import date_integrity
    return {"version": "1.3.149", "dates": date_integrity(DB_PATH),
            "cloud_sync": CloudSyncService(DB_PATH).get_status(),
            "database_integrity": BackupService(DB_PATH, DATA_ROOT).run_integrity_check()}

class CloudReloadRequest(BaseModel):
    confirm: bool = False

@app.post("/api/cloud-sync/reload")
def api_cloud_reload(req: CloudReloadRequest):
    if not req.confirm:
        raise HTTPException(400, detail="confirm=true is required. This reloads the remote snapshot.")
    svc = CloudSyncService(DB_PATH)
    if svc.base_state().get("pending"):
        raise HTTPException(409, detail="Unsynced local changes exist. Download the current snapshot for manual reconciliation; reload is blocked to avoid losing them.")
    from psx_app.database.turso import enabled
    if enabled():
        invalidate_api_cache()
        _READ_FRESHNESS.clear()
        return {"pulled": False, "backend": __import__("psx_app.database.turso", fromlist=["backend_name"]).backend_name(), "reason": "Views refreshed; reads come directly from the configured remote database."}
    BackupService(DB_PATH, DATA_ROOT).create_backup(label="pre_cloud_reload")
    result = svc.pull_latest_db_on_startup()
    invalidate_api_cache()
    if result.get("error"):
        raise HTTPException(503, detail=result["error"])
    return result


# Mount Static Frontend SPA & Explicit Root Asset Routes for Serverless (Vercel) Compatibility
STATIC_DIR = APP_ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)


@app.get("/", include_in_schema=False)
def serve_spa_index() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"), media_type="text/html", headers={"Cache-Control": "no-store, max-age=0"})


@app.get("/styles.css", include_in_schema=False)
def serve_spa_css() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "styles.css"), media_type="text/css", headers={"Cache-Control": "no-store, max-age=0"})


@app.get("/app.js", include_in_schema=False)
def serve_spa_js() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "app.js"), media_type="application/javascript", headers={"Cache-Control": "no-store, max-age=0"})


@app.get("/upgrade139.js", include_in_schema=False)
def serve_upgrade_js():
    return FileResponse(str(STATIC_DIR / "upgrade139.js"), media_type="application/javascript", headers={"Cache-Control":"no-store, max-age=0"})

app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
