// Broker statements — Sherman Securities (Pvt.) Ltd. Client Detail
// statements, 1–7 Dec 2026 (5 trading days: 1, 2, 3, 4, 7 Dec).
// Generated from broker_statements.json — do not hand-edit; regenerate
// from the verified JSON (see ~/workspace/psx-broker-statements/).
// Signed ledger balances use the broker's convention: positive = Dr,
// negative = Cr. ledger_close is the closing balance of the statement
// date: it EXCLUDES entries dated after the statement date (T+1
// settlement entries and the daily DFC demand reversal). ledger_total
// is the statement Total exactly as printed, which INCLUDES those
// next-day entries and is shown separately in the tab.
// Futures P/L prints as 0.00 on every statement (Avg Rate = Closing
// for every contract). Net worth / margin excess are shown exactly as
// printed (negative on these statements under the broker's convention:
// Net Worth = Ledger balance - CDC balance - Profit withheld).
const BROKER_STATEMENTS_1382={
 "91269": {
  "name": "ASMA",
  "cdc": "18038",
  "dates": [
   {
    "date": "2026-12-01",
    "ledger_close": 71707.93,
    "ledger_close_side": "Dr",
    "ledger_total": -1176012.57,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-02",
      "voucher": "GV120011",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1247720.5
     }
    ],
    "holdings": [
     {
      "s": "MARI",
      "c": "MARI ENERGIES LTD",
      "q": 500,
      "avg": 724.34,
      "cost": 362172.0,
      "close": 725.36,
      "mv": 362680.0,
      "m2m": 508.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 9500,
      "avg": 486.41,
      "cost": 4620926.0,
      "close": 459.83,
      "mv": 4368385.0,
      "m2m": -252541.0
     },
     {
      "s": "OGDC",
      "c": "OIL & GAS DEVELOPMENT CO",
      "q": 5000,
      "avg": 311.57,
      "cost": 1557832.0,
      "close": 308.78,
      "mv": 1543900.0,
      "m2m": -13932.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 11500,
      "avg": 222.19,
      "cost": 2555190.0,
      "close": 220.22,
      "mv": 2532530.0,
      "m2m": -22660.0
     },
     {
      "s": "PRL",
      "c": "PAKISTAN REFINERY LTD.",
      "q": 37000,
      "avg": 86.11,
      "cost": 3185933.0,
      "close": 79.04,
      "mv": 2924480.0,
      "m2m": -261453.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 13000,
      "avg": 359.41,
      "cost": 4672299.0,
      "close": 356.82,
      "mv": 4638660.0,
      "m2m": -33639.0
     },
     {
      "s": "SAZEW",
      "c": "SAZGAR ENGINEERING WORK",
      "q": 500,
      "avg": 1434.29,
      "cost": 717143.0,
      "close": 1434.38,
      "mv": 717190.0,
      "m2m": 47.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 13000,
      "avg": 77.89,
      "cost": 1012589.0,
      "close": 76.24,
      "mv": 991120.0,
      "m2m": -21469.0
     }
    ],
    "holdings_total": {
     "q": 90000,
     "cost": 18684084.0,
     "mv": 18078945.0,
     "m2m": -605139.0
    },
    "futures": [
     {
      "ct": "MARI-DEC",
      "s": "MARI",
      "q": -500,
      "out": -365755.0,
      "avg": 731.51,
      "close": 731.51,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -9500,
      "out": -4398785.0,
      "avg": 463.03,
      "close": 463.03,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "OGDC-DECB",
      "s": "OGDC",
      "q": -5000,
      "out": -1555850.0,
      "avg": 311.17,
      "close": 311.17,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -11500,
      "out": -2558405.0,
      "avg": 222.47,
      "close": 222.47,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PRL-DEC",
      "s": "PRL",
      "q": -37000,
      "out": -2945570.0,
      "avg": 79.61,
      "close": 79.61,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -13000,
      "out": -4676100.0,
      "avg": 359.7,
      "close": 359.7,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "SAZEW-DECB",
      "s": "SAZEW",
      "q": -500,
      "out": -722400.0,
      "avg": 1444.8,
      "close": 1444.8,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -13000,
      "out": -998400.0,
      "avg": 76.8,
      "close": 76.8,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 90000,
     "out": 18221265.0,
     "pl": 0.0
    },
    "withheld": 258056.51,
    "net_worth": -19513014.08,
    "margin_excess": -19254957.57,
    "cdc_balance": 18078945.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-02",
    "ledger_close": -91201.07,
    "ledger_close_side": "Cr",
    "ledger_total": -1338921.57,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-03",
      "voucher": "GV120018",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1247720.5
     }
    ],
    "holdings": [
     {
      "s": "MARI",
      "c": "MARI ENERGIES LTD",
      "q": 500,
      "avg": 724.34,
      "cost": 362172.0,
      "close": 719.88,
      "mv": 359940.0,
      "m2m": -2232.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 9500,
      "avg": 486.41,
      "cost": 4620926.0,
      "close": 448.68,
      "mv": 4262460.0,
      "m2m": -358466.0
     },
     {
      "s": "OGDC",
      "c": "OIL & GAS DEVELOPMENT CO",
      "q": 5000,
      "avg": 311.57,
      "cost": 1557832.0,
      "close": 308.48,
      "mv": 1542400.0,
      "m2m": -15432.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 11500,
      "avg": 222.19,
      "cost": 2555190.0,
      "close": 218.85,
      "mv": 2516775.0,
      "m2m": -38415.0
     },
     {
      "s": "PRL",
      "c": "PAKISTAN REFINERY LTD.",
      "q": 37000,
      "avg": 86.11,
      "cost": 3185933.0,
      "close": 78.57,
      "mv": 2907090.0,
      "m2m": -278843.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 13000,
      "avg": 359.41,
      "cost": 4672299.0,
      "close": 355.3,
      "mv": 4618900.0,
      "m2m": -53399.0
     },
     {
      "s": "SAZEW",
      "c": "SAZGAR ENGINEERING WORK",
      "q": 500,
      "avg": 1434.29,
      "cost": 717143.0,
      "close": 1426.43,
      "mv": 713215.0,
      "m2m": -3928.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 13000,
      "avg": 77.89,
      "cost": 1012589.0,
      "close": 75.12,
      "mv": 976560.0,
      "m2m": -36029.0
     }
    ],
    "holdings_total": {
     "q": 90000,
     "cost": 18684084.0,
     "mv": 17897340.0,
     "m2m": -786744.0
    },
    "futures": [
     {
      "ct": "MARI-DEC",
      "s": "MARI",
      "q": -500,
      "out": -362555.0,
      "avg": 725.11,
      "close": 725.11,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -9500,
      "out": -4299130.0,
      "avg": 452.54,
      "close": 452.54,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "OGDC-DECB",
      "s": "OGDC",
      "q": -5000,
      "out": -1553850.0,
      "avg": 310.77,
      "close": 310.77,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -11500,
      "out": -2538855.0,
      "avg": 220.77,
      "close": 220.77,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PRL-DEC",
      "s": "PRL",
      "q": -37000,
      "out": -2927810.0,
      "avg": 79.13,
      "close": 79.13,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -13000,
      "out": -4652440.0,
      "avg": 357.88,
      "close": 357.88,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "SAZEW-DECB",
      "s": "SAZEW",
      "q": -500,
      "out": -718700.0,
      "avg": 1437.4,
      "close": 1437.4,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -13000,
      "out": -986180.0,
      "avg": 75.86,
      "close": 75.86,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 90000,
     "out": 18039520.0,
     "pl": 0.0
    },
    "withheld": 276892.5,
    "net_worth": -19513154.07,
    "margin_excess": -19236261.57,
    "cdc_balance": 17897340.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-03",
    "ledger_close": -90629.9,
    "ledger_close_side": "Cr",
    "ledger_total": -1338350.4,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-04",
      "voucher": "GV120025",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1247720.5
     }
    ],
    "holdings": [
     {
      "s": "MARI",
      "c": "MARI ENERGIES LTD",
      "q": 500,
      "avg": 724.34,
      "cost": 362172.0,
      "close": 720.32,
      "mv": 360160.0,
      "m2m": -2012.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 9500,
      "avg": 486.41,
      "cost": 4620926.0,
      "close": 444.81,
      "mv": 4225695.0,
      "m2m": -395231.0
     },
     {
      "s": "OGDC",
      "c": "OIL & GAS DEVELOPMENT CO",
      "q": 5000,
      "avg": 311.57,
      "cost": 1557832.0,
      "close": 306.34,
      "mv": 1531700.0,
      "m2m": -26132.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 11500,
      "avg": 222.19,
      "cost": 2555190.0,
      "close": 216.2,
      "mv": 2486300.0,
      "m2m": -68890.0
     },
     {
      "s": "PRL",
      "c": "PAKISTAN REFINERY LTD.",
      "q": 37000,
      "avg": 86.11,
      "cost": 3185933.0,
      "close": 78.09,
      "mv": 2889330.0,
      "m2m": -296603.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 13000,
      "avg": 359.41,
      "cost": 4672299.0,
      "close": 353.06,
      "mv": 4589780.0,
      "m2m": -82519.0
     },
     {
      "s": "SAZEW",
      "c": "SAZGAR ENGINEERING WORK",
      "q": 500,
      "avg": 1434.29,
      "cost": 717143.0,
      "close": 1431.28,
      "mv": 715640.0,
      "m2m": -1503.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 13000,
      "avg": 77.89,
      "cost": 1012589.0,
      "close": 75.25,
      "mv": 978250.0,
      "m2m": -34339.0
     }
    ],
    "holdings_total": {
     "q": 90000,
     "cost": 18684084.0,
     "mv": 17776855.0,
     "m2m": -907229.0
    },
    "futures": [
     {
      "ct": "MARI-DEC",
      "s": "MARI",
      "q": -500,
      "out": -362450.0,
      "avg": 724.9,
      "close": 724.9,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -9500,
      "out": -4265405.0,
      "avg": 448.99,
      "close": 448.99,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "OGDC-DECB",
      "s": "OGDC",
      "q": -5000,
      "out": -1543750.0,
      "avg": 308.75,
      "close": 308.75,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -11500,
      "out": -2506310.0,
      "avg": 217.94,
      "close": 217.94,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PRL-DEC",
      "s": "PRL",
      "q": -37000,
      "out": -2911160.0,
      "avg": 78.68,
      "close": 78.68,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -13000,
      "out": -4627350.0,
      "avg": 355.95,
      "close": 355.95,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "SAZEW-DECB",
      "s": "SAZEW",
      "q": -500,
      "out": -721310.0,
      "avg": 1442.62,
      "close": 1442.62,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -13000,
      "out": -985660.0,
      "avg": 75.82,
      "close": 75.82,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 90000,
     "out": 17923395.0,
     "pl": 0.0
    },
    "withheld": 393588.67,
    "net_worth": -19508794.07,
    "margin_excess": -19115205.4,
    "cdc_balance": 17776855.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-04",
    "ledger_close": -87898.57,
    "ledger_close_side": "Cr",
    "ledger_total": -1334295.48,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 Difference # 7001 GRYL 2000 @ 0.64 COMM 40.51 SST",
      "debit": 1323.59,
      "credit": 0.0
     },
     {
      "date": "2026-12-07",
      "voucher": "GV120034",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1247720.5
     }
    ],
    "holdings": [
     {
      "s": "MARI",
      "c": "MARI ENERGIES LTD",
      "q": 500,
      "avg": 724.34,
      "cost": 362172.0,
      "close": 719.04,
      "mv": 359520.0,
      "m2m": -2652.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 9500,
      "avg": 486.41,
      "cost": 4620926.0,
      "close": 451.78,
      "mv": 4291910.0,
      "m2m": -329016.0
     },
     {
      "s": "OGDC",
      "c": "OIL & GAS DEVELOPMENT CO",
      "q": 5000,
      "avg": 311.57,
      "cost": 1557832.0,
      "close": 306.85,
      "mv": 1534250.0,
      "m2m": -23582.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 11500,
      "avg": 222.19,
      "cost": 2555190.0,
      "close": 218.59,
      "mv": 2513785.0,
      "m2m": -41405.0
     },
     {
      "s": "PRL",
      "c": "PAKISTAN REFINERY LTD.",
      "q": 37000,
      "avg": 86.11,
      "cost": 3185933.0,
      "close": 79.88,
      "mv": 2955560.0,
      "m2m": -230373.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 13000,
      "avg": 359.41,
      "cost": 4672299.0,
      "close": 353.46,
      "mv": 4594980.0,
      "m2m": -77319.0
     },
     {
      "s": "SAZEW",
      "c": "SAZGAR ENGINEERING WORK",
      "q": 500,
      "avg": 1434.29,
      "cost": 717143.0,
      "close": 1421.43,
      "mv": 710715.0,
      "m2m": -6428.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 13000,
      "avg": 77.89,
      "cost": 1012589.0,
      "close": 74.54,
      "mv": 969020.0,
      "m2m": -43569.0
     }
    ],
    "holdings_total": {
     "q": 90000,
     "cost": 18684084.0,
     "mv": 17929740.0,
     "m2m": -754344.0
    },
    "futures": [
     {
      "ct": "MARI-DEC",
      "s": "MARI",
      "q": -500,
      "out": -361825.0,
      "avg": 723.65,
      "close": 723.65,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -9500,
      "out": -4320980.0,
      "avg": 454.84,
      "close": 454.84,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "OGDC-DECB",
      "s": "OGDC",
      "q": -5000,
      "out": -1545000.0,
      "avg": 309.0,
      "close": 309.0,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -11500,
      "out": -2528850.0,
      "avg": 219.9,
      "close": 219.9,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PRL-DEC",
      "s": "PRL",
      "q": -37000,
      "out": -2971470.0,
      "avg": 80.31,
      "close": 80.31,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -13000,
      "out": -4625270.0,
      "avg": 355.79,
      "close": 355.79,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "SAZEW-DECB",
      "s": "SAZEW",
      "q": -500,
      "out": -717730.0,
      "avg": 1435.46,
      "close": 1435.46,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -13000,
      "out": -975000.0,
      "avg": 75.0,
      "close": 75.0,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 90000,
     "out": 18046125.0,
     "pl": 0.0
    },
    "withheld": 273590.0,
    "net_worth": -19537625.48,
    "margin_excess": -19264035.48,
    "cdc_balance": 17929740.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-07",
    "ledger_close": -157067.03,
    "ledger_close_side": "Cr",
    "ledger_total": -2063031.93,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 Difference # 7056 MLCF 10000 @ 0.32 COMM 329 SST 4",
      "debit": 3615.18,
      "credit": 0.0
     },
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 Difference # 7056 NBP 1000 @ 0.71 COMM 57.11 SST 8",
      "debit": 0.0,
      "credit": 640.42
     },
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 Difference # 7056 OGDC 1980 @ 0.97 COMM 192.85 SS",
      "debit": 0.0,
      "credit": 1690.7
     },
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 Difference # 7056 PSO 2 @ 1.01 COMM .23 SST .03",
      "debit": 2.28,
      "credit": 0.0
     },
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 Difference # 7056 SYS 2093 @ 1.34 COMM 78.49 SST 1",
      "debit": 0.0,
      "credit": 2711.63
     },
     {
      "date": "2026-12-08",
      "voucher": "CV120020",
      "narration": "T+1 SELL # 11658 PSO 2000 @ 350.49 COMM 227.8 SST 34",
      "debit": 0.0,
      "credit": 700721.61
     },
     {
      "date": "2026-12-08",
      "voucher": "GV120043",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1203818.0
     }
    ],
    "holdings": [
     {
      "s": "MARI",
      "c": "MARI ENERGIES LTD",
      "q": 500,
      "avg": 724.34,
      "cost": 362172.0,
      "close": 703.73,
      "mv": 351865.0,
      "m2m": -10307.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 9500,
      "avg": 486.41,
      "cost": 4620926.0,
      "close": 444.46,
      "mv": 4222370.0,
      "m2m": -398556.0
     },
     {
      "s": "OGDC",
      "c": "OIL & GAS DEVELOPMENT CO",
      "q": 5000,
      "avg": 311.57,
      "cost": 1557832.0,
      "close": 296.62,
      "mv": 1483100.0,
      "m2m": -74732.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 11500,
      "avg": 222.19,
      "cost": 2555190.0,
      "close": 210.23,
      "mv": 2417645.0,
      "m2m": -137545.0
     },
     {
      "s": "PRL",
      "c": "PAKISTAN REFINERY LTD.",
      "q": 37000,
      "avg": 86.11,
      "cost": 3185933.0,
      "close": 79.28,
      "mv": 2933360.0,
      "m2m": -252573.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 11000,
      "avg": 358.46,
      "cost": 3943077.0,
      "close": 352.03,
      "mv": 3872330.0,
      "m2m": -70747.0
     },
     {
      "s": "SAZEW",
      "c": "SAZGAR ENGINEERING WORK",
      "q": 500,
      "avg": 1434.29,
      "cost": 717143.0,
      "close": 1408.62,
      "mv": 704310.0,
      "m2m": -12833.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 13000,
      "avg": 77.89,
      "cost": 1012589.0,
      "close": 73.58,
      "mv": 956540.0,
      "m2m": -56049.0
     }
    ],
    "holdings_total": {
     "q": 88000,
     "cost": 17954862.0,
     "mv": 16941520.0,
     "m2m": -1013342.0
    },
    "futures": [
     {
      "ct": "MARI-DEC",
      "s": "MARI",
      "q": -500,
      "out": -353990.0,
      "avg": 707.98,
      "close": 707.98,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -9500,
      "out": -4250395.0,
      "avg": 447.41,
      "close": 447.41,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "OGDC-DECB",
      "s": "OGDC",
      "q": -5000,
      "out": -1491500.0,
      "avg": 298.3,
      "close": 298.3,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -11500,
      "out": -2429605.0,
      "avg": 211.27,
      "close": 211.27,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PRL-DEC",
      "s": "PRL",
      "q": -37000,
      "out": -2951860.0,
      "avg": 79.78,
      "close": 79.78,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -11000,
      "out": -3900930.0,
      "avg": 354.63,
      "close": 354.63,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "SAZEW-DECB",
      "s": "SAZEW",
      "q": -500,
      "out": -709955.0,
      "avg": 1419.91,
      "close": 1419.91,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -13000,
      "out": -965770.0,
      "avg": 74.29,
      "close": 74.29,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 88000,
     "out": 17054005.0,
     "pl": 0.0
    },
    "withheld": 467560.36,
    "net_worth": -19472112.29,
    "margin_excess": -19004551.93,
    "cdc_balance": 16941520.0,
    "withdrawals": [
     {
      "date": "2026-12-07",
      "amount": 75000.0,
      "cheque": "11175600",
      "narration": "PAID TO 91269"
     }
    ]
   }
  ]
 },
 "91404": {
  "name": "MR. MUHAMMAD ZAIN",
  "cdc": "24168",
  "dates": [
   {
    "date": "2026-12-01",
    "ledger_close": 83512.48,
    "ledger_close_side": "Dr",
    "ledger_total": -945085.99,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-02",
      "voucher": "CV120004",
      "narration": "T+1 Difference # 6818 NRL 10 @ 0.98 COMM 1.5 SST .22",
      "debit": 0.0,
      "credit": 8.08
     },
     {
      "date": "2026-12-02",
      "voucher": "CV120004",
      "narration": "T+1 Difference # 6818 ZALR 10000 @ 0.00 COMM 175 SST 2",
      "debit": 201.25,
      "credit": 0.0
     },
     {
      "date": "2026-12-02",
      "voucher": "CV120004",
      "narration": "T+1 Difference # 6818 OGDC 2500 @ 0.00 COMM 250.75 SS",
      "debit": 288.36,
      "credit": 0.0
     },
     {
      "date": "2026-12-02",
      "voucher": "GV120011",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 1029080.0
     }
    ],
    "holdings": [
     {
      "s": "DGKC",
      "c": "D. G. KHAN CEMENT CO. LIMIT",
      "q": 5000,
      "avg": 205.1,
      "cost": 1025483.0,
      "close": 202.53,
      "mv": 1012650.0,
      "m2m": -12833.0
     },
     {
      "s": "FCCL",
      "c": "FAUJI CEMENT COMPANY LTD",
      "q": 44000,
      "avg": 60.35,
      "cost": 2655456.0,
      "close": 60.24,
      "mv": 2650560.0,
      "m2m": -4896.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 5500,
      "avg": 467.84,
      "cost": 2573099.0,
      "close": 459.83,
      "mv": 2529065.0,
      "m2m": -44034.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 2500,
      "avg": 224.58,
      "cost": 561460.0,
      "close": 220.22,
      "mv": 550550.0,
      "m2m": -10910.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 20000,
      "avg": 359.09,
      "cost": 7181884.0,
      "close": 356.82,
      "mv": 7136400.0,
      "m2m": -45484.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 10000,
      "avg": 74.22,
      "cost": 742220.0,
      "close": 76.24,
      "mv": 762400.0,
      "m2m": 20180.0
     },
     {
      "s": "TRG",
      "c": "TRG PAKISTAN LTD CLASS \"A\"",
      "q": 19000,
      "avg": 54.09,
      "cost": 1027722.0,
      "close": 56.15,
      "mv": 1066850.0,
      "m2m": 39128.0
     }
    ],
    "holdings_total": {
     "q": 106000,
     "cost": 15767323.0,
     "mv": 15708475.0,
     "m2m": -58848.0
    },
    "futures": [
     {
      "ct": "DGKC-DECB",
      "s": "DGKC",
      "q": -5000,
      "out": -1019250.0,
      "avg": 203.85,
      "close": 203.85,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "FCCL-DEC",
      "s": "FCCL",
      "q": -44000,
      "out": -2669040.0,
      "avg": 60.66,
      "close": 60.66,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -5500,
      "out": -2546665.0,
      "avg": 463.03,
      "close": 463.03,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -2500,
      "out": -556175.0,
      "avg": 222.47,
      "close": 222.47,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -20000,
      "out": -7194000.0,
      "avg": 359.7,
      "close": 359.7,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -10000,
      "out": -768000.0,
      "avg": 76.8,
      "close": 76.8,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "TRG-DEC",
      "s": "TRG",
      "q": -19000,
      "out": -1074450.0,
      "avg": 56.55,
      "close": 56.55,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 106000,
     "out": 15827580.0,
     "pl": 0.0
    },
    "withheld": 198467.12,
    "net_worth": -16852028.11,
    "margin_excess": -16653560.99,
    "cdc_balance": 15708475.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-02",
    "ledger_close": -115719.15,
    "ledger_close_side": "Cr",
    "ledger_total": -1982850.9,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-03",
      "voucher": "CV120008",
      "narration": "T+1 Difference # 6882 SYS 3000 @ 0.16 COMM 114.67 SST",
      "debit": 0.0,
      "credit": 355.01
     },
     {
      "date": "2026-12-03",
      "voucher": "CV120008",
      "narration": "T+1 Difference # 6882 DGKC 1000 @ 0.43 COMM 65.29 SST",
      "debit": 0.0,
      "credit": 358.2
     },
     {
      "date": "2026-12-03",
      "voucher": "CV120008",
      "narration": "T+1 SELL # 11387 PSO 2500 @ 355.50 COMM 288.75 SST 4",
      "debit": 0.0,
      "credit": 888418.04
     },
     {
      "date": "2026-12-03",
      "voucher": "GV120018",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 978000.5
     }
    ],
    "holdings": [
     {
      "s": "DGKC",
      "c": "D. G. KHAN CEMENT CO. LIMIT",
      "q": 5000,
      "avg": 205.1,
      "cost": 1025483.0,
      "close": 200.2,
      "mv": 1001000.0,
      "m2m": -24483.0
     },
     {
      "s": "FCCL",
      "c": "FAUJI CEMENT COMPANY LTD",
      "q": 44000,
      "avg": 60.35,
      "cost": 2655456.0,
      "close": 59.74,
      "mv": 2628560.0,
      "m2m": -26896.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 5500,
      "avg": 467.84,
      "cost": 2573099.0,
      "close": 448.68,
      "mv": 2467740.0,
      "m2m": -105359.0
     },
     {
      "s": "PPL",
      "c": "PAKISTAN PETROLEUM LTD.",
      "q": 2500,
      "avg": 224.58,
      "cost": 561460.0,
      "close": 218.85,
      "mv": 547125.0,
      "m2m": -14335.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 17500,
      "avg": 359.09,
      "cost": 6284149.0,
      "close": 355.3,
      "mv": 6217750.0,
      "m2m": -66399.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 10000,
      "avg": 74.22,
      "cost": 742220.0,
      "close": 75.12,
      "mv": 751200.0,
      "m2m": 8980.0
     },
     {
      "s": "TRG",
      "c": "TRG PAKISTAN LTD CLASS \"A\"",
      "q": 19000,
      "avg": 54.09,
      "cost": 1027722.0,
      "close": 55.0,
      "mv": 1045000.0,
      "m2m": 17278.0
     }
    ],
    "holdings_total": {
     "q": 103500,
     "cost": 14869588.0,
     "mv": 14658375.0,
     "m2m": -211213.0
    },
    "futures": [
     {
      "ct": "DGKC-DECB",
      "s": "DGKC",
      "q": -5000,
      "out": -1010000.0,
      "avg": 202.0,
      "close": 202.0,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "FCCL-DEC",
      "s": "FCCL",
      "q": -44000,
      "out": -2651000.0,
      "avg": 60.25,
      "close": 60.25,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -5500,
      "out": -2488970.0,
      "avg": 452.54,
      "close": 452.54,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PPL-DECC",
      "s": "PPL",
      "q": -2500,
      "out": -551925.0,
      "avg": 220.77,
      "close": 220.77,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -17500,
      "out": -6262900.0,
      "avg": 357.88,
      "close": 357.88,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -10000,
      "out": -758600.0,
      "avg": 75.86,
      "close": 75.86,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "TRG-DEC",
      "s": "TRG",
      "q": -19000,
      "out": -1053170.0,
      "avg": 55.43,
      "close": 55.43,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 103500,
     "out": 14776565.0,
     "pl": 0.0
    },
    "withheld": 207662.5,
    "net_worth": -16848888.4,
    "margin_excess": -16641225.9,
    "cdc_balance": 14658375.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-03",
    "ledger_close": -1060077.12,
    "ledger_close_side": "Cr",
    "ledger_total": -3783406.0,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-04",
      "voucher": "CV120012",
      "narration": "T+1 Difference # 6940 NRL 47 @ 0.74 COMM 6.83 SST 1.02",
      "debit": 0.0,
      "credit": 26.93
     },
     {
      "date": "2026-12-04",
      "voucher": "CV120012",
      "narration": "T+1 Difference # 6940 SYS 1000 @ 0.05 COMM 38.7 SST 5.8",
      "debit": 94.51,
      "credit": 0.0
     },
     {
      "date": "2026-12-04",
      "voucher": "CV120012",
      "narration": "T+1 SELL # 11479 FCCL 10000 @ 61.19 COMM 199 SST 29.",
      "debit": 0.0,
      "credit": 611671.15
     },
     {
      "date": "2026-12-04",
      "voucher": "CV120012",
      "narration": "T+1 SELL # 11479 PPL 2500 @ 215.80 COMM 175.25 SST 2",
      "debit": 0.0,
      "credit": 539298.46
     },
     {
      "date": "2026-12-04",
      "voucher": "CV120012",
      "narration": "T+1 SELL # 11479 PSO 2000 @ 351.58 COMM 228.48 SST 3",
      "debit": 0.0,
      "credit": 702894.85
     },
     {
      "date": "2026-12-04",
      "voucher": "GV120025",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 869532.0
     }
    ],
    "holdings": [
     {
      "s": "DGKC",
      "c": "D. G. KHAN CEMENT CO. LIMIT",
      "q": 5000,
      "avg": 205.1,
      "cost": 1025483.0,
      "close": 202.47,
      "mv": 1012350.0,
      "m2m": -13133.0
     },
     {
      "s": "FCCL",
      "c": "FAUJI CEMENT COMPANY LTD",
      "q": 34000,
      "avg": 60.33,
      "cost": 2051231.0,
      "close": 61.65,
      "mv": 2096100.0,
      "m2m": 44869.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 5500,
      "avg": 467.84,
      "cost": 2573099.0,
      "close": 444.81,
      "mv": 2446455.0,
      "m2m": -126644.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 15500,
      "avg": 359.09,
      "cost": 5565960.0,
      "close": 353.06,
      "mv": 5472430.0,
      "m2m": -93530.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 10000,
      "avg": 74.22,
      "cost": 742220.0,
      "close": 75.25,
      "mv": 752500.0,
      "m2m": 10280.0
     },
     {
      "s": "TRG",
      "c": "TRG PAKISTAN LTD CLASS \"A\"",
      "q": 19000,
      "avg": 54.09,
      "cost": 1027722.0,
      "close": 54.55,
      "mv": 1036450.0,
      "m2m": 8728.0
     }
    ],
    "holdings_total": {
     "q": 89000,
     "cost": 12985715.0,
     "mv": 12816285.0,
     "m2m": -169430.0
    },
    "futures": [
     {
      "ct": "DGKC-DECB",
      "s": "DGKC",
      "q": -5000,
      "out": -1020950.0,
      "avg": 204.19,
      "close": 204.19,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "FCCL-DEC",
      "s": "FCCL",
      "q": -34000,
      "out": -2110720.0,
      "avg": 62.08,
      "close": 62.08,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -5500,
      "out": -2469445.0,
      "avg": 448.99,
      "close": 448.99,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -15500,
      "out": -5517225.0,
      "avg": 355.95,
      "close": 355.95,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -10000,
      "out": -758200.0,
      "avg": 75.82,
      "close": 75.82,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "TRG-DEC",
      "s": "TRG",
      "q": -19000,
      "out": -1044620.0,
      "avg": 54.98,
      "close": 54.98,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 89000,
     "out": 12921160.0,
     "pl": 0.0
    },
    "withheld": 252359.48,
    "net_worth": -16852050.48,
    "margin_excess": -16599691.0,
    "cdc_balance": 12816285.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-04",
    "ledger_close": -3181539.33,
    "ledger_close_side": "Cr",
    "ledger_total": -6648235.38,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 Difference # 7004 DGKC 2500 @ 0.50 COMM 165.25 SS",
      "debit": 1428.99,
      "credit": 0.0
     },
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 Difference # 7004 CHCC 1000 @ 2.21 COMM 93.68 SST",
      "debit": 0.0,
      "credit": 2102.17
     },
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 SELL # 11572 THCCL 5000 @ 74.45 COMM 120.9 SST 1",
      "debit": 0.0,
      "credit": 372133.32
     },
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 SELL # 11572 FCCL 10000 @ 62.47 COMM 203 SST 30.",
      "debit": 0.0,
      "credit": 624442.53
     },
     {
      "date": "2026-12-07",
      "voucher": "CV120016",
      "narration": "T+1 SELL # 11572 PSO 5000 @ 353.50 COMM 574.5 SST 86",
      "debit": 0.0,
      "credit": 1766835.02
     },
     {
      "date": "2026-12-07",
      "voucher": "GV120034",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 702612.0
     }
    ],
    "holdings": [
     {
      "s": "DGKC",
      "c": "D. G. KHAN CEMENT CO. LIMIT",
      "q": 5000,
      "avg": 205.1,
      "cost": 1025483.0,
      "close": 196.98,
      "mv": 984900.0,
      "m2m": -40583.0
     },
     {
      "s": "FCCL",
      "c": "FAUJI CEMENT COMPANY LTD",
      "q": 24000,
      "avg": 59.97,
      "cost": 1439323.0,
      "close": 58.32,
      "mv": 1399680.0,
      "m2m": -39643.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 5500,
      "avg": 467.84,
      "cost": 2573099.0,
      "close": 451.78,
      "mv": 2484790.0,
      "m2m": -88309.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 10500,
      "avg": 359.09,
      "cost": 3770489.0,
      "close": 353.46,
      "mv": 3711330.0,
      "m2m": -59159.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 5000,
      "avg": 74.22,
      "cost": 371110.0,
      "close": 74.54,
      "mv": 372700.0,
      "m2m": 1590.0
     },
     {
      "s": "TRG",
      "c": "TRG PAKISTAN LTD CLASS \"A\"",
      "q": 19000,
      "avg": 54.09,
      "cost": 1027722.0,
      "close": 54.74,
      "mv": 1040060.0,
      "m2m": 12338.0
     }
    ],
    "holdings_total": {
     "q": 69000,
     "cost": 10207226.0,
     "mv": 9993460.0,
     "m2m": -213766.0
    },
    "futures": [
     {
      "ct": "DGKC-DECB",
      "s": "DGKC",
      "q": -5000,
      "out": -992300.0,
      "avg": 198.46,
      "close": 198.46,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "FCCL-DEC",
      "s": "FCCL",
      "q": -24000,
      "out": -1407120.0,
      "avg": 58.63,
      "close": 58.63,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -5500,
      "out": -2501620.0,
      "avg": 454.84,
      "close": 454.84,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -10500,
      "out": -3735795.0,
      "avg": 355.79,
      "close": 355.79,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -5000,
      "out": -375000.0,
      "avg": 75.0,
      "close": 75.0,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "TRG-DEC",
      "s": "TRG",
      "q": -19000,
      "out": -1046710.0,
      "avg": 55.09,
      "close": 55.09,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 69000,
     "out": 10058545.0,
     "pl": 0.0
    },
    "withheld": 246310.0,
    "net_worth": -16888005.38,
    "margin_excess": -16641695.38,
    "cdc_balance": 9993460.0,
    "withdrawals": []
   },
   {
    "date": "2026-12-07",
    "ledger_close": -3454563.77,
    "ledger_close_side": "Cr",
    "ledger_total": -4157175.77,
    "ledger_total_side": "Cr",
    "next_day": [
     {
      "date": "2026-12-08",
      "voucher": "GV120043",
      "narration": "DFC DEMAND",
      "debit": 0.0,
      "credit": 702612.0
     }
    ],
    "holdings": [
     {
      "s": "DGKC",
      "c": "D. G. KHAN CEMENT CO. LIMIT",
      "q": 5000,
      "avg": 205.1,
      "cost": 1025483.0,
      "close": 197.95,
      "mv": 989750.0,
      "m2m": -35733.0
     },
     {
      "s": "FCCL",
      "c": "FAUJI CEMENT COMPANY LTD",
      "q": 24000,
      "avg": 59.97,
      "cost": 1439323.0,
      "close": 58.35,
      "mv": 1400400.0,
      "m2m": -38923.0
     },
     {
      "s": "NRL",
      "c": "NATIONAL REFINERY LTD.",
      "q": 5500,
      "avg": 467.84,
      "cost": 2573099.0,
      "close": 444.46,
      "mv": 2444530.0,
      "m2m": -128569.0
     },
     {
      "s": "PSO",
      "c": "PAKISTAN STATE OIL CO. LTD",
      "q": 10500,
      "avg": 359.09,
      "cost": 3770489.0,
      "close": 352.03,
      "mv": 3696315.0,
      "m2m": -74174.0
     },
     {
      "s": "THCCL",
      "c": "THATTA CEMENT CO LIMITED",
      "q": 5000,
      "avg": 74.22,
      "cost": 371110.0,
      "close": 73.58,
      "mv": 367900.0,
      "m2m": -3210.0
     },
     {
      "s": "TRG",
      "c": "TRG PAKISTAN LTD CLASS \"A\"",
      "q": 19000,
      "avg": 54.09,
      "cost": 1027722.0,
      "close": 53.76,
      "mv": 1021440.0,
      "m2m": -6282.0
     }
    ],
    "holdings_total": {
     "q": 69000,
     "cost": 10207226.0,
     "mv": 9920335.0,
     "m2m": -286891.0
    },
    "futures": [
     {
      "ct": "DGKC-DECB",
      "s": "DGKC",
      "q": -5000,
      "out": -996700.0,
      "avg": 199.34,
      "close": 199.34,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "FCCL-DEC",
      "s": "FCCL",
      "q": -24000,
      "out": -1409520.0,
      "avg": 58.73,
      "close": 58.73,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "NRL-DEC",
      "s": "NRL",
      "q": -5500,
      "out": -2460755.0,
      "avg": 447.41,
      "close": 447.41,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "PSO-DECB",
      "s": "PSO",
      "q": -10500,
      "out": -3723615.0,
      "avg": 354.63,
      "close": 354.63,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "THCCL-DECB",
      "s": "THCCL",
      "q": -5000,
      "out": -371450.0,
      "avg": 74.29,
      "close": 74.29,
      "pl": 0.0,
      "diff": 0
     },
     {
      "ct": "TRG-DEC",
      "s": "TRG",
      "q": -19000,
      "out": -1028280.0,
      "avg": 54.12,
      "close": 54.12,
      "pl": 0.0,
      "diff": 0
     }
    ],
    "futures_total": {
     "q": 69000,
     "out": 9990320.0,
     "pl": 0.0
    },
    "withheld": 305594.61,
    "net_worth": -14383105.38,
    "margin_excess": -14077510.77,
    "cdc_balance": 9920335.0,
    "withdrawals": [
     {
      "date": "2026-12-07",
      "amount": 2500000.0,
      "cheque": "193868181",
      "narration": "PAID TO 91404"
     }
    ]
   }
  ]
 }
};
