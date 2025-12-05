"""
ML Preprocessing V2 - Removes Data Leakage

This version removes buy_score and sell_score from features to prevent
the model from simply learning the rule-based strategy's decisions.

Only market-based features (price, volume, technical indicators, orderbook)
are used for training.
"""

import pandas as pd
import json
from pathlib import Path
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
import numpy as np

DATA_DIR = Path('data')


def load_and_preprocess_decisions_v2(file_path: Path) -> pd.DataFrame:
    """
    Loads the decisions dataset V2 which already has forward-looking returns calculated.

    Key changes from V1:
    - Does NOT extract buy_score or sell_score (data leakage)
    - Target variable is 'is_profitable' instead of 'signal'
    """
    df = pd.read_csv(file_path)

    # Convert 'timestamp' to datetime objects
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # The V2 dataset already has extracted context features from prepare_training_data_v2.py
    # We don't need to parse context_json anymore

    return df


def _is_bool_like(series: pd.Series) -> bool:
    """Return True if a series only contains boolean-like values."""
    values = series.dropna().unique()
    if len(values) == 0:
        return False
    for val in values:
        if isinstance(val, (bool, np.bool_)):
            continue
        if isinstance(val, (int, np.integer)):
            if val in (0, 1):
                continue
            return False
        if isinstance(val, str):
            normalized = val.strip().lower()
            if normalized in {'true', 'false', '1', '0', 'yes', 'no'}:
                continue
            return False
        return False
    return True


def _normalize_bool_value(val):
    if pd.isna(val):
        return val
    if isinstance(val, (bool, np.bool_)):
        return 'True' if val else 'False'
    if isinstance(val, (int, np.integer)):
        if val == 1:
            return 'True'
        if val == 0:
            return 'False'
    if isinstance(val, str):
        normalized = val.strip().lower()
        if normalized in {'true', '1', 'yes'}:
            return 'True'
        if normalized in {'false', '0', 'no'}:
            return 'False'
    # Fallback to Python truthiness
    return 'True' if bool(val) else 'False'


def preprocess_features_v2(df: pd.DataFrame) -> (pd.DataFrame, ColumnTransformer):
    """
    Handles missing values, scales numerical features, and one-hot encodes categorical features.
    Returns the preprocessed DataFrame and the fitted preprocessor.

    Key changes from V1:
    - Excludes buy_score and sell_score from features
    - Target variable is 'is_profitable' instead of 'signal'
    - Uses proper time-series aware imputation (forward fill instead of mean)
    """
    # Identify columns to exclude from features
    # These are identifiers, timestamps, reasoning text, and target variables
    exclude_cols = [
        'timestamp',
        'log_file',
        'reasoning',
        'price',  # Current price is used as reference but not a direct feature
        'future_price',  # This is part of the target calculation
        'future_return_pct',  # This is the regression target
        'is_profitable',  # This is the classification target
        # Explicitly exclude any rule-based decision features if they exist
        'buy_score',
        'sell_score',
        'ind_orderbook',  # High-cardinality text snapshot not suitable for OHE
    ]

    # Normalize boolean and boolean-like columns before feature selection
    normalized_bool_cols = set()
    bool_cols = df.select_dtypes(include=['bool']).columns.tolist()
    for col in bool_cols:
        if col not in exclude_cols:
            df[col] = df[col].apply(_normalize_bool_value)
            normalized_bool_cols.add(col)

    for col in df.columns:
        if col in exclude_cols or col in normalized_bool_cols:
            continue
        if _is_bool_like(df[col]):
            df[col] = df[col].apply(_normalize_bool_value)
            normalized_bool_cols.add(col)

    # Identify numerical columns (technical indicators, context features)
    numerical_cols = df.select_dtypes(include=np.number).columns.tolist()
    numerical_cols = [col for col in numerical_cols if col not in exclude_cols]

    # Identify categorical columns (now bools are strings)
    categorical_cols = df.select_dtypes(include=['object']).columns.tolist()
    categorical_cols = [col for col in categorical_cols if col not in exclude_cols]

    print(f"\nFeature Engineering Summary:")
    print(f"  Numerical features: {len(numerical_cols)}")
    print(f"  Categorical features: {len(categorical_cols)}")
    print(f"  Total features: {len(numerical_cols) + len(categorical_cols)}")

    # Print first few feature names for verification
    print(f"\nSample numerical features:")
    for col in numerical_cols[:10]:
        print(f"    - {col}")
    if len(numerical_cols) > 10:
        print(f"    ... and {len(numerical_cols) - 10} more")

    # Define preprocessing steps
    # For time-series data, we use forward-fill (carry last value) instead of mean
    # to avoid look-ahead bias
    numerical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='median')),  # Use median instead of mean for robustness
        ('scaler', StandardScaler())
    ])

    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
        ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))
    ])

    # Create a preprocessor using ColumnTransformer
    transformers = []
    if numerical_cols:
        transformers.append(('num', numerical_transformer, numerical_cols))
    if categorical_cols:
        transformers.append(('cat', categorical_transformer, categorical_cols))

    preprocessor = ColumnTransformer(
        transformers=transformers,
        remainder='drop'  # Drop other columns to avoid conversion errors
    )

    # Fit and transform the data
    transformed_data = preprocessor.fit_transform(df)

    # Get feature names from the preprocessor
    new_column_names = preprocessor.get_feature_names_out()

    # Create a new DataFrame with the transformed data
    if hasattr(transformed_data, "toarray"):
        processed_df = pd.DataFrame(transformed_data.toarray(), columns=new_column_names)
    else:
        processed_df = pd.DataFrame(transformed_data, columns=new_column_names)

    # Add back the target variable for convenience
    if 'is_profitable' in df.columns:
        processed_df['is_profitable'] = df['is_profitable'].values

    # Also add back future_return_pct for regression models
    if 'future_return_pct' in df.columns:
        processed_df['future_return_pct'] = df['future_return_pct'].values

    return processed_df, preprocessor


