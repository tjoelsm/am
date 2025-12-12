
import datetime
from .providers.openfigi import OpenFigiProvider
from .providers.marketstack import MarketstackProvider
from .providers.leeway import LeewayProvider
from .providers.newsapi import NewsAPIProvider
from .sentiment import simple_sentiment
import pandas as pd
import numpy as np

class Agent:
    def __init__(self, openfigi_key=None, marketstack_key=None, leeway_key=None, newsapi_key=None):
        self.openfigi = OpenFigiProvider(api_key=openfigi_key)
        self.providers = {
            "marketstack": MarketstackProvider(api_key=marketstack_key),
            "leeway": LeewayProvider(api_key=leeway_key)
        }
        self.news = NewsAPIProvider(api_key=newsapi_key)

    def _select_provider_for_market(self, market_code: str):
        # Simple selection rule: prefer leeway for "LS" (Euronext Lisbon), otherwise marketstack
        if market_code and market_code.upper() in ["LS", "XLIS", "XLIS"]:
            return self.providers.get("leeway")
        return self.providers.get("marketstack")

    def generate_report(self, isin: str) -> str:
        # 1) Map ISIN -> ticker + market
        mapping = self.openfigi.map_isin(isin)
        if not mapping or "ticker" not in mapping:
            raise ValueError("No se pudo mapear el ISIN a un ticker/mercado. Revisa la clave de OpenFIGI y la cobertura.")
        ticker = mapping["ticker"]
        market = mapping.get("market", mapping.get("exchange", None))

        provider = self._select_provider_for_market(market)
        if provider is None:
            raise ValueError(f"No hay proveedor configurado para el mercado {market}")

        # 2) Fetch market data (historical)
        market_data = provider.fetch_time_series(ticker, market)
        if market_data is None or market_data.empty:
            raise ValueError(f"No se pudieron obtener datos de mercado para {ticker} en {market}")

        # 3) Compute technicals
        hist = market_data.copy()
        hist = hist.sort_index()
        hist["Close"] = hist["close"]
        hist["SMA10"] = hist["Close"].rolling(10).mean()
        hist["SMA50"] = hist["Close"].rolling(50).mean()
        last = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) >= 2 else last
        change_pct = (last["Close"] - prev["Close"]) / prev["Close"] * 100 if prev["Close"] != 0 else 0.0
        sma_trend = None
        if not pd.isna(last.get("SMA10")) and not pd.isna(last.get("SMA50")):
            sma_trend = "alcista" if last["SMA10"] > last["SMA50"] else "bajista"
        vol30 = hist["Close"].pct_change().rolling(30).std().iloc[-1] if len(hist) >= 30 else None

        # 4) News + sentiment
        articles = self.news.fetch(ticker)
        sentiment_score = simple_sentiment(articles)

        # 5) Decision heuristic
        score = 0.0
        score += sentiment_score * 2.0
        if sma_trend == "alcista":
            score += 1.0
        elif sma_trend == "bajista":
            score -= 1.0
        if change_pct > 1.0:
            score += 0.5
        elif change_pct < -1.0:
            score -= 0.5
        if vol30 and vol30 > 0.05:
            score -= 0.5

        decision = "Mantener"
        if score >= 1.0:
            decision = "Comprar"
        elif score <= -1.0:
            decision = "Vender"

        # 6) Build report text (spanish)
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        report = []
        report.append(f"Informe diario — ISIN {isin} (Ticker {ticker})")
        report.append(f"Fecha: {now}")
        report.append("")
        report.append("Resumen ejecutivo:")
        report.append(f"- Precio cierre: {last['Close']:.2f} (variación diaria: {change_pct:.2f}%)")
        report.append(f"- Recomendación: {decision}")
        report.append(f"- Motivo breve: puntuación {score:.2f} (sentimiento {sentiment_score:.2f}, tendencia {sma_trend})")
        report.append("")
        report.append("Métricas clave:")
        report.append(f"- SMA10: {last.get('SMA10'):.2f} | SMA50: {last.get('SMA50'):.2f} | Tendencia: {sma_trend}")
        report.append(f"- Volatilidad 30d: {vol30:.4f}" if vol30 is not None else "- Volatilidad 30d: N/A")
        report.append("")
        report.append("Noticias relevantes (top 5):")
        for a in articles[:5]:
            published = a.get("publishedAt","")[:19].replace("T"," ") if a.get("publishedAt") else ""
            report.append(f"- {published} | {a.get('source')} | {a.get('title')} ({a.get('url')})")
        report.append("")
        report.append("Nota: informe automatizado orientativo. No es asesoramiento financiero.")
        return "\n".join(report)
