import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

US_INDEX_TICKER = "^GSPC" # S&P 500

US_SP500_LEADERS = [
    "NVDA", "META", "MSFT", "AAPL", "AMZN", "GOOGL", "LLY", "AVGO", "TSLA",
    "COST", "AMD", "NFLX", "PLTR", "PANW", "SMCI", "QCOM", "NOW", "INTU",
    "CRM", "AMAT", "MU", "LRCX", "ADI", "KLAC", "SNPS", "CDNS", "ASML",
    "ISRG", "TXN", "ANET", "APP", "ORCL", "GE", "CAT", "DE", "HON", "UNH",
    "V", "MA", "AXP", "GS", "JPM", "MS", "BLK", "BRK-B", "SPGI", "MCO",
    "SCHW", "PG", "PM", "KO", "PEP", "MDLZ", "WMT", "TGT", "HD", "LOW",
    "ELV", "CI", "ABBV", "JNJ", "PFE", "MRK", "TMO", "DHR", "REGN", "VRTX",
    "MCK", "SYK", "BSX", "EW", "COP", "EOG", "SLB", "XOM", "CVX"
]

US_MEGA_CAPS = ["NVDA", "META", "MSFT", "AAPL", "AMZN", "GOOGL", "LLY", "AVGO", "TSLA", "COST", "PLTR", "NFLX"]

US_NASDAQ_100 = [
    "AAPL", "ABNB", "ADBE", "ADI", "ADP", "ADSK", "AEP", "AMAT", "AMD", "AMGN",
    "AMZN", "ANSS", "ASML", "AVGO", "BKR", "BIIB", "BKNG", "CDNS", "CEG", "CHTR",
    "CMCSA", "COST", "CPRT", "CSGP", "CSX", "CTAS", "CTSH", "DDOG", "DLTR", "DXCM",
    "EA", "EXC", "FANG", "FAST", "FTNT", "GEHC", "GILD", "GOOG", "GOOGL", "HON",
    "IDXX", "ILMN", "INTC", "INTU", "ISRG", "KDP", "KLAC", "KHC", "LRCX", "LULU",
    "MAR", "MCHP", "MDLZ", "MELI", "META", "MNST", "MRVL", "MSFT", "MU", "NFLX",
    "NVDA", "NXPI", "ODFL", "ORLY", "PANW", "PAYX", "PCAR", "PDD", "PEP", "PYPL",
    "QCOM", "REGN", "ROP", "ROST", "SBUX", "SMCI", "SNPS", "TEAM", "TMUS", "TSLA",
    "TXN", "VRSK", "VRTX", "WBD", "WDAY", "XEL", "ZS"
]

