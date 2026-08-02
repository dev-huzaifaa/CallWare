from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from db import supabase
from scoring import client


def generate_insights():
    result = supabase.table("calls").select("transcript").execute()

    texts = []
    for row in result.data:
        transcript = row.get("transcript")
        if transcript and transcript.get("text"):
            texts.append(transcript["text"])

    # Kaafi data nahi hai clustering ke liye
    if len(texts) < 4:
        return {
            "topics": [],
            "recommendation": "Upload a few more calls to unlock topic insights.",
            "total_calls": len(texts)
        }

    # Cluster count data size ke hisaab se decide karo (min 2, max 5)
    n_clusters = min(5, max(2, len(texts) // 5))

    vectorizer = TfidfVectorizer(max_features=300, stop_words="english")
    X = vectorizer.fit_transform(texts)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X)

    terms = vectorizer.get_feature_names_out()
    order_centroids = kmeans.cluster_centers_.argsort()[:, ::-1]

    cluster_counts = Counter(labels)
    total = len(texts)

    topics = []
    for cluster_id, count in cluster_counts.most_common():
        top_words = [terms[i] for i in order_centroids[cluster_id, :3]]
        label = " / ".join(w.capitalize() for w in top_words)
        pct = round((count / total) * 100)
        topics.append({"label": label, "pct": pct, "count": int(count)})

    top_3 = topics[:3]

    # Sabse bade cluster ki example calls se recommendation banao
    biggest_cluster_id = cluster_counts.most_common(1)[0][0]
    example_texts = [texts[i] for i in range(len(texts)) if labels[i] == biggest_cluster_id][:5]
    examples_joined = "\n---\n".join(example_texts)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a QA insights assistant. Based on these call excerpts from the same topic cluster, write ONE short, actionable recommendation (max 25 words) for the support team."},
                {"role": "user", "content": examples_joined}
            ]
        )
        recommendation = response.choices[0].message.content.strip()
    except Exception:
        recommendation = "AI recommendation unavailable right now."

    return {
        "topics": top_3,
        "recommendation": recommendation,
        "total_calls": total
    }