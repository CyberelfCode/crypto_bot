// BiBoBot Dashboard - Main JavaScript
const API_BASE = '/api';
let updateInterval;
let priceChart = null;
let updateIntervalMs = 3000; // Default: 3 seconds (can be adjusted via UI)
let baseAsset = 'ETH';
const MANUAL_TRADE_AMOUNT = 100;
let chartType = 'line'; // 'line' or 'candlestick'

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    console.log('BiBoBot Dashboard initialized');
    console.log('API Base URL:', API_BASE);
    
    // Test API connectivity first
    console.log('Testing API connection to:', `${API_BASE}/status`);
    fetch(`${API_BASE}/status`, {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
        }
    })
        .then(response => {
            console.log('API response status:', response.status, response.statusText);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('API connection successful. Bot status:', data.running ? 'Running' : 'Stopped');
            initializeChart();
            startUpdates();
        })
        .catch(error => {
            console.error('Failed to connect to API:', error);
            console.error('Error details:', error.message);
            console.error('Make sure the bot is running: python bot_with_ui.py');
            console.error('Check that the API server is accessible at:', window.location.origin + API_BASE + '/status');
            setBotStatus('stopped');
            // Show connection error in UI
            const statusEl = document.getElementById('bot-status');
            if (statusEl) {
                statusEl.textContent = '● Connection Error';
                statusEl.className = 'status-badge stopped';
            }
            // Still initialize chart and start updates (will retry)
            initializeChart();
            startUpdates();
        });
    
    // Setup interval control
    const intervalInput = document.getElementById('update-interval-input');
    if (intervalInput) {
        intervalInput.addEventListener('change', (e) => {
            const seconds = parseInt(e.target.value, 10);
            if (seconds >= 1 && seconds <= 60) {
                changeUpdateInterval(seconds);
            } else {
                e.target.value = updateIntervalMs / 1000;
                alert('Update interval must be between 1 and 60 seconds');
            }
        });
    }

    setupManualTradeButtons();
    setupChartTypeToggle();
});

// Start periodic updates
function startUpdates() {
    // Load saved interval from localStorage
    const savedInterval = localStorage.getItem('bibobot_update_interval');
    if (savedInterval) {
        updateIntervalMs = parseInt(savedInterval, 10);
    }
    
    // Update UI to reflect current interval
    updateIntervalDisplay();
    
    updateAll();
    restartUpdateInterval();
}

// Restart update interval with current setting
function restartUpdateInterval() {
    if (updateInterval) {
        clearInterval(updateInterval);
    }
    updateInterval = setInterval(updateAll, updateIntervalMs);
}

// Update interval display in UI
function updateIntervalDisplay() {
    const intervalInput = document.getElementById('update-interval-input');
    const intervalDisplay = document.getElementById('update-interval-display');
    if (intervalInput) {
        intervalInput.value = updateIntervalMs / 1000; // Convert to seconds for display
    }
    if (intervalDisplay) {
        intervalDisplay.textContent = `${updateIntervalMs / 1000}s`;
    }
}

// Change update interval
function changeUpdateInterval(seconds) {
    updateIntervalMs = seconds * 1000;
    localStorage.setItem('bibobot_update_interval', updateIntervalMs.toString());
    updateIntervalDisplay();
    restartUpdateInterval();
    console.log(`Update interval changed to ${seconds} seconds`);
}

// Update all dashboard data
async function updateAll() {
    try {
        const results = await Promise.allSettled([
            updateStatus(),
            updatePosition(),
            updateIndicators(),
            updateTrades(),
            updateAnalytics(),
            updateChart()
        ]);
        
        // Log any failed updates for debugging
        results.forEach((result, index) => {
            if (result.status === 'rejected') {
                const updateNames = ['Status', 'Position', 'Indicators', 'Trades', 'Analytics', 'Chart'];
                console.error(`Failed to update ${updateNames[index]}:`, result.reason);
            }
        });
        updateLastUpdateTime();
    } catch (error) {
        console.error('Error updating dashboard:', error);
        setBotStatus('stopped');
    }
}

// Update goal information
function updateGoalInfo(goalData) {
    const goalInfoElement = document.getElementById('goal-info');
    if (!goalInfoElement) return;
    
    if (!goalData || !goalData.goal_enabled) {
        goalInfoElement.innerHTML = '<div class="no-goal">No goal set - running indefinitely</div>';
        return;
    }
    
    if (goalData.goal_reached) {
        goalInfoElement.innerHTML = `
            <div class="goal-reached">
                <div class="goal-status">✅ Goal Achieved!</div>
                <div class="goal-details">
                    <div class="goal-metric">
                        <label>Target Profit</label>
                        <div class="value">${formatCurrency(goalData.target_profit)}</div>
                    </div>
                    <div class="goal-metric">
                        <label>Final Profit</label>
                        <div class="value positive">${formatCurrency(goalData.current_profit)}</div>
                    </div>
                </div>
            </div>
        `;
        return;
    }
    
    const progressPercent = Math.min(100, Math.max(0, goalData.progress_percent || 0));
    const goalModeLabel = goalData.goal_mode === 'percent' ? '%' : '$';
    const goalValueDisplay = goalData.goal_mode === 'percent' 
        ? `${goalData.goal_value}%` 
        : formatCurrency(goalData.goal_value);
    
    goalInfoElement.innerHTML = `
        <div class="goal-active">
            <div class="goal-header">
                <div class="goal-target">
                    <label>Profit Goal</label>
                    <div class="goal-value">${goalValueDisplay}</div>
                </div>
                <div class="goal-progress-percent">${progressPercent.toFixed(1)}%</div>
            </div>
            <div class="goal-progress-bar">
                <div class="goal-progress-fill" style="width: ${progressPercent}%"></div>
            </div>
            <div class="goal-metrics">
                <div class="goal-metric">
                    <label>Current</label>
                    <div class="value ${goalData.current_profit >= 0 ? 'positive' : 'negative'}">${formatCurrency(goalData.current_profit)}</div>
                </div>
                <div class="goal-metric">
                    <label>Remaining</label>
                    <div class="value">${formatCurrency(goalData.remaining_profit)}</div>
                </div>
                <div class="goal-metric">
                    <label>Est. Time</label>
                    <div class="value">${goalData.estimated_time_to_goal || 'Calculating...'}</div>
                </div>
            </div>
        </div>
    `;
}

function updateNewsSection(newsData) {
    const sentimentEl = document.getElementById('news-sentiment');
    const labelEl = document.getElementById('news-label');
    const updatedEl = document.getElementById('news-last-updated');
    const headlinesEl = document.getElementById('news-headlines');

    if (!sentimentEl || !labelEl || !updatedEl || !headlinesEl) {
        return;
    }

    if (!newsData || !newsData.enabled) {
        sentimentEl.textContent = 'News feed disabled';
        sentimentEl.className = 'news-sentiment';
        labelEl.textContent = 'Provide NEWSAPI_KEY to enable';
        updatedEl.textContent = '';
        headlinesEl.innerHTML = '<li class="news-placeholder">Latest sentiment will appear here once enabled.</li>';
        return;
    }

    const label = newsData.label || 'Neutral';
    sentimentEl.textContent = `${label} sentiment`;
    sentimentEl.className = `news-sentiment ${label.toLowerCase()}`;
    labelEl.textContent = `Score: ${(newsData.score ?? 0).toFixed(2)}`;
    updatedEl.textContent = newsData.last_updated ? `Updated ${new Date(newsData.last_updated).toLocaleTimeString()}` : '';

    const headlines = (newsData.top_headlines || []).slice(0, 4);
    if (headlines.length === 0) {
        headlinesEl.innerHTML = '<li class="news-placeholder">No recent headlines found.</li>';
    } else {
        headlinesEl.innerHTML = headlines.map(headline => `<li>${headline}</li>`).join('');
    }
}

