"""
CS ML - Assignment 2: Evaluation measures and curves for an ID3 classifier.
Project: Callwave (AI quality assurance for customer-service calls).
Task: route a customer request to the Billing team (positive class) or to Other teams.
Data: Bitext customer-support dataset + K-Means cluster id from the Callwave project.
"""
import json, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")                       # save figures without opening windows
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import (confusion_matrix, accuracy_score, precision_score, recall_score,
                             f1_score, roc_curve, auc, precision_recall_curve,
                             average_precision_score, classification_report)

# ---------------------------------------------------------------
# 1. DATA PREPARATION
# ---------------------------------------------------------------
DATASET = "clustered_output.csv"
TARGET = "Target"
POSITIVE_CLASS = "Billing"
NEGATIVE_CLASS = "Other"
FEATURES = ["Question", "Placeholder", "Length", "Colloquial", "Cluster"]

raw = pd.read_csv(DATASET)                                   # 26,872 rows
BILLING = {"REFUND", "PAYMENT", "INVOICE", "SUBSCRIPTION"}   # categories handled by billing
raw[TARGET] = raw["category"].apply(lambda c: POSITIVE_CLASS if c in BILLING else NEGATIVE_CLASS)

words = raw["instruction"].str.split().str.len()
raw["Question"]    = raw["flags"].str.contains("I").map({True: "Yes", False: "No"})
raw["Placeholder"] = raw["instruction"].str.contains(r"\{\{").map({True: "Yes", False: "No"})
raw["Length"]      = words.apply(lambda w: "Short" if w <= 8 else ("Medium" if w <= 10 else "Long"))
raw["Colloquial"]  = raw["flags"].str.contains("Q").map({True: "Yes", False: "No"})
raw["Cluster"]     = "C" + raw["cluster"].astype(str)

# Random sample of 200 requests (fixed seed), then stratified 70/30 split
data = raw.sample(n=200, random_state=42)[FEATURES + [TARGET]].reset_index(drop=True)
X, y = data[FEATURES], data[TARGET]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.30, random_state=42, stratify=y)

# ---------------------------------------------------------------
# 2. ID3 DECISION TREE (written from scratch)
# ---------------------------------------------------------------
def entropy(labels):
    """Entropy in bits of a list of class labels."""
    counts = pd.Series(labels).value_counts()
    total = len(labels)
    return -sum((c / total) * math.log2(c / total) for c in counts)

def build_tree(df, attributes):
    """Recursive ID3. A leaf stores its class counts so we can give a score later."""
    labels = df[TARGET]
    counts = labels.value_counts().to_dict()
    if labels.nunique() == 1:                                # all rows same class
        return {"leaf": labels.iloc[0], "counts": counts}
    if not attributes:                                       # no attributes left
        return {"leaf": labels.value_counts().idxmax(), "counts": counts}
    base = entropy(labels)
    gains = {}
    for a in attributes:
        weighted = sum(len(s) / len(df) * entropy(s[TARGET]) for _, s in df.groupby(a))
        gains[a] = base - weighted                           # information gain
    best = max(gains, key=gains.get)
    rest = [a for a in attributes if a != best]
    return {"attribute": best, "fallback": labels.value_counts().idxmax(),
            "fallback_counts": counts,
            "branches": {str(v): build_tree(s, rest) for v, s in df.groupby(best)}}

def predict_one(tree, row):
    """Walk the tree and return the predicted class."""
    if "leaf" in tree:
        return tree["leaf"]
    branch = tree["branches"].get(str(row[tree["attribute"]]))
    return tree["fallback"] if branch is None else predict_one(branch, row)

def billing_score(tree, row):
    """Score for ROC/PR curves = share of Billing rows in the leaf the request reaches."""
    if "leaf" in tree:
        return tree["counts"].get(POSITIVE_CLASS, 0) / sum(tree["counts"].values())
    branch = tree["branches"].get(str(row[tree["attribute"]]))
    if branch is None:
        c = tree["fallback_counts"]
        return c.get(POSITIVE_CLASS, 0) / sum(c.values())
    return billing_score(branch, row)

train_df = X_train.copy()
train_df[TARGET] = y_train.values
tree = build_tree(train_df, FEATURES)

y_pred_train = [predict_one(tree, r) for _, r in X_train.iterrows()]
y_pred = [predict_one(tree, r) for _, r in X_test.iterrows()]
y_score = np.array([billing_score(tree, r) for _, r in X_test.iterrows()])
y_true_bin = (y_test == POSITIVE_CLASS).astype(int)          # 1 = Billing

# ---------------------------------------------------------------
# 3. EVALUATION MEASURES
# ---------------------------------------------------------------
print("Dataset: %d rows | Train: %d | Test: %d" % (len(data), len(X_train), len(X_test)))
print("Test class counts:", {k: int(v) for k, v in y_test.value_counts().items()})

