from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from deep_translator import GoogleTranslator
from langdetect import detect, LangDetectException

_analyzer = SentimentIntensityAnalyzer()

def _detectar_idioma(texto: str) -> str:
    try:
        return detect(texto)          # 'es', 'en', etc.
    except LangDetectException:
        return "en"                   # fallback

def _traducir_si_es_necesario(texto: str, idioma: str) -> str:
    if idioma == "es":
        return GoogleTranslator(source="es", target="en").translate(texto)
    return texto                      # ya está en inglés

def analizar(texto: str) -> dict:
    """
    Retorna:
      idioma_detectado, sentimiento_label,
      score_positivo, score_neutro, score_negativo, score_compound
    """
    if not texto or not texto.strip():
        return _scores_neutros()

    idioma  = _detectar_idioma(texto)
    analizar = _traducir_si_es_necesario(texto, idioma)
    scores  = _analyzer.polarity_scores(analizar)

    compound = scores["compound"]
    if compound >= 0.05:
        label = "positivo"
    elif compound <= -0.05:
        label = "negativo"
    else:
        label = "neutro"

    return {
        "idioma_detectado":  idioma,
        "sentimiento_label": label,
        "score_positivo":    round(scores["pos"], 4),
        "score_neutro":      round(scores["neu"], 4),
        "score_negativo":    round(scores["neg"], 4),
        "score_compound":    round(compound, 4),
    }

def _scores_neutros() -> dict:
    return {
        "idioma_detectado":  "und",
        "sentimiento_label": "neutro",
        "score_positivo":    0.0,
        "score_neutro":      1.0,
        "score_negativo":    0.0,
        "score_compound":    0.0,
    }