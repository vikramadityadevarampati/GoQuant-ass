# Technical Documentation - GoQuant Trading Information System

## 🏗️ System Architecture

### Overview
The GoQuant Trading Information System is a sophisticated real-time trading platform that combines multiple services to provide arbitrage detection and market consolidation through a Telegram bot interface.

### Architecture Diagram
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Telegram Bot  │    │  GoMarket API    │    │   SQLite DB     │
│                 │    │                  │    │                 │
│ • User Interface│◄──►│ • Real-time Data │◄──►│ • Persistence   │
│ • Commands      │    │ • Market Data    │    │ • Configurations│
│ • Alerts        │    │ • Symbol Lists   │    │ • History       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│ Arbitrage Service│    │Market Consolidation│   │  Cache Layer    │
│                 │    │     Service       │    │                 │
│ • Price Monitor │    │ • BBO Aggregation │    │ • TTL Management│
│ • Opportunity   │    │ • Venue Signaling │    │ • Memory Cache  │
│   Detection     │    │ • CBBO Calculation│    │ • Data Validation│
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

## 🔧 Core Components

### 1. GoMarket Client (`gomarket_client.py`)

#### Purpose
Handles all communication with the GoMarket API, providing normalized access to real-time market data from multiple exchanges.

#### Key Features
- **Async HTTP Client**: Uses aiohttp for non-blocking API calls
- **Intelligent Caching**: TTL-based caching to reduce API calls
- **Error Handling**: Graceful degradation with mock data
- **Rate Limiting**: Built-in request throttling

#### API Endpoints Used
```python
# Symbol Discovery
GET /api/symbols/{exchange}/spot

# L1 Market Data (BBO, Last Trade)
GET /api/market/{exchange}/spot/{symbol}/l1

# L2 Order Book Data
GET /api/market/{exchange}/spot/{symbol}/l2?depth={depth}

# OHLCV Data
GET /api/market/{exchange}/spot/{symbol}/ohlcv?interval={interval}&limit={limit}
```

#### Caching Strategy
```python
# Cache TTL Configuration
CACHE_TTL = {
    'symbols': 300,      # 5 minutes
    'l1_data': 2,        # 2 seconds
    'l2_data': 1,        # 1 second
    'ohlcv': 60          # 1 minute
}
```

### 2. Arbitrage Service (`arbitrage_service.py`)

#### Purpose
Monitors price differences across exchanges to identify arbitrage opportunities.

#### Algorithm
```python
def calculate_arbitrage_opportunity(price1_data, price2_data, threshold):
    # Scenario 1: Buy Low, Sell High
    buy_price = min(ask1, ask2)
    sell_price = max(bid1, bid2)
    profit = sell_price - buy_price
    
    # Scenario 2: Cross Exchange (Exchange1 -> Exchange2)
    profit = bid2 - ask1
    
    # Scenario 3: Cross Exchange Reverse (Exchange2 -> Exchange1)
    profit = bid1 - ask2
    
    # Calculate profit percentage
    profit_percent = (profit / buy_price) * 100
    
    return profit_percent >= threshold
```

#### Monitoring Loop
```python
async def _monitor_arbitrage(user_id, config):
    while user_id in self.active_monitors:
        # Get prices from all exchanges
        prices = await self._get_all_prices(config['assets'], config['exchanges'])
        
        # Find opportunities
        opportunities = self._find_arbitrage_opportunities(prices, config['threshold'])
        
        # Process and alert
        for opportunity in opportunities:
            await self._process_arbitrage_opportunity(user_id, opportunity)
        
        # Wait for next cycle
        await asyncio.sleep(config['update_interval'])
```

### 3. Market Consolidation Service (`market_consolidation_service.py`)

#### Purpose
Aggregates market data across exchanges to provide consolidated best bid/offer and venue signaling.

