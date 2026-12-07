"""Paquet rag : charge .env avant tout module, pour que CHROMA_DIR, EMB_MODEL et RAG_SEUIL soient lus."""
from dotenv import load_dotenv

load_dotenv()
