import os
import json
import chromadb
from sentence_transformers import SentenceTransformer
from groq import Groq
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

model = SentenceTransformer('all-MiniLM-L6-v2')

CHROMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chroma_data")
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(name="call_transcripts")

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)


def retrieve_relevant_calls(query: str, n_results: int = 5):
    query_embedding = model.encode(query).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results
    )
    return results


def search_similar_calls(query: str) -> str:
    """For questions about call CONTENT — 'calls about billing', 'rude agents', etc."""
    retrieved = retrieve_relevant_calls(query, n_results=5)
    context = "\n\n---\n\n".join([
        f"Call (Agent: {meta['agent_name']}, Score: {meta['overall_score']}):\n{doc}"
        for doc, meta in zip(retrieved['documents'][0], retrieved['metadatas'][0])
    ])
    return context


def query_call_stats(order_direction: str = "ascending", limit: int = 10, agent_name: str = None) -> str:
    """For questions about NUMBERS/RANKINGS across all calls — lowest scores, worst agent, resolution rates, etc."""
    q = supabase.table("calls").select("id, agent_name, overall_score, scores")

    if agent_name:
        q = q.eq("agent_name", agent_name)

    desc = order_direction == "descending"
    q = q.order("overall_score", desc=desc).limit(limit)
    result = q.execute()

    rows = [
        f"{r['agent_name']}: score {r['overall_score']}, resolved: {r.get('scores', {}).get('issue_resolved')}"
        for r in result.data
    ]
    return "\n".join(rows) if rows else "No matching calls found."


TOOLS_SCHEMA = [
    {"type": "function", "function": {
        "name": "search_similar_calls",
        "description": "Search for calls similar in CONTENT/TOPIC to a question — e.g. 'calls about billing complaints', 'rude agents', 'shipping delays'. Use for content/topic questions, NOT for rankings or aggregate stats.",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}
        }, "required": ["query"]}
    }},
    {"type": "function", "function": {
        "name": "query_call_stats",
        "description": "Query real numeric/statistical data across ALL calls — lowest/highest scores, worst/best agent, resolution counts. Use for ranking, aggregate, or 'which agent' questions.",
        "parameters": {"type": "object", "properties": {
            "order_direction": {"type": "string", "enum": ["ascending", "descending"], "description": "ascending = lowest first, descending = highest first"},
            "limit": {"type": "integer", "description": "How many results to return"},
            "agent_name": {"type": "string", "description": "Optional: filter to one specific agent"}
        }, "required": ["order_direction"]}
    }}
]

AVAILABLE_FUNCTIONS = {
    "search_similar_calls": search_similar_calls,
    "query_call_stats": query_call_stats,
}


def ask_about_calls(query: str):
    messages = [
        {
            "role": "system",
            "content": "You are a QA manager assistant. You have two tools: one for searching call content/topics, one for numeric rankings across all calls. Pick whichever tool actually fits the question. Answer using ONLY the tool results — if the answer isn't there, say so."
        },
        {"role": "user", "content": query}
    ]

    max_turns = 3

    for _ in range(max_turns):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                tools=TOOLS_SCHEMA,
            )
        except Exception as e:
            return f"I had trouble processing that question. Try rephrasing it more simply. (Error: {str(e)[:100]})"

        response_message = response.choices[0].message
        messages.append(response_message)

        if not response_message.tool_calls:
            return response_message.content

        for tool_call in response_message.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            function_to_call = AVAILABLE_FUNCTIONS[function_name]
            function_result = function_to_call(**function_args)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": function_result
            })

    return "Reached max turns without a final answer."


if __name__ == "__main__":
    print(ask_about_calls("which agent had the lowest scores?"))