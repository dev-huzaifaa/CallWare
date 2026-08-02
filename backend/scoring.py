import os
import json
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

SCORING_TOOL = [{
    "type": "function",
    "function": {
        "name": "score_call",
        "description": "Score a customer support call transcript",
        "parameters": {
            "type": "object",
            "properties": {
                "greeting_present": {"type": "boolean"},
                "politeness_score": {"type": "integer"},
                "issue_resolved": {"type": "boolean"},
                "resolution_summary": {"type": "string"},
                "closing_present": {"type": "boolean"},
                "overall_score": {"type": "number"},
                "flags": {"type": "array", "items": {"type": "string"}}
            },
            "required": ["greeting_present", "politeness_score", "issue_resolved",
                         "resolution_summary", "closing_present", "overall_score", "flags"]
        }
    }
}]

def score_transcript(transcript_text: str):
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": """You are a strict call quality analyst. Score this customer support call from 1-10.

        Be accurate, not uniformly harsh. Negative calls and genuinely good calls should be scored just as confidently — do not compress scores toward the middle out of caution.

        NEGATIVE CALLS: If the agent is dismissive, rude, or the customer remains angry/unresolved by the end, score should be 1-3, not higher. Do not be generous just because the call is short.
        Example: A call where the agent says "not my department" and customer says "ridiculous, I want a refund" with no resolution = score of 2, not 3-4.

        POSITIVE CALLS: If the agent is polite, resolves the customer's issue, and the customer leaves satisfied, score should typically be 8-9. Do not dock points out of excessive caution — a well-handled, resolved call deserves an 8 or 9.
        Example: A call where the agent greets the customer warmly, correctly diagnoses the issue, resolves it within the call, and the customer thanks them = score of 8-9, not 5-6.

        Reserve a 10 ONLY for exceptional calls that go beyond normal resolution — e.g. the agent proactively catches a second issue the customer didn't mention, offers something above and beyond policy, or the customer explicitly praises the service as outstanding. A standard well-handled resolved call is an 8 or 9, not automatically a 10.

        NEUTRAL/MIXED CALLS: If the call is professional but has minor issues (slight delay, agent had to check something, mild but not resolved friction), score 4-7 based on severity.

        Score each call on its own merits — negative calls should not pull down your baseline for positive ones, and vice versa."""},
                    {"role": "user", "content": transcript_text}
        ],
        tools=SCORING_TOOL,
        tool_choice={"type": "function", "function": {"name": "score_call"}}
    )
    tool_call = response.choices[0].message.tool_calls[0]
    return json.loads(tool_call.function.arguments)


RESOLUTION_KEYWORDS = [
    "resolved", "fixed", "sorted", "solved", "taken care of",
    "thank you", "thanks", "appreciate", "that works", "no problem",
    "glad i could help", "you're welcome"
]

def guardrail_check(transcript_text: str, score_result: dict) -> dict:
    """Deterministic sanity check on top of the LLM's score.
    If the LLM claims the issue was resolved but no resolution-adjacent
    language appears anywhere in the transcript, flag it for human review
    instead of trusting the LLM's claim blindly.
    """
    if score_result.get("issue_resolved"):
        text_lower = transcript_text.lower()
        if not any(kw in text_lower for kw in RESOLUTION_KEYWORDS):
            flags = score_result.get("flags", [])
            if "needs_human_review" not in flags:
                flags.append("needs_human_review")
            score_result["flags"] = flags
    return score_result