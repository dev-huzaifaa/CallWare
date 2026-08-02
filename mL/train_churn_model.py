import os
import pandas as pd
import joblib
from dotenv import load_dotenv
from supabase import create_client
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, confusion_matrix

# ---------- Step 1: Load data ----------

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase = create_client(url, key)

result = supabase.table("calls").select("*").execute()
df = pd.DataFrame(result.data)
print(f"Loaded {len(df)} calls from Supabase")

# ---------- Step 2: Feature engineering ----------

def extract_features(row):
    transcript = row.get("transcript")
    if not transcript:
        return None
    utterances = transcript.get("utterances", [])
    if not utterances:
        return None

    total = len(utterances)
    positive = sum(1 for u in utterances if u.get("sentiment") == "POSITIVE")
    negative = sum(1 for u in utterances if u.get("sentiment") == "NEGATIVE")
    neutral = total - positive - negative

    agent_words = sum(len(u["text"].split()) for u in utterances if u.get("speaker") == "A")
    customer_words = sum(len(u["text"].split()) for u in utterances if u.get("speaker") == "B")
    talk_ratio = agent_words / customer_words if customer_words > 0 else 0

    full_text = " ".join(u["text"].lower() for u in utterances)
    has_greeting_kw = any(kw in full_text for kw in ["hello", "hi ", "good morning", "good afternoon"])
    has_resolution_kw = any(kw in full_text for kw in ["issue resolved", "been fixed", "all sorted", "processed your refund", "replacement sent", "successfully resolved"])
    return {
        "pct_positive": positive / total,
        "pct_negative": negative / total,
        "pct_neutral": neutral / total,
        "talk_ratio": talk_ratio,
        "word_count": agent_words + customer_words,
        "has_greeting_kw": int(has_greeting_kw),
        "has_resolution_kw": int(has_resolution_kw),
    }

# ---------- Step 3: Build label — will this call escalate? ----------

def will_escalate(row):
    scores = row.get("scores")
    if not scores:
        return None
    # Escalation = issue was NOT resolved (proxy for "customer stays unhappy")
    return 0 if scores.get("issue_resolved") else 1

features_list = []
labels_list = []

for _, row in df.iterrows():
    feats = extract_features(row)
    label = will_escalate(row)
    if feats is not None and label is not None:
        features_list.append(feats)
        labels_list.append(label)

X = pd.DataFrame(features_list)
y = pd.Series(labels_list)

print(f"\nBuilt feature set: {len(X)} usable calls")
print(f"Escalation rate in data: {y.mean():.1%}  ({y.sum()} escalated / {len(y)} total)")

if len(X) < 10:
    print("Not enough usable calls. Check your data.")
    exit()

# ---------- Step 4: Train/test split and train the classifier ----------

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

model = LogisticRegression()
model.fit(X_train, y_train)

predictions = model.predict(X_test)

# ---------- Step 5: Evaluate ----------

acc = accuracy_score(y_test, predictions)
prec = precision_score(y_test, predictions, zero_division=0)
rec = recall_score(y_test, predictions, zero_division=0)
cm = confusion_matrix(y_test, predictions)

print(f"\n--- Results ---")
print(f"Trained on {len(X_train)} calls, tested on {len(X_test)} calls")
print(f"Accuracy:  {acc:.2f}")
print(f"Precision: {prec:.2f}")
print(f"Recall:    {rec:.2f}")
print(f"\nConfusion Matrix:")
print(f"                 Predicted: No Escalation | Predicted: Escalation")
print(f"Actual: No Escalation    {cm[0][0]:>15}  |  {cm[0][1]:>15}")
print(f"Actual: Escalation       {cm[1][0]:>15}  |  {cm[1][1]:>15}")

print(f"\nFeature importance (coefficients):")
for feat, coef in zip(X.columns, model.coef_[0]):
    print(f"  {feat}: {coef:.3f}")

# ---------- Step 6: Save the model ----------

joblib.dump(model, "churn_risk_model.pkl")
print("\nModel saved to ml/churn_risk_model.pkl")