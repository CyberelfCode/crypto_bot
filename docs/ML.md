# Machine Learning Framework for the Autonomous Trading Bot

This document describes the machine learning framework and the "Path to True Autonomy" for the self-learning trading bot.

## Overview

The trading bot includes a self-learning framework that allows it to learn from its past performance and automatically improve its trading strategy over time. This is achieved through an automated ML pipeline that retrains, evaluates, and deploys new models without manual intervention.

The core of this framework is the `ml_orchestrator.py` script, which automates the entire ML lifecycle.

## The ML Pipeline (`ml_orchestrator.py`)

The `ml_orchestrator.py` script orchestrates the following steps:

1.  **Automated Data Pipeline:**
    *   The script first runs `prepare_training_data.py` to convert the raw log files (`logs/decisions_*.log`, `logs/trades_*.log`) into structured CSV datasets (`data/decisions_dataset.csv`, `data/trades_dataset.csv`).
    *   It then uses the functions in `ml_preprocessing.py` to perform feature engineering (extracting data from `context_json`), align decisions with trade outcomes, and apply preprocessing steps (imputation, scaling, encoding).
    *   The final, training-ready dataset is saved to `data/preprocessed_dataset.csv`.
    *   The fitted `preprocessor` object is saved to `models/preprocessor.pkl`.

2.  **Automated Model Retraining:**
    *   The orchestrator loads the `preprocessed_dataset.csv`.
    *   It trains a `RandomForestClassifier` model to predict the `signal` (`BUY`/`SELL`/`HOLD`).
    *   The newly trained model is saved with a timestamp to the `models/` directory (e.g., `signal_model_20251129_140000.pkl`).

3.  **Automated Model Evaluation and Promotion:**
    *   After a new model is trained, it is evaluated against the current production model (`models/production_model.pkl`) on a consistent test set.
    *   The evaluation metric is accuracy.
    *   If the new model has a higher accuracy, it is "promoted" to become the new production model. This is done by renaming the new model's file to `production_model.pkl`.
    *   The old production model is archived with a timestamp (e.g., `production_model_archived_20251129_140000.pkl`).

This entire process creates a closed-loop, self-improving system.

## How to Use the Self-Learning System

1.  **Generate Data:**
    *   Run the bot in its default `rule_based` mode to generate log data.
    *   `python bot.py`

2.  **Create the First ML Model:**
    *   Run the `ml_orchestrator.py` script. This will process the logs and create the first `production_model.pkl` and `preprocessor.pkl`.
    *   `python ml_orchestrator.py`

3.  **Switch to the ML Strategy:**
    *   In your `.env` file, set `STRATEGY_TYPE=ml`.

4.  **Run the Bot with the ML Strategy:**
    *   Start the bot. It will now load `models/production_model.pkl` and `models/preprocessor.pkl` and use the ML model to make its trading decisions.
    *   `python bot.py`

5.  **Iterate and Improve:**
    *   As the bot runs with the ML strategy, it will continue to generate logs.
    *   Periodically, you can re-run `ml_orchestrator.py` to train a new model on all the accumulated data. The system will automatically evaluate the new model and promote it if it's better, ensuring the bot's strategy continuously improves.

## The ML Model

*   **Model:** `RandomForestClassifier` from `scikit-learn`. This is an ensemble model that is robust, performs well on tabular data, and provides insights into feature importance.
*   **Target Variable:** `signal` (`BUY`, `SELL`, `HOLD`).
*   **Features:** The model is trained on a wide range of features, including:
    *   **Technical Indicators:** RSI, MACD, EMA, Stochastic Oscillator, ATR.
    *   **Order Book Data:** Mid price, spread, imbalance.
    *   **Decision Context:** Buy/sell scores, volatility checks, trend gap percentage.
    *   **Trade Data:** Information from past trades (when aligned).

This data-rich approach allows the model to learn complex, non-linear relationships in the market data and make more informed trading decisions.

## Monitoring and Alerting

To ensure the reliability of the ML-based strategy, a monitoring and alerting system (`ml_monitor.py`) has been implemented.

### Overview

The `ModelMonitor` class tracks the live performance of the deployed ML model and triggers alerts if performance degrades significantly. This is a crucial component for identifying when the model may no longer be effective due to changes in market dynamics (concept drift).

### How it Works

1.  **Initialization:** When the bot is started with the `ml` strategy, the `ModelMonitor` is initialized with a baseline performance metric (e.g., the accuracy of the model on its test set).
2.  **Prediction Recording:** Every time the ML model makes a prediction (`BUY`, `SELL`, or `HOLD`), the prediction and its context are recorded.
3.  **Outcome Recording:** When a trade based on an ML prediction is closed, the outcome (i.e., whether the trade was profitable) is linked back to the original prediction.
4.  **Performance Check:** Periodically, the monitor calculates the model's accuracy on the most recent trades (a "live accuracy" score).
5.  **Alerting:** If the live accuracy drops below a certain threshold (e.g., 80% of the baseline accuracy), a warning is logged to `logs/ml_alerts.log`.

### Alert Log

Alerts are saved in `logs/ml_alerts.log`. An alert message will look like this:

```
2025-11-29 15:00:00 - WARNING - ML Model Performance Alert: Live accuracy (0.5500) has dropped below the threshold (0.6000). Baseline accuracy was 0.7500.
```

Reviewing this log file can help you decide when it's necessary to retrain the model by running `ml_orchestrator.py`.
