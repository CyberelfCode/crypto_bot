# BiBoBot Folder Structure

## Root Directory

### Core Bot Files
- `bot.py` - Main trading bot orchestrator
- `bot_with_ui.py` - Bot with web UI interface
- `config.py` - Configuration management
- `data_fetcher.py` - Binance API integration
- `paper_trader.py` - Simulated trading environment
- `strategy.py` - Rule-based trading strategy

### ML Strategy Files (Used by Bot at Runtime)
- `ml_strategy.py` - ML strategy V1 (mimics rules)
- `ml_strategy_v2.py` - ML strategy V2 (predicts profitability)
- `ml_strategy_simple.py` - Simple ML strategy
- `ml_monitor.py` - Live model performance monitoring

### Support Files
- `analytics.py` - Trade performance analysis
- `api_server.py` - Flask REST API for web UI
- `logger_setup.py` - Logging infrastructure
- `colors.py` - Color utilities for console output
- `generate_daily_report.py` - HTML report generation

### Features (Used by Bot)
- `auto_optimizer.py` - Automated parameter optimization
- `goal_tracker.py` - Goal-based trading tracking
- `safety_monitor.py` - Safety monitoring

## Subdirectories

### `/machine_learning/`
**ML Training Scripts** - Used offline to train models

#### V2 Pipeline (Recommended)
- `prepare_training_data_v2.py`
- `ml_preprocessing_v2.py`
- `ml_orchestrator_v2.py`

#### V1 Pipeline (Legacy)
- `prepare_training_data.py`
- `ml_preprocessing.py`
- `ml_orchestrator.py`

#### Specialized Training
- `ml_train_simple.py`
- `ml_train_filtered.py`
- `ml_retrain_filtered.py`
- `retrain_all_data.py`
- `retrain_robust_model.py`
- `reduce_features.py`

#### Testing
- `test_model.py`
- `test_import.py`
- `validate_simple_model.py`

See: `machine_learning/README.md`

### `/backup/`
**Old & Archived Files** - Not actively used

- Old shell scripts
- Archive directories
- Historical data packages

See: `backup/README.md`

### `/ui/`
**Web Interface** - Frontend files
- HTML, CSS, JavaScript for web UI

### `/docs/`
**Documentation** - All documentation files
- ML guides, migration docs, technical papers

### `/logs/`
**Runtime Logs** - Generated during bot operation
- Decision logs, trade logs, system logs

### `/data/`
**Training Data** - ML datasets
- CSV files for training

### `/models/`
**Trained Models** - ML model files
- Production models, preprocessors

## How to Use

### Running the Bot
```bash
# From /root/bibobot/
python bot.py
```

### Training ML Models
```bash
# From /root/bibobot/
python machine_learning/ml_orchestrator_v2.py
```

### API Server
```bash
# From /root/bibobot/
python api_server.py
```

## Import Dependencies

**bot.py imports:**
- strategy.py
- ml_strategy.py
- ml_strategy_simple.py
- ml_monitor.py
- auto_optimizer.py
- safety_monitor.py
- goal_tracker.py
- paper_trader.py
- data_fetcher.py
- config.py
- analytics.py
- logger_setup.py

**bot_with_ui.py imports:**
- bot.py
- api_server.py

**All imports are from root directory** - no cross-folder imports needed.
