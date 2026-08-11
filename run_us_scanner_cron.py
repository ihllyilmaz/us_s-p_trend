import os
import sys
import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from us_engine.backtester import run_us_backtest
from us_engine.telegram_notifier import send_us_telegram_message, format_us_telegram_report, load_chat_id

def get_tsi_time_str() -> str:
    """Calculates Turkey Time (TSİ / UTC+3) regardless of runner environment."""
    try:
        import pytz
        tsi_dt = datetime.datetime.now(pytz.timezone('Europe/Istanbul'))
    except Exception:
        # Fallback UTC+3
        tsi_dt = datetime.datetime.utcnow() + datetime.timedelta(hours=3)
    return tsi_dt.strftime("%Y-%m-%d %H:%M TSİ")

def run_daily_us_scan(scan_name: str = "7/24 Bulut ABD Taraması"):
    now_str = get_tsi_time_str()
    print(f"\n[US Cron Scanner] Running daily scan at {now_str}...")

    chat_id = os.environ.get('TELEGRAM_CHAT_ID') or load_chat_id() or "5695510635"

    try:
        results = run_us_backtest(
            universe="US_SP500_LEADERS",
            strategy_mode="LONG_TERM_GROWTH",
            start_date="2023-01-01",
            end_date=datetime.datetime.now().strftime("%Y-%m-%d"),
            initial_capital=100000.0
        )

        if "error" in results:
            err_msg = f"❌ <b>ABD Tarama Hatası:</b> {results['error']}"
            send_us_telegram_message(err_msg, chat_id=chat_id)
            return

        report = format_us_telegram_report(results, strategy_title=f"{scan_name} ({now_str})")
        sent = send_us_telegram_message(report, chat_id=chat_id)

        if sent:
            print(f"[{now_str}] Daily US Stock Telegram report successfully delivered to Telegram!")
        else:
            print(f"[{now_str}] Failed to deliver Telegram report.")

    except Exception as e:
        import traceback
        traceback.print_exc()
        send_us_telegram_message(f"❌ <b>ABD Tarama Hatası:</b> {e}", chat_id=chat_id)

if __name__ == '__main__':
    scan_type = sys.argv[1] if len(sys.argv) > 1 else "⚡ 7/24 Bulut ABD Taraması"
    run_daily_us_scan(scan_name=scan_type)
