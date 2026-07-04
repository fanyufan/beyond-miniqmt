#coding:gbk
import pandas as pd

# ==================== 公共配置区 ====================
STOCK_LIST = ["600519.SH"]
START_TIME = "20260701"
END_TIME   = "20260703"
FIELDS     = ['open', 'high', 'low', 'close', 'volume', 'amount']
PERIOD     = "1d"

# ==================== 数据库配置区 ====================
DB_HOST = '127.0.0.1'
DB_PORT = 3306
DB_USER = 'root'
DB_PASS = 'your_password'
DB_NAME = 'wucai_trade'
TABLE_NAME = 'trade_stock_daily'
# ===================================================

# ==================== 全局状态区 ====================
G = {}
# ===================================================

def _get_float_shares(C, stock_code):
    """
    获取流通股本（股），用于计算换手率
    使用 QMT 的 C.get_instrument_detail
    """
    try:
        detail = C.get_instrument_detail(stock_code)
        if detail:
            # 依次尝试可能的字段名（不同券商QMT版本返回字段名可能不同）
            float_shares = (
                detail.get('NegotiableVolume') or      # 流通股数（最常见）
                detail.get('流通股本') or
                detail.get('circulatingCapital') or
                detail.get('CirculatingCapital') or
                detail.get('negotiableShares') or
                detail.get('TotalVolume') or          # 总股本（兜底）
                detail.get('totalCapital') or
                detail.get('totalShares') or
                0
            )
            if float_shares > 0:
                return float(float_shares)
    except Exception as e:
        print(f"[{stock_code}] 获取合约详情失败: {e}")
    return 0


def _write_df_to_mysql(C, df, stock_code):
    """
    将 QMT 日线 DataFrame 写入 trade_stock_daily（含换手率）
    """
    try:
        import pymysql
    except ImportError:
        print("【错误】当前 QMT Python 环境缺少 pymysql")
        return

    float_shares = _get_float_shares(C, stock_code)
    if float_shares <= 0:
        print(f"[{stock_code}] 警告：未获取到流通股本，turnover_rate 将设为 NULL")

    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=DB_USER,
        password=DB_PASS, database=DB_NAME, charset='utf8mb4'
    )
    cursor = conn.cursor()

    records = []
    for idx, row in df.iterrows():
        trade_date = idx.strftime('%Y-%m-%d') if hasattr(idx, 'strftime') else str(idx)[:10]

        vol = int(row['volume']) if pd.notna(row['volume']) else 0

        # 若换手率普遍 > 100%，说明 volume 单位可能是"手"，取消下面注释：
        # vol = vol * 100

        turnover = None
        if float_shares > 0 and vol > 0:
            turnover = round(vol / float_shares * 100, 4)

        records.append((
            stock_code,
            trade_date,
            float(row['open']) if pd.notna(row['open']) else None,
            float(row['high']) if pd.notna(row['high']) else None,
            float(row['low']) if pd.notna(row['low']) else None,
            float(row['close']) if pd.notna(row['close']) else None,
            vol if vol > 0 else None,
            float(row['amount']) if pd.notna(row['amount']) else None,
            turnover,
        ))

    if not records:
        print(f"[{stock_code}] 无数据可写入")
        cursor.close()
        conn.close()
        return

    sql = f"""INSERT INTO {TABLE_NAME} 
        (stock_code, trade_date, open_price, high_price, low_price, close_price, volume, amount, turnover_rate)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
        open_price     = VALUES(open_price),
        high_price     = VALUES(high_price),
        low_price      = VALUES(low_price),
        close_price    = VALUES(close_price),
        volume         = VALUES(volume),
        amount         = VALUES(amount),
        turnover_rate  = VALUES(turnover_rate)"""

    try:
        cursor.executemany(sql, records)
        conn.commit()
        latest_turnover = records[-1][8] if records[-1][8] else 'N/A'
        print(f"[{stock_code}] 成功写入/更新 {len(records)} 条记录"
              f" (流通股本: {float_shares:,.0f}股, 最新换手: {latest_turnover}%)")
    except Exception as e:
        conn.rollback()
        print(f"[{stock_code}] 数据库写入失败: {e}")
    finally:
        cursor.close()
        conn.close()


def _download_and_cache(C, stock_list, start, end, fields, period):
    for code in stock_list:
        download_history_data(code, period, start, end)

    G['cached_data'] = C.get_market_data_ex(
        fields, stock_list, period=period, start_time=start, end_time=end
    )

    for code in stock_list:
        df = G['cached_data'].get(code)
        if df is not None and not df.empty:
            print(f"[{code}] 获取到数据 shape: {df.shape}")
            print(df.head(3))
            print(df.tail(3))

            _write_df_to_mysql(C, df, code)


def init(C):
    G['stock_list'] = STOCK_LIST
    G['start_time'] = START_TIME
    G['end_time']   = END_TIME
    G['fields']     = FIELDS
    G['period']     = PERIOD

    _download_and_cache(C, G['stock_list'], G['start_time'], G['end_time'],
                        G['fields'], G['period'])


def handlebar(C):
    return