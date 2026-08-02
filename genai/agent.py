from groq import Groq
import os, json
from dotenv import load_dotenv
from rag import retrieve_relevant_calls
from supabase import create_client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def check_sentiment(transcript_text: str) -> str:
    negative_words = ["frustrat", "ridiculous", "not happy", "angry", "unacceptable"]
    if any(w in transcript_text.lower() for w in negative_words):
        return "Overall sentiment: NEGATIVE"
    return "Overall sentiment: NEUTRAL or POSITIVE"

def check_resolution(transcript_text: str) -> str:
    resolution_words = ["resolved", "fixed", "refund processed", "sorted"]
    found = [w for w in resolution_words if w in transcript_text.lower()]
    return f"Resolution keywords found: {found}" if found else "No resolution keywords found"

def search_similar_past_calls(query: str) -> str:
    results = retrieve_relevant_calls(query, n_results=3)
    summaries = [doc[:150] for doc in results['documents'][0]]
    return f"Similar past calls: {summaries}"

def flag_for_human_review(reason: str) -> str:
    return f"FLAGGED for human review. Reason: {reason}"

TOOLS_SCHEMA = [
    {"type": "function", "function": {
        "name": "check_sentiment",
        "description": "Check overall sentiment of the call transcript",
        "parameters": {"type": "object", "properties": {
            "transcript_text": {"type": "string"}
        }, "required": ["transcript_text"]}
    }},
    {"type": "function", "function": {
        "name": "check_resolution",
        "description": "Check if the call transcript mentions issue resolution",
        "parameters": {"type": "object", "properties": {
            "transcript_text": {"type": "string"}
        }, "required": ["transcript_text"]}
    }},
    {"type": "function", "function": {
        "name": "search_similar_past_calls",
        "description": "Find similar past calls to compare patterns",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"}
        }, "required": ["query"]}
    }},
    {"type": "function", "function": {
        "name": "flag_for_human_review",
        "description": "Flag this call for human review if uncertain",
        "parameters": {"type": "object", "properties": {
            "reason": {"type": "string"}
        }, "required": ["reason"]}
    }}
]

AVAILABLE_FUNCTIONS = {
    "check_sentiment": check_sentiment,
    "check_resolution": check_resolution,
    "search_similar_past_calls": search_similar_past_calls,
    "flag_for_human_review": flag_for_human_review
}

def run_agent_scoring(transcript_text: str, call_id: str = None):
    messages = [
        {
            "role": "system",
            "content": """You are a call quality analyst agent. You have tools available to investigate the call before giving a final score.
            
Use check_sentiment and check_resolution to gather facts. If the situation seems ambiguous or you're not confident, use search_similar_past_calls to compare, or flag_for_human_review.

Once you have enough information, respond with a final JSON assessment containing: overall_score (1-10), issue_resolved (bool), summary (text), needs_human_review (bool)."""
        },
        {"role": "user", "content": f"Analyze this call transcript:\n\n{transcript_text}"}
    ]

    max_turns = 5  # safety limit — agent zyada se zyada 5 rounds tak sochega
    
    for turn in range(max_turns):
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=TOOLS_SCHEMA,
        )
        
        response_message = response.choices[0].message
        messages.append(response_message)

        # Agar LLM ne koi tool call nahi kiya, matlab wo final answer de raha hai
        if not response_message.tool_calls:
            return response_message.content

        # Agar tool call kiya hai, to har tool ko actually run karo
        for tool_call in response_message.tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)
            
            print(f"  → Agent is calling: {function_name}({function_args})")
            
            function_to_call = AVAILABLE_FUNCTIONS[function_name]
            function_result = function_to_call(**function_args)
            
            # Result ko wapis conversation mein add karo, taake LLM use dekh sake
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": function_name,
                "content": function_result
            })
    
    return "Agent reached max turns without final answer."
if __name__ == "__main__":
    result = supabase.table("calls").select("id, transcript").limit(1).execute()
    call = result.data[0]
    transcript_text = call["transcript"]["text"]
    
    print(f"Analyzing call {call['id']}...\n")
    final_answer = run_agent_scoring(transcript_text)
    print("\n--- FINAL AGENT ANSWER ---")
    print(final_answer)