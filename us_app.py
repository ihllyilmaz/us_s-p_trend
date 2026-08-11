from flask import Flask, render_template, request, jsonify
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from us_engine.backtester import run_us_backtest
from us_engine.data_loader import US_MEGA_CAPS, US_NASDAQ_100, US_SP500_500, US_SP500_LEADERS
from us_engine.telegram_notifier import send_us_telegram_message, format_us_telegram_report

app = Flask(__name__, template_folder="templates", static_folder="static")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/tickers', methods=['GET'])
def get_tickers():
    return jsonify({
        "us_sp500_leaders": US_SP500_LEADERS,
        "us_sp500_all": US_SP500_500,
        "us_nasdaq_100": US_NASDAQ_100,
        "us_mega_caps": US_MEGA_CAPS
    })

@app.route('/api/backtest', methods=['POST'])
def handle_backtest():
    try:
        data = request.json or {}
        
        universe = data.get('universe', 'US_SP500_LEADERS')
        strategy_mode = data.get('strategy_mode', 'LONG_TERM_GROWTH')
        tickers = data.get('tickers', US_SP500_LEADERS)
        start_date = data.get('start_date', '2023-01-01')
        end_date = data.get('end_date', '2026-08-08')
        initial_capital = float(data.get('initial_capital', 100000.0))
        risk_per_trade = float(data.get('risk_per_trade', 0.02))
        alloc_pct = float(data.get('alloc_pct', 0.33))
        stop_atr_mult = float(data.get('stop_atr_mult', 3.5))
        trailing_atr_mult = float(data.get('trailing_atr_mult', 4.0))
        volume_mult = float(data.get('volume_mult', 1.15))
        min_daily_volume_usd = float(data.get('min_daily_volume_usd', 5000000.0))
        
        use_sp500_filter = bool(data.get('use_sp500_filter', True))
        use_trend_template = bool(data.get('use_trend_template', True))
        use_rs_filter = bool(data.get('use_rs_filter', True))
        use_breakeven = bool(data.get('use_breakeven', False))
        use_partial_tp = bool(data.get('use_partial_tp', False))
        
        tp1_r_mult = float(data.get('tp1_r_mult', 2.0))
        tp1_pct = float(data.get('tp1_pct', 0.25))
        tp2_r_mult = float(data.get('tp2_r_mult', 4.0))
        tp2_pct = float(data.get('tp2_pct', 0.25))

        print(f"[US API] Running Engine mode={strategy_mode} for universe={universe}")
        
        results = run_us_backtest(
            tickers=tickers,
            universe=universe,
            strategy_mode=strategy_mode,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            risk_per_trade=risk_per_trade,
            alloc_pct=alloc_pct,
            stop_atr_mult=stop_atr_mult,
            trailing_atr_mult=trailing_atr_mult,
            volume_mult=volume_mult,
            min_daily_volume_usd=min_daily_volume_usd,
            use_sp500_filter=use_sp500_filter,
            use_trend_template=use_trend_template,
            use_rs_filter=use_rs_filter,
            use_breakeven=use_breakeven,
            use_partial_tp=use_partial_tp,
            tp1_r_mult=tp1_r_mult,
            tp1_pct=tp1_pct,
            tp2_r_mult=tp2_r_mult,
            tp2_pct=tp2_pct
        )
        
        return jsonify(results)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/telegram/send', methods=['POST'])
def send_telegram():
    try:
        data = request.json or {}
        strategy_mode = data.get('strategy_mode', 'LONG_TERM_GROWTH')
        results = data.get('results', {})
        
        title_map = {
            "LONG_TERM_GROWTH": "Uzun Vadeli Büyüme Portföyü",
            "LONG_TERM": "Monster Compounder Portföyü",
            "SWING_TRADING": "Kısa-Orta Vadeli Swing Trade"
        }
        title = title_map.get(strategy_mode, "Uzun Vadeli Büyüme Portföyü")
        
        if not results:
            results = run_us_backtest(universe="US_SP500_LEADERS", strategy_mode=strategy_mode)

        report = format_us_telegram_report(results, strategy_title=title)
        sent = send_us_telegram_message(report)
        
        if sent:
            return jsonify({"status": "success", "message": "Telegram bildirimi @Trend_ihy_bot üzerinden iletildi."})
        else:
            return jsonify({"status": "error", "message": "Telegram bildirimi gönderilemedi."}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("[Server] Starting US Stock Quantitative Platform on http://127.0.0.1:5055")
    app.run(host='127.0.0.1', port=5055, debug=True)
