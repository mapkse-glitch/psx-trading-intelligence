"""Import Center round (v1.3.73): trade-log latest-file-wins sync, batch
delete (48h window), auto-commit and the upload refresh pause.

Incident: batch #234 (TradeLog-2 Dec 2026.txt, 74 rows) committed 17 bad
executions into account 91404 (a PSO sell with no buy, a PSO-DECB buy with
no sell). Re-uploading the cleaned 57-row file four times showed 0 new /
57 duplicates and removed nothing, because re-upload only ignored duplicates.
The sync below makes a re-uploaded trade log win for the (account, date)
pairs it covers; batch delete is the escape hatch for a wholly wrong file.
"""
import json
import subprocess
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient

from psx_app.database.schema import get_connection, init_db
from psx_app.main import app
from psx_app.services.import_orchestrator import ImportOrchestrator

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'psx_app/static'

HEADER = ('Date,Time,Terminal,Market,Symbol,Transaction Type,Order ID,Execution ID,'
          'Account,Status,Quantity,Remaining Quantity,Order Quantity,Trade Price,Trade Value\n')


def tradelog(date, account, rows):
    """rows: (exec_id, symbol, side, qty, price); date as DD/MM/YYYY."""
    lines = [HEADER]
    for i, (eid, sym, side, qty, price) in enumerate(rows):
        hh, mm = 10 + i // 60, i % 60
        lines.append(f'{date},{hh:02d}:{mm:02d}:00,THM00601,REG,{sym},{side},O{eid},{eid},'
                     f'{account},FILLED,{qty},0,{qty},{price},{qty * price}\n')
    return ''.join(lines).encode()


def _orch(tmp_path):
    db = tmp_path / 'database' / 'app.db'
    db.parent.mkdir(parents=True, exist_ok=True)
    init_db(db)
    return db, ImportOrchestrator(db, tmp_path)


def _stage_commit(orch, filename, data):
    stage = orch.stage_uploaded_files([(filename, data)])
    return orch.commit_staged_batch(stage['batch_uuid']), stage


def _incident_rows():
    """57 good OGDC rows + 17 bad PSO rows, mirroring batch #234."""
    good = [(f'E{i:03d}', 'OGDC', 'Buy' if i % 2 else 'Sell', 100, 200 if i % 2 else 202)
            for i in range(1, 58)]
    bad = [(f'E{i:03d}', 'PSO', 'Sell', 2500, 355.50) for i in range(58, 75)]
    return good, bad


def test_tradelog_sync_removes_17_missing_rows(tmp_path):
    db, orch = _orch(tmp_path)
    good, bad = _incident_rows()
    res, _ = _stage_commit(orch, 'TradeLog-2 Dec 2026.txt',
                           tradelog('02/12/2026', '91404', good + bad))
    assert res['new_records'] == 74
    assert res['rows_removed'] == 0
    stage2 = orch.stage_uploaded_files([('TradeLog-2 Dec 2026.txt',
                                         tradelog('02/12/2026', '91404', good))])
    assert stage2['rows_to_remove'] == 17
    assert stage2['files'][0]['rows_to_remove'] == 17
    assert stage2['new_records'] == 0
    assert stage2['duplicates_ignored'] == 57
    res2 = orch.commit_staged_batch(stage2['batch_uuid'])
    assert res2['rows_removed'] == 17
    assert res2['duplicates_ignored'] == 57
    assert res2['new_records'] == 0
    assert res2['affected_account_dates'] == ['91404:2026-12-02']
    with get_connection(db) as c:
        assert c.execute("SELECT COUNT(*) FROM trade_executions WHERE account_id='91404' AND trade_date='2026-12-02'").fetchone()[0] == 57
        keys = {r[0] for r in c.execute("SELECT unique_trade_key FROM trade_executions").fetchall()}
        assert all(f'91404|E{i:03d}' in keys for i in range(1, 58))
        assert not any(f'91404|E{i:03d}' in keys for i in range(58, 75))
        assert c.execute("SELECT COUNT(*) FROM source_revisions WHERE reason='Removed by re-uploaded trade log'").fetchone()[0] == 17
        # PSO lost every execution on the date, so its per-symbol summary is gone too.
        assert c.execute("SELECT COUNT(*) FROM account_daily_symbol_summary WHERE account_id='91404' AND trade_date='2026-12-02' AND symbol='PSO'").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM account_daily_symbol_summary WHERE account_id='91404' AND trade_date='2026-12-02' AND symbol='OGDC'").fetchone()[0] == 1


