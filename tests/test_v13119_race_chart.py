"""v1.3.119 Race Chart tab."""


def test_race_chart_wiring():
    tabs = open("psx_app/static/market1321.js").read()
    assert "['raceChart','Race Chart']" in tabs
    upgrade = open("psx_app/static/upgrade139.js").read()
    assert "renderRaceChart13119" in upgrade
    routes = open("psx_app/upgrade_routes.py").read()
    assert "/market/race-chart" in routes
    html = open("psx_app/static/index.html").read()
    assert '/raceChart13119.js?v=1.3.122' in html
    cache = open("psx_app/services/result_cache.py").read()
    assert "'psx_app.services.racechart13119.RaceChart13119.report': '1.3.121'" in cache


def test_race_chart_universes_and_split_adjust():
    svc = open("psx_app/services/racechart13119.py").read()
    for u in ("kse100", "all", "kse30", "sector"):
        assert u in svc
    assert "adjust_price" in svc
    js = open("psx_app/static/raceChart13119.js").read()
    for label in ("KSE-100 Index", "KSE All Share", "KSE-30 Index", "Sector-wise"):
        assert label in js
