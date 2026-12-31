import os
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

BASE_DIR = Path(__file__).resolve().parent
DATASETS_DIR = BASE_DIR / "datasets"
MODELS_DIR = BASE_DIR / "models"
DATASETS_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

RAW_DATASET_PATH = DATASETS_DIR / "Crop_recommendation.csv"
STANDARD_DATASET_PATH = DATASETS_DIR / "crop_data.csv"
MODEL_PATH = MODELS_DIR / "crop_model.pkl"

FEATURE_COLS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


def main() -> None:
    if not RAW_DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {RAW_DATASET_PATH}. Please place Crop_recommendation.csv in datasets/."
        )

    df = pd.read_csv(RAW_DATASET_PATH)
    target_col = "label" if "label" in df.columns else "crop"

    # Clean missing values and standardize crop labels to Title Case
    df = df.dropna(subset=FEATURE_COLS + [target_col]).copy()
    df["crop"] = df[target_col].astype(str).str.strip().str.title()

    clean_df = df[FEATURE_COLS + ["crop"]].copy()
    clean_df.to_csv(STANDARD_DATASET_PATH, index=False)
    print(f"Standardized dataset saved to {STANDARD_DATASET_PATH}")
    print(f"Total rows: {len(clean_df)}, Unique crops: {clean_df['crop'].nunique()}")
    print("Crops:", sorted(clean_df["crop"].unique().tolist()))

    le = LabelEncoder()
    y = le.fit_transform(clean_df["crop"])
    X = clean_df[FEATURE_COLS]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = RandomForestClassifier(n_estimators=200, random_state=42)
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"Test Accuracy: {acc:.4f}")
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    joblib.dump(
        {
            "model": clf,
            "label_encoder": le,
            "features": FEATURE_COLS,
            "dataset_source": "Crop_recommendation.csv",
        },
        MODEL_PATH,
    )
    print(f"Model saved to {MODEL_PATH} with {len(le.classes_)} crop classes.")


if __name__ == "__main__":
    main()
