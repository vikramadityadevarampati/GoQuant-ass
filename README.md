# GoQuant Trading Information System

A sophisticated trading information system that leverages GoMarket data to provide real-time arbitrage detection and consolidated market views through a Telegram bot interface.

## 🚀 Features

### 🔍 Multi-Exchange Arbitrage Detection
- **Real-time monitoring** across multiple exchanges (OKX, Deribit, Bybit, Binance)
- **Configurable thresholds** for arbitrage opportunity detection
- **Interactive Telegram alerts** with detailed opportunity information
- **Historical statistics** and performance tracking

### 📊 Consolidated Market View
- **Best Bid/Offer (BBO)** aggregation across exchanges
- **Consolidated BBO (CBBO)** calculation with mid-price
- **Venue signaling** to identify optimal trading venues
- **Real-time updates** via Telegram notifications

### 🤖 Telegram Bot Interface
- **Interactive commands** with inline keyboards
- **Real-time alerts** and notifications
- **User-specific configurations** and monitoring
- **Comprehensive help system** and status reporting

## 📋 Requirements

- Python 3.8 or higher
- Telegram Bot Token (from @BotFather)
- GoMarket API access (code: 2194)
- Internet connection for real-time data

## 🛠️ Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd goquant-trading-system
```

### 2. Run Setup Script
```bash
python setup.py
```

### 3. Configure Environment
Edit the `.env` file with your credentials:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
```

### 4. Create Telegram Bot
1. Message @BotFather on Telegram
2. Use `/newbot` command
3. Follow instructions to create your bot
4. Copy the bot token to your `.env` file

### 5. Start the Application
```bash
python main.py
```

## 📖 Usage Guide

### Bot Commands

#### 🔍 Arbitrage Monitoring
- `/monitor_arb <asset> <exchange1> <exchange2> <threshold>` - Start arbitrage monitoring
- `/stop_arb` - Stop arbitrage monitoring
- `/arb_status` - Check monitoring status
- `/arb_stats <symbol>` - Get arbitrage statistics

**Example:**
```
/monitor_arb BTC-USDT okx binance 0.5
```

#### 📊 Market View
- `/view_market <symbol> <exchange1> <exchange2> ...` - Start market monitoring
- `/stop_market` - Stop market monitoring
- `/get_cbbo <symbol>` - Get consolidated BBO
- `/list_symbols <exchange>` - List available symbols

**Example:**
```
/view_market BTC-USDT okx bybit binance
/get_cbbo ETH-USDT
```

#### 🎛️ General Commands
- `/start` - Welcome message and setup
- `/help` - Comprehensive help guide
- `/menu` - Interactive main menu

### Interactive Features

#### 📱 Inline Keyboards
The bot provides interactive buttons for:
- Starting/stopping monitoring services
- Quick access to common commands
- Configuration options

#### 🔔 Real-time Alerts
- **Arbitrage opportunities** with profit calculations
- **Market updates** with venue recommendations
- **System status** notifications

## 🏗️ System Architecture

### Core Components

1. **GoMarket Client** (`gomarket_client.py`)
   - Handles API communication with GoMarket
   - Provides real-time market data access
   - Implements caching for performance

2. **Arbitrage Service** (`arbitrage_service.py`)
   - Multi-exchange price monitoring
   - Arbitrage opportunity detection
   - Configurable threshold management

3. **Market Consolidation Service** (`market_consolidation_service.py`)
   - Aggregates market data across exchanges
   - Calculates consolidated BBO and mid-prices
   - Provides venue signaling

4. **Telegram Bot** (`telegram_bot.py`)
   - User interface and interaction
   - Command processing and responses
   - Real-time alert delivery

5. **Database Manager** (`database.py`)
   - SQLite-based data persistence
   - User configurations and history
   - Performance statistics

### Data Flow

```
GoMarket API → GoMarket Client → Services → Database
                                    ↓
Telegram Users ← Telegram Bot ← Alert System
```

## 🔧 Configuration

### Supported Exchanges
- **OKX SPOT** - OKX exchange spot trading
- **Deribit SPOT** - Deribit exchange spot trading
- **Bybit SPOT** - Bybit exchange spot trading
- **Binance SPOT** - Binance exchange spot trading