cm = confusion_matrix(y_test, y_pred, labels=[NEGATIVE_CLASS, POSITIVE_CLASS])
tn, fp, fn, tp = cm.ravel()
print("\nConfusion Matrix (rows = actual, columns = predicted) [Other, Billing]:")
print(cm)
print("TP=%d  FN=%d  FP=%d  TN=%d" % (tp, fn, fp, tn))

accuracy = accuracy_score(y_test, y_pred)
train_acc = accuracy_score(y_train, y_pred_train)
precision = precision_score(y_test, y_pred, pos_label=POSITIVE_CLASS, zero_division=0)
recall = recall_score(y_test, y_pred, pos_label=POSITIVE_CLASS, zero_division=0)
specificity = tn / (tn + fp) if (tn + fp) > 0 else 0
f1 = f1_score(y_test, y_pred, pos_label=POSITIVE_CLASS, zero_division=0)
balanced = (recall + specificity) / 2

print("\nTraining accuracy   = %.4f" % train_acc)
print("Testing accuracy    = %.4f" % accuracy)
print("Precision (Billing) = %.4f" % precision)
print("Recall/Sensitivity  = %.4f" % recall)
print("Specificity         = %.4f" % specificity)
print("F1-score            = %.4f" % f1)
print("Balanced accuracy   = %.4f" % balanced)

print("\nClassification Report:")
print(classification_report(y_test, y_pred, labels=[NEGATIVE_CLASS, POSITIVE_CLASS], zero_division=0))

# ---------------------------------------------------------------
# 4. CURVES
# ---------------------------------------------------------------
fpr, tpr, _ = roc_curve(y_true_bin, y_score)
roc_auc = auc(fpr, tpr)
print("ROC-AUC           = %.4f" % roc_auc)
plt.figure(figsize=(5.5, 4.5))
plt.plot(fpr, tpr, label="ID3 ROC (AUC=%.3f)" % roc_auc)
plt.plot([0, 1], [0, 1], "--", label="Random baseline")
plt.xlabel("False Positive Rate"); plt.ylabel("True Positive Rate")
plt.title("ROC Curve - Callwave Billing Routing (ID3)")
plt.legend(); plt.grid(True); plt.tight_layout()
plt.savefig("ROC_Curve.png", dpi=150); plt.close()

pr_p, pr_r, _ = precision_recall_curve(y_true_bin, y_score)
ap = average_precision_score(y_true_bin, y_score)
print("Average Precision = %.4f" % ap)
plt.figure(figsize=(5.5, 4.5))
plt.plot(pr_r, pr_p, label="ID3 PR (AP=%.3f)" % ap)
plt.axhline(y_true_bin.mean(), linestyle="--", color="gray", label="No-skill baseline")
plt.xlabel("Recall"); plt.ylabel("Precision")
plt.title("Precision-Recall Curve - Callwave Billing Routing (ID3)")
plt.legend(); plt.grid(True); plt.tight_layout()
plt.savefig("Precision_Recall_Curve.png", dpi=150); plt.close()

plt.figure(figsize=(5, 4.2))
plt.imshow(cm, cmap="Blues")
plt.title("Confusion Matrix - Callwave Billing Routing (ID3)")
plt.xticks([0, 1], ["Other", "Billing"]); plt.yticks([0, 1], ["Other", "Billing"])
plt.xlabel("Predicted"); plt.ylabel("Actual"); plt.colorbar()
labels_cm = [["%d (TN)" % tn, "%d (FP)" % fp], ["%d (FN)" % fn, "%d (TP)" % tp]]
for i in range(2):
    for j in range(2):
        plt.text(j, i, labels_cm[i][j], ha="center", va="center",
                 color="white" if cm[i, j] > cm.max() / 2 else "black")
plt.tight_layout(); plt.savefig("Confusion_Matrix.png", dpi=150); plt.close()

json.dump({"tp": int(tp), "fn": int(fn), "fp": int(fp), "tn": int(tn), "train_acc": train_acc,
           "accuracy": accuracy, "precision": precision, "recall": recall,
           "specificity": specificity, "f1": f1, "balanced": balanced, "auc": roc_auc, "ap": ap,
           "n_train": len(X_train), "n_test": len(X_test),
           "test_billing": int(y_true_bin.sum()), "test_other": int(len(y_true_bin) - y_true_bin.sum()),
           "total_billing": int((y == POSITIVE_CLASS).sum()), "total_other": int((y == NEGATIVE_CLASS).sum())},
          open("metrics.json", "w"))
print("\nFigures saved: Confusion_Matrix.png, ROC_Curve.png, Precision_Recall_Curve.png")