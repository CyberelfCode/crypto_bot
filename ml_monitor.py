"""
Monitors the performance of the deployed ML model in a live or paper trading environment.
"""
import logging
from collections import deque
from datetime import datetime
from pathlib import Path

# Configure a specific logger for the monitor
monitor_logger = logging.getLogger(__name__)

class ModelMonitor:
    """
    Tracks live model performance and triggers alerts if performance degrades.
    """
    def __init__(self, baseline_accuracy: float, window_size: int = 100):
        self.baseline_accuracy = baseline_accuracy
        self.window_size = window_size
        self.predictions = deque(maxlen=window_size)
        self.outcomes = deque(maxlen=window_size)
        self.alert_log_file = Path('logs') / 'ml_alerts.log'

        # Set up a dedicated logger for alerts
        self.alert_logger = logging.getLogger('MLAlerts')
        self.alert_logger.setLevel(logging.WARNING)
        handler = logging.FileHandler(self.alert_log_file)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        self.alert_logger.addHandler(handler)

        monitor_logger.info(f"ModelMonitor initialized with baseline accuracy: {baseline_accuracy:.4f}")

    def record_prediction(self, prediction_id: str, prediction: str, context: dict):
        """Records a prediction made by the model."""
        self.predictions.append({
            'id': prediction_id,
            'timestamp': datetime.now(),
            'prediction': prediction,
            'context': context,
            'outcome': None # To be filled later
        })
        monitor_logger.debug(f"Recorded prediction {prediction_id}: {prediction}")

    def record_outcome(self, prediction_id: str, actual_outcome: bool):
        """Records the actual outcome of a prediction (e.g., whether a trade was profitable)."""
        for pred in self.predictions:
            if pred['id'] == prediction_id:
                pred['outcome'] = actual_outcome
                monitor_logger.debug(f"Recorded outcome for prediction {prediction_id}: {'Profitable' if actual_outcome else 'Not Profitable'}")
                return
        monitor_logger.warning(f"Could not find prediction with ID {prediction_id} to record outcome.")

    def check_performance(self):
        """
        Calculates the live performance and triggers an alert if it drops below a threshold.
        """
        if len(self.predictions) < self.window_size:
            monitor_logger.info(f"Not enough data to check performance (have {len(self.predictions)}/{self.window_size}).")
            return

        # For simplicity, we'll define a "correct" prediction as a BUY signal that leads to a profitable trade,
        # or a SELL signal that leads to a profitable trade (closing a position).
        # This is a simplification and can be improved.
        correct_predictions = 0
        total_predictions_with_outcome = 0

        for pred in self.predictions:
            if pred['outcome'] is not None:
                total_predictions_with_outcome += 1
                if pred['prediction'] in ['BUY', 'SELL'] and pred['outcome'] is True:
                    correct_predictions += 1
        
        if total_predictions_with_outcome == 0:
            monitor_logger.info("No predictions with outcomes yet. Cannot calculate live accuracy.")
            return

        live_accuracy = correct_predictions / total_predictions_with_outcome
        monitor_logger.info(f"Live model accuracy over last {total_predictions_with_outcome} outcomes: {live_accuracy:.4f}")

        # Alerting logic
        accuracy_threshold = self.baseline_accuracy * 0.8 # e.g., alert if accuracy drops by 20%
        if live_accuracy < accuracy_threshold:
            alert_message = (
                f"ML Model Performance Alert: "
                f"Live accuracy ({live_accuracy:.4f}) has dropped below the threshold ({accuracy_threshold:.4f}). "
                f"Baseline accuracy was {self.baseline_accuracy:.4f}."
            )
            self.alert_logger.warning(alert_message)
            monitor_logger.warning(alert_message)

if __name__ == '__main__':
    # Example usage
    monitor = ModelMonitor(baseline_accuracy=0.75)
    
    # Simulate some predictions and outcomes
    for i in range(100):
        pred_id = f"pred_{i}"
        # Simulate a mix of BUY/SELL/HOLD
        pred_signal = ['BUY', 'SELL', 'HOLD'][i % 3]
        monitor.record_prediction(pred_id, pred_signal, {})
        
        # Simulate that only BUY/SELL trades have outcomes
        if pred_signal != 'HOLD':
            # Simulate a 60% success rate
            outcome = (i % 10) < 6
            monitor.record_outcome(pred_id, outcome)
            
    monitor.check_performance()
    
    # Simulate performance degradation
    for i in range(100, 200):
        pred_id = f"pred_{i}"
        pred_signal = ['BUY', 'SELL', 'HOLD'][i % 3]
        monitor.record_prediction(pred_id, pred_signal, {})
        if pred_signal != 'HOLD':
            # Simulate a 30% success rate
            outcome = (i % 10) < 3
            monitor.record_outcome(pred_id, outcome)
            
    monitor.check_performance()
