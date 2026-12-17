"""Step 2: search by meaning.  Run: python step2_embeddings.py"""
import math
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30_000),
)


def embed(texts: list[str]) -> list[list[float]]:
    """Text in, numbers out. One list of floats per text."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=texts,
        config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
    )
    return [e.values for e in response.embeddings]


def similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity: higher means closer in meaning."""
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.hypot(*a) * math.hypot(*b))


chunks = [
    "Employees get 7 casual leaves per year. Unused casual leaves expire on 31 December.",
    "The notice period for all full-time employees is 60 days.",
    "Employees may work from home up to 2 days a week with manager approval.",
    "Salaries are credited on the last working day of every month.",
    "Office hours are 10 AM to 7 PM, Monday to Friday.",
]
chunk_vectors = embed(chunks)  # this is our entire "vector DB": a list in memory

print(f"One embedding has {len(chunk_vectors[0])} numbers.")
print(f"The first five: {chunk_vectors[0][:5]}")


def search(question: str) -> list[tuple[float, str]]:
    """Return (score, chunk) for every chunk, best match first."""
    question_vector = embed([question])[0]
    results = []
    for text, vec in zip(chunks, chunk_vectors):
        score = similarity(question_vector, vec)
        results.append((score, text))
    return sorted(results, reverse=True)
    # YOUR TURN (about 5 lines). You have:
    #   question_vector -> the question, as numbers
    #   chunks          -> the 5 texts
    #   chunk_vectors   -> their numbers, in the same order
    #   similarity(a, b)
    #
    # 1. score every chunk against the question
    # 2. build a list of (score, chunk) pairs
    # 3. return it sorted, highest score first
    #
    # Python notes:
    #   for text, vec in zip(chunks, chunk_vectors):   # loop over two lists together
    #   results.append((score, text))                  # add a pair to a list
    #   sorted(results, reverse=True)                  # sort, biggest first
    raise NotImplementedError("write me")


questions = [
    "What's the best biryani place in Delhi?",
"Can I take casual leave during my notice period?"
]

for q in questions:
    print(f"\nQ: {q}")
    for score, text in search(q):
        print(f"  {score:.3f}  {text}")