US_SP500_500 = [
    "MMM", "AOS", "ABT", "ABBV", "ACN", "ADBE", "AMD", "AES", "AFL", "A",
    "APD", "ABNB", "AKAM", "ALB", "ARE", "ALGN", "ALLE", "LNT", "ALL", "GOOGL",
    "GOOG", "MO", "AMZN", "AMCR", "AEE", "AEP", "AXP", "AIG", "AMT", "AWK",
    "AMP", "AME", "AMGN", "APH", "ADI", "ANSS", "AON", "APA", "AAPL", "AMAT",
    "APTV", "ACGL", "ADM", "ANET", "AJG", "AIZ", "T", "ATO", "ADSK", "ADP",
    "AZO", "AVB", "AVY", "AXON", "BKR", "BALL", "BAC", "BAX", "BDX", "BRK-B",
    "BBY", "TECH", "BIIB", "BLK", "BX", "BA", "BK", "BRO", "BF-B", "BLDR",
    "BG", "BXP", "CHRW", "CDNS", "CZR", "CPT", "CPB", "COF", "CAH", "KMX",
    "CCL", "CARR", "CTLT", "CAT", "CBOE", "CBRE", "CDW", "CE", "COR", "CNC",
    "CNP", "CF", "CRL", "SCHW", "CHTR", "CVX", "CMG", "CB", "CHD", "CI",
    "CINF", "CTAS", "CSCO", "C", "CFG", "CLX", "CME", "CMS", "KO", "CTSH",
    "CL", "CMCSA", "CAG", "COP", "ED", "STZ", "CEG", "COO", "CPRT", "GLW",
    "CPAY", "CTVA", "CSGP", "COST", "CTRA", "CCI", "CSX", "CMI", "CVS", "DHR",
    "DRI", "DVA", "DAY", "DECK", "DE", "DAL", "DVN", "DXCM", "FANG", "DLR",
    "DFS", "DG", "DLTR", "D", "DPZ", "DOV", "DOW", "DHI", "DTE", "DUK",
    "DD", "EMN", "ETN", "EBAY", "ECL", "EIX", "EW", "EA", "ELV", "EMR",
    "ENPH", "ETR", "EOG", "EPAM", "EQT", "EFX", "EQIX", "EQR", "ERIE", "ESS",
    "EL", "EG", "EVRG", "ES", "EXC", "EXPE", "EXPD", "EXR", "XOM", "FFIV",
    "FSLR", "FAST", "FRT", "FDX", "FIS", "FITB", "FSERV", "FMC", "F", "FTNT",
    "FTV", "FOXA", "FOX", "BEN", "FCX", "GRMN", "IT", "GE", "GEHC", "GEV",
    "GEN", "GNRC", "GD", "GIS", "GM", "GPC", "GILD", "GPN", "GL", "GS",
    "HAL", "HIG", "HAS", "HCA", "DOC", "PEAK", "HSIC", "HSY", "HES", "HPE",
    "HLT", "HOLX", "HD", "HON", "HRL", "HST", "HWM", "HPQ", "HUBB", "HUM",
    "HBAN", "HII", "IBM", "IEX", "IDXX", "ITW", "ILMN", "INCY", "IR", "PODD",
    "INTC", "ICE", "IFF", "IP", "IPG", "INTU", "ISRG", "IVZ", "INVH", "IQV",
    "IRM", "JBHT", "JBL", "JKHY", "J", "JNJ", "JCI", "JPM", "JNPR", "K",
    "KVUE", "KDP", "KEY", "KEYS", "KMB", "KIM", "KMI", "KLAC", "KNDI", "KKR",
    "KR", "LHX", "LH", "LRCX", "LW", "LVS", "LDOS", "LEN", "LLY", "LIN",
    "LYV", "LKQ", "LMT", "L", "LOW", "LULU", "LYB", "MTB", "MRO", "MPC",
    "MKTX", "MAR", "MMC", "MLM", "MAS", "MA", "MTCH", "MKC", "MCD", "MCK",
    "MDT", "MRK", "META", "MET", "MTD", "MGM", "MCHP", "MU", "MSFT", "MAA",
    "MRNA", "MHK", "TAP", "MDLZ", "MPWR", "MNST", "MCO", "MS", "MOS", "MSI",
    "MSCI", "NDAQ", "NTAP", "NFLX", "NEM", "NWSA", "NWS", "NEE", "NKE", "NI",
    "NDSN", "NSC", "NTRS", "NOC", "NCLH", "NRG", "NUE", "NVDA", "NVR", "NXPI",
    "ORLY", "OXY", "ODFL", "OMC", "ON", "OKE", "ORCL", "OTIS", "PCAR", "PKG",
    "PANW", "PH", "PAYX", "PAYC", "PYPL", "PNR", "PEP", "PFE", "PCG", "PM",
    "PSX", "PNW", "PNC", "POOL", "PPG", "PPL", "PFG", "PG", "PGR", "PLD",
    "PRU", "PEG", "PTC", "PSA", "PHM", "QRVO", "PWR", "QCOM", "DGX", "RL",
    "RJF", "RTX", "O", "REG", "REGN", "RF", "RSG", "RMD", "RVTY", "ROK",
    "ROL", "ROP", "ROST", "RCL", "SPGI", "CRM", "SBAC", "SLB", "STX", "SRE",
    "NOW", "SHW", "SPG", "SWKS", "SJM", "SNA", "SOLV", "SO", "LUV", "SWK",
    "SBUX", "STT", "STLD", "STE", "SYK", "SYF", "SNPS", "SYY", "TMUS", "TROW",
    "TTWO", "TPR", "TRGP", "TGT", "TEL", "TDY", "TFX", "TER", "TSLA", "TXN",
    "TXT", "TMO", "TJX", "TSCO", "TT", "TDG", "TRV", "TRMB", "TFC", "TYL",
    "TSN", "USB", "UDR", "ULTA", "UNP", "UAL", "UPS", "URI", "UNH", "UHS",
    "VLO", "VTR", "VRSN", "VRSK", "VZ", "VRTX", "VTRS", "VICI", "V", "VST",
    "VMC", "WRB", "GWW", "WAB", "WMT", "WBD", "WM", "WAT", "WEC", "WFC",
    "WELL", "WST", "WDC", "WRK", "WY", "WHR", "WMB", "WTW", "WYNN", "XEL",
    "XYL", "YUM", "ZBRA", "ZBH", "ZTS"
]

