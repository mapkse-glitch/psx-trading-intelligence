import json,hashlib
from fastapi import APIRouter,File,UploadFile,HTTPException,Query
from pydantic import BaseModel,Field
from psx_app.config import DB_PATH
from psx_app.database.schema import get_connection
from psx_app.services.market_explorer import MarketExplorer
from psx_app.services.sector_reference import SectorReference
from psx_app.services.forecast_ledger import ForecastLedger,execution_contract
from psx_app.services.technical_service import TechnicalService

router=APIRouter(prefix='/api/v139')
class ReferenceCommit(BaseModel): token:str=Field(min_length=64,max_length=64)
class ForecastRequest(BaseModel): symbol:str=Field(min_length=1,max_length=24)

@router.get('/market/meta')
def metadata():return MarketExplorer(DB_PATH).metadata()
@router.get('/market/volume')
def volume(date:str|None=None,n:int=Query(10,ge=1,le=10)):return MarketExplorer(DB_PATH).volume(date,n)
from psx_app.services.daily_summary import DailySummary

@router.get('/market/daily-summary')
def daily_summary(date:str|None=Query(None,max_length=10)):
    try:return DailySummary(DB_PATH).report(date)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/daily-volume-index')
def daily_volume_index_route(start:str=Query(...,max_length=10),end:str=Query(...,max_length=10)):
    from psx_app.services.volume_index1339 import daily_volume_index
    try:return daily_volume_index(DB_PATH,start,end)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/records/new-highs')
def new_highs_route(date:str=Query(...,max_length=10)):
    from psx_app.services.records1339 import new_highs
    try:return new_highs(DB_PATH,date)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/records/estimated-caps')
def estimated_caps_route(date:str=Query(...,max_length=10)):
    from psx_app.services.records1339 import estimated_caps
    try:return estimated_caps(DB_PATH,date)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/records/announcements-bundle')
def announcements_bundle_route():
    from psx_app.services.announcements_db import bundle
    try:
        return bundle()
    except Exception:
        return {'source':'fallback','counts':{}}
@router.get('/records/announcement-check-status')
def announcement_check_status_route():
    from psx_app.services.announcements_db import check_status
    try:
        return check_status()
    except Exception:
        return {'state':'unknown','last_success_pkt':None,'added_total':None,
                'workflow_url':'https://github.com/mapkse-glitch/psx-trading-intelligence/actions/workflows/daily-announcement-check.yml'}
@router.get('/records/share-splits-live')
def share_splits_live_route(items:str=Query(...,max_length=6000)):
    import json as _json
    from psx_app.services.share_splits_live import split_price_points
    try:
        return split_price_points(DB_PATH,_json.loads(items))
    except Exception:
        return {'rows':[]}
@router.get('/records/ipos')
def ipos_route():
    from psx_app.services.ipos13180 import ipos_report
    return ipos_report(DB_PATH)

@router.get('/top-symbol-volumes')
def top_symbol_volumes_route(date:str=Query(...,max_length=10),symbol:str=Query('',max_length=24)):
    from psx_app.services.top_volume1339 import top_volumes
    try:return top_volumes(DB_PATH,date,symbol)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/company-records')
def company_records_route(letter:str='A',sort:str='company',direction:str='asc',page:int=Query(1,ge=1)):
    from psx_app.services.company_records1339 import company_records
    try:return company_records(DB_PATH,letter,sort,direction,page)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/quick-view/meta')
def quick_view_metadata():
    from psx_app.services.quick_view1343 import QuickView
    return QuickView(DB_PATH).metadata()

@router.get('/market/quick-view/{symbol}')
def quick_view_report(symbol:str):
    from psx_app.services.quick_view1343 import QuickView
    try:return QuickView(DB_PATH).report(symbol)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/heat-map')
def heat_map_route(date:str|None=Query(None,max_length=10),period:str=Query('day',max_length=10),scope:str=Query('all',max_length=10),sector:str|None=Query(None,max_length=150)):
    from psx_app.services.heat_map1350 import HeatMap
    try:return HeatMap(DB_PATH).report(date,period,scope,sector)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/abnormal-behaviour')
def abnormal_behaviour_route():
    from psx_app.services.abnormal1377 import Abnormal1377
    try:return Abnormal1377(DB_PATH).report()
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/kse100-contribution')
def kse100_contribution_route(date:str|None=Query(None,max_length=10)):
    from psx_app.services.kse100_contribution1380 import Kse100Contribution
    try:return Kse100Contribution(DB_PATH).report(date)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/market-wrap')
