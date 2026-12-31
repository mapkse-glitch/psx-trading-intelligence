import sqlite3, tempfile, os, sys
sys.path.insert(0,'.')
# stub get_connection target: service uses psx_app.database.schema.get_connection(db_path)
from psx_app.services.share_splits_live import split_price_points
fd,path=tempfile.mkstemp(suffix='.db');os.close(fd)
c=sqlite3.connect(path);c.execute('CREATE TABLE equity_ohlcv(symbol TEXT,trade_date TEXT,open REAL,high REAL,low REAL,close REAL,volume REAL)')
c.executemany('INSERT INTO equity_ohlcv VALUES(?,?,?,?,?,?,?)',[
 ('NATF','2026-12-11',330,340,325,335,100),('NATF','2026-12-14',68,72,66,70,100),
 ('LSECL','2026-12-04',6,6.5,5.9,6.2,100),('LSECL','2026-12-07',1.3,1.4,1.2,1.35,100)])
c.commit();c.close()
r=split_price_points(path,[{'symbol':'NATF','old_symbol':'NATF','effective_date':'2026-12-14'},
 {'symbol':'LSECL','old_symbol':'LSECL','effective_date':'2026-12-07'},
 {'symbol':'NATF','old_symbol':'NATF','effective_date':'2014-11-28'}])['rows']
assert r[0]['close_before']==335 and r[0]['pre_split_high']==340 and r[0]['post_split_high']==72, r
assert r[1]['close_before']==6.2 and r[1]['post_split_high']==1.4
assert r[2]['close_before'] is None and r[2]['post_split_high'] is None
print('PASS')