def test_tradelog_sync_never_touches_other_dates_or_accounts(tmp_path):
    db, orch = _orch(tmp_path)
    good, bad = _incident_rows()
    _stage_commit(orch, 'TradeLog-1 Dec 2026.txt',
                  tradelog('01/12/2026', '91404', [(f'E{i:03d}', 'OGDC', 'Buy', 100, 200) for i in range(101, 106)]))
    _stage_commit(orch, 'TradeLog-2 Dec 2026.txt',
                  tradelog('02/12/2026', '91269', [(f'E{i:03d}', 'OGDC', 'Buy', 100, 200) for i in range(201, 204)]))
    _stage_commit(orch, 'TradeLog-2 Dec 2026.txt', tradelog('02/12/2026', '91404', good + bad))
    stage = orch.stage_uploaded_files([('TradeLog-2 Dec 2026.txt', tradelog('02/12/2026', '91404', good))])
    assert stage['rows_to_remove'] == 17
    res = orch.commit_staged_batch(stage['batch_uuid'])
    assert res['rows_removed'] == 17
    with get_connection(db) as c:
        assert c.execute("SELECT COUNT(*) FROM trade_executions WHERE account_id='91404' AND trade_date='2026-12-01'").fetchone()[0] == 5
        assert c.execute("SELECT COUNT(*) FROM trade_executions WHERE account_id='91269' AND trade_date='2026-12-02'").fetchone()[0] == 3
        assert c.execute("SELECT COUNT(*) FROM trade_executions WHERE account_id='91404' AND trade_date='2026-12-02'").fetchone()[0] == 57


def test_tradelog_changed_row_revises(tmp_path):
    db, orch = _orch(tmp_path)
    rows = [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 202)]
    _stage_commit(orch, 'TradeLog.csv', tradelog('02/12/2026', '91404', rows))
    changed = [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 205)]
    stage = orch.stage_uploaded_files([('TradeLog.csv', tradelog('02/12/2026', '91404', changed))])
    assert stage['revisions_count'] == 1
    assert stage['rows_to_remove'] == 0
    res = orch.commit_staged_batch(stage['batch_uuid'])
    assert res['revisions_count'] == 1
    assert res['rows_removed'] == 0
    with get_connection(db) as c:
        assert c.execute("SELECT price FROM trade_executions WHERE unique_trade_key='91404|E002'").fetchone()[0] == 205
        rev = c.execute("SELECT old_value_json FROM source_revisions WHERE table_name='trade_executions' AND reason='Revised source upload'").fetchone()
        assert rev is not None and json.loads(rev[0])['price'] == 202


def _commit_tradelog(orch, rows, date='02/12/2026', account='91404'):
    _res, stage = _stage_commit(orch, 'TradeLog.csv', tradelog(date, account, rows))
    return stage['batch_uuid']


def test_batch_delete_happy_path(tmp_path):
    db, orch = _orch(tmp_path)
    uuid = _commit_tradelog(orch, [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 202)])
    prev = orch.delete_committed_batch(uuid, confirm=False)
    assert prev['status'] == 'PREVIEW'
    assert prev['counts']['trade_executions'] == 2
    assert prev['total_rows'] == 2
    assert prev['requires_confirmation'] is True
    assert 'good rows as well as bad ones' in prev['warning']
    done = orch.delete_committed_batch(uuid, confirm=True)
    assert done['status'] == 'DELETED'
    assert done['deleted_rows']['trade_executions'] == 2
    assert done['deleted_total_rows'] == 2
    with get_connection(db) as c:
        assert c.execute("SELECT COUNT(*) FROM trade_executions").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM account_daily_symbol_summary").fetchone()[0] == 0
        brow = c.execute("SELECT status, summary_json FROM import_batches WHERE batch_uuid=?", (uuid,)).fetchone()
        assert brow['status'] == 'DELETED'  # history row kept, manifest preserved
        assert json.loads(brow['summary_json'])['deleted_total_rows'] == 2
        assert c.execute("SELECT COUNT(*) FROM audit_events WHERE event_type='BATCH_DELETED'").fetchone()[0] == 1


