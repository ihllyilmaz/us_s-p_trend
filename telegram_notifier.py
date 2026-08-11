import urllib.request
import urllib.parse
import json
import os
from typing import Dict, Any, Optional

TELEGRAM_BOT_TOKEN = "8769706494:AAEJMsLyUv-j-YZKcNPkMPIjoMB5MtFwxlI"
DEFAULT_CHAT_ID = "5695510635"
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "telegram_config.json")

def load_chat_id() -> str:
    """Loads saved chat_id or returns default."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('chat_id', DEFAULT_CHAT_ID)
        except Exception:
            pass
    return DEFAULT_CHAT_ID

def save_chat_id(chat_id: str):
    """Saves chat_id to json file."""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump({'chat_id': str(chat_id)}, f)
    except Exception as e:
        print(f"[US Telegram] Failed to save chat_id: {e}")

def send_us_telegram_message(text: str, chat_id: Optional[str] = None) -> bool:
    """Sends HTML formatted message to Telegram."""
    if not chat_id:
        chat_id = load_chat_id()

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req) as resp:
            res_data = json.loads(resp.read().decode('utf-8'))
            if res_data.get('ok'):
                print(f"[US Telegram] Message successfully sent to {chat_id}")
                return True
            else:
                print(f"[US Telegram] API error: {res_data}")
    except Exception as e:
        print(f"[US Telegram] Failed to send message: {e}")
    return False

def format_us_telegram_report(results: Dict[str, Any], strategy_title: str = "Uzun Vadeli Büyüme Portföyü") -> str:
    """Formats US Stock scan results into HTML for Telegram notification."""
    metrics = results.get('metrics', {})
    buy_signals = results.get('today_buy_signals', [])
    partial_tp_signals = results.get('today_partial_tp_signals', [])
    sell_signals = results.get('today_sell_signals', [])
    open_positions = results.get('open_positions', [])

    lines = []
    lines.append(f"🇺🇸 <b>WALL STREET ABD BORSASI RAPORU</b>")
    lines.append(f"🏛️ <b>Strateji:</b> {strategy_title}")
    lines.append(f"🎯 <b>Evren:</b> S&P 500 Büyüme Liderleri")
    lines.append(f"━━━━━━━━━━━━━━━━━━━━━━")

    # Metrics Summary
    final_eq = metrics.get('final_equity', 100000)
    net_ret = metrics.get('net_return_pct', 0.0)
    pf = metrics.get('profit_factor', 0.0)
    wr = metrics.get('win_rate_pct', 0.0)

    lines.append(f"💵 <b>Net USD Getirisi:</b> +%{net_ret}% (${final_eq:,.2f} USD)")
    lines.append(f"⚖️ <b>Profit Factor:</b> {pf} | <b>Win Rate:</b> %{wr}")
    lines.append(f"━━━━━━━━━━━━━━━━━━━━━━")

    # 1. NEW BUY SIGNALS
    lines.append(f"\n🟢 <b>YENİ AL SİNYALLERİ ({len(buy_signals)} Hisse)</b>")
    if buy_signals:
        for b in buy_signals:
            lines.append(f"• <b>{b['ticker']}</b> ➔ Giriş: ${b['entry_price']} | Adet: {b['shares']} | Stop: ${b['stop_price']}")
    else:
        lines.append("<i>Bugün yeni AL sinyali oluşmadı.</i>")

    # 2. PARTIAL TP SIGNALS
    if partial_tp_signals:
        lines.append(f"\n🪙 <b>KADEMELİ KÂR AL SİNYALLERİ ({len(partial_tp_signals)} Hisse)</b>")
        for tp in partial_tp_signals:
            lines.append(f"• <b>{tp['ticker']}</b> ➔ Kâr Al: ${tp['tp_exit_price']} | Realize Kâr: +${tp['realized_pnl']:,.2f} (+%{tp['realized_pnl_pct']}%)")

    # 3. EXIT SIGNALS
    lines.append(f"\n🔴 <b>SAT / ÇIKIŞ SİNYALLERİ ({len(sell_signals)} Hisse)</b>")
    if sell_signals:
        for s in sell_signals:
            pnl_icon = "🟩" if s.get('pnl', 0) >= 0 else "🟥"
            lines.append(f"• {pnl_icon} <b>{s['ticker']}</b> ➔ Çıkış: ${s['exit_price']} | PnL: ${s['pnl']:,.2f} ({s['exit_reason']})")
    else:
        lines.append("<i>Bugün SAT / Çıkış sinyali yok.</i>")

    # 4. ACTIVE OPEN POSITIONS
    lines.append(f"\n💼 <b>AKTİF UZUN VADELİ POZİSYONLAR ({len(open_positions)} Hisse)</b>")
    if open_positions:
        for pos in open_positions:
            pnl_val = pos.get('unrealized_pnl', 0)
            pnl_pct = pos.get('unrealized_pnl_pct', 0)
            pnl_icon = "🟩" if pnl_val >= 0 else "🟥"
            lines.append(f"• {pnl_icon} <b>{pos['ticker']}</b> | Güncel: ${pos['current_price']} | PnL: +${pnl_val:,.2f} (+%{pnl_pct}%) | Stop: ${pos['stop_price']}")
    else:
        lines.append("<i>Açık pozisyon bulunmuyor.</i>")

    lines.append(f"\n🤖 <i>@Trend_ihy_bot üzerinden otomatik iletilmiştir.</i>")
    return "\n".join(lines)
