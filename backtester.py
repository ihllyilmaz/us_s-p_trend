import pandas as pd
import numpy as np
from typing import Dict, List, Any
try:
    from us_engine.data_loader import fetch_us_stock_data, US_MEGA_CAPS, US_NASDAQ_100, US_SP500_500, US_SP500_LEADERS
except ModuleNotFoundError:
    from data_loader import fetch_us_stock_data, US_MEGA_CAPS, US_NASDAQ_100, US_SP500_500, US_SP500_LEADERS


def run_us_backtest(
    tickers: List[str] = None,
    universe: str = "US_SP500_LEADERS",
    strategy_mode: str = "LONG_TERM_GROWTH", # "LONG_TERM_GROWTH" vs "LONG_TERM" vs "SWING_TRADING"
    start_date: str = "2023-01-01",
    end_date: str = "2026-08-08",
    initial_capital: float = 100000.0,
    risk_per_trade: float = 0.02,
    alloc_pct: float = 0.33,
    stop_atr_mult: float = 1.5,
    trailing_atr_mult: float = 3.5,
    volume_mult: float = 1.15,
    min_daily_volume_usd: float = 5000000.0,
    use_sp500_filter: bool = True,
    use_trend_template: bool = True,
    use_rs_filter: bool = True,
    use_breakeven: bool = True,
    breakeven_r_mult: float = 1.0,
    use_partial_tp: bool = True,
    tp1_r_mult: float = 2.0,
    tp1_pct: float = 0.25,
    tp2_r_mult: float = 4.0,
    tp2_pct: float = 0.25,
    max_rsi_entry: float = 75.0,
    commission_rate: float = 0.0005
) -> Dict[str, Any]:
    """
    Wall Street ABD Borsası Çoklu Strateji Motoru ($ USD).
    3 Ana Yatırım Stratejisi:
    1. LONG_TERM_GROWTH: Uzun Vadeli Büyüme Portföyü (Çifte Kazanç Motoru: USD + Kur Koruması)
    2. LONG_TERM: Monster Compounder Portföyü (Asimetrik Yüksek R Bileşik Kâr)
    3. SWING_TRADING: Kısa-Orta Vadeli Swing Trade
    """
    # Preset Configuration by Strategy Mode
    if strategy_mode == "LONG_TERM_GROWTH":
        # Uzun Vadeli Büyüme Portföyü (Geniş stoplar, Kâr Al KAPALI, Hisseleri 180-360 gün taşıma)
        max_positions_allowed = 3
        alloc_pct = alloc_pct if alloc_pct != 0.33 else 0.33
        stop_atr_mult = 3.5
        trailing_atr_mult = 4.0
        use_partial_tp = False
        use_breakeven = False
        use_sp500_filter = True
        use_trend_template = True
        use_rs_filter = True
    elif strategy_mode == "SWING_TRADING":
        max_positions_allowed = 6
        alloc_pct = 0.16
        stop_atr_mult = 1.8
        trailing_atr_mult = 3.0
        use_partial_tp = True
        tp1_r_mult = 1.0
        tp1_pct = 0.50
        tp2_r_mult = 2.0
        tp2_pct = 0.25
        use_breakeven = True
    else: # "LONG_TERM" (Monster Compounder)
        max_positions_allowed = 3
        alloc_pct = alloc_pct if alloc_pct != 0.33 else 0.33

    if universe == "US_SP500_LEADERS":
        tickers = US_SP500_LEADERS
    elif universe == "US_SP500_ALL":
        tickers = US_SP500_500
    elif universe == "US_NASDAQ_100":
        tickers = US_NASDAQ_100
    elif universe == "US_MEGA_CAPS":
        tickers = US_MEGA_CAPS
    elif not tickers:
        tickers = US_SP500_LEADERS

    sp500_df, stock_dfs = fetch_us_stock_data(tickers, start_date=start_date, end_date=end_date)

    if not stock_dfs:
        return {"error": "Veri çekilemedi. Lütfen tarih aralığını ve internet bağlantısını kontrol edin."}

    all_dates_set = set()
    for df in stock_dfs.values():
        all_dates_set.update(df.index)
    all_dates = sorted(list(all_dates_set))
    all_dates = [d for d in all_dates if pd.to_datetime(start_date) <= d <= pd.to_datetime(end_date)]

    if not all_dates:
        return {"error": "Belirtilen tarihlerde işlem günü bulunamadı."}

    cash = initial_capital
    portfolio_history = []
    trades_log = []
    active_positions: Dict[str, Dict[str, Any]] = {}
    today_new_buy_signals: List[Dict[str, Any]] = []
    today_new_sell_signals: List[Dict[str, Any]] = []
    today_new_partial_tp_signals: List[Dict[str, Any]] = []

    last_date = all_dates[-1]

    for current_date in all_dates:
        is_last_day = (current_date == last_date)

        # Market Guard: S&P 500 > 200 SMA
        sp500_bullish = True
        if use_sp500_filter and not sp500_df.empty and current_date in sp500_df.index:
            sp_row = sp500_df.loc[current_date]
            if pd.notna(sp_row.get('SMA_200')) and sp_row['Close'] < sp_row['SMA_200']:
                sp500_bullish = False

        open_positions_value = 0.0
        for ticker, pos in list(active_positions.items()):
            df = stock_dfs[ticker]
            if current_date in df.index:
                curr_price = df.loc[current_date, 'Close']
                pos['current_price'] = curr_price
                open_positions_value += pos['shares'] * curr_price
            else:
                open_positions_value += pos['shares'] * pos['current_price']

        current_portfolio_value = cash + open_positions_value

        # -------------------------------------------------------------
        # STEP 1: MANAGE EXISTING POSITIONS
        # -------------------------------------------------------------
        for ticker in list(active_positions.keys()):
            pos = active_positions[ticker]
            df = stock_dfs[ticker]

            if current_date not in df.index:
                continue

            row = df.loc[current_date]
            high_price = row['High']
            low_price = row['Low']
            close_price = row['Close']
            atr = row.get('ATR_14', pos['entry_atr'])
            if pd.isna(atr) or atr <= 0:
                atr = pos['entry_atr']

            if high_price > pos['highest_price']:
                pos['highest_price'] = high_price

            stop_dist = pos['entry_price'] - pos['initial_stop']

            # 1. TP1 TARGET LOCK
            tp1_target_price = pos['entry_price'] + (tp1_r_mult * stop_dist)
            if use_partial_tp and not pos['tp1_taken'] and high_price >= tp1_target_price:
                tp1_shares = int(pos['orig_shares'] * tp1_pct)
                if tp1_shares > 0 and pos['shares'] >= tp1_shares:
                    gross_rev = tp1_shares * tp1_target_price
                    fee = gross_rev * commission_rate
                    net_rev = gross_rev - fee
                    
                    cost_basis = (pos['total_cost'] / pos['shares']) * tp1_shares
                    pnl = net_rev - cost_basis
                    pnl_pct = (pnl / cost_basis) * 100
                    
                    pos['shares'] -= tp1_shares
                    pos['total_cost'] -= cost_basis
                    pos['tp1_taken'] = True
                    pos['stop_price'] = max(pos['stop_price'], pos['entry_price'] + (0.8 * stop_dist))
                    cash += net_rev

                    if is_last_day:
                        today_new_partial_tp_signals.append({
                            "ticker": ticker,
                            "date": current_date.strftime("%Y-%m-%d"),
                            "entry_price": round(pos['entry_price'], 2),
                            "tp_exit_price": round(tp1_target_price, 2),
                            "shares_sold": tp1_shares,
                            "remaining_shares": pos['shares'],
                            "realized_pnl": round(pnl, 2),
                            "realized_pnl_pct": round(pnl_pct, 2),
                            "net_revenue": round(net_rev, 2),
                            "currency": "$"
                        })

                    trades_log.append({
                        "ticker": ticker,
                        "entry_date": pos['entry_date'].strftime("%Y-%m-%d"),
                        "exit_date": current_date.strftime("%Y-%m-%d"),
                        "duration_days": (current_date - pos['entry_date']).days,
                        "entry_price": round(pos['entry_price'], 2),
                        "exit_price": round(tp1_target_price, 2),
                        "shares": tp1_shares,
                        "total_cost": round(cost_basis, 2),
                        "net_revenue": round(net_rev, 2),
                        "pnl": round(pnl, 2),
                        "pnl_pct": round(pnl_pct, 2),
                        "r_multiple": round(tp1_r_mult, 2),
                        "exit_reason": f"TP1 Kâr Kilitlendi (+{tp1_r_mult}R %{int(tp1_pct*100)})"
                    })

            # 2. TP2 TARGET LOCK
            tp2_target_price = pos['entry_price'] + (tp2_r_mult * stop_dist)
            if use_partial_tp and pos['tp1_taken'] and not pos['tp2_taken'] and high_price >= tp2_target_price:
                tp2_shares = int(pos['orig_shares'] * tp2_pct)
                if tp2_shares > 0 and pos['shares'] >= tp2_shares:
                    gross_rev = tp2_shares * tp2_target_price
                    fee = gross_rev * commission_rate
                    net_rev = gross_rev - fee
                    
                    cost_basis = (pos['total_cost'] / pos['shares']) * tp2_shares
                    pnl = net_rev - cost_basis
                    pnl_pct = (pnl / cost_basis) * 100
                    
                    pos['shares'] -= tp2_shares
                    pos['total_cost'] -= cost_basis
                    pos['tp2_taken'] = True
                    pos['stop_price'] = max(pos['stop_price'], pos['entry_price'] + (2.5 * stop_dist))
                    cash += net_rev

                    if is_last_day:
                        today_new_partial_tp_signals.append({
                            "ticker": ticker,
                            "date": current_date.strftime("%Y-%m-%d"),
                            "entry_price": round(pos['entry_price'], 2),
                            "tp_exit_price": round(tp2_target_price, 2),
                            "shares_sold": tp2_shares,
                            "remaining_shares": pos['shares'],
                            "realized_pnl": round(pnl, 2),
                            "realized_pnl_pct": round(pnl_pct, 2),
                            "net_revenue": round(net_rev, 2),
                            "currency": "$"
                        })

                    trades_log.append({
                        "ticker": ticker,
                        "entry_date": pos['entry_date'].strftime("%Y-%m-%d"),
                        "exit_date": current_date.strftime("%Y-%m-%d"),
                        "duration_days": (current_date - pos['entry_date']).days,
                        "entry_price": round(pos['entry_price'], 2),
                        "exit_price": round(tp2_target_price, 2),
                        "shares": tp2_shares,
                        "total_cost": round(cost_basis, 2),
                        "net_revenue": round(net_rev, 2),
                        "pnl": round(pnl, 2),
                        "pnl_pct": round(pnl_pct, 2),
                        "r_multiple": round(tp2_r_mult, 2),
                        "exit_reason": f"TP2 Kâr Kilitlendi (+{tp2_r_mult}R %{int(tp2_pct*100)})"
                    })

            # 3. BREAKEVEN RISK LOCK
            if use_breakeven and not pos['is_breakeven_active']:
                be_target = pos['entry_price'] + (breakeven_r_mult * stop_dist)
                if high_price >= be_target:
                    pos['stop_price'] = max(pos['stop_price'], pos['entry_price'] + (0.5 * stop_dist))
                    pos['is_breakeven_active'] = True

            # 4. TRAILING STOP FOR REMAINING SHARES
            new_trailing_stop = pos['highest_price'] - (trailing_atr_mult * atr)
            if new_trailing_stop > pos['stop_price']:
                pos['stop_price'] = new_trailing_stop

            stop_hit = low_price <= pos['stop_price']

            if stop_hit:
                exit_price = min(row['Open'], pos['stop_price'])
                exit_reason = "İzleyen Stop Çıkışı"

                gross_revenue = pos['shares'] * exit_price
                fee = gross_revenue * commission_rate
                net_revenue = gross_revenue - fee

                cash += net_revenue
                pnl = net_revenue - pos['total_cost']
                pnl_pct = (pnl / pos['total_cost']) * 100
                r_multiple = pnl / pos['risk_amount'] if pos['risk_amount'] > 0 else 0

                if is_last_day:
                    today_new_sell_signals.append({
                        "ticker": ticker,
                        "exit_date": current_date.strftime("%Y-%m-%d"),
                        "exit_price": round(exit_price, 2),
                        "shares": pos['shares'],
                        "net_revenue": round(net_revenue, 2),
                        "pnl": round(pnl, 2),
                        "pnl_pct": round(pnl_pct, 2),
                        "exit_reason": exit_reason,
                        "stop_price": round(pos['stop_price'], 2),
                        "currency": "$"
                    })

                trades_log.append({
                    "ticker": ticker,
                    "entry_date": pos['entry_date'].strftime("%Y-%m-%d"),
                    "exit_date": current_date.strftime("%Y-%m-%d"),
                    "duration_days": (current_date - pos['entry_date']).days,
                    "entry_price": round(pos['entry_price'], 2),
                    "exit_price": round(exit_price, 2),
                    "shares": pos['shares'],
                    "total_cost": round(pos['total_cost'], 2),
                    "net_revenue": round(net_revenue, 2),
                    "pnl": round(pnl, 2),
                    "pnl_pct": round(pnl_pct, 2),
                    "r_multiple": round(r_multiple, 2),
                    "exit_reason": exit_reason
                })

                del active_positions[ticker]

        # -------------------------------------------------------------
        # STEP 2: CHECK FOR COMPOUNDING ENTRY SIGNALS
        # -------------------------------------------------------------
        if sp500_bullish and len(active_positions) < max_positions_allowed:
            for ticker, df in stock_dfs.items():
                if ticker in active_positions:
                    continue
                if current_date not in df.index:
                    continue

                row = df.loc[current_date]
                close = row['Close']
                high = row['High']
                low = row['Low']
                open_p = row['Open']
                vol = row['Volume']
                vol_sma = row.get('Volume_SMA_20')
                atr = row.get('ATR_14')
                rsi = row.get('RSI_14')
                ema_21 = row.get('EMA_21')
                sma_50 = row.get('SMA_50')
                sma_200 = row.get('SMA_200')
                trend_passed = row.get('Trend_Template_Passed', False)
                rs_vs_sp = row.get('RS_Vs_SP500', 0.0)

                if any(pd.isna(x) for x in [ema_21, sma_50, sma_200, atr, vol_sma]) or atr <= 0:
                    continue

                # Liquidity Filter ($5M+ daily volume)
                daily_usd_vol = close * vol
                if daily_usd_vol < min_daily_volume_usd:
                    continue

                # 1. Trend Alignment: Close > SMA 50 > SMA 200
                if use_trend_template:
                    if not trend_passed:
                        continue
                else:
                    if not ((close > sma_50) and (sma_50 > sma_200)):
                        continue

                # 2. Relative Strength vs S&P 500 (Outperforming SPY)
                if use_rs_filter and rs_vs_sp <= 0.08:
                    continue

                # 3. Volume Surge
                if pd.notna(vol_sma) and vol < (vol_sma * volume_mult):
                    continue

                # 4. Green Candle & Close Ratio (Upper 35% of daily range)
                if close < open_p:
                    continue
                rng = high - low
                if rng > 0:
                    close_ratio = (close - low) / rng
                    if close_ratio < 0.65:
                        continue

                # 5. Breakout of 10-day High
                high_10 = df['High'].shift(1).rolling(10).max().loc[current_date]
                is_breakout = (close > high_10) if pd.notna(high_10) else False

                if not is_breakout:
                    continue

                # Execution & Risk Management
                initial_stop = close - (stop_atr_mult * atr)
                if initial_stop >= close:
                    continue

                stop_distance = close - initial_stop
                risk_amount = current_portfolio_value * risk_per_trade

                # Compounding Allocation Sizing
                shares = int((current_portfolio_value * alloc_pct) / close)

                if shares <= 0:
                    continue

                total_cost_raw = shares * close
                buy_fee = total_cost_raw * commission_rate
                total_cost = total_cost_raw + buy_fee

                if cash >= total_cost:
                    cash -= total_cost
                    active_positions[ticker] = {
                        "entry_date": current_date,
                        "entry_price": close,
                        "shares": shares,
                        "orig_shares": shares,
                        "total_cost": total_cost,
                        "initial_stop": initial_stop,
                        "stop_price": initial_stop,
                        "highest_price": close,
                        "entry_atr": atr,
                        "risk_amount": risk_amount,
                        "current_price": close,
                        "is_breakeven_active": False,
                        "tp1_taken": False,
                        "tp2_taken": False,
                        "partial_tp_taken": False
                    }

                    if is_last_day:
                        today_new_buy_signals.append({
                            "ticker": ticker,
                            "entry_date": current_date.strftime("%Y-%m-%d"),
                            "close_price": round(close, 2),
                            "recommended_shares": shares,
                            "daily_volume_m_usd": round(daily_usd_vol / 1000000.0, 1),
                            "entry_price": round(close, 2),
                            "shares": shares,
                            "total_cost": round(total_cost, 2),
                            "stop_price": round(initial_stop, 2),
                            "stop_pct": round(((close - initial_stop) / close) * 100, 1),
                            "target_price": "İzleyen Stop",
                            "currency": "$"
                        })

        # Calculate End-of-Day Portfolio Value
        current_open_val = sum(pos['shares'] * pos['current_price'] for pos in active_positions.values())
        total_val = cash + current_open_val
        portfolio_history.append({
            "date": current_date.strftime("%Y-%m-%d"),
            "total_value": round(total_val, 2),
            "equity": round(total_val, 2),
            "cash": round(cash, 2),
            "open_positions_val": round(current_open_val, 2),
            "num_open_positions": len(active_positions)
        })

    # -------------------------------------------------------------
    # STEP 3: ADVANCED US QUANT METRICS HESABI
    # -------------------------------------------------------------
    equity_df = pd.DataFrame(portfolio_history)
    equity_df['peak'] = equity_df['total_value'].cummax()
    equity_df['drawdown'] = (equity_df['total_value'] - equity_df['peak']) / equity_df['peak']
    max_drawdown_pct = abs(equity_df['drawdown'].min()) * 100 if not equity_df.empty else 0.0

    equity_curve = []
    for idx, item in enumerate(portfolio_history):
        dd_val = float(equity_df['drawdown'].iloc[idx] * 100) if not equity_df.empty else 0.0
        equity_curve.append({
            "date": item["date"],
            "equity": item["total_value"],
            "total_value": item["total_value"],
            "cash": item["cash"],
            "open_positions_val": item["open_positions_val"],
            "drawdown_pct": round(abs(dd_val), 2)
        })

    final_equity = portfolio_history[-1]['total_value'] if portfolio_history else initial_capital
    net_return_pct = ((final_equity - initial_capital) / initial_capital) * 100

    # Benchmark: S&P 500 (^GSPC) Return
    benchmark_return_pct = 0.0
    if not sp500_df.empty and len(sp500_df) > 1:
        first_sp = sp500_df['Close'].iloc[0]
        last_sp = sp500_df['Close'].iloc[-1]
        benchmark_return_pct = ((last_sp - first_sp) / first_sp) * 100

    wins = [t for t in trades_log if t['pnl'] > 0]
    losses = [t for t in trades_log if t['pnl'] <= 0]
    
    win_trades = len(wins)
    loss_trades = len(losses)
    total_trades = len(trades_log)

    win_rate_pct = (win_trades / total_trades * 100) if total_trades > 0 else 0.0
    
    total_profit = sum(t['pnl'] for t in wins)
    total_loss = abs(sum(t['pnl'] for t in losses))
    profit_factor = (total_profit / total_loss) if total_loss > 0 else (total_profit if total_profit > 0 else 0.0)

    avg_win_usd = (total_profit / win_trades) if win_trades > 0 else 0.0
    avg_loss_usd = (total_loss / loss_trades) if loss_trades > 0 else 0.0
    win_loss_ratio = (avg_win_usd / avg_loss_usd) if avg_loss_usd > 0 else 0.0

    expectancy_usd = (total_profit - total_loss) / total_trades if total_trades > 0 else 0.0
    expectancy_pct = (expectancy_usd / (initial_capital * risk_per_trade)) * 100 if initial_capital > 0 else 0.0

    avg_duration_days = np.mean([t['duration_days'] for t in trades_log]) if trades_log else 0.0

    equity_df['daily_return'] = equity_df['total_value'].pct_change()
    daily_returns = equity_df['daily_return'].dropna()
    
    mean_ret = daily_returns.mean()
    std_ret = daily_returns.std()
    
    sharpe_ratio = (mean_ret / std_ret * np.sqrt(252)) if std_ret > 0 else 0.0
    downside_returns = daily_returns[daily_returns < 0]
    downside_std = downside_returns.std()
    sortino_ratio = (mean_ret / downside_std * np.sqrt(252)) if downside_std > 0 else 0.0

    open_positions_summary = []
    for ticker, pos in active_positions.items():
        entry_p = pos['entry_price']
        curr_p = pos['current_price']
        cost = pos['total_cost']
        val = pos['shares'] * curr_p
        pnl = val - cost
        pnl_pct = (pnl / cost) * 100
        stop_dist_pct = ((curr_p - pos['stop_price']) / curr_p) * 100
        days_held = (last_date - pos['entry_date']).days if last_date else 0

        status_str = "UZUN VADELİ BÜYÜME" if strategy_mode == "LONG_TERM_GROWTH" else "MONSTER COMPOUNDER BÜYÜME"
        status_badge = "HOLD"
        if pos['tp1_taken']:
            status_str += f" + %{int(tp1_pct*100)} KÂR KİLİTLENDİ"
        if pos['tp2_taken']:
            status_str += f" + %{int(tp2_pct*100)} KÂR KİLİTLENDİ"

        open_positions_summary.append({
            "ticker": ticker,
            "entry_date": pos['entry_date'].strftime("%Y-%m-%d"),
            "entry_price": round(entry_p, 2),
            "current_price": round(curr_p, 2),
            "shares": pos['shares'],
            "total_cost": round(cost, 2),
            "current_value": round(val, 2),
            "unrealized_pnl": round(pnl, 2),
            "unrealized_pnl_pct": round(pnl_pct, 2),
            "stop_price": round(pos['stop_price'], 2),
            "current_stop_price": round(pos['stop_price'], 2),
            "stop_distance_pct": round(stop_dist_pct, 2),
            "days_held": days_held,
            "duration_days": days_held,
            "status": status_str,
            "status_badge": status_badge,
            "currency": "$"
        })

    return {
        "metrics": {
            "initial_capital": round(initial_capital, 2),
            "final_equity": round(final_equity, 2),
            "net_return_pct": round(net_return_pct, 2),
            "benchmark_return_pct": round(benchmark_return_pct, 2),
            "max_drawdown_pct": round(max_drawdown_pct, 2),
            "profit_factor": round(profit_factor, 2),
            "expectancy_tl": round(expectancy_usd, 2),
            "expectancy_pct": round(expectancy_pct, 2),
            "win_rate_pct": round(win_rate_pct, 2),
            "total_trades": total_trades,
            "win_trades": win_trades,
            "loss_trades": loss_trades,
            "sharpe_ratio": round(sharpe_ratio, 2),
            "sortino_ratio": round(sortino_ratio, 2),
            "avg_win_tl": round(avg_win_usd, 2),
            "avg_loss_tl": round(avg_loss_usd, 2),
            "win_loss_ratio": round(win_loss_ratio, 2),
            "avg_duration_days": round(avg_duration_days, 1),
            "open_positions_count": len(active_positions),
            "today_buy_signals_count": len(today_new_buy_signals),
            "today_sell_signals_count": len(today_new_sell_signals),
            "today_partial_tp_signals_count": len(today_new_partial_tp_signals),
            "currency": "$"
        },
        "portfolio_history": portfolio_history,
        "equity_curve": equity_curve,
        "trades_log": trades_log,
        "trades": trades_log,
        "open_positions": open_positions_summary,
        "today_buy_signals": today_new_buy_signals,
        "today_sell_signals": today_new_sell_signals,
        "today_partial_tp_signals": today_new_partial_tp_signals,
        "currency": "$"
    }
