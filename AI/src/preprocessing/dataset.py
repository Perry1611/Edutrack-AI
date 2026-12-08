import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ORDINAL_MAPPINGS = {
    "Parental_Involvement": ["Low", "Medium", "High"],
    "Access_to_Resources": ["Low", "Medium", "High"],
    "Motivation_Level": ["Low", "Medium", "High"],
    "Family_Income": ["Low", "Medium", "High"],
    "Teacher_Quality": ["Low", "Medium", "High"],
    "Peer_Influence": ["Negative", "Neutral", "Positive"],
    "Parental_Education_Level": ["High School", "College", "Postgraduate"],
    "Distance_from_Home": ["Near", "Moderate", "Far"],
}


def _remove_iqr_outliers(df: pd.DataFrame, col: str) -> pd.DataFrame:
    q1 = df[col].quantile(0.25)
    q3 = df[col].quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return df[(df[col] >= lower) & (df[col] <= upper)]


def load_and_split_data(csv_path: str, test_size: float = 0.2, random_state: int = 42):
    df = pd.read_csv(csv_path)

    # 1. Hapus duplikat & baris dengan target Exam_Score kosong
    df = df.drop_duplicates().dropna(subset=["Exam_Score"]).copy()

    # 2. Filter batas valid domain (0 - 100)
    df = df[(df["Exam_Score"] >= 0) & (df["Exam_Score"] <= 100)].copy()
    if "Attendance" in df.columns:
        df = df[(df["Attendance"] >= 0) & (df["Attendance"] <= 100)].copy()

    # 3. Hapus outlier ekstrem pada Hours_Studied & Attendance (sesuai tahap wrangling)
    for col in ["Hours_Studied", "Attendance"]:
        if col in df.columns:
            df = _remove_iqr_outliers(df, col)

    if "Performance_Category" in df.columns:
        df = df.drop(columns=["Performance_Category"])

    X = df.drop(columns=["Exam_Score"])
    y = df["Exam_Score"]

    return train_test_split(X, y, test_size=test_size, random_state=random_state)


def build_preprocessor(X: pd.DataFrame, scale_numeric: bool = True) -> ColumnTransformer:
    ordinal_cols = [col for col in ORDINAL_MAPPINGS if col in X.columns]
    ordinal_categories = [ORDINAL_MAPPINGS[col] for col in ordinal_cols]

    nominal_cols = [
        col for col in X.select_dtypes(include=["object", "category"]).columns
        if col not in ordinal_cols
    ]
    numeric_cols = X.select_dtypes(include=["int64", "float64"]).columns.tolist()

    if scale_numeric:
        # Pipeline untuk Multiple Linear Regression (Impute -> Encode -> Scale)
        num_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ])
        ord_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("enc", OrdinalEncoder(categories=ordinal_categories, handle_unknown="use_encoded_value", unknown_value=-1)),
            ("scaler", StandardScaler()),
        ])
        nom_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("enc", OneHotEncoder(drop="first", handle_unknown="ignore")),
        ])
    else:
        # Pipeline untuk Random Forest Regressor (Impute -> Encode, tanpa scaling)
        num_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
        ])
        ord_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("enc", OrdinalEncoder(categories=ordinal_categories, handle_unknown="use_encoded_value", unknown_value=-1)),
        ])
        nom_transformer = Pipeline([
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("enc", OneHotEncoder(handle_unknown="ignore")),
        ])

    return ColumnTransformer(
        transformers=[
            ("num", num_transformer, numeric_cols),
            ("ord", ord_transformer, ordinal_cols),
            ("nom", nom_transformer, nominal_cols),
        ]
    )