#### CBBO Calculation
```python
def calculate_consolidated_metrics(symbol, market_data):
    # Find best bid across all exchanges
    best_bid_price = max(data['bid'] for data in market_data.values())
    best_bid_exchange = find_exchange_with_price(market_data, best_bid_price, 'bid')
    
    # Find best ask across all exchanges
    best_ask_price = min(data['ask'] for data in market_data.values())
    best_ask_exchange = find_exchange_with_price(market_data, best_ask_price, 'ask')
    
    # Calculate mid price
    mid_price = (best_bid_price + best_ask_price) / 2
    
    # Calculate spread
    spread = best_ask_price - best_bid_price
    spread_percent = (spread / mid_price) * 100
    
    return {
        'best_bid_exchange': best_bid_exchange,
        'best_bid_price': best_bid_price,
        'best_ask_exchange': best_ask_exchange,
        'best_ask_price': best_ask_price,
        'mid_price': mid_price,
        'spread_percent': spread_percent
    }
```

### 4. Database Manager (`database.py`)

#### Purpose
Provides persistent storage for user configurations, arbitrage opportunities, and market data.

#### Schema Design
```sql
-- User Configurations
CREATE TABLE user_configs (
    user_id INTEGER PRIMARY KEY,
    chat_id INTEGER,
    arbitrage_config TEXT,      -- JSON configuration
    market_view_config TEXT,    -- JSON configuration
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Arbitrage Opportunities
CREATE TABLE arbitrage_opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    symbol TEXT,
    exchange1 TEXT,
    exchange2 TEXT,
    price1 REAL,
    price2 REAL,
    spread_percent REAL,
    spread_amount REAL,
    timestamp TIMESTAMP,
    status TEXT DEFAULT 'active'
);

-- Consolidated Market View
CREATE TABLE consolidated_market_view (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT UNIQUE,
    best_bid_exchange TEXT,
    best_bid_price REAL,
    best_ask_exchange TEXT,
    best_ask_price REAL,
    mid_price REAL,
    timestamp TIMESTAMP
);
```

#### Performance Optimizations
- **Indexed queries** for fast lookups
- **Batch operations** for bulk inserts
- **Connection pooling** for concurrent access
- **Automatic cleanup** of old data

### 5. Telegram Bot (`telegram_bot.py`)

#### Purpose
Provides user interface and real-time communication through Telegram.

#### Command Structure
```python
# Command Handlers
CommandHandler("start", self.start_command)
CommandHandler("monitor_arb", self.monitor_arbitrage_command)
CommandHandler("view_market", self.view_market_command)
CommandHandler("get_cbbo", self.get_cbbo_command)

# Interactive Elements
CallbackQueryHandler(self.button_callback)  # Inline keyboards
MessageHandler(filters.TEXT, self.handle_message)  # Text messages
```

#### Alert System
```python
async def send_arbitrage_alert(self, user_id, opportunity):
    message = f"""
🚨 ARBITRAGE OPPORTUNITY DETECTED!

Asset: {opportunity['asset']}
Buy on: {opportunity['buy_exchange']} @ {opportunity['buy_price']}
Sell on: {opportunity['sell_exchange']} @ {opportunity['sell_price']}
Profit: {opportunity['profit_percent']:.2f}%
    """
    await self.application.bot.send_message(chat_id, message)
```

## 🔄 Data Flow

### 1. Arbitrage Detection Flow
```
User Command → Bot Parser → Arbitrage Service → GoMarket API
     ↓              ↓              ↓              ↓
Config Save → Monitoring Start → Price Fetch → Data Processing
     ↓              ↓              ↓              ↓
Database ← Alert Generation ← Opportunity Detection ← Price Comparison
```

### 2. Market Consolidation Flow
```
User Command → Bot Parser → Market Service → Multi-Exchange Data
     ↓              ↓              ↓              ↓
Config Save → Monitoring Start → Price Aggregation → CBBO Calculation
     ↓              ↓              ↓              ↓
Database ← Alert Generation ← Venue Signaling ← Best Price Identification
```

