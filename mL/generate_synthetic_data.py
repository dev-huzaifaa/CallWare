import os
import random
import uuid
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

AGENT_LINES_GOOD = [
    "Hello, thank you for calling, how can I help you today?",
    "I understand your frustration, let me look into that right away.",
    "I've found the issue and it's been fixed on our end.",
    "Is there anything else I can help you with today?",
    "Thank you for your patience, have a great day!",
    "Let me check that for you, one moment please.",
    "I've gone ahead and processed your refund.",
    "I completely understand, let's get this sorted for you."
]
AGENT_LINES_BAD = [
    "Yeah what do you want.",
    "That's not really my department.",
    "I don't know, try calling back later.",
    "Can you hurry up, I have other calls.",
    "I can't do anything about that.",
    "You'll have to figure that out yourself."
]
CUSTOMER_LINES_POS = [
    "Oh great, thank you so much!",
    "That's perfect, appreciate the help.",
    "Awesome, that solved it.",
    "Okay that makes sense, thanks.",
    "Alright, sounds good."
]
CUSTOMER_LINES_NEG = [
    "This is really frustrating, I've called three times already.",
    "I'm not happy with this at all.",
    "This is ridiculous, I want a refund.",
    "I've been waiting for weeks now.",
    "Nobody seems to know what's going on."
]
CUSTOMER_LINES_NEUTRAL = [
    "I'm calling about my recent order.",
    "I had a question about my account.",
    "Can you check the status for me?",
    "I need some information about my subscription."
]

def sentiment_for(text):
    positive_words = ["thank", "great", "perfect", "awesome", "sounds good", "makes sense"]
    negative_words = ["frustrate", "ridiculous", "not happy", "waiting", "nobody"]
    text_l = text.lower()
    if any(w in text_l for w in negative_words):
        return "NEGATIVE"
    if any(w in text_l for w in positive_words):
        return "POSITIVE"
    return "NEUTRAL"

def generate_call():
    # Instead of a strict "good"/"bad" switch, roll independent dials.
    # This breaks the artificial perfect correlation from v1.
    agent_quality = random.random()       # 0 = rude agent, 1 = great agent
    issue_resolved = random.random() < (0.3 + agent_quality * 0.5)  # better agents resolve more, but not guaranteed
    customer_mood_roll = random.random()

    utterances = []
    for i in range(8):
        speaker = "A" if i % 2 == 0 else "B"
        if speaker == "A":
            pool = AGENT_LINES_GOOD if agent_quality > 0.4 else AGENT_LINES_BAD
        else:
            if customer_mood_roll < 0.35:
                pool = CUSTOMER_LINES_NEG
            elif customer_mood_roll < 0.65:
                pool = CUSTOMER_LINES_NEUTRAL
            else:
                pool = CUSTOMER_LINES_POS
        text = random.choice(pool)
        utterances.append({"speaker": speaker, "text": text, "sentiment": sentiment_for(text)})

    # Score is influenced by agent_quality AND resolution, but with noise —
    # not a rigid formula, so it isn't perfectly predictable from features alone.
    base_score = agent_quality * 6 + (2.5 if issue_resolved else 0)
    noise = random.uniform(-1.2, 1.2)
    overall_score = round(max(1.0, min(10.0, base_score + noise + 1)), 1)

    politeness_score = round(max(1, min(10, agent_quality * 9 + random.uniform(-1.5, 1.5))))
    greeting_present = random.random() < (0.5 + agent_quality * 0.4)  # good agents greet more, but not always
    closing_present = random.random() < (0.5 + agent_quality * 0.4)

    return {
        "agent_name": random.choice(["Sarah", "Mike", "Priya", "James", "Ahmed", "Lena"]),
        "customer_label": f"Customer-{uuid.uuid4().hex[:6]}",
        "duration_seconds": random.randint(60, 400),
        "transcript": {"text": " ".join(u["text"] for u in utterances), "utterances": utterances},
        "sentiment_arc": [u["sentiment"] for u in utterances],
        "scores": {
            "greeting_present": greeting_present,
            "politeness_score": politeness_score,
            "issue_resolved": issue_resolved,
            "resolution_summary": "Issue was resolved successfully." if issue_resolved else "Issue was not fully addressed.",
            "closing_present": closing_present,
            "overall_score": overall_score,
            "flags": [] if issue_resolved else ["needs_human_review"]
        },
        "overall_score": overall_score
    }

if __name__ == "__main__":
    n_calls = 80
    for i in range(n_calls):
        call = generate_call()
        supabase.table("calls").insert(call).execute()
        print(f"Inserted call {i+1}/{n_calls} (score: {call['overall_score']}, resolved: {call['scores']['issue_resolved']})")

    print("Done! Messier synthetic data ready in Supabase.")