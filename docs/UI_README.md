# BiBoBot Web UI

A modern, real-time web dashboard for monitoring your autonomous ETH trading bot.

## Features

- **Real-time Dashboard**: Live updates every 5 seconds showing bot status, portfolio metrics, and trading signals
- **Portfolio Overview**: Current price, portfolio value, P&L, balances, and iteration count
- **Position Tracking**: Detailed view of current positions with entry price, unrealized P&L, stop loss, and take profit levels
- **Trading Signals**: Visual display of BUY/SELL/HOLD signals with scoring and reasoning
- **Technical Indicators**: Real-time RSI, MACD, EMA, and ATR values with visual indicators
- **Performance Analytics**: Win rate, profit factor, average profit, and trading recommendations
- **Trade History**: Complete log of all executed trades with profit/loss information
- **Price Charts**: Interactive chart showing price movement with EMA overlays

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Port (Optional)

By default, the UI runs on port 5000. To use a different port, set the `UI_PORT` environment variable:

```bash
export UI_PORT=8080  # Use port 8080 instead
```

Or add it to your `.env` file:
```
UI_PORT=8080
```

### 3. Run Bot with UI

```bash
python bot_with_ui.py
```

The bot will start and display the server IP and port. The web UI will be accessible at:
- **Local**: `http://localhost:5000` (or your configured port)
- **Remote**: `http://your-server-ip:5000` (or your configured port)

### 4. Access the Dashboard

**For VPS/Remote Server Access:**

1. **Get your server's IP address** (shown when bot starts)
2. **Ensure the port is open** in your firewall:
   ```bash
   # UFW (Ubuntu)
   sudo ufw allow 5000/tcp
   
   # firewalld (CentOS/RHEL)
   sudo firewall-cmd --permanent --add-port=5000/tcp
   sudo firewall-cmd --reload
   
   # iptables
   sudo iptables -A INPUT -p tcp --dport 5000 -j ACCEPT
   ```

3. **Open in your browser**:
   ```
   http://your-server-ip:5000
   ```

**Note**: If port 5000 is already in use or blocked, change it using `UI_PORT` environment variable.

## Dashboard Sections

### Portfolio Overview
- Current ETH price
- Total portfolio value
- Real-time P&L (profit/loss)
- USDT and ETH balances
- Bot iteration count

### Current Position
- Entry price and current price
- Position size in ETH
- Unrealized profit/loss
- Stop loss and take profit levels
- Trailing stop status

### Trading Signal
- Current signal (BUY/SELL/HOLD)
- Buy and sell scores
- Detailed reasoning for signals
- Volatility and trend filters

### Technical Indicators
- **RSI**: Relative Strength Index (0-100)
- **MACD**: Moving Average Convergence Divergence
- **EMA Short/Long**: Exponential Moving Averages
- **ATR**: Average True Range (volatility measure)

### Performance Analytics
- Total trades executed
- Win rate percentage
- Profit factor
- Average profit per trade
- Trading recommendations

### Trade History
- Complete list of all trades
- Entry and exit prices
- Profit/loss per trade
- Timestamps

### Price Chart
- Real-time price visualization
- EMA Short and EMA Long overlays
- Last 50 data points

## API Endpoints

The UI uses the following REST API endpoints:

- `GET /api/status` - Bot status and portfolio overview
- `GET /api/position` - Current position details
- `GET /api/indicators` - Technical indicators and signals
- `GET /api/trades` - Trade history
- `GET /api/analytics` - Performance analytics
- `GET /api/chart-data` - Historical price data
- `GET /api/config` - Bot configuration

## Troubleshooting

### UI not loading
- Ensure Flask dependencies are installed: `pip install flask flask-cors`
- Check that port 5000 is not already in use
- Verify the bot is running: `python bot_with_ui.py`

### No data showing
- Wait a few seconds for the bot to complete its first iteration
- Check browser console for JavaScript errors (F12)
- Verify API endpoints are responding: `curl http://localhost:5000/api/status`

### Chart not displaying
- Ensure Chart.js is loading (check browser console)
- Verify `/api/chart-data` endpoint returns data

## Notes

- The UI updates automatically every 5 seconds
- All data is fetched from the running bot instance
- The bot continues trading normally while the UI is active
- Closing the browser does not stop the bot