// Update bot status
async function updateStatus() {
    try {
        const response = await fetch(`${API_BASE}/status`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        if (!response.ok) {
            console.error(`Status API error: ${response.status} ${response.statusText}`);
            if (response.status === 503) {
                console.error('Bot instance not available - the bot may not be fully initialized yet');
            }
            setBotStatus('stopped');
            updateStrategyType(null); // Try to update even on error
            return;
        }
        
        const data = await response.json();
        
        // Debug: log the full response to see what we're getting
        console.log('Full API response:', JSON.stringify(data, null, 2));
        console.log('strategy_type field:', data.strategy_type);
        
        // Update strategy type FIRST, before checking for errors
        updateStrategyType(data.strategy_type);
        
        if (data.error) {
            console.error('Status API returned error:', data.error);
            setBotStatus('stopped');
            return;
        }
        
        setBotStatus(data.running ? 'running' : 'stopped');
        
        // Update portfolio metrics
        document.getElementById('current-price').textContent = formatCurrency(data.current_price || 0);
        document.getElementById('portfolio-value').textContent = formatCurrency(data.portfolio_value || 0);
        
        const pnlElement = document.getElementById('total-pnl');
        const pnlPercentElement = document.getElementById('pnl-percent');
        const pnl = data.pnl || 0;
        const pnlPercent = data.pnl_percent || 0;
        
        pnlElement.textContent = formatCurrency(pnl);
        pnlPercentElement.textContent = `${pnlPercent >= 0 ? '+' : ''}${pnlPercent.toFixed(2)}%`;
        pnlPercentElement.className = `percent ${pnl >= 0 ? 'positive' : 'negative'}`;
        
        document.getElementById('usdt-balance').textContent = formatCurrency(data.usdt_balance || 0);
        document.getElementById('btc-balance').textContent = (data.btc_balance || 0).toFixed(6);
        document.getElementById('iterations').textContent = data.iteration || 0;
        
        // Update goal information
        updateGoalInfo(data.goal || {});

        // Update news/sentiment section
        updateNewsSection(data.news || {});
        
        // Update asset labels
        if (data.base_asset) {
            baseAsset = data.base_asset; // Store for use in other functions
            const baseAssetLabel = document.getElementById('base-asset-label');
            if (baseAssetLabel) {
                baseAssetLabel.textContent = `${data.base_asset} Balance`;
            }
            const amountHeader = document.getElementById('amount-header');
            if (amountHeader) {
                amountHeader.textContent = `Amount (${data.base_asset})`;
            }
        }
    } catch (error) {
        console.error('Error updating status:', error);
        updateStrategyType(null); // Try to update even on error
    }
}

// Helper function to update strategy type badge
function updateStrategyType(strategyTypeValue) {
    // Debug: log the value received
    console.log('updateStrategyType called with:', strategyTypeValue, 'type:', typeof strategyTypeValue);
    
    const strategyType = (strategyTypeValue || '').toLowerCase().trim();
    const strategyTypeElement = document.getElementById('strategy-type');
    
    if (!strategyTypeElement) {
        console.error('strategy-type element not found in DOM');
        return;
    }
    
    let displayName = 'Unknown';
    let className = 'strategy-badge';
    
    if (strategyType === 'ml' || strategyType === 'ml_alpha' || strategyType === 'ml_production') {
        if (strategyType === 'ml_alpha') {
            displayName = 'ML Alpha';
        } else if (strategyType === 'ml_production') {
            displayName = 'ML Production';
        } else {
            displayName = 'Machine Learning';
        }
        className = 'strategy-badge ml';
    } else if (strategyType === 'rule_based') {
        displayName = 'Standard';
        className = 'strategy-badge rule_based';
    } else if (strategyType === 'ml_v2') {
        displayName = 'ML V2';
        className = 'strategy-badge ml';
    } else {
        // Debug: log the actual value received
        console.warn('Unknown strategy_type received:', strategyTypeValue, 'normalized to:', strategyType);
    }
    
    console.log('Setting strategy badge to:', displayName, 'with class:', className);
    strategyTypeElement.textContent = displayName;
    strategyTypeElement.className = className;
}

// Update position info
async function updatePosition() {
    try {
        const response = await fetch(`${API_BASE}/position`);
        const data = await response.json();
        
        const positionInfo = document.getElementById('position-info');
        
        if (!data.has_position) {
            positionInfo.innerHTML = '<div class="no-position">No active position</div>';
            return;
        }
        
        const unrealizedPnl = data.unrealized_pnl || 0;
        const unrealizedPnlPercent = data.unrealized_pnl_percent || 0;
        const pnlClass = unrealizedPnl >= 0 ? 'positive' : 'negative';
        
        positionInfo.innerHTML = `
            <div class="position-details">
                <div class="position-row">
                    <span class="position-label">Entry Price</span>
                    <span class="position-value">${formatCurrency(data.entry_price)}</span>
                </div>
                <div class="position-row">
                    <span class="position-label">Current Price</span>
                    <span class="position-value">${formatCurrency(data.current_price)}</span>
                </div>
                <div class="position-row">
                    <span class="position-label">Amount</span>
                    <span class="position-value asset-amount">${data.amount.toFixed(6)} ${baseAsset}</span>
                </div>
                <div class="position-row">
                    <span class="position-label">Unrealized P&L</span>
                    <span class="position-value ${pnlClass}">${formatCurrency(unrealizedPnl)} (${unrealizedPnlPercent >= 0 ? '+' : ''}${unrealizedPnlPercent.toFixed(2)}%)</span>
                </div>
                ${data.stop_loss ? `
                <div class="position-row">
                    <span class="position-label">Stop Loss</span>
                    <span class="position-value">${formatCurrency(data.stop_loss)}</span>
                </div>
                ` : ''}
                ${data.take_profit ? `
                <div class="position-row">
                    <span class="position-label">Take Profit</span>
                    <span class="position-value">${formatCurrency(data.take_profit)}</span>
                </div>
                ` : ''}
                ${data.trailing_enabled ? `
                <div class="position-row">
                    <span class="position-label">Trailing Stop</span>
                    <span class="position-value">Enabled</span>
                </div>
                ` : ''}
            </div>
        `;
    } catch (error) {
        console.error('Error updating position:', error);
    }
}

// Update indicators
async function updateIndicators() {
    try {
        const response = await fetch(`${API_BASE}/indicators`);
        if (!response.ok) {
            console.error(`Indicators API error: ${response.status} ${response.statusText}`);
            return;
        }
        const data = await response.json();
        
        if (data.error) {
            console.error('Indicators API returned error:', data.error);
            return;
        }
        
        // Update signal badge
        const signalBadge = document.getElementById('signal-badge');
        signalBadge.textContent = data.signal || 'HOLD';
        signalBadge.className = `signal-badge ${data.signal || 'HOLD'}`;
        
        // Update scores
        document.getElementById('buy-score').textContent = (data.buy_score || 0).toFixed(2);
        document.getElementById('sell-score').textContent = (data.sell_score || 0).toFixed(2);
        
        // Update signal reasons
        const reasonsDiv = document.getElementById('signal-reasons');
        
        // Check if ML diagnostics are available (for ml_production strategy)
        if (data.ml_diagnostics && data.ml_diagnostics.status) {
            const diag = data.ml_diagnostics;
            // Format timestamp if available
            let timestampHtml = '';
            if (diag.timestamp) {
                const timestamp = new Date(diag.timestamp);
                const timeStr = timestamp.toLocaleTimeString();
                timestampHtml = `<div class="ml-diagnostics-timestamp">Updated: ${timeStr}</div>`;
            }
            
            let html = `
                <div class="ml-diagnostics">
                    <div class="ml-diagnostics-header">--- ML BRAIN DIAGNOSTICS ---</div>
                    <div class="ml-diagnostics-decision">
                        <strong>DECISION:</strong> ${diag.status} (Conf: ${diag.confidence_percent.toFixed(2)}% vs Req: ${diag.required_confidence_percent.toFixed(0)}%)
                    </div>
                    <div class="ml-diagnostics-inputs">
                        <strong>INPUTS:</strong> RSI: ${diag.rsi.toFixed(1)}${diag.log_return_percent !== undefined ? ` | LogRet: ${diag.log_return_percent.toFixed(3)}%` : ` | Stoch: ${diag.stoch.toFixed(1)} | MACD: ${diag.macd.toFixed(2)}`}
                    </div>
                    ${diag.insight ? `<div class="ml-diagnostics-insight"><strong>INSIGHT:</strong> ${diag.insight}</div>` : ''}
                    ${timestampHtml}
                    <div class="ml-diagnostics-footer">----------------------------</div>
                </div>
            `;
            reasonsDiv.innerHTML = html;
        } else {
            // Fallback to regular reasons for non-ML strategies
            const reasons = [];
            
            if (data.buy_reasons && data.buy_reasons.length > 0) {
                reasons.push(...data.buy_reasons.map(r => `BUY: ${r[0]} (+${r[1]})`));
            }
            if (data.sell_reasons && data.sell_reasons.length > 0) {
                reasons.push(...data.sell_reasons.map(r => `SELL: ${r[0]} (+${r[1]})`));
            }
            if (data.volatility_reason) {
                reasons.push(`⚠️ ${data.volatility_reason}`);
            }
            if (data.trend_filter) {
                reasons.push(`📊 ${data.trend_filter}`);
            }
            
            if (reasons.length > 0) {
                reasonsDiv.innerHTML = reasons.map(r => `<div class="reason-item">${r}</div>`).join('');
            } else {
                // Show detailed market analysis when no reasons available
                const signalInfo = [];
                signalInfo.push(`<div class="reason-item signal-header"><strong>Current Signal:</strong> ${data.signal || 'HOLD'}</div>`);
                
                // Add current market indicators analysis
                if (data.rsi !== null && !isNaN(data.rsi)) {
                    const rsiValue = parseFloat(data.rsi);
                    let rsiStatus = 'Neutral';
                    let rsiColor = '';
                    if (rsiValue > 70) {
                        rsiStatus = 'Overbought ⚠️';
                        rsiColor = 'color: var(--accent-red);';
                    } else if (rsiValue < 30) {
                        rsiStatus = 'Oversold 📉';
                        rsiColor = 'color: var(--accent-green);';
                    }
                    signalInfo.push(`<div class="reason-item"><strong>RSI:</strong> <span style="${rsiColor}">${rsiValue.toFixed(2)}</span> (${rsiStatus})</div>`);
                }
                
                if (data.macd !== null && data.macd_signal !== null && !isNaN(data.macd) && !isNaN(data.macd_signal)) {
                    const macdValue = parseFloat(data.macd);
                    const macdSignal = parseFloat(data.macd_signal);
                    const macdTrend = macdValue > macdSignal ? 'Bullish 📈' : 'Bearish 📉';
                    const macdColor = macdValue > macdSignal ? 'color: var(--accent-green);' : 'color: var(--accent-red);';
                    signalInfo.push(`<div class="reason-item"><strong>MACD:</strong> <span style="${macdColor}">${macdTrend}</span> (${macdValue.toFixed(4)} vs ${macdSignal.toFixed(4)})</div>`);
                }
                
                if (data.ema_short !== null && data.ema_long !== null && !isNaN(data.ema_short) && !isNaN(data.ema_long)) {
                    const emaShort = parseFloat(data.ema_short);
                    const emaLong = parseFloat(data.ema_long);
                    const emaTrend = emaShort > emaLong ? 'Bullish 📈' : 'Bearish 📉';
                    const emaColor = emaShort > emaLong ? 'color: var(--accent-green);' : 'color: var(--accent-red);';
                    const priceVsEma = data.price ? (data.price > emaShort ? 'Above' : 'Below') : '';
                    signalInfo.push(`<div class="reason-item"><strong>EMA Trend:</strong> <span style="${emaColor}">${emaTrend}</span> ${priceVsEma ? `(Price ${priceVsEma} Short EMA)` : ''}</div>`);
                }
                
                if (data.atr_percent !== null && !isNaN(data.atr_percent)) {
                    const atrPercent = parseFloat(data.atr_percent);
                    let volatility = 'Moderate';
                    let volColor = '';
                    if (atrPercent > 1.0) {
                        volatility = 'High ⚠️';
                        volColor = 'color: var(--accent-yellow);';
                    } else if (atrPercent < 0.5) {
                        volatility = 'Low';
                        volColor = 'color: var(--accent-blue);';
                    }
                    signalInfo.push(`<div class="reason-item"><strong>Volatility:</strong> <span style="${volColor}">${volatility}</span> (ATR: ${atrPercent.toFixed(2)}%)</div>`);
                }
                
                // Add price information
                if (data.price) {
                    signalInfo.push(`<div class="reason-item"><strong>Current Price:</strong> ${formatCurrency(data.price)}</div>`);
                }
                
                // Add buy/sell scores if available
                if (data.buy_score > 0 || data.sell_score > 0) {
                    signalInfo.push(`<div class="reason-item"><strong>Scores:</strong> BUY: ${data.buy_score.toFixed(2)} | SELL: ${data.sell_score.toFixed(2)}</div>`);
                }
                
                if (signalInfo.length === 1) {
                    signalInfo.push(`<div class="reason-item">Analyzing market conditions...</div>`);
                }
                
                reasonsDiv.innerHTML = signalInfo.join('');
            }
        }
        
        // Update indicator values
        document.getElementById('rsi').textContent = data.rsi !== null ? data.rsi.toFixed(2) : '-';
        document.getElementById('macd').textContent = data.macd !== null ? data.macd.toFixed(4) : '-';
        document.getElementById('macd-signal').textContent = data.macd_signal !== null ? data.macd_signal.toFixed(4) : '-';
        document.getElementById('ema-short').textContent = data.ema_short !== null ? formatCurrency(data.ema_short) : '-';
        document.getElementById('ema-long').textContent = data.ema_long !== null ? formatCurrency(data.ema_long) : '-';
        document.getElementById('atr').textContent = data.atr !== null ? formatCurrency(data.atr) : '-';
        document.getElementById('atr-percent').textContent = data.atr_percent !== null ? `${data.atr_percent.toFixed(2)}%` : '-';
        
        // Update RSI bar
        if (data.rsi !== null) {
            const rsiBar = document.getElementById('rsi-bar');
            rsiBar.style.width = `${Math.min(100, Math.max(0, data.rsi))}%`;
        }
        
        // Update orderbook data (only if orderbook card exists)
        try {
            const bestBidEl = document.getElementById('best-bid');
            const bestAskEl = document.getElementById('best-ask');
            const spreadEl = document.getElementById('spread');
            const spreadPercentEl = document.getElementById('spread-percent');
            const midPriceEl = document.getElementById('mid-price');
            const spreadWarningEl = document.getElementById('spread-warning');
            
            // Only update if orderbook elements exist (card might be commented out)
            if (bestBidEl && bestAskEl && spreadEl && spreadPercentEl && midPriceEl) {
                if (data.orderbook && typeof data.orderbook === 'object') {
                    const ob = data.orderbook;
                    bestBidEl.textContent = (ob.best_bid !== null && ob.best_bid !== undefined) ? formatCurrency(ob.best_bid) : '-';
                    bestAskEl.textContent = (ob.best_ask !== null && ob.best_ask !== undefined) ? formatCurrency(ob.best_ask) : '-';
                    spreadEl.textContent = (ob.spread !== null && ob.spread !== undefined) ? formatCurrency(ob.spread) : '-';
                    spreadPercentEl.textContent = (ob.spread_percent !== null && ob.spread_percent !== undefined) ? `${ob.spread_percent.toFixed(4)}%` : '-';
                    midPriceEl.textContent = (ob.mid_price !== null && ob.mid_price !== undefined) ? formatCurrency(ob.mid_price) : '-';
                    
                    // Show spread warning if applicable
                    if (spreadWarningEl) {
                        if (data.spread_warning && ob.spread_percent !== null && ob.spread_percent !== undefined) {
                            spreadWarningEl.textContent = `⚠️ Wide spread detected: ${ob.spread_percent.toFixed(2)}% - Low liquidity caution`;
                            spreadWarningEl.classList.remove('hidden');
                        } else {
                            spreadWarningEl.classList.add('hidden');
                        }
                    }
                } else {
                    // No orderbook data available
                    bestBidEl.textContent = '-';
                    bestAskEl.textContent = '-';
                    spreadEl.textContent = '-';
                    spreadPercentEl.textContent = '-';
                    midPriceEl.textContent = '-';
                    if (spreadWarningEl) {
                        spreadWarningEl.classList.add('hidden');
                    }
                    
                    // Show error message if available
                    if (data.orderbook_error_msg && spreadWarningEl) {
                        console.warn('Orderbook error:', data.orderbook_error_msg);
                        spreadWarningEl.textContent = `⚠️ ${data.orderbook_error_msg}`;
                        spreadWarningEl.classList.remove('hidden');
                    } else if (!data.orderbook_error_msg) {
                        console.warn('No orderbook data available in API response');
                    }
                }
            }
        } catch (error) {
            console.error('Error updating orderbook data:', error);
            // Silently fail if orderbook elements don't exist
        }
    } catch (error) {
        console.error('Error updating indicators:', error);
    }
}

// Update trades table
async function updateTrades() {
    try {
        const response = await fetch(`${API_BASE}/trades`);
        const data = await response.json();
        
        if (data.error || !data.trades || data.trades.length === 0) {
            document.getElementById('trades-body').innerHTML = '<tr><td colspan="10" class="no-data">No trades yet</td></tr>';
            return;
        }
        
        const tbody = document.getElementById('trades-body');
        tbody.innerHTML = data.trades.slice(-20).reverse().map(trade => {
            const time = formatOsloDateTime(trade.timestamp);
            const profit = trade.profit !== undefined ? trade.profit : null;
            const profitPercent = trade.profit_percent !== undefined ? trade.profit_percent : null;
            const profitClass = profit !== null ? (profit >= 0 ? 'positive' : 'negative') : '';
            
            // For BUY trades with open positions, show potential profit
            let potentialProfitHtml = '-';
            let potentialProfitPercentHtml = '-';
            let actionHtml = '-';
            
            // Debug: log trade data for BUY trades
            if (trade.type === 'BUY') {
                console.log('[Trades] BUY trade:', {
                    type: trade.type,
                    is_open: trade.is_open,
                    position_id: trade.position_id,
                    has_potential_profit: trade.potential_profit !== undefined
                });
            }
            
            if (trade.type === 'BUY' && trade.is_open && trade.position_id !== undefined) {
                const potentialProfit = trade.potential_profit !== undefined ? trade.potential_profit : null;
                const potentialProfitPercent = trade.potential_profit_percent !== undefined ? trade.potential_profit_percent : null;
                const potentialProfitClass = potentialProfit !== null ? (potentialProfit >= 0 ? 'positive' : 'negative') : '';
                
                potentialProfitHtml = potentialProfit !== null ? 
                    `<span class="profit ${potentialProfitClass}">${formatCurrency(potentialProfit)}</span>` : '-';
                potentialProfitPercentHtml = potentialProfitPercent !== null ? 
                    `<span class="profit ${potentialProfitClass}">${potentialProfitPercent >= 0 ? '+' : ''}${potentialProfitPercent.toFixed(2)}%</span>` : '-';
                
                // Add sell button for open BUY positions
                actionHtml = `<button class="btn-sell-position" data-position-id="${trade.position_id}" onclick="closePosition(${trade.position_id})">Sell</button>`;
                console.log('[Trades] Adding sell button for position:', trade.position_id);
            } else if (trade.type === 'BUY') {
                console.log('[Trades] BUY trade but no button - is_open:', trade.is_open, 'position_id:', trade.position_id);
            }
            
            return `
                <tr>
                    <td>${time}</td>
                    <td><span class="trade-type ${trade.type}">${trade.type}</span></td>
                    <td>${formatCurrency(trade.price)}</td>
                    <td class="asset-amount">${trade.amount_btc.toFixed(6)}</td>
                    <td>${formatCurrency(trade.amount_usdt)}</td>
                    <td class="profit ${profitClass}">${profit !== null ? formatCurrency(profit) : '-'}</td>
                    <td class="profit ${profitClass}">${profitPercent !== null ? `${profitPercent >= 0 ? '+' : ''}${profitPercent.toFixed(2)}%` : '-'}</td>
                    <td>${potentialProfitHtml}</td>
                    <td>${potentialProfitPercentHtml}</td>
                    <td>${actionHtml}</td>
                </tr>
            `;
        }).join('');
    } catch (error) {
        console.error('Error updating trades:', error);
    }
}

// Close a specific position
async function closePosition(positionId) {
    if (!confirm(`Are you sure you want to close position ${positionId}?`)) {
        return;
    }
    
    const button = event.target;
    const originalText = button.textContent;
    button.disabled = true;
    button.textContent = 'Closing...';
    
    try {
        const response = await fetch(`${API_BASE}/close-position/${positionId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        const data = await response.json();
        
        if (!response.ok || data.error) {
            throw new Error(data.error || 'Failed to close position');
        }
        
        // Show success message
        button.textContent = 'Closed!';
        button.classList.add('success');
        
        // Refresh trades and other data
        updateAll();
        
        // Reset button after 2 seconds
        setTimeout(() => {
            button.disabled = false;
            button.textContent = originalText;
            button.classList.remove('success');
        }, 2000);
    } catch (error) {
        console.error('Error closing position:', error);
        button.textContent = 'Error';
        button.classList.add('error');
        setTimeout(() => {
            button.disabled = false;
            button.textContent = originalText;
            button.classList.remove('error');
        }, 2000);
    }
}

// Make closePosition available globally
window.closePosition = closePosition;

function setupManualTradeButtons() {
    const buyBtn = document.getElementById('manual-buy-btn');
    const sellBtn = document.getElementById('manual-sell-btn');
    const statusEl = document.getElementById('manual-trade-status');
    if (!buyBtn || !sellBtn || !statusEl) {
        return;
    }

    const setStatus = (message, type = '') => {
        statusEl.textContent = message;
        statusEl.className = `manual-trade-status ${type}`.trim();
    };

    const triggerTrade = async (action) => {
        buyBtn.disabled = true;
        sellBtn.disabled = true;
        setStatus('Submitting order…');
        try {
            const response = await fetch(`${API_BASE}/manual-trade`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ action, amount_usdt: MANUAL_TRADE_AMOUNT })
            });
            const data = await response.json();
            if (!response.ok || data.error) {
                throw new Error(data.error || 'Manual trade failed');
            }
            setStatus(data.message || 'Trade executed', 'success');
            updateAll();
        } catch (error) {
            console.error('Manual trade failed:', error);
            setStatus(error.message || 'Manual trade failed', 'error');
        } finally {
            buyBtn.disabled = false;
            sellBtn.disabled = false;
        }
    };

    buyBtn.addEventListener('click', () => triggerTrade('buy'));
    sellBtn.addEventListener('click', () => triggerTrade('sell'));
}

function setupChartTypeToggle() {
    const lineBtn = document.getElementById('chart-type-line');
    const candlestickBtn = document.getElementById('chart-type-candlestick');
    
    if (!lineBtn || !candlestickBtn) {
        return;
    }
    
    lineBtn.addEventListener('click', () => {
        chartType = 'line';
        lineBtn.classList.add('active');
        candlestickBtn.classList.remove('active');
        initializeChart();
        updateChart();
    });
    
    candlestickBtn.addEventListener('click', () => {
        console.log('Switching to candlestick chart');
        chartType = 'candlestick';
        candlestickBtn.classList.add('active');
        lineBtn.classList.remove('active');
        initializeChart();
        // Small delay to ensure chart is initialized before updating
        setTimeout(() => {
            updateChart();
        }, 100);
    });
}

// Update analytics
async function updateAnalytics() {
    try {
        console.log('[Analytics] Fetching analytics data...');
        const response = await fetch(`${API_BASE}/analytics`);
        if (!response.ok) {
            console.error(`[Analytics] API error: ${response.status} ${response.statusText}`);
            return;
        }
        
        let data;
        try {
            const responseText = await response.text();
            console.log('[Analytics] Raw API response:', responseText.substring(0, 500));
            data = JSON.parse(responseText);
            console.log('[Analytics] Parsed API response:', JSON.stringify(data, null, 2));
        } catch (jsonError) {
            console.error('[Analytics] JSON parse error:', jsonError);
            console.error('[Analytics] This usually means the API returned invalid JSON (e.g., Infinity value)');
            // Show error state in UI
            const totalTradesEl = document.getElementById('total-trades');
            if (totalTradesEl) totalTradesEl.textContent = 'JSON Error';
            return;
        }
        
        if (data.error) {
            console.error('[Analytics] API returned error:', data.error);
            // Show error state in UI
            const totalTradesEl = document.getElementById('total-trades');
            if (totalTradesEl) totalTradesEl.textContent = 'Error';
            return;
        }
        
        // Check if analysis has a message (no completed trades yet)
        if (data.analysis && data.analysis.message) {
            console.log('[Analytics] No completed trades yet - showing info');
            const totalTradesEl = document.getElementById('total-trades');
            const winRateEl = document.getElementById('win-rate');
            const profitFactorEl = document.getElementById('profit-factor');
            const avgProfitEl = document.getElementById('avg-profit');
            
            // Show total trades (including BUY trades) if available
            if (data.analysis.total_all_trades !== undefined) {
                if (totalTradesEl) {
                    const completedTrades = data.analysis.total_trades || 0;
                    const allTrades = data.analysis.total_all_trades || 0;
                    if (completedTrades > 0) {
                        totalTradesEl.textContent = String(completedTrades);
                    } else {
                        // Show total trades including open positions
                        totalTradesEl.textContent = `${allTrades} (${data.analysis.total_buy_trades || 0} open)`;
                    }
                }
            } else {
                if (totalTradesEl) totalTradesEl.textContent = '0';
            }
            
            if (winRateEl) winRateEl.textContent = '0%';
            if (profitFactorEl) profitFactorEl.textContent = '0.00';
            if (avgProfitEl) avgProfitEl.textContent = '$0.00';
            const recommendationsDiv = document.getElementById('recommendations');
            if (recommendationsDiv) {
                recommendationsDiv.innerHTML = '';
            }
            return;
        }
        
        if (!data.analysis) {
            console.warn('[Analytics] No analysis data available');
            console.warn('[Analytics] Available data keys:', Object.keys(data));
            // Show error state in UI
            const totalTradesEl = document.getElementById('total-trades');
            if (totalTradesEl) totalTradesEl.textContent = 'No Data';
            return;
        }
        
        const analysis = data.analysis;
        console.log('[Analytics] Analysis object:', JSON.stringify(analysis, null, 2));
        
        const totalTradesEl = document.getElementById('total-trades');
        const winRateEl = document.getElementById('win-rate');
        const profitFactorEl = document.getElementById('profit-factor');
        const avgProfitEl = document.getElementById('avg-profit');
        
        if (!totalTradesEl || !winRateEl || !profitFactorEl || !avgProfitEl) {
            console.error('[Analytics] Missing required DOM elements:', {
                totalTradesEl: !!totalTradesEl,
                winRateEl: !!winRateEl,
                profitFactorEl: !!profitFactorEl,
                avgProfitEl: !!avgProfitEl
            });
            // Try to find the analytics card to verify it exists
            const analyticsCard = document.querySelector('.analytics-card');
            console.error('[Analytics] Analytics card exists:', !!analyticsCard);
            if (analyticsCard) {
                console.error('[Analytics] Analytics card innerHTML preview:', analyticsCard.innerHTML.substring(0, 300));
            }
            return;
        }
        
        // Parse and validate values before updating
        // Use total_all_trades if available (includes BUY trades), otherwise use total_trades (completed trades only)
        const totalTrades = analysis.total_all_trades !== undefined && analysis.total_all_trades !== null 
            ? Number(analysis.total_all_trades) 
            : (analysis.total_trades !== undefined && analysis.total_trades !== null ? Number(analysis.total_trades) : 0);
        const winRate = analysis.win_rate !== undefined && analysis.win_rate !== null ? Number(analysis.win_rate) : 0;
        // Handle Infinity: backend converts it to null, so null means Infinity
        const profitFactor = analysis.profit_factor === null || analysis.profit_factor === undefined
            ? null  // null means Infinity (no losses, only profits)
            : (analysis.profit_factor === Infinity ? null : Number(analysis.profit_factor));
        const avgProfit = analysis.average_profit !== undefined && analysis.average_profit !== null 
            ? Number(analysis.average_profit) 
            : 0;
        
        console.log('[Analytics] Parsed values:', {
            totalTrades,
            winRate,
            profitFactor: profitFactor === null ? 'Infinity' : profitFactor,
            avgProfit
        });
        
        // Update DOM elements
        totalTradesEl.textContent = String(totalTrades);
        winRateEl.textContent = `${winRate.toFixed(2)}%`;
        profitFactorEl.textContent = profitFactor === null ? '∞' : profitFactor.toFixed(2);
        avgProfitEl.textContent = formatCurrency(avgProfit);
        
        console.log('[Analytics] Updated DOM with values:', {
            total_trades: totalTradesEl.textContent,
            win_rate: winRateEl.textContent,
            profit_factor: profitFactorEl.textContent,
            avg_profit: avgProfitEl.textContent
        });
        
        console.log('[Analytics] Updated values:', {
            total_trades: analysis.total_trades || 0,
            win_rate: analysis.win_rate !== undefined && analysis.win_rate !== null ? `${analysis.win_rate.toFixed(2)}%` : '0%',
            profit_factor: analysis.profit_factor !== undefined && analysis.profit_factor !== null 
                ? (analysis.profit_factor === Infinity ? '∞' : analysis.profit_factor.toFixed(2))
                : '0.00',
            avg_profit: analysis.average_profit !== undefined && analysis.average_profit !== null 
                ? formatCurrency(analysis.average_profit) 
                : '$0.00'
        });
        
        // Update recommendations
        const recommendationsDiv = document.getElementById('recommendations');
        if (recommendationsDiv) {
            if (data.recommendations && data.recommendations.length > 0) {
                recommendationsDiv.innerHTML = data.recommendations.map(rec => {
                    let className = 'recommendation';
                    if (rec.includes('LOW') || rec.includes('POOR') || rec.includes('NEGATIVE')) {
                        className += ' error';
                    } else if (rec.includes('HIGH') || rec.includes('STRONG') || rec.includes('EXCELLENT')) {
                        className += ' success';
                    } else {
                        className += ' warning';
                    }
                    return `<div class="${className}">${rec}</div>`;
                }).join('');
            } else {
                recommendationsDiv.innerHTML = '';
            }
        }
        
        console.log('[Analytics] Update complete');
    } catch (error) {
        console.error('[Analytics] Error updating analytics:', error);
    }
}

// Initialize price chart
function initializeChart() {
    const ctx = document.getElementById('price-chart');
    if (!ctx) return;
    
    // Destroy existing chart if it exists
    if (priceChart) {
        priceChart.destroy();
    }
    
    if (chartType === 'candlestick') {
        // Check if financial controller is available
        if (typeof Chart === 'undefined') {
            console.error('Chart.js not loaded');
            chartType = 'line';
            document.getElementById('chart-type-line')?.classList.add('active');
            document.getElementById('chart-type-candlestick')?.classList.remove('active');
            initializeChart();
            return;
        }
        
        // Use bar chart to implement candlesticks manually (more reliable than external library)
        console.log('Initializing candlestick chart using bar chart');
        
        // Use line chart as base (no bars), draw candlesticks completely custom
        priceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Price',
                        data: [],
                        // Make line invisible - we'll draw candlesticks custom
                        borderColor: 'rgba(0, 0, 0, 0)',
                        backgroundColor: 'rgba(0, 0, 0, 0)',
                        pointRadius: 0,
                        pointHoverRadius: 0,
                        borderWidth: 0,
                        // Store OHLC values for custom rendering
                        openValues: [],
                        closeValues: [],
                        highValues: [],
                        lowValues: []
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        enabled: true,
                        callbacks: {
                            label: function(context) {
                                const index = context.dataIndex;
                                const dataset = context.dataset;
                                if (dataset.openValues && dataset.closeValues) {
                                    const open = dataset.openValues[index];
                                    const high = dataset.highValues[index];
                                    const low = dataset.lowValues[index];
                                    const close = dataset.closeValues[index];
                                    return [
                                        `Open: $${open.toFixed(2)}`,
                                        `High: $${high.toFixed(2)}`,
                                        `Low: $${low.toFixed(2)}`,
                                        `Close: $${close.toFixed(2)}`
                                    ];
                                }
                                return [];
                            }
                        },
                        backgroundColor: 'rgba(26, 31, 58, 0.9)',
                        titleColor: '#ffffff',
                        bodyColor: '#a0aec0',
                        borderColor: '#2d3748',
                        borderWidth: 1
                    },
                    zoom: {
                        zoom: {
                            wheel: {
                                enabled: true,
                                speed: 0.1
                            },
                            pinch: {
                                enabled: true
                            },
                            mode: 'xy',
                            drag: {
                                enabled: true,
                                modifierKey: 'ctrl'
                            }
                        },
                        pan: {
                            enabled: true,
                            mode: 'xy'
                        },
                        limits: {
                            x: {
                                min: 'original',
                                max: 'original'
                            },
                            y: {
                                min: 'original',
                                max: 'original'
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: {
                            color: '#a0aec0',
                            maxRotation: 0,
                            autoSkip: true,
                            maxTicksLimit: 10
                        },
                        grid: {
                            color: '#2d3748',
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: false,
                        ticks: {
                            color: '#a0aec0',
                            stepSize: 10, // Show ticks every 10 USDT
                            callback: function(value) {
                                return '$' + value.toFixed(2);
                            },
                            // Manually control tick spacing to ensure exactly 10 USDT between ticks
                            afterBuildTicks: function(scale) {
                                const min = scale.min;
                                const max = scale.max;
                                const stepSize = 10;
                                
                                // Round min down to nearest 10
                                const roundedMin = Math.floor(min / stepSize) * stepSize;
                                
                                // Generate ticks every 10 USDT
                                const ticks = [];
                                for (let tick = roundedMin; tick <= max; tick += stepSize) {
                                    ticks.push(tick);
                                }
                                
                                scale.ticks = ticks.map(value => ({ value: value }));
                            }
                        },
                        grid: {
                            color: '#2d3748'
                        }
                    }
                }
            },
            plugins: [{
                id: 'candlestickDrawer',
                afterDatasetsDraw: function(chart) {
                    const ctx = chart.ctx;
                    const dataset = chart.data.datasets[0];
                    const meta = chart.getDatasetMeta(0);
                    
                    if (!dataset.openValues || !dataset.closeValues || !dataset.highValues || !dataset.lowValues) {
                        return;
                    }
                    
                    ctx.save();
                    
                    // Calculate spacing between candles (professional crypto platform style)
                    const labelCount = chart.data.labels.length;
                    const candleSpacing = labelCount > 1 ? (meta.data[1]?.x - meta.data[0]?.x) || 10 : 10;
                    // Candle width: Binance-style - wider bodies for better visibility
                    // Use 70-85% of spacing, ensuring minimum 4px width for visibility
                    const candleWidth = Math.max(4, Math.min(candleSpacing * 0.8, candleSpacing - 1));
                    
                    dataset.data.forEach((value, index) => {
                        if (meta.data[index]) {
                            const point = meta.data[index];
                            const open = dataset.openValues[index];
                            const close = dataset.closeValues[index];
                            const high = dataset.highValues[index];
                            const low = dataset.lowValues[index];
                            
                            if (open === undefined || close === undefined || high === undefined || low === undefined) {
                                return;
                            }
                            
                            const x = point.x;
                            
                            // CANDLESTICK STANDARD IMPLEMENTATION:
                            // Each candle shows price movement during a time period (1-minute intervals)
                            // Four essential data points: Open, High, Low, Close
                            // Data comes from Binance API which aggregates trade data into OHLC candles
                            
                            // Get pixel coordinates for OHLC values
                            const yHigh = chart.scales.y.getPixelForValue(high);   // Highest traded price in period
                            const yLow = chart.scales.y.getPixelForValue(low);     // Lowest traded price in period
                            const yOpen = chart.scales.y.getPixelForValue(open);    // First traded price in period
                            const yClose = chart.scales.y.getPixelForValue(close); // Last traded price in period
                            
                            // BODY: Forms between open and close prices
                            // Bullish candle: close > open (price went up) → Green
                            // Bearish candle: close < open (price went down) → Red
                            const isBullish = close >= open;
                            
                            // Professional crypto platform colors (Binance/Coinbase style)
                            const bodyColor = isBullish ? '#26a69a' : '#ef4444'; // Green for bullish, Red for bearish
                            const wickColor = bodyColor; // Wicks same color as body (standard)
                            
                            // Calculate body boundaries
                            // Body top = higher of open/close (visually top of rectangle)
                            // Body bottom = lower of open/close (visually bottom of rectangle)
                            // Body size shows strength of movement: long bodies = strong conviction
                            let bodyTop = Math.min(yOpen, yClose);
                            let bodyBottom = Math.max(yOpen, yClose);
                            let bodyHeight = bodyBottom - bodyTop;
                            
                            // BINANCE-STYLE FIX: Ensure minimum body height for visibility
                            // Even small price movements should show as visible rectangles, not lines
                            // Binance always shows bodies as visible rectangles, never as single-pixel lines
                            const MIN_BODY_HEIGHT_PX = 3; // Minimum 3 pixels for clear visibility (like Binance)
                            if (bodyHeight < MIN_BODY_HEIGHT_PX) {
                                // For very small movements, ensure body is always visible
                                // Center the minimum-height body around the open/close midpoint
                                const centerY = (yOpen + yClose) / 2;
                                bodyTop = centerY - MIN_BODY_HEIGHT_PX / 2;
                                bodyBottom = centerY + MIN_BODY_HEIGHT_PX / 2;
                                bodyHeight = MIN_BODY_HEIGHT_PX;
                            }
                            
                            // For doji candles (open == close), draw a horizontal line
                            // Only mark as doji if open and close are truly equal (within floating point precision)
                            const isDoji = Math.abs(open - close) < 0.0001;
                            
                            // WICKS (SHADOWS): Thin lines extending above and below the body
                            // Upper wick: reaches from body top to period's HIGH (shows rejection/volatility above)
                            // Lower wick: reaches from body bottom to period's LOW (shows rejection/volatility below)
                            // Long wicks signal rejection or high volatility during the period
                            ctx.strokeStyle = wickColor;
                            ctx.lineWidth = 1; // Thin wicks like professional platforms
                            
                            if (!isDoji) {
                                // Upper wick: extends from body top up to high
                                if (yHigh < bodyTop) {
                                    ctx.beginPath();
                                    ctx.moveTo(x, yHigh);      // Start at high
                                    ctx.lineTo(x, bodyTop);    // End at body top
                                    ctx.stroke();
                                }
                                
                                // Lower wick: extends from body bottom down to low
                                if (yLow > bodyBottom) {
                                    ctx.beginPath();
                                    ctx.moveTo(x, bodyBottom); // Start at body bottom
                                    ctx.lineTo(x, yLow);      // End at low
                                    ctx.stroke();
                                }
                            } else {
                                // Doji candle (open == close): draw full wick from high to low
                                // Body is just a horizontal line, wicks show the full range
                                ctx.beginPath();
                                ctx.moveTo(x, yHigh);
                                ctx.lineTo(x, yLow);
                                ctx.stroke();
                            }
                            
                            // Draw body (filled rectangle, standard crypto platform style)
                            if (isDoji) {
                                // Doji: draw a thin horizontal line at the open/close price
                                ctx.strokeStyle = bodyColor;
                                ctx.lineWidth = 1.5;
                                const centerY = (yOpen + yClose) / 2;
                                ctx.beginPath();
                                ctx.moveTo(x - candleWidth / 2, centerY);
                                ctx.lineTo(x + candleWidth / 2, centerY);
                                ctx.stroke();
                            } else {
                                // Normal candle: draw filled rectangle body (Binance-style)
                                // CRITICAL: Use the bodyHeight that was already adjusted with MIN_BODY_HEIGHT_PX
                                // Don't override it with Math.max(bodyHeight, 1) - that would make it too thin!
                                const bodyWidth = candleWidth;
                                
                                // Fill the body rectangle (bodyHeight is already >= MIN_BODY_HEIGHT_PX from above)
                                ctx.fillStyle = bodyColor;
                                ctx.fillRect(
                                    x - bodyWidth / 2, 
                                    bodyTop, 
                                    bodyWidth, 
                                    bodyHeight  // Use the already-adjusted bodyHeight
                                );
                                
                                // Draw body border for crisp edges (like Binance)
                                ctx.strokeStyle = bodyColor;
                                ctx.lineWidth = 1;
                                ctx.strokeRect(
                                    x - bodyWidth / 2, 
                                    bodyTop, 
                                    bodyWidth, 
                                    bodyHeight  // Use the already-adjusted bodyHeight
                                );
                            }
                        }
                    });
                    
                    ctx.restore();
                }
            }]
        });
    } else {
        // Initialize line chart
        priceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [
                    {
                        label: 'Price',
                        data: [],
                        borderColor: '#3b82f6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        tension: 0.4,
                        fill: true
                    },
                    {
                        label: 'EMA Short',
                        data: [],
                        borderColor: '#10b981',
                        backgroundColor: 'transparent',
                        tension: 0.4,
                        borderWidth: 1.5
                    },
                    {
                        label: 'EMA Long',
                        data: [],
                        borderColor: '#f59e0b',
                        backgroundColor: 'transparent',
                        tension: 0.4,
                        borderWidth: 1.5
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: '#a0aec0'
                        },
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        backgroundColor: 'rgba(26, 31, 58, 0.9)',
                        titleColor: '#ffffff',
                        bodyColor: '#a0aec0',
                        borderColor: '#2d3748',
                        borderWidth: 1
                    },
                    zoom: {
                        zoom: {
                            wheel: {
                                enabled: true,
                                speed: 0.1
                            },
                            pinch: {
                                enabled: true
                            },
                            mode: 'xy',
                            drag: {
                                enabled: true,
                                modifierKey: 'ctrl'
                            }
                        },
                        pan: {
                            enabled: true,
                            mode: 'xy'
                        },
                        limits: {
                            x: {
                                min: 'original',
                                max: 'original'
                            },
                            y: {
                                min: 'original',
                                max: 'original'
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        ticks: {
                            color: '#a0aec0'
                        },
                        grid: {
                            color: '#2d3748'
                        }
                    },
                    y: {
                        ticks: {
                            color: '#a0aec0',
                            stepSize: 10, // Show ticks every 10 USDT
                            callback: function(value) {
                                return '$' + value.toFixed(2);
                            },
                            // Manually control tick spacing to ensure exactly 10 USDT between ticks
                            afterBuildTicks: function(scale) {
                                const min = scale.min;
                                const max = scale.max;
                                const stepSize = 10;
                                
                                // Round min down to nearest 10
                                const roundedMin = Math.floor(min / stepSize) * stepSize;
                                
                                // Generate ticks every 10 USDT
                                const ticks = [];
                                for (let tick = roundedMin; tick <= max; tick += stepSize) {
                                    ticks.push(tick);
                                }
                                
                                scale.ticks = ticks.map(value => ({ value: value }));
                            }
                        },
                        grid: {
                            color: '#2d3748'
                        }
                    }
                }
            }
        });
    }
}

// Helper function to format time in Oslo timezone
function formatOsloTime(dateString) {
    // Parse timestamp - if no timezone, assume UTC
    let dateStr = String(dateString);
    // Check if it has timezone info (Z or +/-HH:MM pattern)
    const hasTimezone = dateStr.includes('Z') || dateStr.match(/[+-]\d{2}:?\d{2}$/);
    if (!hasTimezone) {
        // No timezone info - assume UTC and append Z
        dateStr = dateStr + 'Z';
    }
    const date = new Date(dateStr);
    
    // Convert to Oslo timezone
    return date.toLocaleTimeString('en-GB', {
        timeZone: 'Europe/Oslo',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}

// Helper function to format date and time in Oslo timezone
function formatOsloDateTime(dateString) {
    // Parse timestamp - if no timezone, assume UTC
    let dateStr = String(dateString);
    
    // Check if it has timezone info (Z or +/-HH:MM pattern at the end)
    // Handle both formats: "2025-11-28T14:07:32.433696+00:00" and "2025-11-28T14:07:32Z"
    const hasTimezone = dateStr.includes('Z') || dateStr.match(/[+-]\d{2}:?\d{2}$/);
    
    if (!hasTimezone) {
        // Handle ISO format with microseconds (e.g., "2025-11-28T09:35:18.639843")
        if (dateStr.includes('.')) {
            // Has microseconds - truncate to milliseconds for proper parsing
            const parts = dateStr.split('.');
            if (parts.length === 2) {
                const fractionalSeconds = parts[1];
                // Keep only first 3 digits (milliseconds) for proper Date parsing
                const milliseconds = fractionalSeconds.length > 3 ? fractionalSeconds.substring(0, 3) : fractionalSeconds.padEnd(3, '0');
                dateStr = parts[0] + '.' + milliseconds + 'Z';
            } else {
                dateStr = dateStr + 'Z';
            }
        } else {
            // No timezone info and no microseconds - assume UTC and append Z
            dateStr = dateStr + 'Z';
        }
    } else {
        // Has timezone info, but might have microseconds that need truncation
        // Handle format like "2025-11-28T14:07:32.433696+00:00"
        if (dateStr.includes('.') && dateStr.match(/[+-]\d{2}:?\d{2}$/)) {
            // Extract timezone part
            const tzMatch = dateStr.match(/([+-]\d{2}:?\d{2})$/);
            if (tzMatch) {
                const tzPart = tzMatch[1];
                // Remove timezone, truncate microseconds, re-add timezone
                const withoutTz = dateStr.replace(/[+-]\d{2}:?\d{2}$/, '');
                const parts = withoutTz.split('.');
                if (parts.length === 2) {
                    const fractionalSeconds = parts[1];
                    const milliseconds = fractionalSeconds.length > 3 ? fractionalSeconds.substring(0, 3) : fractionalSeconds.padEnd(3, '0');
                    dateStr = parts[0] + '.' + milliseconds + tzPart;
                }
            }
        }
    }
    
    const date = new Date(dateStr);
    
    // Verify date is valid
    if (isNaN(date.getTime())) {
        console.warn('Invalid date:', dateString, '->', dateStr);
        return dateString; // Return original if parsing fails
    }
    
    // Convert to Oslo timezone
    return date.toLocaleString('en-GB', {
        timeZone: 'Europe/Oslo',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}

// Register zoom plugin if available
if (typeof Chart !== 'undefined' && typeof zoomPlugin !== 'undefined') {
    try {
        Chart.register(zoomPlugin);
        console.log('Zoom plugin registered');
    } catch (e) {
        console.log('Zoom plugin already registered or not available');
    }
}

// Update chart
async function updateChart() {
    try {
        const response = await fetch(`${API_BASE}/chart-data`);
        const data = await response.json();
        
        if (data.error || !data.data || data.data.length === 0 || !priceChart) {
            return;
        }
        
        const chartData = data.data.slice(-50); // Last 50 data points
        
        if (chartType === 'candlestick') {
            console.log('Updating candlestick chart with', chartData.length, 'data points');
            
            // Format data for manual candlestick chart using bar chart
            const labels = [];
            const highValues = [];
            const openValues = [];
            const closeValues = [];
            const lowValues = [];
            
            chartData.forEach(d => {
                const osloTime = formatOsloTime(d.time);
                labels.push(osloTime);
                
                const open = parseFloat(d.open);
                const high = parseFloat(d.high);
                const low = parseFloat(d.low);
                const close = parseFloat(d.close);
                
                if (!isFinite(open) || !isFinite(high) || !isFinite(low) || !isFinite(close)) {
                    console.warn('[Chart] Skipping invalid candle', d);
                    labels.pop();
                    return;
                }
                
                // Validate OHLC data: high should be >= max(open, close), low should be <= min(open, close)
                const maxOC = Math.max(open, close);
                const minOC = Math.min(open, close);
                
                // Fix invalid data: ensure high/low are within reasonable bounds
                const correctedHigh = Math.max(high, maxOC);
                const correctedLow = Math.min(low, minOC);
                
                openValues.push(open);
                highValues.push(correctedHigh);
                lowValues.push(correctedLow);
                closeValues.push(close);
            });
            
            // Calculate the full price range for proper scaling
            const minLow = Math.min(...lowValues);
            const maxHigh = Math.max(...highValues);
            const range = maxHigh - minLow;
            
            // Get the last price (current price) - center the chart around this
            const lastPrice = closeValues[closeValues.length - 1];
            
            // Calculate the distance from last price to the extremes
            const distanceAbove = maxHigh - lastPrice;
            const distanceBelow = lastPrice - minLow;
            const maxDistance = Math.max(distanceAbove, distanceBelow);
            
            // Use a minimum range to ensure good visibility (at least 2% of price or 20 USDT)
            const minRange = Math.max(maxDistance * 2, lastPrice * 0.02, 20);
            const halfRange = minRange / 2;
            
            // Center the scale around the last price, ensuring all data is visible
            let scaleMin = lastPrice - halfRange;
            let scaleMax = lastPrice + halfRange;
            
            // Adjust if we need to include data points outside the centered range
            if (minLow < scaleMin) {
                const adjustment = scaleMin - minLow;
                scaleMin = minLow;
                scaleMax = scaleMax + adjustment; // Keep last price centered
            }
            if (maxHigh > scaleMax) {
                const adjustment = maxHigh - scaleMax;
                scaleMax = maxHigh;
                scaleMin = scaleMin - adjustment; // Keep last price centered
            }
            
            // Add padding
            const padding = Math.max((scaleMax - scaleMin) * 0.05, 5);
            const finalScaleMin = scaleMin - padding;
            const finalScaleMax = scaleMax + padding;
            
            // Set Y-axis scale BEFORE updating data to ensure proper scaling
            if (priceChart.options.scales && priceChart.options.scales.y) {
                // Remove any existing limits that might interfere
                delete priceChart.options.scales.y.min;
                delete priceChart.options.scales.y.max;
                
                // Set explicit bounds that Chart.js must respect
                priceChart.options.scales.y.min = finalScaleMin;
                priceChart.options.scales.y.max = finalScaleMax;
                
                // Also set suggested values as backup
                priceChart.options.scales.y.suggestedMin = finalScaleMin;
                priceChart.options.scales.y.suggestedMax = finalScaleMax;
                
                // Ensure stepSize and afterBuildTicks are maintained (10 USDT between ticks)
                if (priceChart.options.scales.y.ticks) {
                    priceChart.options.scales.y.ticks.stepSize = 10;
                    // Re-apply afterBuildTicks to ensure exact 10 USDT spacing
                    priceChart.options.scales.y.ticks.afterBuildTicks = function(scale) {
                        const min = scale.min;
                        const max = scale.max;
                        const stepSize = 10;
                        
                        // Round min down to nearest 10
                        const roundedMin = Math.floor(min / stepSize) * stepSize;
                        
                        // Generate ticks every 10 USDT
                        const ticks = [];
                        for (let tick = roundedMin; tick <= max; tick += stepSize) {
                            ticks.push(tick);
                        }
                        
                        scale.ticks = ticks.map(value => ({ value: value }));
                    };
                }
            }
            
            priceChart.data.labels = labels;
            // Store OHLC values in dataset for the custom plugin to draw candlesticks
            // Use close prices for the line chart base (line will be invisible)
            // The scale is already set to include full high/low range above
            priceChart.data.datasets[0].data = closeValues;
            priceChart.data.datasets[0].openValues = openValues;
            priceChart.data.datasets[0].closeValues = closeValues;
            priceChart.data.datasets[0].highValues = highValues;
            priceChart.data.datasets[0].lowValues = lowValues;
            
            // Ensure line is invisible
            priceChart.data.datasets[0].borderColor = 'rgba(0, 0, 0, 0)';
            priceChart.data.datasets[0].pointRadius = 0;
            
            // Trigger redraw to show candlesticks
            priceChart.update('none');
        } else {
            // Line chart format
            priceChart.data.labels = chartData.map(d => {
                const osloTime = formatOsloTime(d.time);
                return osloTime;
            });
            
            const lineCloseValues = chartData.map(d => d.close);
            priceChart.data.datasets[0].data = lineCloseValues;
            if (priceChart.data.datasets.length > 1) {
                priceChart.data.datasets[1].data = chartData.map(d => d.ema_short || null);
            }
            if (priceChart.data.datasets.length > 2) {
                priceChart.data.datasets[2].data = chartData.map(d => d.ema_long || null);
            }
            
            // Center line chart around last price as well
            const lastLinePrice = lineCloseValues[lineCloseValues.length - 1];
            const lineMin = Math.min(...lineCloseValues.filter(v => v !== null));
            const lineMax = Math.max(...lineCloseValues.filter(v => v !== null));
            const lineRange = lineMax - lineMin;
            const lineMinRange = Math.max(lineRange, lastLinePrice * 0.05);
            const lineHalfRange = lineMinRange / 2;
            
            const lineScaleMin = lastLinePrice - lineHalfRange;
            const lineScaleMax = lastLinePrice + lineHalfRange;
            
            const lineActualMin = Math.min(lineMin, lineScaleMin);
            const lineActualMax = Math.max(lineMax, lineScaleMax);
            const linePadding = Math.max((lineActualMax - lineActualMin) * 0.05, 5);
            
            if (priceChart.options.scales && priceChart.options.scales.y) {
                priceChart.options.scales.y.min = lineActualMin - linePadding;
                priceChart.options.scales.y.max = lineActualMax + linePadding;
                priceChart.options.scales.y.suggestedMin = lineActualMin - linePadding;
                priceChart.options.scales.y.suggestedMax = lineActualMax + linePadding;
            }
        }
        
        priceChart.update('none'); // Update without animation for performance
    } catch (error) {
        console.error('Error updating chart:', error);
    }
}

// Set bot status indicator
function setBotStatus(status) {
    const statusElement = document.getElementById('bot-status');
    statusElement.textContent = status === 'running' ? '● Running' : status === 'stopped' ? '● Stopped' : '● Connecting...';
    statusElement.className = `status-badge ${status}`;
}

// Update last update time
function updateLastUpdateTime() {
    const now = new Date();
    const osloTime = now.toLocaleTimeString('en-GB', {
        timeZone: 'Europe/Oslo',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
    document.getElementById('last-update').textContent = `Last update: ${osloTime} (Oslo)`;
}

// Format currency
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }).format(value);
}
