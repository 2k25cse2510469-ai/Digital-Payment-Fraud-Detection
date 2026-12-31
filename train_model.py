import pandas as pd
import pickle

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    roc_auc_score,
    roc_curve
)

import matplotlib.pyplot as plt


# ---------------------------------------
# 1. Load dataset
# ---------------------------------------

data = pd.read_csv("data/transactions.csv")

print("Dataset loaded successfully!")
print()
print("Dataset shape:", data.shape)
print()
print(data.head())


# ---------------------------------------
# 2. Separate features and target
# ---------------------------------------

X = data.drop("is_fraud", axis=1)

y = data["is_fraud"]


# ---------------------------------------
# 3. Categorical features
# ---------------------------------------

categorical_features = [
    "transaction_type"
]


# ---------------------------------------
# 4. Preprocessing
# ---------------------------------------

preprocessor = ColumnTransformer(
    transformers=[
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features
        )
    ],
    remainder="passthrough"
)


# ---------------------------------------
# 5. Random Forest model
# ---------------------------------------

model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)


# ---------------------------------------
# 6. Complete ML pipeline
# ---------------------------------------

pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("model", model)
    ]
)


# ---------------------------------------
# 7. Split dataset
# ---------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


print()
print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))


# ---------------------------------------
# 8. Train model
# ---------------------------------------

print()
print("Training Random Forest model...")

pipeline.fit(X_train, y_train)

print("Training completed!")


# ---------------------------------------
# 9. Predictions
# ---------------------------------------

predictions = pipeline.predict(X_test)
# ---------------------------------------
# ROC-AUC
# ---------------------------------------

probabilities = pipeline.predict_proba(X_test)[:, 1]

roc_auc = roc_auc_score(
    y_test,
    probabilities
)

print()
print("ROC-AUC Score:", round(roc_auc, 4))


# ---------------------------------------
# 10. Accuracy
# ---------------------------------------

accuracy = accuracy_score(
    y_test,
    predictions
)

print()
print("Model Accuracy:", round(accuracy * 100, 2), "%")


# ---------------------------------------
# 11. Classification Report
# ---------------------------------------

print()
print("Classification Report:")
print(
    classification_report(
        y_test,
        predictions
    )
)


# ---------------------------------------
# 12. Confusion Matrix
# ---------------------------------------

print()
print("Confusion Matrix:")

print(
    confusion_matrix(
        y_test,
        predictions
    )
)
# ---------------------------------------
# Confusion Matrix Visualization
# ---------------------------------------

cm = confusion_matrix(
    y_test,
    predictions
)

plt.figure(figsize=(6, 5))

plt.imshow(cm)

plt.title("Confusion Matrix")

plt.xlabel("Predicted Label")
plt.ylabel("Actual Label")

plt.xticks(
    [0, 1],
    ["Normal", "Fraud"]
)

plt.yticks(
    [0, 1],
    ["Normal", "Fraud"]
)

for i in range(2):
    for j in range(2):
        plt.text(
            j,
            i,
            cm[i, j],
            ha="center",
            va="center"
        )

plt.tight_layout()

plt.savefig(
    "confusion_matrix.png"
)

plt.show()
# ---------------------------------------
# ROC Curve
# ---------------------------------------

fpr, tpr, thresholds = roc_curve(
    y_test,
    probabilities
)

plt.figure(figsize=(6, 5))

plt.plot(
    fpr,
    tpr,
    label=f"ROC-AUC = {roc_auc:.2f}"
)

plt.plot(
    [0, 1],
    [0, 1],
    linestyle="--"
)

plt.xlabel("False Positive Rate")

plt.ylabel("True Positive Rate")

plt.title("ROC Curve")

plt.legend()

plt.tight_layout()

plt.savefig(
    "roc_curve.png"
)

plt.show()



# ---------------------------------------
# 13. Feature Importance
# ---------------------------------------

random_forest = pipeline.named_steps["model"]

feature_names = pipeline.named_steps[
    "preprocessor"
].get_feature_names_out()

importances = random_forest.feature_importances_

feature_importance = pd.DataFrame({
    "feature": feature_names,
    "importance": importances
})

feature_importance = feature_importance.sort_values(
    by="importance",
    ascending=False
)

print()
print("Feature Importance:")
print(feature_importance.to_string(index=False))


# ---------------------------------------
# 14. Save trained model
# ---------------------------------------

with open("model.pkl", "wb") as file:

    pickle.dump(
        pipeline,
        file
    )

print()
print("Model saved successfully as model.pkl")