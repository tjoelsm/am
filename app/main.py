
from fastapi import FastAPI, HTTPException
from .agent import Agent
import os

app = FastAPI(title="Agente de Mercados - API")

# Instantiate agent with config from env or defaults
agent = Agent(
    openfigi_key=os.getenv("OPENFIGI_APIKEY"),
    marketstack_key=os.getenv("MARKETSTACK_APIKEY"),
    leeway_key=os.getenv("LEEWAY_APIKEY"),
    newsapi_key=os.getenv("NEWSAPI_KEY"),
)

@app.get("/report/{isin}")
def report(isin: str):
    try:
        rep = agent.generate_report(isin)
        return {"isin": isin, "report": rep}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