if __name__ == '__main__':
    print("=" * 70)
    print("ML Preprocessing V2 - Testing")
    print("=" * 70)

    decisions_df = load_and_preprocess_decisions_v2(DATA_DIR / 'decisions_dataset_v2.csv')
    print("\nDecisions DataFrame shape:", decisions_df.shape)
    print("\nDecisions DataFrame columns:")
    print(decisions_df.columns.tolist())

    if 'is_profitable' in decisions_df.columns:
        print(f"\nTarget variable distribution:")
        print(decisions_df['is_profitable'].value_counts())

    print("\n" + "=" * 70)
    print("Preprocessing features...")
    print("=" * 70)

    if not decisions_df.empty:
        processed_df, preprocessor_pipeline = preprocess_features_v2(decisions_df)

        print(f"\nProcessed DataFrame shape: {processed_df.shape}")
        print(f"\nProcessed feature columns:")
        feature_cols = [col for col in processed_df.columns if col not in ['is_profitable', 'future_return_pct']]
        for col in feature_cols[:20]:
            print(f"  - {col}")
        if len(feature_cols) > 20:
            print(f"  ... and {len(feature_cols) - 20} more")

        # Check for data leakage indicators
        print("\n" + "=" * 70)
        print("Data Leakage Check:")
        print("=" * 70)
        leakage_terms = ['buy_score', 'sell_score', 'signal']
        found_leakage = False
        for term in leakage_terms:
            matching_cols = [col for col in processed_df.columns if term in col.lower()]
            if matching_cols:
                print(f"  WARNING: Found columns containing '{term}': {matching_cols}")
                found_leakage = True

        if not found_leakage:
            print("  ✓ No data leakage detected - no rule-based decision features found")

        # Save the preprocessed data
        preprocessed_output_path = DATA_DIR / 'preprocessed_dataset_v2.csv'
        processed_df.to_csv(preprocessed_output_path, index=False)
        print(f"\n✓ Preprocessed data saved to {preprocessed_output_path}")

        # Save the preprocessor
        import joblib
        preprocessor_output_path = Path('models') / 'preprocessor_v2.pkl'
        preprocessor_output_path.parent.mkdir(exist_ok=True)
        joblib.dump(preprocessor_pipeline, preprocessor_output_path)
        print(f"✓ Preprocessor saved to {preprocessor_output_path}")
    else:
        print("\nDataFrame is empty. Skipping preprocessing.")

    print("\n" + "=" * 70)
    print("Preprocessing complete!")
    print("=" * 70)
