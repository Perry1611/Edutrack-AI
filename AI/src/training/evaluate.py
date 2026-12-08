import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import KFold, cross_val_score


def evaluate_model(model, X_train, y_train, X_test, y_test, model_name: str = "Model"):
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    cv_rmse = -cross_val_score(
        model, X_train, y_train, cv=cv, scoring="neg_root_mean_squared_error", n_jobs=-1
    )

    y_pred = model.predict(X_test)
    metrics = {
        "cv_rmse_mean": float(np.mean(cv_rmse)),
        "cv_rmse_std": float(np.std(cv_rmse)),
        "test_mae": float(mean_absolute_error(y_test, y_pred)),
        "test_rmse": float(root_mean_squared_error(y_test, y_pred)),
        "test_r2": float(r2_score(y_test, y_pred)),
    }

    print(f"=== {model_name} ===")
    print(f"CV RMSE (5-Fold) : {metrics['cv_rmse_mean']:.4f} (+/- {metrics['cv_rmse_std']:.4f})")
    print(f"Test MAE         : {metrics['test_mae']:.4f}")
    print(f"Test RMSE        : {metrics['test_rmse']:.4f}")
    print(f"Test R2          : {metrics['test_r2']:.4f}\n")

    return metrics