def test_batch_delete_refuses_after_48h(tmp_path):
    _db, orch = _orch(tmp_path)
    uuid = _commit_tradelog(orch, [('E001', 'OGDC', 'Buy', 100, 200)])
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    with get_connection(_db) as c:
        c.execute("UPDATE import_batches SET committed_at=? WHERE batch_uuid=?", (old, uuid))
        c.commit()
    with pytest.raises(ValueError, match='48-hour'):
        orch.delete_committed_batch(uuid, confirm=False)


def test_batch_delete_refuses_when_row_later_revised(tmp_path):
    _db, orch = _orch(tmp_path)
    uuid = _commit_tradelog(orch, [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 202)])
    changed = [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 205)]
    _stage_commit(orch, 'TradeLog.csv', tradelog('02/12/2026', '91404', changed))
    with pytest.raises(ValueError, match='later revised'):
        orch.delete_committed_batch(uuid, confirm=False)


def test_batch_delete_refuses_staged_batch(tmp_path):
    _db, orch = _orch(tmp_path)
    stage = orch.stage_uploaded_files([('TradeLog.csv', tradelog('02/12/2026', '91404', [('E001', 'OGDC', 'Buy', 100, 200)]))])
    with pytest.raises(ValueError, match='STAGED'):
        orch.delete_committed_batch(stage['batch_uuid'], confirm=False)
    with pytest.raises(LookupError):
        orch.delete_committed_batch('does-not-exist', confirm=False)


def _futures_book(close=101):
    wb = openpyxl.Workbook()
    wb.active.title = '2026'
    wb.active.append(['DATE', 'SYMBOL', 'VOLUME', 'PR-CLOSE', 'HIGH', 'LOW', 'OPEN', 'CLOSE', 'AVG'])
    wb.active.append([datetime(2026, 10, 12), 'OGDC-OCT', 1000, 100, 103, 99, 100, close, 101])
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def test_batch_delete_removes_ohlcv_rows(tmp_path):
    db, orch = _orch(tmp_path)
    stage = orch.stage_uploaded_files([('2026F.xlsx', _futures_book())])
    orch.commit_staged_batch(stage['batch_uuid'])
    prev = orch.delete_committed_batch(stage['batch_uuid'], confirm=False)
    assert prev['counts']['futures_ohlcv'] == 1
    assert prev['total_rows'] == 1
    done = orch.delete_committed_batch(stage['batch_uuid'], confirm=True)
    assert done['status'] == 'DELETED'
    with get_connection(db) as c:
        assert c.execute("SELECT COUNT(*) FROM futures_ohlcv").fetchone()[0] == 0


def test_delete_batch_endpoint_preview_and_confirm():
    client = TestClient(app)
    data = tradelog('02/12/2026', '91404', [('E001', 'OGDC', 'Buy', 100, 200), ('E002', 'OGDC', 'Sell', 100, 202)])
    staged = client.post('/api/imports/stage', files=[('files', ('TradeLog.csv', data, 'text/plain'))])
    assert staged.status_code == 200
    uuid = staged.json()['batch_uuid']
    committed = client.post('/api/imports/commit', json={'batch_uuid': uuid})
    assert committed.status_code == 200
    prev = client.post('/api/imports/delete-batch', json={'batch_uuid': uuid, 'confirm': False})
    assert prev.status_code == 200
    assert prev.json()['status'] == 'PREVIEW'
    assert prev.json()['counts']['trade_executions'] == 2
    done = client.post('/api/imports/delete-batch', json={'batch_uuid': uuid, 'confirm': True})
    assert done.status_code == 200
    assert done.json()['status'] == 'DELETED'
    assert done.json()['deleted_total_rows'] == 2
    missing = client.post('/api/imports/delete-batch', json={'batch_uuid': 'no-such-batch', 'confirm': False})
    assert missing.status_code == 404
    gone = client.post('/api/imports/delete-batch', json={'batch_uuid': uuid, 'confirm': False})
    assert gone.status_code == 400


# ------------------------------------------------------------------
# Frontend (node): auto-commit and the upload refresh pause
# ------------------------------------------------------------------

def _node(program):
    return json.loads(subprocess.check_output(['node', '-e', program], text=True, timeout=60))


