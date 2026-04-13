"""
A股量价分析引擎 — 支撑/阻力位识别
数据源: akshare (东方财富 + 新浪备用)
自动重试 + 备用接口
"""

import numpy as np
import pandas as pd
import akshare as ak
from datetime import datetime, timedelta
import time


def normalize_code(raw: str) -> str:
    code = raw.strip().upper()
    for suffix in [".SS", ".SZ", ".SH"]:
        if code.endswith(suffix):
            code = code[:-len(suffix)]
            break
    if code.startswith("SH") or code.startswith("SZ"):
        code = code[2:]
    return code


def get_stock_name(code: str) -> str:
    try:
        info = ak.stock_individual_info_em(symbol=code)
        name_row = info[info["item"] == "股票简称"]
        if not name_row.empty:
            return str(name_row["value"].iloc[0])
    except:
        pass
    return code


def _fetch_eastmoney(code, start, end):
    """主数据源: 东方财富"""
    df = ak.stock_zh_a_hist(
        symbol=code, period="daily",
        start_date=start.replace("-", ""),
        end_date=end.replace("-", ""),
        adjust="qfq",
    )
    if df.empty:
        return None
    df = df.rename(columns={
        "日期": "Date", "开盘": "Open", "收盘": "Close",
        "最高": "High", "最低": "Low", "成交量": "Volume",
    })
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.set_index("Date")
    for col in ["Open", "Close", "High", "Low", "Volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.dropna(subset=["Open", "Close", "High", "Low", "Volume"])


def _fetch_sina(code, start, end):
    """备用数据源: 新浪财经"""
    try:
        df = ak.stock_zh_a_daily(symbol=f"sh{code}" if code.startswith("6") else f"sz{code}",
                                  start_date=start.replace("-", ""),
                                  end_date=end.replace("-", ""),
                                  adjust="qfq")
        if df is None or df.empty:
            return None
        df = df.rename(columns={
            "date": "Date", "open": "Open", "close": "Close",
            "high": "High", "low": "Low", "volume": "Volume",
        })
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"])
            df = df.set_index("Date")
        for col in ["Open", "Close", "High", "Low", "Volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df.dropna(subset=["Open", "Close", "High", "Low", "Volume"])
    except:
        return None


def fetch_data(code: str, start: str, end: str) -> pd.DataFrame:
    """
    带重试和备用源的数据获取
    尝试顺序: 东方财富(3次) → 新浪(2次)
    """
    errors = []

    # 东方财富 — 3次重试
    for attempt in range(3):
        try:
            df = _fetch_eastmoney(code, start, end)
            if df is not None and not df.empty:
                return df
        except Exception as e:
            errors.append(f"东方财富 第{attempt+1}次: {type(e).__name__}")
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))  # 递增等待

    # 新浪备用 — 2次重试
    for attempt in range(2):
        try:
            df = _fetch_sina(code, start, end)
            if df is not None and not df.empty:
                return df
        except Exception as e:
            errors.append(f"新浪 第{attempt+1}次: {type(e).__name__}")
            if attempt < 1:
                time.sleep(2)

    raise ValueError(
        f"无法获取 {code} 的数据（已尝试5次）。\n"
        f"请检查: ①代码是否正确 ②网络是否正常 ③稍后重试\n"
        f"详情: {'; '.join(errors)}"
    )


def compute_volume_profile(df, bin_size=0.005, vol_threshold=1.2, volatility_min=0.012):
    data = df.copy()
    data["range_pct"] = (data["High"] - data["Low"]) / data["Close"].shift(1)
    data["vol_ma10"] = data["Volume"].rolling(10).mean()
    data.dropna(inplace=True)

    valid = data[
        (data["Volume"] > vol_threshold * data["vol_ma10"])
        & (data["range_pct"] > volatility_min)
    ]
    if valid.empty:
        valid = data[data["Volume"] > 0.8 * data["vol_ma10"]]
    if valid.empty:
        valid = data

    lo = valid["Close"].quantile(0.02)
    hi = valid["Close"].quantile(0.98)
    step = max(bin_size * (hi - lo), 0.01)
    bins = np.arange(lo - step, hi + 2 * step, step)

    valid = valid.copy()
    valid["bin"] = pd.cut(valid["Close"], bins=bins, labels=bins[:-1])
    profile = valid.groupby("bin", observed=True)["Volume"].sum().reset_index()
    profile.columns = ["price_level", "total_volume"]
    profile["price_level"] = profile["price_level"].astype(float)
    profile = profile[profile["total_volume"] > 0].sort_values("price_level")
    return profile


def identify_hvn(profile, window=5, threshold=1.5):
    if len(profile) < window:
        return profile.nlargest(3, "total_volume")
    rm = profile["total_volume"].rolling(window, center=True, min_periods=1).mean()
    hvn = profile[profile["total_volume"] > threshold * rm].copy()
    if hvn.empty:
        hvn = profile.nlargest(3, "total_volume")
    return hvn


def classify_levels(hvn, current_price):
    lv = hvn.copy()
    lv["type"] = np.where(lv["price_level"] < current_price, "支撑", "阻力")
    lv["distance_pct"] = ((lv["price_level"] - current_price) / current_price * 100).round(2)
    lv["strength"] = (lv["total_volume"] / lv["total_volume"].max() * 100).round(1)
    return lv.sort_values("price_level", ascending=False)


def generate_signals(df, sr_levels, lookback=5):
    if df.empty or sr_levels.empty:
        return []
    recent = df.tail(lookback)
    current = float(recent["Close"].iloc[-1])
    signals = []
    for _, lv in sr_levels.iterrows():
        price = lv["price_level"]
        dist = abs(current - price) / current
        if dist < 0.025:
            chg = float((recent["Close"].iloc[-1] - recent["Close"].iloc[0]) / recent["Close"].iloc[0])
            if lv["type"] == "支撑" and chg < -0.01:
                action, sev = "⚠️ 价格正在回落测试支撑", "high"
            elif lv["type"] == "阻力" and chg > 0.01:
                action, sev = "⚠️ 价格正在上攻阻力位", "high"
            elif lv["type"] == "支撑" and chg > 0.005:
                action, sev = "✅ 价格在支撑位附近反弹", "medium"
            else:
                action, sev = "📍 价格接近关键位置", "low"
            signals.append({
                "level": round(price, 2), "type": lv["type"],
                "strength": lv["strength"], "distance_pct": lv["distance_pct"],
                "signal": action, "severity": sev,
            })
    return signals


def full_analysis(raw_code, start=None, end=None):
    code = normalize_code(raw_code)
    if end is None:
        end = datetime.today().strftime("%Y-%m-%d")
    if start is None:
        start = (datetime.today() - timedelta(days=365)).strftime("%Y-%m-%d")

    name = get_stock_name(code)
    df = fetch_data(code, start, end)
    profile = compute_volume_profile(df)
    hvn = identify_hvn(profile)
    cp = float(df["Close"].iloc[-1])
    sr = classify_levels(hvn, cp)
    sigs = generate_signals(df, sr)

    return {
        "df": df, "profile": profile, "hvn": hvn,
        "sr_levels": sr, "signals": sigs,
        "current_price": cp,
        "ticker": code, "raw_code": raw_code,
        "name": name,
    }