### 3. Real-time Update Flow
```
GoMarket API → Cache Layer → Service Processing → Opportunity Detection
     ↓              ↓              ↓              ↓
Data Validation → TTL Check → Alert Generation → Telegram Delivery
     ↓              ↓              ↓              ↓
Database Storage ← Statistics Update ← User Notification ← Message Queue
```

## 🚀 Performance Characteristics

### Scalability
- **Async Architecture**: Non-blocking I/O operations
- **Connection Pooling**: Efficient resource utilization
- **Caching Strategy**: Reduced API dependency
- **Database Optimization**: Indexed queries and batch operations

### Reliability
- **Error Handling**: Graceful degradation and recovery
- **Retry Mechanisms**: Automatic retry for failed operations
- **Data Validation**: Input sanitization and validation
- **Monitoring**: Comprehensive logging and status tracking

### Resource Usage
- **Memory**: ~50MB base usage, scales with active monitors
- **CPU**: Low usage, primarily I/O bound operations
- **Network**: Optimized API calls with caching
- **Storage**: SQLite database, typically <100MB

## 🔒 Security Implementation

### Data Protection
```python
# Environment Variable Management
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
GOMARKET_ACCESS_CODE = "2194"

# Input Validation
def validate_exchange(exchange):
    if exchange not in SUPPORTED_EXCHANGES:
        raise ValueError(f"Unsupported exchange: {exchange}")

# SQL Injection Prevention
cursor.execute('SELECT * FROM user_configs WHERE user_id = ?', (user_id,))
```

### Access Control
- **User Authentication**: Telegram user ID validation
- **Command Authorization**: User-specific configurations
- **Data Isolation**: User-scoped data access
- **Rate Limiting**: API call throttling

## 🧪 Testing Strategy

### Unit Tests
```python
def test_arbitrage_calculation():
    price1 = {'bid': 50000, 'ask': 50010}
    price2 = {'bid': 50020, 'ask': 50030}
    opportunity = calculate_arbitrage_opportunity(price1, price2, 0.1)
    assert opportunity['profit_percent'] > 0.1

def test_cbbo_calculation():
    market_data = {
        'okx': {'bid': 50000, 'ask': 50010},
        'binance': {'bid': 50005, 'ask': 50008}
    }
    cbbo = calculate_consolidated_metrics('BTC-USDT', market_data)
    assert cbbo['best_bid_price'] == 50005
    assert cbbo['best_ask_price'] == 50008
```

### Integration Tests
- **API Connectivity**: GoMarket API integration
- **Database Operations**: CRUD functionality
- **Bot Communication**: Telegram message handling
- **End-to-End**: Complete user workflows

## 📊 Monitoring and Metrics

### Key Metrics
```python
# Performance Metrics
- API response times
- Cache hit rates
- Database query performance
- Memory usage patterns

# Business Metrics
- Arbitrage opportunities detected
- User engagement levels
- Alert delivery success rates
- System uptime and availability
```

### Logging Strategy
```python
# Structured Logging
logger.info(f"Arbitrage opportunity detected: {opportunity}")
logger.error(f"API request failed: {response.status}")
logger.debug(f"Cache hit for key: {cache_key}")

# Log Levels
- DEBUG: Detailed debugging information
- INFO: General system information
- WARNING: Non-critical issues
- ERROR: Error conditions
- CRITICAL: System failures
```

## 🔮 Future Enhancements

### Technical Improvements
- **WebSocket Integration**: Real-time data streaming
- **Microservices Architecture**: Service decomposition
- **Containerization**: Docker deployment
- **Load Balancing**: Multi-instance support

### Feature Additions
- **Machine Learning**: Predictive arbitrage detection
- **Advanced Analytics**: Performance optimization
- **Multi-Asset Arbitrage**: Cross-asset opportunities
- **Risk Management**: Automated risk controls

### Scalability Enhancements
- **Distributed Caching**: Redis integration
- **Message Queues**: Async task processing
- **Database Sharding**: Horizontal scaling
- **API Gateway**: Centralized API management

---

This technical documentation provides a comprehensive overview of the system architecture, implementation details, and operational characteristics of the GoQuant Trading Information System.