def _app_program(manifest):
    # app.js is too large to pass on a `node -e` command line (ARG_MAX), so
    # node reads it from disk instead of embedding it in the program.
    return (
        "const vm=require('node:vm');\n"
        "const fs=require('node:fs');\n"
        "const src=fs.readFileSync(" + json.dumps(str(STATIC / 'app.js')) + ",'utf8');\n"
        "const MANIFEST=" + json.dumps(manifest) + ";\n"
        "const calls=[];\n"
        "const previewEl={innerHTML:''};\n"
        "const stubEl=()=>({textContent:'',style:{},classList:{add(){},remove(){},toggle(){}},dataset:{},innerHTML:'',after(){},querySelector:()=>null});\n"
        "const context={\n"
        "  setTimeout,clearTimeout,\n"
        "  performance:{now:()=>0},\n"
        "  FormData:class{append(){}},\n"
        "  MutationObserver:class{observe(){}},\n"
        "  window:{addEventListener(){}},\n"
        "  localStorage:{getItem:()=>null,setItem(){}},\n"
        "  document:{\n"
        "    addEventListener(){},\n"
        "    getElementById:id=>id==='stagedPreviewArea'?previewEl:(id==='moduleLatestBadge'?null:stubEl()),\n"
        "    querySelectorAll:()=>[],\n"
        "    querySelector:()=>null,\n"
        "    createElement:()=>stubEl(),\n"
        "    body:{},\n"
        "  },\n"
        "  fetch:async(url,opts)=>{calls.push(String(url));\n"
        "    if(String(url).includes('/api/imports/stage')) return {ok:true,json:async()=>MANIFEST};\n"
        "    if(String(url).includes('/api/imports/commit')) return {ok:true,json:async()=>({status:'COMMITTED',new_records:2,duplicates_ignored:0,rows_removed:0,verified_date_repairs:0,cloud_sync:{}})};\n"
        "    return {ok:true,json:async()=>({})};\n"
        "  },\n"
        "};\n"
        "vm.createContext(context);\n"
        "context.file={name:'TradeLog.csv',size:100};\n"
        "vm.runInContext(src,context);\n"
        "context.renderImportCenter=async()=>{calls.push('renderImportCenter');};\n"
        "(async()=>{\n"
        " await vm.runInContext('handleStageFiles([file])',context);\n"
        " console.log(JSON.stringify({commitCalled:calls.some(u=>u.includes('/api/imports/commit')),previewShown:previewEl.innerHTML.includes('Staged Import Preview'),removalNotice:previewEl.innerHTML.includes('will remove'),uploadFlagOff:vm.runInContext('state.uploadInFlight',context)===false}));\n"
        "})();\n"
    )


def _clean_manifest(with_error=False):
    issues = [{'severity': 'ERROR', 'issue_type': 'EMPTY_FILE', 'message': 'bad file', 'filename': 'TradeLog.csv'}] if with_error else []
    return {
        'batch_uuid': 'test-uuid-1373', 'files_count': 1, 'rows_read': 2, 'rows_accepted': 2,
        'new_records': 2, 'duplicates_ignored': 0, 'revisions_count': 0, 'rows_to_remove': 0,
        'files': [{'filename': 'TradeLog.csv', 'file_type': 'TRADELOG', 'module': 'B',
                   'detected_dates': ['2026-12-02'], 'detected_accounts': ['91404'],
                   'rows_read': 2, 'rows_accepted': 2, 'new_records': 2, 'duplicates_ignored': 0,
                   'revisions_count': 0, 'rows_to_remove': 0, 'issues': issues}],
        'issues': issues,
    }


def test_auto_commit_on_clean_staging():
    out = _node(_app_program(_clean_manifest()))
    assert out == {'commitCalled': True, 'previewShown': False, 'removalNotice': False, 'uploadFlagOff': True}


def test_no_auto_commit_when_errors_exist():
    out = _node(_app_program(_clean_manifest(with_error=True)))
    assert out == {'commitCalled': False, 'previewShown': True, 'removalNotice': False, 'uploadFlagOff': True}


def test_no_auto_commit_when_rows_would_be_removed():
    # A staging that would remove rows (trade-log sync) must stop for review:
    # the preview shows the removal notice and the per-file count instead of
    # auto-committing.
    manifest = _clean_manifest()
    manifest['rows_to_remove'] = 17
    manifest['files'][0]['rows_to_remove'] = 17
    out = _node(_app_program(manifest))
    assert out == {'commitCalled': False, 'previewShown': True, 'removalNotice': True, 'uploadFlagOff': True}


