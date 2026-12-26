"""v1.3.178 speed round 3: memory cache layer, big-payload persist,
basis batch+persist, skeleton/progressive loading."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def test_memory_cache_layer_and_limits():
    src = (ROOT/"psx_app/services/result_cache.py").read_text()
    assert "_MEM_MAX_BYTES=32*1024*1024" in src
    assert "len(raw)>8*1024*1024" in src
    assert "len(packed)>2*1024*1024" in src
    assert "LIMIT 300" in src
    assert "_mem_put(mem_key,packed)" in src

def test_mem_roundtrip():
    from psx_app.services.result_cache import _mem_put,_mem_get,_unpack
    import base64,gzip,json
    packed=base64.b64encode(gzip.compress(json.dumps({"a":1}).encode())).decode()
    _mem_put("test13178",packed)
    assert _unpack(_mem_get("test13178"))=={"a":1}

def test_basis_persisted_batched():
    src=(ROOT/"psx_app/services/basis_change13166.py").read_text()
    assert "@persisted_result" in src
    assert "symbol IN ({ph}) AND trade_date IN (?,?)" in src
    assert "ready_map" in src and "futures_map" in src

def test_reconciliation_and_filters_cached():
    assert "_compute_reconciliation" in (ROOT/"psx_app/main.py").read_text()
    src=(ROOT/"psx_app/services/intelligence_service.py").read_text()
    assert "@persisted_result\n    def get_available_sectors_and_filters" in src

def test_skeleton_progressive():
    up=(ROOT/"psx_app/static/upgrade139.js").read_text()
    assert "skeleton13178" in up and "sk-kpis13178" in up
    app=(ROOT/"psx_app/static/app.js").read_text()
    assert "progressiveReveal13178" in app
    css=(ROOT/"psx_app/static/styles.css").read_text()
    assert ".prog-pending13178" in css and "content-visibility:auto" in css
    assert "#03D815" in css and "#F63131" in css

def test_version():
    assert 'version="1.3.180"' in (ROOT/"psx_app/main.py").read_text()
    assert "1.3.180" in (ROOT/"psx_app/static/index.html").read_text()
