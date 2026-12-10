"""
=========================================================
TenderIQ Semantic Similarity Service
---------------------------------------------------------
Responsibilities

1. Load Sentence Transformer model
2. Generate clause embeddings
3. Calculate cosine similarity
=========================================================
"""

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")

# =========================================================
# Generate Single Embedding
# =========================================================

def generate_embedding(text):

    if not text:
        return None

    return model.encode(text,convert_to_numpy=True)

# =========================================================
# Generate Multiple Embeddings
# =========================================================

def generate_embeddings(texts):

    if not texts:
        return []

    return model.encode(texts,convert_to_numpy=True)

# =========================================================
# Cosine Similarity
# =========================================================

def calculate_similarity(embedding1, embedding2):
    embedding1 = np.array(embedding1).reshape(1, -1)
    embedding2 = np.array(embedding2).reshape(1, -1)
    similarity = cosine_similarity(embedding1,embedding2)[0][0]
    return round(similarity * 100, 2)