def test_refresh_guards_pause_during_upload():
    out = _node(
        "const fs=require('node:fs');\n"
        "const src=fs.readFileSync(" + json.dumps(str(STATIC / 'app.js')) + ",'utf8');\n"
        "console.log(JSON.stringify({\n"
        "  stateInit: src.includes('uploadInFlight: false,'),\n"
        "  setTrue: src.includes('state.uploadInFlight = true;'),\n"
        "  clearFinally: src.includes('state.uploadInFlight = false;'),\n"
        "  intervalGuard: /setInterval\\(\\(\\) => \\{ if \\(!document\\.hidden && !state\\.commitInFlight && !state\\.stagedBatch && !state\\.uploadInFlight\\) refreshIfCloudChanged\\(\\); \\}, 300000\\)/.test(src),\n"
        "  visibilityGuard: /visibilitychange.*!state\\.uploadInFlight/.test(src),\n"
        "  refreshGuard: /result\\.browserChanged && !state\\.commitInFlight && !state\\.stagedBatch && !state\\.uploadInFlight/.test(src),\n"
        "  deleteButton: src.includes(\"deleteCommittedBatch('${b.batch_uuid}'\"),\n"
        "  deleteEndpoint: src.includes('/api/imports/delete-batch'),\n"
        "}));\n"
    )
    assert out == {'stateInit': True, 'setTrue': True, 'clearFinally': True,
                   'intervalGuard': True, 'visibilityGuard': True, 'refreshGuard': True,
                   'deleteButton': True, 'deleteEndpoint': True}


def test_automatic_refresh_is_silent_and_date_gated():
    # v1.3.85: the automatic refresh must not toast and must only re-render
    # the visible view when that view's key date (same mapping as
    # renderLatestBadge) actually moved between two /api/data-dates reads.
    # The user-initiated refreshCurrentView keeps its own toast.
    out = _node(
        "const fs=require('node:fs');\n"
        "const src=fs.readFileSync(" + json.dumps(str(STATIC / 'app.js')) + ",'utf8');\n"
        "function fnBody(name){const s=src.indexOf('async function '+name+'() {');if(s<0)return null;let i=src.indexOf('{',s),d=0;for(;i<src.length;i++){const c=src[i];if(c==='{')d++;else if(c==='}'){d--;if(d===0)return src.slice(s,i+1);}}return null;}\n"
        "const auto=fnBody('refreshIfCloudChanged');\n"
        "const manual=fnBody('refreshCurrentView');\n"
        "const badge=src.slice(src.indexOf('async function renderLatestBadge'),src.indexOf('async function verifyWorkspaceFreshness'));\n"
        "const mapRe=/\\{top5:'top5'[^}]*\\}/;\n"
        "const autoMap=auto&&auto.match(mapRe),badgeMap=badge&&badge.match(mapRe);\n"
        "const datesIdx=auto?auto.indexOf(\"apiGet('/api/data-dates'\"):-1;\n"
        "const clearIdx=auto?auto.indexOf('clearClientCache()'):-1;\n"
        "console.log(JSON.stringify({\n"
        "  autoFound: !!auto,\n"
        "  autoNoToast: !!auto && !auto.includes('showToast'),\n"
        "  manualHasToast: !!manual && manual.includes('showToast'),\n"
        "  autoToastGone: !src.includes('Cloud data changed. Dates and analysis were refreshed'),\n"
        "  dateGateBeforeClear: datesIdx>=0 && clearIdx>datesIdx,\n"
        "  viewKeyCompared: !!auto && auto.includes('beforeKeyDate !== afterDates[key]'),\n"
        "  mappingMatchesBadge: !!autoMap && !!badgeMap && autoMap[0]===badgeMap[0],\n"
        "}));\n"
    )
    assert out == {'autoFound': True, 'autoNoToast': True, 'manualHasToast': True,
                   'autoToastGone': True, 'dateGateBeforeClear': True,
                   'viewKeyCompared': True, 'mappingMatchesBadge': True}


def test_version_pins_1373():
    main = (ROOT / 'psx_app/main.py').read_text()
    assert main.count('"1.3.106"') == 6
    html = (STATIC / 'index.html').read_text()
    assert 'psx-build-version" content="1.3.106' in html
    assert 'Trading workspace · v1.3.106' in html
    assert '<script src="/app.js?v=1.3.106"></script>' in html
    assert '<script src="/quickView1343.js?v=1.3.105"></script>' in html  # changed in v1.3.89 (row order), again in v1.3.90 (multi-month cards)
