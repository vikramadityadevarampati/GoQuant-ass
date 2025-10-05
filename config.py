"""
Configuration settings for the GoQuant Trading Information System
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', 'YOUR_CHAT_ID_HERE')

# GoMarket API Configuration
GOMARKET_BASE_URL = "https://gomarket-api.goquant.io/api"
GOMARKET_ACCESS_CODE = "2194"

# Supported Exchanges
SUPPORTED_EXCHANGES = {
    'okx': 'OKX SPOT',
    'deribit': 'Deribit SPOT', 
    'bybit': 'Bybit SPOT',
    'binance': 'Binance SPOT'
}

# Default Configuration
DEFAULT_ARBITRAGE_THRESHOLD = 0.5  # 0.5% threshold
DEFAULT_UPDATE_INTERVAL = 5  # seconds
DEFAULT_MONITORED_ASSETS = ['BTC-USDT', 'ETH-USDT']

# Database Configuration
DATABASE_PATH = 'trading_bot.db'

# Logging Configuration
LOG_LEVEL = 'INFO'
LOG_FILE = 'trading_bot.log'

# Arbitrage Detection Settings
MIN_SPREAD_THRESHOLD = 0.1  # Minimum 0.1% spread to consider
MAX_PRICE_DIFF_AGE = 30  # Maximum age of price data in seconds

# Market Data Settings
BBO_UPDATE_INTERVAL = 2  # seconds
CBBO_CALCULATION_INTERVAL = 1  # seconds
