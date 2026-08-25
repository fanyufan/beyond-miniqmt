

# beyond-miniqmt

> 超越 MiniQMT：QMT（迅投）内部函数外部调用方法与自动化交易实践。

本项目用于探索如何脱离 MiniQMT 的局限，直接利用 QMT 内置 Python 环境的能力完成数据采集、处理与持久化，为外部自动化策略提供稳定的数据来源。

## 背景

QMT（迅投）是国内券商常用的量化交易平台，其内置 Python 环境提供了丰富的行情与交易函数。但在实际使用中，常会遇到以下问题：

- MiniQMT 权限受限或不稳定；
- 外部程序无法直接调用 QMT 内部函数；
- 高频数据采集后缺乏统一的持久化方案。

本项目以 **历史行情数据采集** 为起点，展示如何在 QMT 内置 Python 环境中调用官方数据函数，并将结果写入 MySQL，供外部系统使用。

## 项目内容

### `行情数据采集.py`

该脚本需在 **QMT 内置 Python 环境** 中运行，演示如何：

1. 使用 `download_history_data` 下载指定股票的历史 K 线数据；
2. 使用 `C.get_market_data_ex` 获取日线行情 DataFrame；
3. 使用 `C.get_instrument_detail` 获取流通股本，计算换手率；
4. 将数据写入 MySQL 的 `trade_stock_daily` 表，支持 `ON DUPLICATE KEY UPDATE` 更新。

#### 主要配置

```python
STOCK_LIST = ["600519.SH"]          # 股票代码列表
START_TIME = "20260701"             # 起始日期，格式 YYYYMMDD
END_TIME   = "20260703"             # 结束日期，格式 YYYYMMDD
FIELDS     = ['open', 'high', 'low', 'close', 'volume', 'amount']
PERIOD     = "1d"                   # 周期，如 1d、1m 等

# MySQL 配置
DB_HOST = '127.0.0.1'
DB_PORT = 3306
DB_USER = 'root'
DB_PASS = 'your_password'
DB_NAME = 'wucai_trade'
TABLE_NAME = 'trade_stock_daily'
```

#### 数据表结构

```sql
CREATE TABLE trade_stock_daily (
    stock_code VARCHAR(20) NOT NULL,
    trade_date DATE NOT NULL,
    open_price DECIMAL(18,4),
    high_price DECIMAL(18,4),
    low_price  DECIMAL(18,4),
    close_price DECIMAL(18,4),
    volume BIGINT,
    amount DECIMAL(20,4),
    turnover_rate DECIMAL(10,4),
    PRIMARY KEY (stock_code, trade_date)
);
```

## 运行方式

1. 在 QMT 中打开“策略开发”或“模型交易”，新建一个 Python 模型；
2. 将 `行情数据采集.py` 的内容粘贴进去（注意保持 `#coding:gbk` 头）；
3. 修改 `STOCK_LIST`、`START_TIME`、`END_TIME` 以及 MySQL 配置；
4. 运行策略，脚本会在 `init(C)` 中完成数据下载与 MySQL 写入，观察日志中的写入结果。

## 依赖

- QMT 内置 Python 环境（已内置 `xtquant`、`pandas` 等）
- MySQL 数据库
- `pymysql`（QMT 默认未内置，需手动安装）

### 安装 pymysql

QMT 内置 Python 版本通常为 3.6，建议安装兼容版本：

```text
# 1. 切换到 QMT Python 可执行文件所在目录（请按实际安装路径修改）
cd "C:\光大证券金阳光QMT实盘\bin.x64"

# 2. 安装 pymysql（兼容 Python 3.6）
python.exe -m pip install "pymysql<1.1.0"
```

> 注意：以上路径仅为示例，不同券商的 QMT 安装目录不同，请按本地实际情况修改后再执行。

## 注意事项

- 脚本编码头为 `#coding:gbk`，请勿删除，否则中文注释可能在 QMT 中报错；
- 首次运行某只股票的数据时，QMT 会自动从服务器下载历史数据，耗时较长；
- 若计算的换手率普遍大于 100%，请检查 `volume` 单位是否为“手”，必要时乘以 100；
- 不同券商的 QMT 版本返回的合约详情字段名可能不同，脚本中已做了多字段兼容兜底。

## 参考文档

- [项目配套飞书文档](https://my.feishu.cn/wiki/ItXhwkolxibR5fk9CYHcZIqxndf)
- [迅投 QMT 数据函数官方文档](https://dict.thinktrader.net/innerApi/data_function.html?id=7zqjlm)

## License

详见 [LICENSE](./LICENSE) 文件。
