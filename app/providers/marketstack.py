
import os
import requests
import pandas as pd
from datetime import datetime, timedelta

class MarketstackProvider:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("MARKETSTACK_APIKEY")
        self.base = "http://api.marketstack.com/v1"

    def fetch_time_series(self, symbol: str, market_code: str, days: int=90):
        # Marketstack uses symbol and exchange; this is a simple implementation using 'eod' endpoint
        if not self.api_key:
            # fallback: no API key -> return None
            return pd.DataFrame()
        end = datetime.utcnow().date()
        start = end - timedelta(days=days)
        params = {
            "access_key": self.api_key,
            "symbols": symbol,
            "date_from": start.isoformat(),
            "date_to": end.isoformat(),
            "limit": 1000
        }
        try:
            r = requests.get(self.base + "/eod", params=params, timeout=20)
            j = r.json()
            data = j.get("data", [])
            if not data:
                return pd.DataFrame()
            df = pd.DataFrame(data)
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date').sort_index()
            return df
        except Exception:
            return pd.DataFrame()