def calculate_us_indicators(df: pd.DataFrame, sp500_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Calculates Minervini Trend Template & Relative Strength vs S&P 500.
    """
    df = df.copy()
    close = df['Close']
    high = df['High']
    low = df['Low']
    vol = df['Volume']

    # Moving Averages
    df['SMA_20'] = close.rolling(window=20, min_periods=5).mean()
    df['SMA_50'] = close.rolling(window=50, min_periods=10).mean()
    df['SMA_150'] = close.rolling(window=150, min_periods=20).mean()
    df['SMA_200'] = close.rolling(window=200, min_periods=20).mean()
    df['EMA_21'] = close.ewm(span=21, adjust=False).mean()

    # 200 SMA Slope
    df['SMA_200_Slope'] = (df['SMA_200'] - df['SMA_200'].shift(10)) / df['SMA_200'].shift(10)

    # 52-Week High & Low
    df['Low_52w'] = low.rolling(window=252, min_periods=20).min()
    df['High_52w'] = high.rolling(window=252, min_periods=20).max()

    # Minervini Trend Template Conditions
    c1 = (close > df['SMA_150']) & (close > df['SMA_200'])
    c2 = df['SMA_150'] > df['SMA_200']
    c3 = df['SMA_200_Slope'].fillna(0.01) >= -0.01
    c4 = (df['SMA_50'] > df['SMA_150']) & (df['SMA_50'] > df['SMA_200'])
    c5 = close > df['SMA_50']

    df['Trend_Template_Passed'] = c1 & c2 & c4 & c5

    # ATR 14
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['ATR_14'] = tr.rolling(window=14, min_periods=3).mean().fillna(method='bfill')

    # RSI 14
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14, min_periods=3).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14, min_periods=3).mean()
    rs = gain / loss.replace(0, np.nan)
    df['RSI_14'] = (100 - (100 / (1 + rs))).fillna(50.0)

    # Volume SMA 20
    df['Volume_SMA_20'] = vol.rolling(window=20, min_periods=3).mean()

    # Relative Strength (RS) vs S&P 500 Index (^GSPC)
    if sp500_df is not None and not sp500_df.empty:
        stock_perf_3m = close.pct_change(63).fillna(0) # 3-month performance
        sp_perf_3m = sp500_df['Close'].reindex(df.index).pct_change(63).fillna(0)
        df['RS_Vs_SP500'] = stock_perf_3m - sp_perf_3m
    else:
        df['RS_Vs_SP500'] = 0.0

    return df

def fetch_us_stock_data(
    tickers: List[str] = None,
    start_date: str = "2023-01-01",
    end_date: str = "2026-08-08"
) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
    """
    Fetches US Stock data from start_date.
    """
    if not tickers:
        tickers = US_SP500_LEADERS

    all_tickers = list(set([US_INDEX_TICKER] + tickers))
    print(f"[US DataLoader] Fetching parallel data from {start_date} for {len(all_tickers)} US tickers...")

    stock_dfs: Dict[str, pd.DataFrame] = {}
    sp500_df = pd.DataFrame()

    try:
        raw = yf.download(
            all_tickers,
            start=start_date,
            end=end_date,
            group_by='ticker',
            auto_adjust=True,
            threads=True,
            progress=False
        )

        if not raw.empty:
            # First parse S&P 500 Index
            if US_INDEX_TICKER in raw.columns.levels[0]:
                sp500_df = raw[US_INDEX_TICKER].copy().dropna(subset=['Close'])
                if isinstance(sp500_df.columns, pd.MultiIndex):
                    sp500_df.columns = sp500_df.columns.get_level_values(-1)
                sp500_df['SMA_200'] = sp500_df['Close'].rolling(window=200, min_periods=20).mean()

            # Parse US stocks
            for ticker in tickers:
                if ticker not in raw.columns.levels[0]:
                    continue
                df = raw[ticker].copy().dropna(subset=['Close'])
                if df.empty or len(df) < 20:
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(-1)
                df = calculate_us_indicators(df, sp500_df)
                stock_dfs[ticker] = df

            print(f"[US DataLoader] Successfully loaded {len(stock_dfs)} US stock dataframes.")

    except Exception as e:
        print(f"[US DataLoader] Error downloading US stocks: {e}")

    return sp500_df, stock_dfs
