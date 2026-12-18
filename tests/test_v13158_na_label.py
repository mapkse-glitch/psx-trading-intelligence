from pathlib import Path


def test_no_not_available_display_string():
    # Muhammad (18 Dec 2026): wherever data is missing show "N/A"
    # (capital), never the full "Not available".
    offenders = []
    for root in (Path('psx_app/static'), Path('psx_app/services'),
                 Path('psx_app/parsers')):
        for p in sorted(root.rglob('*')):
            if p.suffix in ('.js', '.html', '.py') and p.is_file():
                if 'not available' in p.read_text(errors='ignore').lower():
                    offenders.append(str(p))
    assert offenders == []
    # Spot-check the label is present where missing values render.
    assert "'N/A'" in Path('psx_app/static/market1321.js').read_text()
    assert "': N/A'" in Path('psx_app/static/oilTicker13146.js').read_text()


def test_v13158_cache_namespaces_bumped():
    # Payloads whose wording changed must not serve same-day cached
    # copies with the old "Not available" text.
    from psx_app.services.result_cache import CACHE_VERSION_OVERRIDES as C
    assert C['psx_app.services.kse100_contribution1380.Kse100Contribution.report'] == '1.3.158'
    assert C['psx_app.services.intelligence_service.IntelligenceService.run_automated_technical_analyst'] == '1.3.158'


def test_futures_tables_fit_page_width():
    # Muhammad (18 Dec 2026): all Futures Comparison subtabs fit one
    # page width, no horizontal scrollbar, concise headings.
    app = Path('psx_app/static/app.js').read_text()
    css = Path('psx_app/static/styles.css').read_text()
    # All four table shapes (8 subtabs) use the fit wrapper + fixed layout.
    assert app.count('futures-fit13158') == 4
    for cls in ('futures-comp13158', 'futures-summary13158',
                'futures-date13158', 'futures-last13158'):
        assert cls in app
    assert '.futures-fit13158{overflow-x:hidden' in css
    assert 'table-layout:fixed' in css
    # Shortened headings, full names kept as tooltips.
    for short, full in [('Ready Vol', 'Ready Volume'),
                        ('F/R Vol %', 'Future vs Ready Volume (%)'),
                        ('Annual. %', 'Annualized %')]:
        assert short in app and f'title="{full}"' in app or f"'{full}'" in app
    # Old 1260px min-width Last Data table no longer referenced.
    assert 'last-data-table1324' not in app
