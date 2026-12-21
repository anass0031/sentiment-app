"""sentiment-app : analyse de sentiment d'avis clients (modèle, API, interface).

La version suit les TP du cours : 0.N.0 à la fin du TP N.
"""

from sentiment_app.predict import predict

__version__ = "1.1.0"
__all__ = ["__version__", "predict"]
