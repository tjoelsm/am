
# Sentiment helpers - versión simple y extensible
POS_KEYWORDS = ["sube", "al alza", "positivo", "beneficio", "crecimiento", "récord", "mejora", "supera", "alcista"]
NEG_KEYWORDS = ["baja", "a la baja", "cae", "pérdida", "crisis", "recorte", "deterioro", "peor", "bajista"]

def score_text(text: str) -> float:
    if not text:
        return 0.0
    t = text.lower()
    score = 0
    for w in POS_KEYWORDS:
        if w in t:
            score += 1
    for w in NEG_KEYWORDS:
        if w in t:
            score -= 1
    return max(-1.0, min(1.0, score / 3.0))

def simple_sentiment(articles):
    if not articles:
        return 0.0
    scores = []
    for a in articles:
        txt = (a.get("title","") or "") + " " + (a.get("description","") or "")
        scores.append(score_text(txt))
    return sum(scores)/len(scores)
