#!/usr/bin/env python3
"""
Test script to query LS Exchange API by ISIN and symbol
Tests different markets and providers
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Add the app to the path
sys.path.insert(0, str(Path(__file__).parent))

from app.providers.lsexchange import LSExchangeProvider

# Popular stocks with ISIN from LS Exchange (Euronext Lisbon)
LS_STOCKS = {
    "EDP": {
        "name": "EDP - Energias de Portugal",
        "isin": "PTEDP0AM0009",
        "sector": "Energy"
    },
    "EDPB": {
        "name": "EDP",
        "isin": "PTEQNC0005006",
        "sector": "Energy"
    },
    "BCP": {
        "name": "Banco Comercial Português",
        "isin": "PTBCM0007006",
        "sector": "Banking"
    },
    "GALP": {
        "name": "Galp Energia",
        "isin": "PTGAL0AM0011",
        "sector": "Energy"
    },
    "JERÓNIMO": {
        "name": "Jerónimo Martins",
        "isin": "PTJMT0AE0006",
        "sector": "Retail"
    },
}

def print_header(text):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")

def test_market_info():
    """Test getting market information"""
    print_header("1. MARKET INFORMATION")
    
    try:
        provider = LSExchangeProvider()
        info = provider.get_market_info()
        print(json.dumps(info, indent=2))
        print("✅ Market info retrieved successfully")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

def test_available_symbols():
    """Test getting available symbols"""
    print_header("2. AVAILABLE SYMBOLS")
    
    try:
        provider = LSExchangeProvider()
        symbols = provider.get_market_symbols()
        print("Available symbols on LS Exchange:")
        for i, symbol in enumerate(symbols, 1):
            print(f"  {i}. {symbol}")
        print(f"\n✅ {len(symbols)} symbols retrieved successfully")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

def test_current_prices():
    """Test getting current prices for popular stocks"""
    print_header("3. CURRENT PRICES")
    
    provider = LSExchangeProvider()
    
    for symbol, info in LS_STOCKS.items():
        print(f"\n📊 {symbol} - {info['name']}")
        print(f"   ISIN: {info['isin']}")
        print(f"   Sector: {info['sector']}")
        
        try:
            price_data = provider.fetch_current_price(symbol)
            
            if price_data:
                print(f"   ✅ Price Data:")
                print(f"      Date: {price_data['date']}")
                print(f"      Close: €{price_data['close']:.2f}" if price_data['close'] else "      Close: N/A")
                print(f"      Open: €{price_data['open']:.2f}" if price_data['open'] else "      Open: N/A")
                print(f"      High: €{price_data['high']:.2f}" if price_data['high'] else "      High: N/A")
                print(f"      Low: €{price_data['low']:.2f}" if price_data['low'] else "      Low: N/A")
                print(f"      Volume: {price_data['volume']:,.0f}" if price_data['volume'] else "      Volume: N/A")
            else:
                print(f"   ⚠️  No price data available")
                
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")

def test_historical_data():
    """Test getting historical data"""
    print_header("4. HISTORICAL DATA (Last 7 Days)")
    
    provider = LSExchangeProvider()
    
    # Test with EDP
    symbol = "EDP"
    print(f"\nFetching historical data for {symbol}...\n")
    
    try:
        df = provider.fetch_time_series(symbol, days=7)
        
        if not df.empty:
            print(f"Retrieved {len(df)} trading days:")
            print(f"\n{'Date':<12} {'Open':<10} {'High':<10} {'Low':<10} {'Close':<10} {'Volume':<15}")
            print("-" * 70)
            
            for date, row in df.iterrows():
                date_str = date.strftime("%Y-%m-%d")
                open_val = row.get('open', row.get('Open', 'N/A'))
                high_val = row.get('high', row.get('High', 'N/A'))
                low_val = row.get('low', row.get('Low', 'N/A'))
                close_val = row.get('close', row.get('Close', 'N/A'))
                vol_val = row.get('volume', row.get('Volume', 'N/A'))
                
                if isinstance(open_val, (int, float)):
                    open_val = f"€{open_val:.2f}"
                if isinstance(high_val, (int, float)):
                    high_val = f"€{high_val:.2f}"
                if isinstance(low_val, (int, float)):
                    low_val = f"€{low_val:.2f}"
                if isinstance(close_val, (int, float)):
                    close_val = f"€{close_val:.2f}"
                if isinstance(vol_val, (int, float)):
                    vol_val = f"{vol_val:,.0f}"
                
                print(f"{date_str:<12} {str(open_val):<10} {str(high_val):<10} {str(low_val):<10} {str(close_val):<10} {str(vol_val):<15}")
            
            print(f"\n✅ Historical data retrieved successfully")
        else:
            print(f"⚠️  No historical data available")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")

def test_different_markets():
    """Test different markets from configuration"""
    print_header("5. DIFFERENT MARKETS")
    
    markets = ["XLIS", "XMAD", "XETR", "XPAR", "XNYS", "XTKS"]
    
    for market_code in markets:
        try:
            provider = LSExchangeProvider(market_code=market_code)
            market_info = provider.get_market_info()
            
            print(f"✅ {market_code} - {market_info.get('name', 'Unknown')}")
            print(f"   Country: {market_info.get('country', 'N/A')}")
            print(f"   Currency: {market_info.get('currency', 'N/A')}")
            print(f"   Trading Hours: {market_info.get('trading_hours', 'N/A')}\n")
            
        except Exception as e:
            print(f"⚠️  {market_code} - Error: {str(e)}\n")

def test_by_isin():
    """Test searching and displaying stocks by ISIN"""
    print_header("6. STOCKS BY ISIN (LS Exchange)")
    
    print("Popular stocks trading on LS Exchange:\n")
    print(f"{'Symbol':<10} {'ISIN':<20} {'Company Name':<35} {'Sector':<15}")
    print("-" * 80)
    
    for symbol, info in LS_STOCKS.items():
        print(f"{symbol:<10} {info['isin']:<20} {info['name']:<35} {info['sector']:<15}")
    
    print(f"\n✅ {len(LS_STOCKS)} stocks listed")

def main():
    """Run all tests"""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*58 + "║")
    print("║" + "  LS EXCHANGE API - TEST SUITE".center(58) + "║")
    print("║" + "  Tested at: {}".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")).ljust(58) + "║")
    print("║" + " "*58 + "║")
    print("╚" + "="*58 + "╝")
    
    try:
        # Run all tests
        test_market_info()
        test_available_symbols()
        test_by_isin()
        test_current_prices()
        test_historical_data()
        test_different_markets()
        
        print_header("✅ ALL TESTS COMPLETED")
        print("Tests finished successfully!\n")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
