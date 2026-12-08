import os
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline

from src.preprocessing.dataset import build_preprocessor, load_and_split_data
from src.training.evaluate import evaluate_model

RAW_DATA_PATH = "data/raw/cleaned_student_performance.csv"  # Sesuaikan nama file di data/raw
SAVED_MODEL_DIR = "saved_model"


def run_training():
    os.makedirs(SAVED_MODEL_DIR, exist_ok=True)
    X_train, X_test, y_train, y_test = load_and_split_data(RAW_DATA_PATH)

    # 1. Pipeline Multiple Linear Regression (MLR)
    mlr_pipeline = Pipeline([
        ("preprocessor", build_preprocessor(X_train, scale_numeric=True)),
        ("regressor", LinearRegression()),
    ])
    mlr_pipeline.fit(X_train, y_train)
    evaluate_model(mlr_pipeline, X_train, y_train, X_test, y_test, "Multiple Linear Regression")

    # 2. Pipeline Random Forest Regressor + Hyperparameter Tuning
    rf_base = Pipeline([
        ("preprocessor", build_preprocessor(X_train, scale_numeric=False)),
        ("regressor", RandomForestRegressor(random_state=42, n_jobs=-1)),
    ])

    param_dist = {
        "regressor__n_estimators": [200, 300, 500],
        "regressor__max_depth": [None, 10, 15, 20],
        "regressor__min_samples_split": [2, 5, 10],
        "regressor__min_samples_leaf": [1, 2, 4],
        "regressor__max_features": ["sqrt", "log2", 0.8],
    }

    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    search = RandomizedSearchCV(
        rf_base,
        param_distributions=param_dist,
        n_iter=15,
        cv=cv,
        scoring="neg_root_mean_squared_error",
        random_state=42,
        n_jobs=-1,
    )
    search.fit(X_train, y_train)

    best_rf_pipeline = search.best_estimator_
    print(f"Best RF Params: {search.best_params_}\n")
    evaluate_model(best_rf_pipeline, X_train, y_train, X_test, y_test, "Tuned Random Forest Regressor")

    # 3. Simpan artefak ke saved_model/ (sesuai penamaan preprocessor.pkl di repo)
    joblib.dump(best_rf_pipeline.named_steps["preprocessor"], os.path.join(SAVED_MODEL_DIR, "preprocessor.pkl"))
    joblib.dump(best_rf_pipeline.named_steps["regressor"], os.path.join(SAVED_MODEL_DIR, "rf_model.pkl"))
    joblib.dump(mlr_pipeline, os.path.join(SAVED_MODEL_DIR, "mlr_pipeline.pkl"))
    print(f"Artefak berhasil disimpan ke folder '{SAVED_MODEL_DIR}/'")


if __name__ == "__main__":
    run_training()