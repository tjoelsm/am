# LS Exchange API Integration

## Descripción

He integrado un proveedor completo para **LS Exchange (Bolsa de Valores de Lisboa)** en tu aplicación. Este permite obtener datos de precios de los diferentes mercados que operan en Euronext Lisbon.

## Endpoints Disponibles

### 1. Información del Mercado
```
GET /ls-exchange/market-info
```

**Respuesta:**
```json
{
  "market_code": "LS",
  "market_name": "Euronext Lisbon / LS Exchange",
  "country": "Portugal",
  "timezone": "WET",
  "trading_hours": "08:00 - 16:30",
  "currency": "EUR"
}
```

### 2. Símbolos Disponibles
```
GET /ls-exchange/symbols
```

**Respuesta:**
```json
{
  "market": "LS",
  "symbols": [
    "EDP",
    "EDPB",
    "BCP",
    "GALP",
    "BMFI",
    "CORTICEIRA",
    "JERÓNIMO",
    "PTI",
    "PHAROL"
  ]
}
```

### 3. Precio Actual
```
GET /ls-exchange/price/{symbol}
```

**Ejemplo:**
```
GET /ls-exchange/price/EDP
```

**Respuesta:**
```json
{
  "symbol": "EDP",
  "market": "LS",
  "date": "2025-12-12T15:30:00",
  "close": 9.45,
  "open": 9.38,
  "high": 9.48,
  "low": 9.35,
  "volume": 2500000
}
```

### 4. Datos Históricos
```
GET /ls-exchange/historical/{symbol}?days={days}
```

**Ejemplo:**
```
GET /ls-exchange/historical/GALP?days=30
```

**Respuesta:**
```json
{
  "symbol": "GALP",
  "market": "LS",
  "days": 30,
  "data": [
    {
      "date": "2025-11-12T00:00:00",
      "open": 14.25,
      "high": 14.50,
      "low": 14.20,
      "close": 14.35,
      "volume": 1500000
    },
    {
      "date": "2025-11-13T00:00:00",
      "open": 14.35,
      "high": 14.60,
      "low": 14.30,
      "close": 14.55,
      "volume": 1800000
    }
  ]
}
```

## Instalación

### Dependencias Requeridas

```bash
pip install requests pandas yfinance
```

Si ya tienes `requirements.txt`, puedes actualizar con:
```bash
pip install yfinance
```

### Variables de Entorno

Aunque el proveedor es funcional sin clave API, puedes opcional configurar:

```bash
# En tu archivo .env o props.env
LSEXCHANGE_APIKEY=tu_clave_api
```

## Métodos Disponibles

El proveedor `LSExchangeProvider` ofrece los siguientes métodos:

### `fetch_time_series(symbol, market_code="LS", days=90)`
Obtiene datos históricos OHLC (Open, High, Low, Close).

**Parámetros:**
- `symbol`: Código del activo (ej: "EDP", "BCP")
- `market_code`: Código de mercado (por defecto: "LS")
- `days`: Número de días históricos (por defecto: 90)

**Retorna:** pandas DataFrame con índice de fecha

### `fetch_current_price(symbol, market_code="LS")`
Obtiene el precio actual del activo.

**Retorna:** dict con los datos del precio actual o None

### `get_market_symbols()`
Obtiene la lista de símbolos disponibles.

### `get_market_info()`
Obtiene información del mercado LS Exchange.

## Uso Programático

```python
from app.providers.lsexchange import LSExchangeProvider

# Instanciar proveedor
provider = LSExchangeProvider()

# Obtener datos históricos
df = provider.fetch_time_series("EDP", days=90)
print(df.head())

# Obtener precio actual
price = provider.fetch_current_price("BCP")
print(price)

# Obtener información del mercado
info = provider.get_market_info()
print(info)

# Obtener símbolos disponibles
symbols = provider.get_market_symbols()
print(symbols)
```

## Fuentes de Datos

El proveedor utiliza múltiples fuentes de datos con fallback automático:

1. **Euronext API** - API oficial de Euronext (cuando está disponible)
2. **Yahoo Finance** - Datos con sufijo `.LS` para Lisbon Exchange

## Stocks Populares en LS Exchange

- **EDP** - EDP Renováveis (energia renovable)
- **EDPB** - EDP Energías de Portugal
- **BCP** - Banco Comercial Português
- **GALP** - Galp Energia
- **BMFI** - Banco Montepio
- **JERÓNIMO** - Jerónimo Martins

## Configuración Actual

Tu archivo `config/markets.json` ya tiene configurado:

```json
{
    "XLIS": {
        "name": "Euronext Lisbon",
        "provider": "leeway",
        "code": "LS"
    }
}
```

Puedes actualizar el provider a "lsexchange" si lo deseas:

```json
{
    "XLIS": {
        "name": "Euronext Lisbon",
        "provider": "lsexchange",
        "code": "LS"
    }
}
```

## Ejemplo de Uso con cURL

```bash
# Información del mercado
curl http://localhost:8000/ls-exchange/market-info

# Símbolos disponibles
curl http://localhost:8000/ls-exchange/symbols

# Precio actual de EDP
curl http://localhost:8000/ls-exchange/price/EDP

# Datos históricos de 30 días para GALP
curl http://localhost:8000/ls-exchange/historical/GALP?days=30
```

## Notas Importantes

- Los datos históricos incluyen hasta 90 días por defecto (configurable)
- El horario de trading es 08:00 - 16:30 (WET)
- Los precios están en EUR (Euro)
- El proveedor incluye manejo automático de errores y fallbacks
