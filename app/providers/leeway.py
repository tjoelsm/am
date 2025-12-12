
import os
import requests
import pandas as pd
from datetime import datetime, timedelta

class LeewayProvider:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("LEEWAY_APIKEY")
        self.base = "https://api.leeway.tech/data"

    def fetch_time_series(self, symbol: str, market_code: str, days: int=90):
        # Example endpoint - adapt según la documentación de Leeway
        if not self.api_key:
            return pd.DataFrame()
        end = datetime.utcnow().date()
        start = end - timedelta(days=days)
        # El endpoint real puede variar; aquí mostramos un ejemplo conceptual
        url = f"{self.base}/timeseries"
        params = {
            "symbol": symbol,
            "market": market_code,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        headers = {"x-api-key": self.api_key}
        try:
            r = requests.get(url, params=params, headers=headers, timeout=20)
            j = r.json()
            data = j.get("data", [])
            if not data:
                return pd.DataFrame()
            df = pd.DataFrame(data)
            # Se espera campos date, open, high, low, close, volume
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date').sort_index()
            return df
        except Exception:
            return pd.DataFrame()
