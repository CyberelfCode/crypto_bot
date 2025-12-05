import pandas as pd
import json
from pathlib import Path
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
import numpy as np

DATA_DIR = Path('data')

def load_and_preprocess_decisions(file_path: Path) -> pd.DataFrame:
    """
    Loads the decisions dataset and extracts features from the 'context_json' column.
    """
    df = pd.read_csv(file_path)

    # Initialize new columns with default values to handle potential missing keys
    df['buy_score'] = 0.0
    df['sell_score'] = 0.0
    df['volatility_ok'] = True
    df['volatility_reason'] = None
    df['atr'] = None
    df['atr_percent'] = None
    df['trend_gap_pct'] = None
    df['orderbook_mid_price'] = None
    df['orderbook_spread_percent'] = None
    df['orderbook_imbalance'] = None

    def extract_context_features(row):
        if pd.notna(row['context_json']) and row['context_json']:
            try:
                context = json.loads(row['context_json'])
                row['buy_score'] = context.get('buy_score', 0.0)
                row['sell_score'] = context.get('sell_score', 0.0)
                row['volatility_ok'] = context.get('volatility_ok', True)
                row['volatility_reason'] = context.get('volatility_reason')
                row['atr'] = context.get('atr')
                row['atr_percent'] = context.get('atr_percent')
                row['trend_gap_pct'] = context.get('trend_gap_pct')

                orderbook = context.get('orderbook')
                if isinstance(orderbook, dict):
                    row['orderbook_mid_price'] = orderbook.get('mid_price')
                    row['orderbook_spread_percent'] = orderbook.get('spread_percent')
                    row['orderbook_imbalance'] = orderbook.get('imbalance')
            except json.JSONDecodeError:
                pass # Handle malformed JSON if necessary

        return row

    df = df.apply(extract_context_features, axis=1)

    # Convert 'timestamp' to datetime objects
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    # Drop the original 'context_json' column as its features have been extracted
    df = df.drop(columns=['context_json'])

    return df

def load_and_preprocess_trades(file_path: Path) -> pd.DataFrame:
    """
    Loads and preprocesses the trades dataset.
    """
    df = pd.read_csv(file_path)

    # Convert 'timestamp' to datetime objects
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    return df

def align_decisions_with_trades(decisions_df: pd.DataFrame, trades_df: pd.DataFrame, time_window_seconds: int = 60) -> pd.DataFrame:
    """
    Aligns decisions with subsequent trades within a given time window.
    Each decision will be linked to the first BUY/SELL trade that occurs after it.
    """
    aligned_data = []

    # Sort both dataframes by timestamp to ensure chronological order
    decisions_df = decisions_df.sort_values(by='timestamp').reset_index(drop=True)
    trades_df = trades_df.sort_values(by='timestamp').reset_index(drop=True)

    trade_index = 0
    for idx, decision_row in decisions_df.iterrows():
        # Look for a trade that happens after the decision
        # We need to find the first trade whose timestamp is AFTER the decision timestamp
        # AND within the time_window_seconds from the decision timestamp
        
        found_trade = False
        for i in range(trade_index, len(trades_df)):
            trade_row = trades_df.iloc[i]

            # Check if the trade occurred after the decision and within the time window
            if trade_row['timestamp'] > decision_row['timestamp'] and \
               (trade_row['timestamp'] - decision_row['timestamp']).total_seconds() <= time_window_seconds:
                
                # Link decision to this trade
                merged_row = decision_row.to_dict()
                
                # Prefix trade columns to avoid name collisions, except for timestamp
                for col_name, value in trade_row.items():
                    if col_name != 'timestamp':
                        merged_row[f'trade_{col_name}'] = value
                
                aligned_data.append(merged_row)
                trade_index = i # Stay at this trade for the next decision, as multiple decisions might lead to the same trade
                found_trade = True
                break
            
            # If the trade timestamp is already too far past the decision,
            # it means we've missed the window for this decision
            if trade_row['timestamp'] > decision_row['timestamp'] + pd.Timedelta(seconds=time_window_seconds):
                break
        
        if not found_trade:
            # If no trade found within the window, still add the decision with NaN for trade info
            merged_row = decision_row.to_dict()
            for col_name in trades_df.columns:
                if col_name != 'timestamp':
                    merged_row[f'trade_{col_name}'] = np.nan # Use np.nan for numerical and None for object/category
            aligned_data.append(merged_row)

    return pd.DataFrame(aligned_data)


