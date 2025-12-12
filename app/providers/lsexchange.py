import os
import json
import requests
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

class LSExchangeProvider:
    """
    Provider for LS Exchange (Bolsa de Valores de Lisboa / Euronext Lisbon)
    Uses Euronext's public API to fetch market data
    """
    
    def __init__(self, api_key=None, config_path=None, market_code="XLIS"):
        self.api_key = api_key or os.getenv("LSEXCHANGE_APIKEY")
        self.market_code_key = market_code
        
        # Load configuration from markets.json
        if config_path is None:
            # Try to find markets.json in config directory
            config_path = Path(__file__).parent.parent.parent / "config" / "markets.json"
        else:
            config_path = Path(config_path)
        
        self.config = self._load_config(config_path)
        
        # Get market configuration
        market_config = self.config.get(market_code, {})
        if not market_config:
            raise ValueError(f"Market configuration '{market_code}' not found in config file")
        
        self.market_info = market_config
        
        # Get API configuration from market config
        api_config = market_config.get("api", {})
        if not api_config:
            raise ValueError(f"API configuration not found for market '{market_code}'")
        
        self.base_url = api_config["base_url"]
        self.timeout = api_config.get("timeout", 10)
        self.fallback = api_config.get("fallback", "yfinance")
        self.market_code = market_config["code"]
        
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    
    def _load_config(self, config_path):
        """Load configuration from markets.json"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load config from {config_path}: {str(e)}")
            return {
                "XLIS": {
                    "name": "Euronext Lisbon",
                    "code": "LS",
                    "provider": "lsexchange",
                    "country": "Portugal",
                    "timezone": "WET",
                    "currency": "EUR",
                    "trading_hours": "08:00 - 16:30",
                    "api": {
                        "base_url": "https://www.euronext.com/en/api",
                        "timeout": 10,
                        "fallback": "yfinance"
                    }
                }
            }

    def fetch_time_series(self, symbol: str, market_code: str = None, days: int = 90):
        """
        Fetch historical price data for a symbol from LS Exchange
        
        Args:
            symbol: Stock symbol (e.g., 'EDP', 'BCP', 'GALP')
            market_code: Market code (default: 'LS' for Lisbon)
            days: Number of days of historical data (default: 90)
            
        Returns:
            pandas DataFrame with OHLC data indexed by date
        """
        if market_code is None:
            market_code = self.market_code
            
        try:
            # Method 1: Try Euronext REST API
            df = self._fetch_from_euronext_api(symbol, market_code, days)
            if not df.empty:
                return df
                
            # Method 2: Fallback to Yahoo Finance for LS Exchange stocks
            return self._fetch_from_yahoo_finance(symbol, market_code, days)
            
        except Exception as e:
            print(f"Error fetching data for {symbol}: {str(e)}")
            return pd.DataFrame()

    def _fetch_from_euronext_api(self, symbol: str, market_code: str, days: int):
        """
        Fetch data from Euronext public API
        Note: This endpoint may require authentication for real-time data
        """
        try:
            # Euronext search endpoint
            search_url = f"{self.base_url}/search/instruments"
            params = {
                "query": symbol,
                "limit": 10
            }
            
            response = self.session.get(search_url, params=params, timeout=self.timeout)
            if response.status_code != 200:
                return pd.DataFrame()
                
            data = response.json()
            instruments = data.get("instruments", [])
            
            if not instruments:
                return pd.DataFrame()
            
            # Find the instrument matching our symbol and market
            instrument = None
            for inst in instruments:
                if inst.get("code") == symbol and market_code.upper() in inst.get("mics", []):
                    instrument = inst
                    break
            
            if not instrument:
                return pd.DataFrame()
            
            isin = instrument.get("isin")
            if not isin:
                return pd.DataFrame()
            
            # Fetch historical data
            end = datetime.utcnow().date()
            start = end - timedelta(days=days)
            
            history_url = f"{self.base_url}/history/{isin}"
            params = {
                "startDate": start.isoformat(),
                "endDate": end.isoformat()
            }
            
            response = self.session.get(history_url, params=params, timeout=self.timeout)
            if response.status_code != 200:
                return pd.DataFrame()
            
            data = response.json()
            prices = data.get("prices", [])
            
            if not prices:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(prices)
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date').sort_index()
            
            return df
            
        except Exception:
            return pd.DataFrame()

    def _fetch_from_yahoo_finance(self, symbol: str, market_code: str, days: int):
        """
        Fallback method using Yahoo Finance for LS Exchange stocks
        Append .LS suffix for Lisbon exchange stocks
        """
        try:
            import yfinance as yf
        except ImportError:
            return pd.DataFrame()
        
        try:
            # Yahoo Finance uses .LS suffix for Lisbon stocks
            if not symbol.endswith(".LS"):
                yahoo_symbol = f"{symbol}.LS"
            else:
                yahoo_symbol = symbol
            
            end = datetime.utcnow().date()
            start = end - timedelta(days=days)
            
            df = yf.download(yahoo_symbol, start=start, end=end, progress=False)
            
            if df.empty:
                return pd.DataFrame()
            
            # Normalize column names
            df.columns = [col.lower() for col in df.columns]
            
            return df
            
        except Exception:
            return pd.DataFrame()

    def fetch_current_price(self, symbol: str, market_code: str = None):
        """
        Fetch current price for a symbol
        
        Args:
            symbol: Stock symbol
            market_code: Market code (default: 'LS')
            
        Returns:
            dict with current price data or None
        """
        if market_code is None:
            market_code = self.market_code
        
        try:
            # Try to fetch latest data
            df = self.fetch_time_series(symbol, market_code, days=1)
            
            if df.empty:
                return None
            
            latest = df.iloc[-1]
            return {
                "symbol": symbol,
                "market": market_code,
                "date": df.index[-1].isoformat(),
                "close": float(latest.get('close', latest.get('Close'))) if 'close' in latest or 'Close' in latest else None,
                "open": float(latest.get('open', latest.get('Open'))) if 'open' in latest or 'Open' in latest else None,
                "high": float(latest.get('high', latest.get('High'))) if 'high' in latest or 'High' in latest else None,
                "low": float(latest.get('low', latest.get('Low'))) if 'low' in latest or 'Low' in latest else None,
                "volume": float(latest.get('volume', latest.get('Volume'))) if 'volume' in latest or 'Volume' in latest else None,
            }
            
        except Exception as e:
            print(f"Error fetching current price for {symbol}: {str(e)}")
            return None

    def get_market_symbols(self):
        """
        Get list of available symbols in LS Exchange
        Returns popular stocks traded on Euronext Lisbon
        """
        return [
            "EDP",      # EDP Renováveis
            "EDPB",     # EDP
            "BCP",      # Banco Comercial Português
            "GALP",     # Galp Energia
            "BMFI",     # Banco Montepio
            "CORTICEIRA", # Corticeira Amorim
            "JERÓNIMO",   # Jerónimo Martins
            "PTI",      # Portugal Telecom
            "PHAROL",   # Pharol
        ]

    def get_market_info(self):
        """
        Get information about LS Exchange market from configuration
        """
        return self.market_info

    def fetch_time_series_by_isin(self, isin: str, days: int = 90):
        """
        Fetch historical price data using ISIN directly (bypass symbol search)
        """
        try:
            end = datetime.utcnow().date()
            start = end - timedelta(days=days)

            history_url = f"{self.base_url}/history/{isin}"
            params = {
                "startDate": start.isoformat(),
                "endDate": end.isoformat()
            }

            response = self.session.get(history_url, params=params, timeout=self.timeout)
            if response.status_code != 200:
                return pd.DataFrame()

            data = response.json()
            prices = data.get("prices", [])
            if not prices:
                return pd.DataFrame()

            df = pd.DataFrame(prices)
            df['date'] = pd.to_datetime(df['date'])
            df = df.set_index('date').sort_index()
            return df

        except Exception:
            return pd.DataFrame()

    def fetch_daily_by_isin(self, isin: str):
        """
        Fetch latest daily summary for a given ISIN
        Returns a dict similar to fetch_current_price output or None
        """
        try:
            df = self.fetch_time_series_by_isin(isin, days=7)
            if df.empty:
                return None

            latest = df.iloc[-1]
            return {
                "isin": isin,
                "date": df.index[-1].isoformat(),
                "open": float(latest.get('open', latest.get('Open'))) if 'open' in latest or 'Open' in latest else None,
                "high": float(latest.get('high', latest.get('High'))) if 'high' in latest or 'High' in latest else None,
                "low": float(latest.get('low', latest.get('Low'))) if 'low' in latest or 'Low' in latest else None,
                "close": float(latest.get('close', latest.get('Close'))) if 'close' in latest or 'Close' in latest else None,
                "volume": float(latest.get('volume', latest.get('Volume'))) if 'volume' in latest or 'Volume' in latest else None,
            }
        except Exception:
            return None