def market_wrap_route(date:str|None=Query(None,max_length=10)):
    from psx_app.services.market_wrap1399 import MarketWrap1399
    try:return MarketWrap1399(DB_PATH).report(date)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/positioning')
def positioning_route():
    from psx_app.services.positioning13106 import Positioning13106
    return Positioning13106(DB_PATH).report()

@router.get('/market/signals')
def signals_route():
    from psx_app.services.signals13107 import Signals13107
    return Signals13107(DB_PATH).report()

@router.get('/market/trade-plan')
def trade_plan_route(sector:str|None=Query(None,max_length=120)):
    from psx_app.services.tradeplan13108 import TradePlan13108
    return TradePlan13108(DB_PATH).report(sector)

@router.get('/market/sector-cards')
def sector_cards_route(sector:str|None=Query(None,max_length=120)):
    from psx_app.services.sectorcards13109 import SectorCards13109
    return SectorCards13109(DB_PATH).report(sector)

@router.get('/market/top30-bars')
def top30_bars_route(period:str=Query('dod',max_length=10),sector:str=Query('ALL',max_length=80),start:str|None=Query(None,max_length=10),end:str|None=Query(None,max_length=10)):
    from psx_app.services.top30bars13186 import top30_bars_report
    try:return top30_bars_report(DB_PATH,period,sector,start,end)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/race-chart')
def race_chart_route(universe:str=Query('kse100',max_length=20),sector:str|None=Query(None,max_length=120),years:int=Query(5,ge=0,le=10)):
    from psx_app.services.racechart13119 import RaceChart13119
    return RaceChart13119(DB_PATH).report(universe,sector,years)

@router.get('/market/race-chart-by-years')
def race_chart_by_years_route(universe:str=Query('kse100',max_length=20),sector:str|None=Query(None,max_length=120),years:str=Query('2023,2024,2025,2026',max_length=60)):
    from psx_app.services.racechart13119 import RaceChart13119
    return RaceChart13119(DB_PATH).report_years(universe,sector,years)

@router.get('/market/from-52-week-high')
def from_52_week_high_route():
    from psx_app.services.from52weekhigh13132 import From52WeekHigh13132
    return From52WeekHigh13132(DB_PATH).report()

@router.get('/market/symbol/{symbol}')
def symbol(symbol:str,n:int=Query(50,ge=1,le=6000),end:str|None=None):return MarketExplorer(DB_PATH).symbol(symbol,n,end)
from psx_app.services.market_panels import MarketPanels

@router.get('/market/matching/{symbol}')
def matching_rates(symbol:str):return MarketPanels(DB_PATH).matching(symbol)
@router.get('/market/matching-range/{symbol}')
def matching_range(symbol:str, low:float=Query(...,ge=0,allow_inf_nan=False), high:float=Query(...,ge=0,allow_inf_nan=False), page:int=Query(1,ge=1,le=1000000), include_recent:bool=False):
    try:return MarketPanels(DB_PATH).matching_range(symbol,low,high,page,include_recent)
    except ValueError as error:raise HTTPException(422,str(error))
from psx_app.services.symbol_insights import SymbolInsights

@router.get('/market/symbol-insights/{symbol}')
def symbol_insights(symbol:str, sessions:int=Query(14,ge=1,le=6000)):
    return SymbolInsights(DB_PATH).report(symbol,sessions)

from psx_app.services.performance_comparison import PerformanceComparison

@router.get('/market/performance-comparison')
def market_performance_comparison(start:str=Query(...,max_length=10), end:str=Query(...,max_length=10), first:str=Query(...,min_length=1,max_length=24), second:str=Query(...,min_length=1,max_length=24), stock:str=Query(...,min_length=1,max_length=24)):
    try:return PerformanceComparison(DB_PATH).report(start,end,first,second,stock)
    except ValueError as error:raise HTTPException(422,str(error))

@router.get('/market/selected-sectors')
def selected_sectors():return MarketPanels(DB_PATH).sectors()
@router.get('/market/small-cards')
def sector_cards(sector:str|None=Query(None,min_length=1,max_length=150),sessions:int=Query(14,ge=1,le=6000)):
    return MarketPanels(DB_PATH).small_cards(sector,sessions)

@router.get('/contract/{symbol}')
def contract(symbol:str):
    r=TechnicalService(DB_PATH).get_ticker_analysis(symbol,tail_bars=120)
    if not r.get('latest'):raise HTTPException(404,'No price data for selected symbol.')
    return {'contract':execution_contract(r['latest']),'latest':r['latest'],'series':r['series']}