def preprocess_features(df: pd.DataFrame) -> (pd.DataFrame, ColumnTransformer):
    """
    Handles missing values, scales numerical features, and one-hot encodes categorical features.
    Returns the preprocessed DataFrame and the fitted preprocessor.
    """
    # Identify numerical and categorical columns
    # Exclude identifier columns and target variables if they exist
    exclude_cols = ['timestamp', 'log_file', 'reasoning', 'signal', 'volatility_reason', # Decision specific
                    'trade_timestamp', 'trade_log_file', 'trade_reason', 'trade_type', # Trade specific and potential targets
                    'ind_orderbook'] # Exclude orderbook (too many unique values, should be parsed separately)
    
    numerical_cols = df.select_dtypes(include=np.number).columns.tolist()
    numerical_cols = [col for col in numerical_cols if col not in exclude_cols]

    categorical_cols = df.select_dtypes(include='object').columns.tolist()
    categorical_cols = [col for col in categorical_cols if col not in exclude_cols]
    
    # Define preprocessing steps
    numerical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='mean')),
        ('scaler', StandardScaler())
    ])

    categorical_transformer = Pipeline(steps=[
        ('imputer', SimpleImputer(strategy='constant', fill_value='missing')),
        ('onehot', OneHotEncoder(handle_unknown='ignore'))
    ])

    # Create a preprocessor using ColumnTransformer
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', numerical_transformer, numerical_cols),
            ('cat', categorical_transformer, categorical_cols)
        ],
        remainder='drop' # Drop other columns to avoid conversion errors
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
    
    # Add back the signal column for convenience, as it's needed for training
    if 'signal' in df.columns:
        processed_df['signal'] = df['signal'].values

    return processed_df, preprocessor


if __name__ == '__main__':
    from sklearn.impute import SimpleImputer # Import SimpleImputer here for the example

    decisions_df = load_and_preprocess_decisions(DATA_DIR / 'decisions_dataset.csv')
    print("Decisions DataFrame head:")
    print(decisions_df.head())
    print("\nDecisions DataFrame info:")
    decisions_df.info()

    trades_df = load_and_preprocess_trades(DATA_DIR / 'trades_dataset.csv')
    print("\nTrades DataFrame head:")
    print(trades_df.head())
    print("\nTrades DataFrame info:")
    trades_df.info()

    aligned_df = align_decisions_with_trades(decisions_df.copy(), trades_df.copy(), time_window_seconds=10)
    print("\nAligned DataFrame head:")
    print(aligned_df.head())
    print("\nAligned DataFrame info:")
    aligned_df.info()
    print("\nAligned DataFrame columns:")
    print(aligned_df.columns.tolist())

    # Preprocess features
    # First, let's make a copy and ensure target/identifier columns are handled
    if not aligned_df.empty:
        df_for_preprocessing = aligned_df.copy()
        
        processed_df, preprocessor_pipeline = preprocess_features(df_for_preprocessing)
        print("\nProcessed DataFrame head (features only):")
        print(processed_df.head())
        print("\nProcessed DataFrame info (features only):")
        processed_df.info()
        
        # Save the preprocessed data
        preprocessed_output_path = DATA_DIR / 'preprocessed_dataset.csv'
        processed_df.to_csv(preprocessed_output_path, index=False)
        print(f"\nPreprocessed data saved to {preprocessed_output_path}")
    else:
        print("\nAligned DataFrame is empty. Skipping preprocessing.")
