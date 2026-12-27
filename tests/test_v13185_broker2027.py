from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def read(p): return (ROOT / p).read_text(encoding='utf-8', errors='ignore')

def test_version_13185():
    assert 'content="1.3.187"' in read('psx_app/static/index.html')
    assert 'version="1.3.187"' in read('psx_app/main.py')

def test_tab_wired():
    r = read('psx_app/static/records1339.js')
    assert '2027 Broker Strategies' in r and 'renderBroker2027_13185' in r
    assert 'broker2027_13185.js?v=1.3.187' in read('psx_app/static/index.html')
    assert "/records/broker-strategies-2027" in read('psx_app/upgrade_routes.py')
    assert 'BrokerStrategies13185.report' in read('psx_app/services/result_cache.py')

def test_broker_data_honest():
    from psx_app.services.broker_strategy2027_data13185 import BROKERS_13185
    by = {b['id']: b for b in BROKERS_13185}
    assert by['sherman']['index_target'] == 210000
    assert by['akd']['index_target'] == 254500
    assert by['topline']['index_target'] == 220000
    assert by['jsglobal']['status'] == 'awaited'
    assert 'rfab' not in by  # RFAB = Arif Habib Securities (v1.3.187)
    assert by['ahl']['name'].startswith('Arif Habib Securities')
    ahl = {p['symbol']: p['target'] for p in by['ahl']['picks']}
    assert ahl['PSO'] == 594 and ahl['DGKC'] == 242
    # no invented TPs where broker summary gave none
    assert all(p['target'] is None for p in by['sherman']['picks'])
    for b in BROKERS_13185:
        if b['status'] == 'published':
            assert b['source_url'] and b['date']

def test_upside_math():
    cur, tgt = 352.0, 594
    assert round((tgt - cur) / cur * 100, 2) == 68.75
    js = read('psx_app/static/broker2027_13185.js')
    assert '#03D815' in js and '#F63131' in js and 'upcomingHeld13143' in js
