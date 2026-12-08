import csv
import os
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, RandomizedSearchCV
from sklearn.pipeline import Pipeline

from src.preprocessing.dataset import build_preprocessor, load_and_split_data
from src.training.evaluate import evaluate_model


def main():
    raw_data_path = "data/raw/dataset.csv"  # Sesuaikan nama file CSV Anda di data/raw/
    saved_model_dir = "saved_model"
    logs_dir = "logs"

    os.makedirs(saved_model_dir, exist_ok=True)
    os.makedirs(logs_dir, exist_ok=True)

    print("--- Loading and Splitting Data ---")
    X_train, X_test, y_train, y_test = load_and_split_data(raw_data_path)
    print(f"Train shapes: {X_train.shape}, {y_train.shape}")
    print(f"Test shapes : {X_test.shape}, {y_test.shape}\n")

    # 1. Baseline Model: Multiple Linear Regression (MLR)
    print("--- Training Multiple Linear Regression (Baseline) ---")
    mlr_pipeline = Pipeline([
        ("preprocessor", build_preprocessor(X_train, scale_numeric=True)),
        ("regressor", LinearRegression()),
    ])
    mlr_pipeline.fit(X_train, y_train)
    mlr_metrics = evaluate_model(
        mlr_pipeline, X_train, y_train, X_test, y_test, "Multiple Linear Regression"
    )

    # 2. Main Model: Random Forest Regressor + Hyperparameter Tuning
    print("--- Training & Tuning Random Forest Regressor ---")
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
    rf_metrics = evaluate_model(
        best_rf_pipeline, X_train, y_train, X_test, y_test, "Tuned Random Forest Regressor"
    )

    # 3. Simpan Hasil Evaluasi ke logs/training_log.csv
    log_path = os.path.join(logs_dir, "training_log.csv")
    with open(log_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["model", "cv_rmse_mean", "cv_rmse_std", "test_mae", "test_rmse", "test_r2"])
        writer.writerow([
            "MultipleLinearRegression",
            f"{mlr_metrics['cv_rmse_mean']:.6f}",
            f"{mlr_metrics['cv_rmse_std']:.6f}",
            f"{mlr_metrics['test_mae']:.6f}",
            f"{mlr_metrics['test_rmse']:.6f}",
            f"{mlr_metrics['test_r2']:.6f}",
        ])
        writer.writerow([
            "RandomForestRegressor",
            f"{rf_metrics['cv_rmse_mean']:.6f}",
            f"{rf_metrics['cv_rmse_std']:.6f}",
            f"{rf_metrics['test_mae']:.6f}",
            f"{rf_metrics['test_rmse']:.6f}",
            f"{rf_metrics['test_r2']:.6f}",
        ])

    # 4. Simpan Model & Preprocessor ke saved_model/
    print("--- Saving Models ---")
    joblib.dump(
        best_rf_pipeline.named_steps["preprocessor"],
        os.path.join(saved_model_dir, "preprocessor.pkl"),
    )
    joblib.dump(
        best_rf_pipeline.named_steps["regressor"],
        os.path.join(saved_model_dir, "rf_model.pkl"),
    )
    joblib.dump(
        mlr_pipeline,
        os.path.join(saved_model_dir, "mlr_pipeline.pkl"),
    )
    print(f"Model & preprocessor berhasil disimpan di '{saved_model_dir}/'")


if __name__ == "__main__":
    main()