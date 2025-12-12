
from fastapi import FastAPI, HTTPException
from .agent import Agent
from .providers.lsexchange import LSExchangeProvider
from .providers.marketstack import MarketstackProvider
from .providers.openfigi import OpenFigiProvider
import os
import json
from pathlib import Path

app = FastAPI(title="Agente de Mercados - API")

# Load configuration
config_path = Path(__file__).parent.parent / "config" / "markets.json"

# Instantiate agent with config from env or defaults
agent = Agent(
    openfigi_key=os.getenv("OPENFIGI_APIKEY"),
    marketstack_key=os.getenv("MARKETSTACK_APIKEY"),
    leeway_key=os.getenv("LEEWAY_APIKEY"),
    newsapi_key=os.getenv("NEWSAPI_KEY"),
)

# Instantiate LS Exchange provider
ls_exchange = LSExchangeProvider(api_key=os.getenv("LSEXCHANGE_APIKEY"), config_path=str(config_path))


def _get_provider_for_market(market_code: str):
    """Return an instantiated provider for the given market_code based on config"""
    # load config
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
    except Exception:
        cfg = {}

    market_cfg = cfg.get(market_code, {})
    provider_name = market_cfg.get('provider', 'lsexchange')

    if provider_name == 'marketstack':
        return MarketstackProvider(api_key=os.getenv('MARKETSTACK_APIKEY'))
    if provider_name == 'lsexchange':
        return LSExchangeProvider(api_key=os.getenv('LSEXCHANGE_APIKEY'), config_path=str(config_path), market_code=market_code)

    # fallback
    return LSExchangeProvider(api_key=os.getenv('LSEXCHANGE_APIKEY'), config_path=str(config_path), market_code=market_code)


def detect_market_from_isin(isin: str):
    """Detect market key from ISIN country code using config/markets.json"""
    cc = isin[:2].upper()
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
    except Exception:
        return None

    for market_key, market_cfg in cfg.items():
        if isinstance(market_cfg, dict):
            if market_cfg.get('country_code', '').upper() == cc:
                return market_key
    return None

@app.get("/report/{isin}")
def report(isin: str):
    try:
        rep = agent.generate_report(isin)
        return {"isin": isin, "report": rep}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ls-exchange/market-info")
def ls_exchange_market_info():
    """Get information about LS Exchange market"""
    return ls_exchange.get_market_info()

@app.get("/ls-exchange/symbols")
def ls_exchange_symbols():
    """Get available symbols in LS Exchange"""
    return {
        "market": "LS",
        "symbols": ls_exchange.get_market_symbols()
    }

@app.get("/ls-exchange/price/{symbol}")
def ls_exchange_current_price(symbol: str):
    """Get current price for a symbol in LS Exchange"""
    try:
        price_data = ls_exchange.fetch_current_price(symbol, market_code="LS")
        if price_data is None:
            raise HTTPException(status_code=404, detail=f"Could not fetch price for {symbol}")
        return price_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/ls-exchange/historical/{symbol}")
