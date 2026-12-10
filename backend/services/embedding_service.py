"""
=========================================================
TenderIQ Embedding Service
---------------------------------------------------------
Responsible for

1. Loading Sentence Transformer model
2. Generating embeddings
3. Reusing the loaded model
=========================================================
"""

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


# =========================================================
# Model Configuration
# =========================================================

MODEL_NAME = "all-MiniLM-L6-v2"
model = None


# =========================================================
# Load Model Only When Required
# =========================================================

def get_model():

    global model

    if model is None:

        print("[Embedding Service] Loading Sentence Transformer...")

        model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        print("[Embedding Service] Model loaded successfully.")

    return model


# =========================================================
# Generate Single Embedding
# =========================================================

def generate_embedding(text):

    if not text:
        return None

    transformer = get_model()

    return transformer.encode(
        text,
        convert_to_numpy=True
    )


# =========================================================
# Generate Multiple Embeddings
# =========================================================

def generate_embeddings(texts):

    if not texts:
        return []

    transformer = get_model()

    return transformer.encode(
        texts,
        convert_to_numpy=True
    )


# =========================================================
# Calculate Cosine Similarity
# =========================================================

def calculate_similarity(embedding1, embedding2):

    if embedding1 is None or embedding2 is None:
        return 0.0

    embedding1 = np.asarray(embedding1).reshape(1, -1)
    embedding2 = np.asarray(embedding2).reshape(1, -1)

    similarity_matrix = cosine_similarity(
        embedding1,
        embedding2
    )

    similarity = float(similarity_matrix[0][0])

    return round(similarity * 100, 2)

# =========================================================
# Calculate Similarity Matrix
# =========================================================

def calculate_similarity_matrix(embeddings1, embeddings2):
    """
    Calculates cosine similarity between every embedding
    from Tender 1 and every embedding from Tender 2.

    Returns
    -------
    numpy.ndarray
        A 2D similarity matrix.
    """

    if embeddings1 is None or embeddings2 is None:
        return np.empty((0, 0))

    if len(embeddings1) == 0 or len(embeddings2) == 0:
        return np.empty((0, 0))

    embeddings1 = np.asarray(embeddings1)
    embeddings2 = np.asarray(embeddings2)

    similarity_matrix = cosine_similarity(
        embeddings1,
        embeddings2
    )

    return similarity_matrix