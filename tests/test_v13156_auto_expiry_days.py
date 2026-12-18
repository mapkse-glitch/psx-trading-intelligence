from psx_app.services.futures_service import contract_last_friday
from pathlib import Path
def test_dec_jan_feb_auto_days():
    # From Fri 18 Dec 2026: DEC last Friday 25 Dec is PSX holiday -> expiry Thu 24 Dec 2026 (DFC-DEC close, settlement 28 Dec) = 6 days
    assert contract_last_friday('DEC','2026-12-18')=={'rule_date':'2026-12-24','days':6,'year_inferred':True,'days_status':'OPEN'}
    assert contract_last_friday('DECB','2026-12-18')['days']==6
    # JAN 2027 last Friday 29 Jan; FEB 2027 last Friday 26 Feb
    assert contract_last_friday('JAN','2026-12-18')['rule_date']=='2027-01-29'
    assert contract_last_friday('JAN','2026-12-18')['days']==42
    assert contract_last_friday('FEB','2026-12-18')['rule_date']=='2027-02-26'
    assert contract_last_friday('FEB','2026-12-18')['days']==70
def test_25dec_exception_generalizes():
    # 25 Dec 2037 is also a Friday -> Thu 24 Dec 2037
    assert contract_last_friday('DEC37','2037-12-18')['rule_date']=='2037-12-24'
    # December where last Friday is not 25th: unchanged (31 Dec 2027 Fri)
    assert contract_last_friday('DEC27','2027-12-18')['rule_date']=='2027-12-31'
def test_no_days_filter_in_ui():
    app=Path('psx_app/static/app.js').read_text()
    assert 'daysCtrl' not in app and 'st.days' not in app
    assert 'Days auto to contract expiry' in app
    idx=Path('psx_app/static/index.html').read_text()
    assert '1.3.156' in idx and '/app.js?v=1.3.156' in idx
