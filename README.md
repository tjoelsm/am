
# Agente de Mercados - Versión completa (lista para Render)

Esta aplicación es un agente que, partiendo de un ISIN, obtiene:
- Mapeo ISIN -> ticker/mercado (OpenFIGI)
- Datos de mercado (Marketstack / Leeway adapters)
- Noticias (NewsAPI)
- Sentimiento simple y señales técnicas (SMA10/SMA50)
- Informe diario con recomendación (Comprar/Mantener/Vender)

## Ficheros relevantes
- app/main.py: servidor FastAPI
- app/agent.py: lógica principal del agente
- app/providers/: adaptadores de datos (openfigi, marketstack, leeway, newsapi)
- app/sentiment.py: heurística simple de sentimiento

## Variables de entorno (recomendado usar .env)
- OPENFIGI_APIKEY (opcional pero recomendado)
- MARKETSTACK_APIKEY (opcional)
- LEEWAY_APIKEY (opcional)
- NEWSAPI_KEY (opcional)

## Ejecutar localmente
1. Crear entorno virtual:
   python -m venv venv
2. Activar:
   source venv/bin/activate   (Linux/Mac)
   venv\Scripts\activate    (Windows)
3. Instalar dependencias:
   pip install -r requirements.txt
4. Crear un .env con tus claves (opcional):
   OPENFIGI_APIKEY=...
   MARKETSTACK_APIKEY=...
   LEEWAY_APIKEY=...
   NEWSAPI_KEY=...
5. Ejecutar:
   uvicorn app.main:app --reload

## Endpoint
GET /report/{ISIN}
Ejemplo: http://127.0.0.1:8000/report/ES0000000000

## Subir a Render
1. Crea un repositorio en GitHub y sube este proyecto.
2. En Render, crea un nuevo **Web Service**.
3. Conecta el repositorio y configura:
   - Branch: main (o el que uses)
   - Environment: Python 3
   - Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
4. En "Environment" añade las variables de entorno (OPENFIGI_APIKEY, MARKETSTACK_APIKEY, etc.)
5. Deploy. Render instalará dependencias desde requirements.txt.

## Añadir más mercados
- Añade un nuevo adaptador en `app/providers/` siguiendo la estructura de `leeway.py`.
- Modifica `_select_provider_for_market` en `app/agent.py` para mapear el `market_code` al proveedor deseado.
- Opcional: crea `config/markets.json` para mapear códigos MIC / exchange a proveedores automáticamente.

## Notas y mejoras
- El mapeo OpenFIGI necesita clave para funcionar correctamente.
- La heurística de sentimiento es básica; para producción usa modelos HuggingFace o servicios especializados.
- Añade tests y backtesting de la heurística antes de usar en producción.

## ejecutar aplicacion
 - python -m venv venv ()
 - Activa el entorno: venv\Scripts\Activate.ps1
   > Si te sale error de “execution policy”:
      Ejecuta esto: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
      Después vuelve a activar: venv\Scripts\Activate.ps1
 - Verás que el prompt cambia a: "(venv) PS C:\path\to\project>"
 - Con el entorno virtual activado, installar credenciales: pip install -r requirements.txt
 - Ejecutar el servidor local: uvicorn app.main:app --reload
   > Si no funciona, puede ser porque Uvicorn no esté en PATH. Puedes ejecutarlo así: python -m uvicorn app.main:app --reload
 - http://127.0.0.1:8000/report/ES0000000000

## obtener las claves par acada market:
Breve plan: te explico dónde conseguir cada clave, cómo guardarla y un par de comandos de prueba.

OpenFIGI (recomendado para mapear ISIN→ticker)

Ir a https://www.openfigi.com/ → Sign up → Dashboard → Generate API key.
Prueba rápida (reemplaza TU_OPENFIGI_KEY):
curl -s -X POST https://api.openfigi.com/v3/mapping -H "Content-Type: text/json" -H "X-OPENFIGI-APIKEY: TU_OPENFIGI_KEY" -d '[{"idType":"ID_ISIN","idValue":"ES0178430E18"}]'
Respuesta JSON mostrará ticker, exchCode/mic, name si existe.
Marketstack (datos de mercado / EOD)

Ir a https://marketstack.com/ → Crear cuenta → Dashboard → Copiar access_key.
Prueba rápida (reemplaza TU_MARKETSTACK_KEY y SYMBOL):
curl "http://api.marketstack.com/v1/eod?access_key=TU_MARKETSTACK_KEY&symbols=SYMBOL&limit=5"
Nota: plan gratuito tiene límites y retraso en tiempo real.
NewsAPI (si lo usas para noticias)

https://newsapi.org/ → Sign up → Obtener apiKey.
Prueba:
curl "https://newsapi.org/v2/top-headlines?country=pt&apiKey=TU_NEWSAPI_KEY"
Leeway / LSEXCHANGE key (si aplica)

leeway parece un proveedor privado; busca su portal/dev docs o contacta al soporte de Leeway para solicitar credenciales.
Euronext oficial: muchas APIs son comerciales. Revisa https://developer.euronext.com/ o contacta ventas para acceso a datos oficiales en tiempo real.
Dónde guardar las claves

Añade en props.env o .env en la raíz del proyecto:
OPENFIGI_APIKEY=tu_openfigi_key
MARKETSTACK_APIKEY=tu_marketstack_key
LSEXCHANGE_APIKEY=tu_lsexchange_key
LEEWAY_APIKEY=tu_leeway_key
NEWSAPI_KEY=tu_newsapi_key