### Default Settings
- **Update Interval**: 5 seconds (arbitrage), 2 seconds (market view)
- **Arbitrage Threshold**: 0.5%
- **Cache TTL**: 30 seconds for market data
- **Alert Cooldown**: 60 seconds per opportunity

### Customization
Edit `config.py` to modify:
- Supported exchanges
- Default thresholds
- Update intervals
- Database settings
- Logging configuration

## 📊 Database Schema

### Tables
- **user_configs** - User configurations and settings
- **arbitrage_opportunities** - Historical arbitrage data
- **market_data_cache** - Cached market data
- **consolidated_market_view** - Consolidated market metrics
- **bot_statistics** - Performance and usage statistics

## 🔍 Monitoring and Logging

### Log Files
- **trading_bot.log** - Main application log
- **Console output** - Real-time status information

### Log Levels
- **INFO** - General information and status
- **WARNING** - Non-critical issues
- **ERROR** - Error conditions and exceptions
- **DEBUG** - Detailed debugging information

## 🚨 Error Handling

### Robust Error Management
- **API failures** - Graceful degradation with cached data
- **Network issues** - Automatic retry mechanisms
- **Database errors** - Transaction rollback and recovery
- **Bot communication** - Message queuing and retry

### Fallback Mechanisms
- **Mock data** - Development and testing support
- **Cached responses** - Reduced API dependency
- **Graceful shutdown** - Clean resource cleanup

## 🔒 Security Considerations

### Data Protection
- **Environment variables** - Sensitive configuration
- **Database encryption** - SQLite with proper permissions
- **API key management** - Secure token storage

### Best Practices
- **Input validation** - All user inputs sanitized
- **Rate limiting** - API call throttling
- **Error logging** - No sensitive data in logs

## 🧪 Testing

### Running Tests
```bash
python setup.py  # Includes basic tests
```

### Test Coverage
- **Module imports** - All components loadable
- **Database operations** - CRUD functionality
- **API integration** - GoMarket client connectivity
- **Bot functionality** - Command processing

## 📈 Performance Optimization

### Caching Strategy
- **Market data** - 30-second TTL for L1 data
- **Symbol lists** - 5-minute TTL for exchange symbols
- **User configurations** - In-memory caching

### Resource Management
- **Connection pooling** - Efficient API usage
- **Memory management** - Automatic cleanup
- **Task scheduling** - Optimized update intervals

## 🔄 Maintenance

### Regular Tasks
- **Database cleanup** - Remove old data (30+ days)
- **Log rotation** - Manage log file sizes
- **Performance monitoring** - Track system metrics

### Updates
- **Dependency updates** - Regular package updates
- **Configuration changes** - Dynamic reconfiguration
- **Feature additions** - Modular architecture support

## 🆘 Troubleshooting

### Common Issues

#### Bot Not Responding
1. Check Telegram bot token in `.env`
2. Verify internet connection
3. Check bot permissions in Telegram

#### No Market Data
1. Verify GoMarket API access
2. Check exchange connectivity
3. Review API rate limits

#### Database Errors
1. Check file permissions
2. Verify disk space
3. Review database integrity

### Debug Mode
Enable debug logging in `config.py`:
```python
LOG_LEVEL = 'DEBUG'
```

## 📞 Support

### Documentation
- **API Documentation**: https://docs.goquant.io/access_gomarket
- **GoMarket Access Code**: 2194
- **Telegram Bot API**: https://core.telegram.org/bots/api

### Contact
- **GoQuant Team**: careers@goquant.io
- **Technical Support**: himanshu.vairagade@goquant.io

## 📄 License

This project is developed for GoQuant recruitment purposes. All rights reserved.

## 🔮 Future Enhancements

### Planned Features
- **Web dashboard** - Browser-based interface
- **Advanced analytics** - Machine learning insights
- **Multi-user support** - Team collaboration features
- **API endpoints** - REST API for external integration

### Potential Improvements
- **WebSocket support** - Real-time data streaming
- **Advanced arbitrage** - Triangular arbitrage detection
- **Portfolio tracking** - Position management
- **Risk management** - Automated risk controls

---

**Developed for GoQuant - Advanced Trading Technology Solutions**