def ls_exchange_historical(symbol: str, days: int = 90):
    """Get historical price data for a symbol in LS Exchange"""
    try:
        df = ls_exchange.fetch_time_series(symbol, market_code="LS", days=days)
        if df.empty:
            raise HTTPException(status_code=404, detail=f"No data found for {symbol}")
        
        # Convert DataFrame to JSON
        data = []
        for date, row in df.iterrows():
            data.append({
                "date": date.isoformat(),
                "open": float(row.get('open', row.get('Open'))),
                "high": float(row.get('high', row.get('High'))),
                "low": float(row.get('low', row.get('Low'))),
                "close": float(row.get('close', row.get('Close'))),
                "volume": float(row.get('volume', row.get('Volume', 0)))
            })
        
        return {
            "symbol": symbol,
            "market": "LS",
            "days": days,
            "data": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ls-exchange/price-by-isin/{isin}")
def ls_exchange_price_by_isin(isin: str, market: str = None):
    """Get current/daily price for an instrument by ISIN.
    Optional query param `market` (e.g. XLIS, XMAD, XNYS) forces the market/provider to use.
    If not provided, the endpoint will try to detect market from ISIN prefix.
    """
    try:
        provider = ls_exchange

        # If explicit market provided, instantiate provider for that market
        if market:
            try:
                provider = LSExchangeProvider(api_key=os.getenv("LSEXCHANGE_APIKEY"), config_path=str(config_path), market_code=market)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid market '{market}': {str(e)}")
        else:
            # Detect market from ISIN using config
            detected = detect_market_from_isin(isin)
            if detected and detected != ls_exchange.market_code_key:
                try:
                    provider = LSExchangeProvider(api_key=os.getenv("LSEXCHANGE_APIKEY"), config_path=str(config_path), market_code=detected)
                except Exception:
                    provider = ls_exchange

        # If provider supports fetch_daily_by_isin use it
        if hasattr(provider, 'fetch_daily_by_isin'):
            price = provider.fetch_daily_by_isin(isin)
            if price is None:
                raise HTTPException(status_code=404, detail=f"No data for ISIN {isin} (tried market: {provider.market_code_key})")
            return price

        # Otherwise try to map ISIN -> ticker using OpenFIGI and fetch via provider
        ofp = OpenFigiProvider(api_key=os.getenv('OPENFIGI_APIKEY'))
        mapping = ofp.map_isin(isin)
        ticker = mapping.get('ticker')
        if not ticker:
            raise HTTPException(status_code=404, detail=f"Could not map ISIN {isin} to ticker")

        # Marketstack provider expects symbol and market code; try to fetch recent data
        if isinstance(provider, MarketstackProvider):
            df = provider.fetch_time_series(ticker, market_code=provider.market_code if hasattr(provider, 'market_code') else market_code, days=7)
            if df.empty:
                raise HTTPException(status_code=404, detail=f"No market data for mapped ticker {ticker} from ISIN {isin}")
            latest = df.iloc[-1]
            return {
                "isin": isin,
                "ticker": ticker,
                "date": df.index[-1].isoformat(),
                "open": float(latest.get('open', latest.get('Open'))) if 'open' in latest or 'Open' in latest else None,
                "high": float(latest.get('high', latest.get('High'))) if 'high' in latest or 'High' in latest else None,
                "low": float(latest.get('low', latest.get('Low'))) if 'low' in latest or 'Low' in latest else None,
                "close": float(latest.get('close', latest.get('Close'))) if 'close' in latest or 'Close' in latest else None,
                "volume": float(latest.get('volume', latest.get('Volume'))) if 'volume' in latest or 'Volume' in latest else None,
            }

        raise HTTPException(status_code=404, detail=f"Provider for market could not return data for ISIN {isin}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ls-exchange/historical-by-isin/{isin}")
def ls_exchange_historical_by_isin(isin: str, days: int = 90, market: str = None):
    """Get historical price data for an instrument by ISIN.
    Optional `market` query param to force market/provider.
    """
    try:
        provider = ls_exchange
        if market:
            try:
                provider = LSExchangeProvider(api_key=os.getenv("LSEXCHANGE_APIKEY"), config_path=str(config_path), market_code=market)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Invalid market '{market}': {str(e)}")
        else:
            # Detect market from ISIN using config
            detected = detect_market_from_isin(isin)
            if detected and detected != ls_exchange.market_code_key:
                try:
                    provider = LSExchangeProvider(api_key=os.getenv("LSEXCHANGE_APIKEY"), config_path=str(config_path), market_code=detected)
                except Exception:
                    provider = ls_exchange

        # If provider supports fetching by ISIN directly
        if hasattr(provider, 'fetch_time_series_by_isin'):
            df = provider.fetch_time_series_by_isin(isin, days=days)
        else:
            # Map ISIN -> ticker via OpenFIGI then fetch time series via provider
            ofp = OpenFigiProvider(api_key=os.getenv('OPENFIGI_APIKEY'))
            mapping = ofp.map_isin(isin)
            ticker = mapping.get('ticker')
            if not ticker:
                raise HTTPException(status_code=404, detail=f"Could not map ISIN {isin} to ticker")
            if isinstance(provider, MarketstackProvider):
                df = provider.fetch_time_series(ticker, market_code=provider.market_code if hasattr(provider, 'market_code') else market_code, days=days)
            else:
                # try generic symbol-based fetch_time_series
                if hasattr(provider, 'fetch_time_series'):
                    df = provider.fetch_time_series(ticker, market_code=provider.market_code if hasattr(provider, 'market_code') else market_code, days=days)
                else:
                    raise HTTPException(status_code=404, detail=f"Provider for market cannot fetch historical data for ISIN {isin}")

        if df.empty:
            raise HTTPException(status_code=404, detail=f"No historical data for ISIN {isin} (tried market: {provider.market_code_key if hasattr(provider, 'market_code_key') else market})")

        data = []
        for date, row in df.iterrows():
            data.append({
                "date": date.isoformat(),
                "open": float(row.get('open', row.get('Open'))) if ('open' in row or 'Open' in row) else None,
                "high": float(row.get('high', row.get('High'))) if ('high' in row or 'High' in row) else None,
                "low": float(row.get('low', row.get('Low'))) if ('low' in row or 'Low' in row) else None,
                "close": float(row.get('close', row.get('Close'))) if ('close' in row or 'Close' in row) else None,
                "volume": float(row.get('volume', row.get('Volume', 0))) if ('volume' in row or 'Volume' in row) else None
            })

        return {
            "isin": isin,
            "market": provider.market_code_key,
            "days": days,
            "data": data
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/ls-exchange/map-isin/{isin}")
def map_isin(isin: str):
    """Map an ISIN to ticker/market using OpenFIGI and test provider data availability."""
    try:
        ofp = OpenFigiProvider(api_key=os.getenv('OPENFIGI_APIKEY'))
        mapping = ofp.map_isin(isin)

        result = {"mapping": mapping}

        ticker = mapping.get('ticker')
        mapped_market = mapping.get('market')

        # Try detected market from ISIN prefix if OpenFIGI didn't return market
        if not mapped_market:
            cc = isin[:2].upper()
            detect_map = {
                'PT': 'XLIS', 'ES': 'XMAD', 'DE': 'XETR', 'FR': 'XPAR', 'NL': 'XAMS',
                'BE': 'XBRU', 'IT': 'XMIL', 'CH': 'XSWX', 'AT': 'XWBO', 'SE': 'XSTO',
                'DK': 'XCSE', 'FI': 'XHEL', 'NO': 'XOSL', 'IL': 'XTAE', 'TR': 'XIST',
                'GB': 'XLON', 'US': 'XNYS', 'JP': 'XTKS'
            }
            mapped_market = detect_map.get(cc)

        result['detected_market'] = mapped_market

        # If we have a ticker, try to fetch a small sample via provider
        if ticker:
            try:
                prov = _get_provider_for_market(mapped_market) if mapped_market else ls_exchange
                # prefer symbol-based fetch_time_series
                if hasattr(prov, 'fetch_time_series'):
                    df = prov.fetch_time_series(ticker, market_code=prov.market_code if hasattr(prov, 'market_code') else mapped_market, days=7)
                    if not df.empty:
                        latest = df.iloc[-1]
                        result['sample'] = {
                            'ticker': ticker,
                            'latest_date': df.index[-1].isoformat(),
                            'close': float(latest.get('close', latest.get('Close'))) if 'close' in latest or 'Close' in latest else None
                        }
                    else:
                        result['sample'] = {'note': 'no market data returned for mapped ticker'}
                else:
                    result['sample'] = {'note': 'provider has no symbol fetch method'}
            except Exception as e:
                result['sample'] = {'error': str(e)}

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
