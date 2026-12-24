"""Расчёты Stock Market Analyzer. Все окна измеряются торговыми сессиями."""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).parent / "data" / "all_stocks_5yr.csv"
SPLIT = pd.Timestamp("2016-08-09")
FEE = 0.001
DEFAULT = ["AAPL", "MSFT", "AMZN", "GOOGL", "NVDA"]


def load_data(path=DATA):
    raw = pd.read_csv(path, parse_dates=["date"])
    clean = raw.drop_duplicates().dropna(subset=["date", "Name", "close", "volume"])
    clean = clean[(clean.close > 0) & (clean.volume >= 0)].copy()
    # Пропуски OHLC восстанавливаются только для описательных графиков.
    for col in ["open", "high", "low"]:
        clean[col] = clean[col].fillna(clean["close"])
    clean = clean.sort_values(["Name", "date"]).drop_duplicates(["Name", "date"])
    return raw, clean


def indicators(data, fast=20, slow=50):
    d = data.sort_values(["Name", "date"]).copy()
    g = d.groupby("Name")["close"]
    d["SMA_fast"] = g.transform(lambda s: s.rolling(fast).mean())
    d["SMA_slow"] = g.transform(lambda s: s.rolling(slow).mean())
    d["signal"] = ((d.SMA_fast > d.SMA_slow) & d.SMA_slow.notna()).astype(int)
    return d


def evaluate(series, start, end):
    """Доходность close-to-close. Сигнал предыдущего закрытия, комиссия на оборот."""
    s = series.set_index("date").sort_index()
    window = s.loc[start:end]
    if len(window) < 3:
        return None
    prices = window.close
    ret = prices.pct_change().iloc[1:]
    positions = s.signal.shift(1).reindex(ret.index).fillna(0)
    result = {}
    for name, pos in [("Удержание", pd.Series(1.0, index=ret.index)),
                      ("SMA", positions.astype(float))]:
        turnover = pos.diff().abs().fillna(pos.abs())
        net = pos * ret - FEE * turnover
        net.iloc[-1] -= FEE * abs(pos.iloc[-1])
        equity = pd.concat([pd.Series([1.0], index=prices.index[:1]), (1 + net).cumprod()])
        peak = equity.cummax()
        result[name] = {
            "equity": equity,
            "return": float(equity.iloc[-1] - 1),
            "vol": float(net.std(ddof=1) * np.sqrt(252)),
            "drawdown": float((equity / peak - 1).min()),
            "trades": int((turnover > 0).sum()) + int(pos.iloc[-1] != 0),
        }
    return result


def compare(data, start, end):
    rows = []
    for name, group in data.groupby("Name"):
        res = evaluate(group, start, end)
        if res is None:
            continue
        for method, m in res.items():
            rows.append({"Тикер": name, "Метод": method, "Доходность, %": 100*m["return"],
                         "Волатильность, %": 100*m["vol"],
                         "Просадка, %": 100*m["drawdown"], "Операции": m["trades"]})
    return pd.DataFrame(rows)


def normalized(data):
    p = data.pivot(index="date", columns="Name", values="close").sort_index().dropna()
    return 100 * p / p.iloc[0] if not p.empty else p


if __name__ == "__main__":
    _, clean = load_data()
    history = indicators(clean[clean.Name.isin(DEFAULT)])
    print(compare(history, SPLIT, history.date.max()).round(2).to_string(index=False))

