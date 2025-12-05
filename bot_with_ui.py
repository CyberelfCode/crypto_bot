"""
Trading bot with integrated web UI
Runs the bot and API server together
"""
import os
import socket
import threading
import time
import signal
import sys
import atexit
from bot import TradingBot
from api_server import app, set_bot_instance, get_server_ip
from werkzeug.serving import make_server

def get_ui_port():
    """Get UI port from environment or default to 5000"""
    return int(os.getenv('UI_PORT', 5000))

def check_port_available(port):
    """Check if a port is available"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(1)
        try:
            sock.bind(('0.0.0.0', port))
            return True
        except OSError as e:
            # Port truly in use
            return False

# Global server instance for cleanup
server_instance = None

def run_api_server(port):
    """Run Flask API server in a separate thread with proper cleanup"""
    global server_instance

    try:
        # Create server with SO_REUSEADDR enabled for immediate port reuse
        server_instance = make_server('0.0.0.0', port, app, threaded=True)
        server_instance.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        print(f"✅ Flask server started on port {port}")
        server_instance.serve_forever()
    except Exception as e:
        print(f"Error starting API server: {e}")

def shutdown_server():
    """Shutdown the Flask server and release port immediately"""
    global server_instance
    if server_instance:
        print("\n🔄 Shutting down Flask server...")
        try:
            server_instance.shutdown()
            server_instance.server_close()
            print("✅ Flask server stopped, port released")
        except Exception as e:
            print(f"Error during server shutdown: {e}")

def main():
    """Main entry point - starts bot and API server"""
    port = get_ui_port()
    server_ip = get_server_ip()

    # Get strategy from environment
    strategy_type = os.getenv('STRATEGY_TYPE', 'rule_based')

    # Check port availability
    if not check_port_available(port):
        print(f"WARNING: Port {port} appears to be in use!")
        print(f"Please stop the service using port {port} or set UI_PORT to a different port.")
        print(f"Example: export UI_PORT=8080 && python bot_with_ui.py")
        return

    print("="*70)
    print("BiBoBot - Autonomous BTC Trading Bot with Web UI")
    print("="*70)

    # Display strategy information
    strategy_info = {
        'rule_based': '📊 Rule-Based (Technical Indicators)',
        'ml': '🤖 ML V1 (Legacy - Echo Chamber ⚠️)',
        'ml_v2': '🚀 ML V2 (Market Outcome Prediction)',
        'ml_alpha': '⭐ ML ALPHA (Triple Barrier Historical)',
        'ml_production': '🏆 ML PRODUCTION (True Alpha - 2:1 Risk/Reward)'
    }

    print(f"\nStrategy: {strategy_info.get(strategy_type, strategy_type)}")

    if strategy_type == 'ml':
        print("⚠️  WARNING: Using legacy ML V1 (echo chamber problem)")
        print("   Consider switching to ml_production by setting STRATEGY_TYPE=ml_production in .env")
    elif strategy_type == 'ml_v2':
        print("✅ Using ML V2 - predicts market profitability")
    elif strategy_type == 'ml_alpha':
        print("🎯 Using ML ALPHA - Triple Barrier Historical Model")
        print("   ✅ Trained on 146K samples from 4.5 months of market data")
    elif strategy_type == 'ml_production':
        print("🏆 USING TRUE ALPHA PRODUCTION MODEL (Holy Grail)")
        print("   ✅ Strategy: 2:1 Reward/Risk Ratio (Target 1.5% / Stop 0.75%)")
        print("   ✅ Logic: Trained on 200k samples (Profitable Sessions Only)")
        print("   ✅ Edge: Uses Raw Weighted Features (No Regime Filter)")
        print("   ✅ Escapes echo chamber by using future price probability")

    print("\nStarting bot and web UI...")
    print(f"Web UI will be available at:")
    print(f"  - Local:  http://localhost:{port}")
    print(f"  - Remote: http://{server_ip}:{port}")
    print(f"\nNote: Ensure port {port} is open in your firewall")
    print(f"      If accessing remotely, use: http://{server_ip}:{port}")
    print("Press Ctrl+C to stop\n")

    # Register cleanup handlers
    atexit.register(shutdown_server)

    def signal_handler(signum, frame):
        """Handle Ctrl+C gracefully"""
        print("\n⚠️  Shutdown signal received...")
        shutdown_server()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Initialize bot
    try:
        bot = TradingBot()
    except Exception as e:
        print(f"❌ FATAL ERROR initializing bot: {e}")
        shutdown_server()
        sys.exit(1)

    # Set bot instance for API
    set_bot_instance(bot)

    # Start API server in background thread (NOT daemon, so we can shut it down properly)
    api_thread = threading.Thread(target=run_api_server, args=(port,))
    api_thread.daemon = False  # Not daemon so we can clean up
    api_thread.start()

    # Give API server time to start
    time.sleep(2)

    try:
        # Run bot in main thread
        bot.run()
    except KeyboardInterrupt:
        print("\n⚠️  Keyboard interrupt detected...")
    except Exception as e:
        print(f"\n❌ Runtime error: {e}")
    finally:
        shutdown_server()
        print("👋 BiBoBot shut down complete")

if __name__ == '__main__':
    main()