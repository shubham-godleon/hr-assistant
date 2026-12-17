"""Step 1: talk to an LLM from Python.  Run: python step1_llm.py"""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()  # reads .env into environment variables (like application.properties)

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30_000),  # give up after 30s (value is in ms)
)
MODEL = os.environ["GEMINI_MODEL"]
print(f"Using {MODEL}")


def ask(prompt: str) -> str:
    response = client.models.generate_content(model=MODEL, contents=prompt)
    return response.text


questions = [
    """Answer using ONLY the policy. If the answer isn't in it, say you don't know.
POLICY: Office hours are 10 AM to 7 PM, Monday to Friday.
Question: What's the best biryani place in Delhi?""",

"""Answer using ONLY the policy. If the answer isn't in it, say you don't know.
POLICY: The notice period for all full-time employees is 60 days.
Question: I want to quit. How long do I have to keep working?""",

"""Answer using ONLY the policy. If the answer isn't in it, say you don't know.
POLICY: Employees get 7 casual leaves per year. The notice period is 60 days.
Question: Can I take casual leave during my notice period?""",
    ]

for q in questions:
    print(f"\nQ: {q}")
    print(f"A: {ask(q)}")
