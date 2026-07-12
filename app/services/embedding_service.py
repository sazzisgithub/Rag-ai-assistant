# """
# Turns text into vectors (embeddings) so we can do similarity search later.

# We use sentence-transformers, which runs 100% locally on your machine.
# No API key, no cost, no internet needed after the model is downloaded
# the first time.
# """

# from sentence_transformers import SentenceTransformer

# from app.config import settings
# from app.utils.logger import logger

# _model = None  # loaded once and reused (loading it is slow, so we cache it)


# def get_embedding_model() -> SentenceTransformer:
#     global _model
#     if _model is None:
#         logger.info(f"Loading embedding model: {settings.embedding_model_name} (first time may take a while)")
#         _model = SentenceTransformer(settings.embedding_model_name)
#     return _model


# def embed_texts(texts: list[str]) -> list[list[float]]:
#     """Embed a list of text chunks. Returns one vector per chunk."""
#     model = get_embedding_model()
#     vectors = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
#     return vectors.tolist()


# def embed_query(query: str) -> list[float]:
#     """Embed a single search query."""
#     model = get_embedding_model()
#     vector = model.encode([query], show_progress_bar=False, convert_to_numpy=True)[0]
#     return vector.tolist()


from fastembed import TextEmbedding

from app.config import settings
from app.utils.logger import logger

_model = None  # loaded once and reused (loading it is slow, so we cache it)


def get_embedding_model() -> TextEmbedding:
    global _model
    if _model is None:
        logger.info(f"Loading embedding model: {settings.embedding_model_name} (first time may take a while)")
        _model = TextEmbedding(model_name=settings.embedding_model_name)
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a list of text chunks. Returns one vector per chunk."""
    model = get_embedding_model()
    # fastembed returns a generator of numpy arrays, one per input text
    vectors = list(model.embed(texts))
    return [v.tolist() for v in vectors]


def embed_query(query: str) -> list[float]:
    """Embed a single search query."""
    model = get_embedding_model()
    vector = list(model.embed([query]))[0]
    return vector.tolist()
