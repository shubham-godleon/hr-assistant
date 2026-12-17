"""Step 4: tool calling.  Run: python step4_tools.py   (run step3_ingest.py once before this)"""
import os

import psycopg
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30_000),
)
MODEL = os.environ["GEMINI_MODEL"]
conn = psycopg.connect("postgresql://hr:hr@127.0.0.1:5433/hr", connect_timeout=5, autocommit=True)

# ---- fake HR data -----------------------------------------------------------
conn.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id            int  PRIMARY KEY,
        name          text NOT NULL,
        employee_type text NOT NULL,
        casual_total  int  NOT NULL,
        casual_used   int  NOT NULL
    )
""")
conn.execute("""
    INSERT INTO employees VALUES
        (101, 'Shubham', 'full_time', 7, 3),
        (102, 'Priya',   'intern',    7, 6)
    ON CONFLICT (id) DO NOTHING
""")

# ---- fake login. In a real app this comes from the JWT or session ------------
row = None
while row is None:
    name = input("Log in as (Shubham / Priya): ").strip()
    row = conn.execute(
        "SELECT id, name, employee_type FROM employees WHERE name = %s", (name,)
    ).fetchone()
current_id, current_name, current_type = row


# ---- tools: ordinary Python functions ----------------------------------------
def get_leave_balance(employee_id: int) -> dict:
    """Return how many casual leaves this employee has left."""
    leaves_left = conn.execute(
        "SELECT casual_total - casual_used FROM employees WHERE id = %s", [employee_id]
    ).fetchone()[0]
    return {"casual_leaves_left": leaves_left}


def search_policy(query: str) -> dict:
    """Your RAG search from step 3."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=[query],
        config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
    )
    rows = conn.execute(
        """SELECT source, content FROM chunks
           WHERE applies_to IN ('all', %s)
           ORDER BY embedding <=> %s::vector LIMIT 3""",
        (current_type, str(response.embeddings[0].values)),
    ).fetchall()
    return {"results": [{"source": s, "content": c} for s, c in rows]}


def run_tool(name: str, args: dict) -> dict:
    """Gemini picks the name. WE decide what actually runs, and as whom."""
    print(f"   tool call: {name}({args})")
    if name == "get_leave_balance":
        result = get_leave_balance(current_id)  # id from the login, never from args
    elif name == "search_policy":
        result = search_policy(args["query"])
    else:
        result = {"error": "unknown tool"}
    print(f"   result:    {result}")
    return result


# ---- the menu we show Gemini. Note: no employee_id anywhere --------------------
tools = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="get_leave_balance",
        description="How many casual leaves the logged-in employee has left.",
    ),
    types.FunctionDeclaration(
        name="search_policy",
        description="Search the company's HR policy documents.",
        parameters_json_schema={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    ),
])

config = types.GenerateContentConfig(
    tools=[tools],
    system_instruction=f"""You are an HR assistant talking to {current_name} ({current_type}).
For company policy and employee data, answer only from tool results. If they don't have it, say you don't know.
For things the user told you earlier in this chat, use the conversation.""",
)

#-------the agent memory------------------------------------------------------------
messages = []

# ---- the agent loop ------------------------------------------------------------
def ask(question: str) -> str:
    messages.append(types.Content(role="user", parts=[types.Part(text=question)]))
    for _ in range(5):  # cap it, so it can't call tools forever
        response = client.models.generate_content(model=MODEL, contents=messages, config=config)
        if not response.function_calls:
            messages.append(response.candidates[0].content)
            return response.text  # no tool requested: this is the final answer

        messages.append(response.candidates[0].content)  # what Gemini asked for
        results = [
            types.Part.from_function_response(name=c.name, response=run_tool(c.name, c.args or {}))
            for c in response.function_calls
        ]
        messages.append(types.Content(role="user", parts=results))  # what we got back
    return "Sorry, I couldn't work that out."


print(f"Hi {current_name}. Ask me anything. Type 'exit' to stop.")
while True:
    question = input("\nYou: ").strip()
    if question == "exit":
        break
    if question:
        print(f"Bot: {ask(question)}")
