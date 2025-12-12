
import requests
import os

class OpenFigiProvider:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("OPENFIGI_APIKEY")

    def map_isin(self, isin: str):
        # Si no hay API key, intentamos un mapeo mínimo: devolver ISIN como ticker (fallback)
        if not self.api_key:
            return {"ticker": isin, "market": None, "name": None}
        url = "https://api.openfigi.com/v3/mapping"
        headers = {"Content-Type": "text/json", "X-OPENFIGI-APIKEY": self.api_key}
        payload = [{"idType": "ID_ISIN", "idValue": isin}]
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=20)
            data = r.json()
            if isinstance(data, list) and len(data) > 0 and data[0].get("data"):
                d = data[0]["data"][0]
                return {
                    "ticker": d.get("ticker") or isin,
                    "market": d.get("exchCode") or d.get("mic"),
                    "name": d.get("name")
                }
        except Exception:
            pass
        return {"ticker": isin, "market": None, "name": None}
