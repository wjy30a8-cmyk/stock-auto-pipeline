# -*- coding: utf-8 -*-
"""最小验证：GitHub Actions 服务器能否访问国内数据源（akshare 腾讯源 + baostock）。
只拉 3 只代表票（沪 600 / 深 000 / 深 002）验证连通性，不拉全池。
用法: python verify_data_source.py --date 2026-08-08
"""
import argparse
import time

import akshare as ak
import baostock as bs


def test_akshare_tx(code6, date):
    """测试 akshare 腾讯源日线。成功返回该股当日收盘价, 失败返回 None。"""
    for attempt in range(3):
        try:
            df = ak.stock_zh_a_hist_tx(symbol=code6, start_date=date,
                                       end_date=date, adjust="")
            if df is not None and len(df) > 0:
                row = df.iloc[-1]
                return {"code": code6, "close": float(row["close"])}
        except Exception as e:
            print(f"  [尝试{attempt+1}] {code6} akshare失败: {type(e).__name__}: {e}")
            time.sleep(2)
    return None


def test_baostock(code6, date):
    """测试 baostock 15min 分钟数据。成功返回 K线根数, 失败返回 None。"""
    prefix = "sh" if code6.startswith("6") else "sz"
    bs_code = f"{prefix}.{code6}"
    try:
        rs = bs.query_history_k_data_plus(
            bs_code, "time,amount",
            start_date=date, end_date=date, frequency="15", adjustflag="3")
        rows = []
        while rs.error_code == "0" and rs.next():
            rows.append(rs.get_row_data())
        return {"code": code6, "k_lines": len(rows)} if rows else {"code": code6, "k_lines": 0}
    except Exception as e:
        print(f"  {code6} baostock失败: {type(e).__name__}: {e}")
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="交易日 YYYY-MM-DD")
    args = ap.parse_args()
    date = args.date

    # 三只代表票：沪市 / 深市主板 000 / 深市主板 002
    samples = ["600519", "000001", "002594"]  # 茅台 / 平安 / 比亚迪
    print(f"=== 数据源连通性验证 {date} ===")
    print(f"测试股票: {samples}\n")

    # --- akshare 腾讯源 ---
    print("--- 1) akshare 腾讯源 (stock_zh_a_hist_tx) ---")
    ak_ok = 0
    for c in samples:
        r = test_akshare_tx(c, date)
        if r:
            ak_ok += 1
            print(f"  ✅ {r['code']} 收盘 {r['close']}")
        else:
            print(f"  ❌ {c} 拉取失败")
    print(f"  akshare 成功率: {ak_ok}/{len(samples)}")

    # --- baostock ---
    print("\n--- 2) baostock 15min (query_history_k_data_plus) ---")
    lg = bs.login()
    if lg.error_code != "0":
        print(f"  ❌ baostock 登录失败: {lg.error_msg}")
    else:
        print("  ✅ baostock 登录成功")
        bs_ok = 0
        for c in samples:
            r = test_baostock(c, date)
            if r is not None:
                bs_ok += 1
                print(f"  ✅ {r['code']} 15min K线 {r['k_lines']} 根")
            else:
                print(f"  ❌ {c} 拉取失败")
        print(f"  baostock 成功率: {bs_ok}/{len(samples)}")
        bs.logout()

    # --- 汇总 ---
    print("\n=== 验证结论 ===")
    print(f"akshare 腾讯源: {'✅ 可用' if ak_ok == len(samples) else '⚠️ 部分/不可用'}")
    print(f"baostock 15min: {'✅ 可用' if 'bs_ok' in dir() and bs_ok == len(samples) else '⚠️ 部分/不可用'}")
    if ak_ok == len(samples):
        print("→ 服务器可访问国内数据源，可继续搭建完整自动选股管线")
    else:
        print("→ 服务器访问国内数据源受阻，建议换国内平台 (Gitee Go / 腾讯云函数)")
    # 失败时非零退出码，方便工作流捕获
    import sys
    if ak_ok != len(samples):
        sys.exit(1)


if __name__ == "__main__":
    main()