@router.post('/reference/preview')
async def preview(file:UploadFile=File(...)):
    try:return SectorReference(DB_PATH).preview(await file.read(2_000_001))
    except Exception as e:raise HTTPException(400,str(e) if isinstance(e,ValueError) else 'Workbook could not be read; use a valid XLSX reference workbook.')
@router.post('/reference/commit')
def commit(req:ReferenceCommit):
    try:
        res=SectorReference(DB_PATH).commit(req.token)
        from psx_app.main import invalidate_api_cache
        invalidate_api_cache();return res
    except ValueError as e:raise HTTPException(400,str(e))
@router.post('/forecasts/record')
def record(req:ForecastRequest):
    try:return ForecastLedger(DB_PATH).record(req.symbol)
    except ValueError as e:raise HTTPException(400,str(e))
@router.post('/forecasts/evaluate')
def evaluate():return ForecastLedger(DB_PATH).reconcile()
@router.get('/forecasts')
def forecasts():return ForecastLedger(DB_PATH).list()
@router.get('/learning/{symbol}')
def learning(symbol:str):
    with get_connection(DB_PATH) as c:
        row=c.execute('SELECT result_json FROM learning_runs WHERE symbol=? ORDER BY created_at DESC LIMIT 1',(symbol.upper(),)).fetchone()
        current=[dict(r) for r in c.execute('SELECT trade_date,close,volume FROM equity_ohlcv WHERE symbol=? ORDER BY trade_date',(symbol.upper(),))] if row else []
    result=json.loads(row[0]) if row else {'status':'NOT_TRAINED','note':'Run python -m tools.refresh_learning outside the web request, or the optional GitHub Actions research workflow.'}
    from psx_app.services.learning_research import VERSION
    result['stale']=bool(row and result.get('run_id')!=hashlib.sha256((VERSION+json.dumps(current,sort_keys=True)).encode()).hexdigest())
    return result

@router.get('/coverage')
def coverage(search: str = Query('', max_length=150)):
    from psx_app.services.data_coverage import DataCoverage
    return DataCoverage(DB_PATH).report(search)

from typing import Literal
from psx_app.services.market_performance import MarketPerformance

@router.get('/market-performance')
def market_performance(period:Literal['daily','weekly','monthly','quarterly','halfyear','ninemonth','yearly']='daily',key:str|None=Query(None,max_length=32),basis:Literal['fiscal','calendar']='fiscal',index:Literal['kse100','allshare']='kse100'):
    try: return MarketPerformance(DB_PATH).report(period,key,basis,index)
    except ValueError as error: raise HTTPException(422,str(error))

from psx_app.services.market_analytics1335 import MarketAnalytics1335
@router.get('/analytics/metadata')
def analytics_metadata():return MarketAnalytics1335(DB_PATH).metadata()
@router.get('/analytics/symbol-chart')
def analytics_symbol_chart(symbol:str=Query(...,min_length=1,max_length=24),sessions:int=Query(14,ge=1,le=6000)):
    return MarketAnalytics1335(DB_PATH).symbol_chart(symbol,sessions)
@router.get('/analytics/high-low')
def analytics_high_low(symbol:str=Query(...,min_length=1,max_length=24)):
    return MarketAnalytics1335(DB_PATH).high_low(symbol)
@router.get('/analytics/sector-monthly')
def analytics_sector_monthly(sector:str=Query(...,min_length=1,max_length=150),year:int=Query(...,ge=1901,le=9998)):
    return MarketAnalytics1335(DB_PATH).sector_monthly(sector,year)
@router.get('/analytics/index-monthly')
def analytics_index_monthly(year:int=Query(...,ge=1901,le=9998)):
    return MarketAnalytics1335(DB_PATH).index_monthly(year)

from psx_app.services.sector_intelligence1336 import SectorIntelligence1336
@router.get('/sector-intelligence')
def sector_intelligence(sector:str=Query(...,min_length=1,max_length=150),period:Literal['daily','weekly','monthly','quarterly','yearly']='daily',year:int|None=Query(None,ge=1904,le=9996)):
    try:return SectorIntelligence1336(DB_PATH).report(sector,period,year)
    except ValueError as e:raise HTTPException(422,str(e))

@router.get('/records/broker-strategies-2027')
def broker_strategies_route():
    from psx_app.services.broker_strategies13185 import broker_strategies_report
    return broker_strategies_report(DB_PATH)
