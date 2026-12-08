import os
import joblib
import pandas as pd

SAVED_MODEL_DIR = "saved_model"


class ExamScorePredictor:
    def __init__(self, model_dir: str = SAVED_MODEL_DIR):
        # Gunakan mlr_pipeline.pkl sebagai model terbaik (sudah termasuk preprocessor)
        self.pipeline = joblib.load(os.path.join(model_dir, "mlr_pipeline.pkl"))
        self.preprocessor = self.pipeline.named_steps["preprocessor"]
        self.model = self.pipeline.named_steps["regressor"]

    def predict(self, input_data: dict | pd.DataFrame) -> float | list[float]:
        is_single = isinstance(input_data, dict)
        df = pd.DataFrame([input_data]) if is_single else input_data.copy()

        preds = self.pipeline.predict(df)
        preds = [round(float(max(0.0, min(100.0, p))), 2) for p in preds]
        return preds[0] if is_single else preds


# Backward-compatible helper functions
def load_inference_components(model_dir: str = SAVED_MODEL_DIR):
    pipeline = joblib.load(os.path.join(model_dir, "mlr_pipeline.pkl"))
    return pipeline.named_steps["regressor"], pipeline.named_steps["preprocessor"]


def preprocess_input(input_data: dict | pd.DataFrame, preprocessor):
    df = pd.DataFrame([input_data]) if isinstance(input_data, dict) else input_data.copy()
    return preprocessor.transform(df)


def predict(model, processed_data) -> float:
    pred = model.predict(processed_data)[0]
    return round(float(max(0.0, min(100.0, pred))), 2)