import json
from pathlib import Path
import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedGroupKFold, cross_validate, RandomizedSearchCV
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix)
from src.data.prepare import load_and_validate, feature_frame, patient_group_split
from config import DATA_PATH, ARTIFACT_DIR

def train(data_path=DATA_PATH, artifact_dir=ARTIFACT_DIR):
    df = load_and_validate(data_path)
    X, y = feature_frame(df)
    train_idx, test_idx = patient_group_split(df, test_size=.2, random_state=42)
    X_train, X_test, y_train, y_test = X.iloc[train_idx], X.iloc[test_idx], y.iloc[train_idx], y.iloc[test_idx]
    groups_train = df.patient_nbr.iloc[train_idx]
    cats = X.select_dtypes(include=["object", "category"]).columns.tolist()
    nums = [c for c in X.columns if c not in cats]
    prep = ColumnTransformer([("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), nums),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore", min_frequency=10))]), cats)])
    models = {"logistic_regression": LogisticRegression(class_weight="balanced", max_iter=1000),
              "random_forest": RandomForestClassifier(n_estimators=160, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=-1, random_state=42)}
    try:
        from xgboost import XGBClassifier
        positives = max(int(y_train.sum()), 1); negatives = int(len(y_train) - y_train.sum())
        models["xgboost"] = XGBClassifier(n_estimators=180, max_depth=5, learning_rate=.05, subsample=.85, colsample_bytree=.85, eval_metric="logloss", scale_pos_weight=negatives / positives, n_jobs=-1, random_state=42)
    except ImportError: pass
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=42)
    results = {}
    for name, model in models.items():
        pipe = Pipeline([("preprocess", prep), ("model", model)])
        # Small reproducible randomized search, fit only on the training partition.
        search_space = {"model__C": [.1, 1.0, 5.0]} if name == "logistic_regression" else (
            {"model__max_depth": [None, 12, 24], "model__min_samples_leaf": [2, 5, 10]} if name == "random_forest" else
            {"model__max_depth": [3, 5, 7], "model__learning_rate": [.03, .05, .1]})
        search = RandomizedSearchCV(pipe, search_space, n_iter=min(3, np.prod([len(v) for v in search_space.values()])), scoring="average_precision", cv=StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=24), n_jobs=1, random_state=42, refit=True)
        search.fit(X_train, y_train, groups=groups_train)
        pipe = search.best_estimator_
        scores = cross_validate(pipe, X_train, y_train, groups=groups_train, cv=cv, scoring={"recall":"recall", "precision":"precision", "pr_auc":"average_precision", "roc_auc":"roc_auc"}, n_jobs=1)
        pipe.fit(X_train, y_train)
        prob = pipe.predict_proba(X_test)[:, 1]
        pred = (prob >= .5).astype(int)
        results[name] = {"best_params": search.best_params_, "cv_mean": {metric: float(np.mean(scores[f"test_{metric}"])) for metric in ["recall", "precision", "pr_auc", "roc_auc"]},
          "test": {"accuracy":float(accuracy_score(y_test,pred)), "precision":float(precision_score(y_test,pred,zero_division=0)), "recall":float(recall_score(y_test,pred,zero_division=0)), "f1":float(f1_score(y_test,pred,zero_division=0)), "roc_auc":float(roc_auc_score(y_test,prob)), "pr_auc":float(average_precision_score(y_test,prob)), "confusion_matrix":confusion_matrix(y_test,pred).tolist(), "threshold":.5}}
        results[name]["pipeline"] = pipe
    selected = max(results, key=lambda n: (results[n]["cv_mean"]["pr_auc"], results[n]["cv_mean"]["recall"]))
    artifact_dir = Path(artifact_dir); artifact_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(results[selected]["pipeline"], artifact_dir / "pipeline.joblib")
    public = {n: {"best_params":v["best_params"], "cv_mean":v["cv_mean"], "test":v["test"]} for n,v in results.items()}
    (artifact_dir / "metrics.json").write_text(json.dumps({"selected_model":selected,"rows":len(df),"target_positive_rate":float(y.mean()),"test_rows":len(y_test),"split":"stratified patient-grouped holdout; grouped stratified 3-fold CV","models":public},indent=2))
    return selected, public

if __name__ == "__main__":
    selected, metrics = train(); print(json.dumps({"selected_model":selected,"metrics":metrics}, indent=2))
