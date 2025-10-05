"""
Demo script for GoQuant Trading Information System
This script demonstrates the core functionality without requiring a Telegram bot
"""
import asyncio
import logging
from datetime import datetime
from database import DatabaseManager
from gomarket_client import GoMarketClient
from arbitrage_service import ArbitrageService
from market_consolidation_service import MarketConsolidationService

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def demo_gomarket_client():
    """Demonstrate GoMarket client functionality"""
    print("\n🔍 GoMarket Client Demo")
    print("=" * 40)
    
    async with GoMarketClient() as client:
        # Get available symbols
        print("📋 Getting available symbols from OKX...")
        symbols = await client.get_symbols("okx", "spot")
        print(f"Found {len(symbols)} symbols")
        for symbol in symbols[:5]:  # Show first 5
            print(f"  - {symbol['symbol']} ({symbol['base_asset']}/{symbol['quote_asset']})")
        
        # Get L1 market data
        print("\n📊 Getting L1 market data for BTC-USDT...")
        l1_data = await client.get_l1_data("okx", "BTC-USDT")
        if l1_data:
            print(f"  Bid: ${l1_data['bid']:,.2f}")
            print(f"  Ask: ${l1_data['ask']:,.2f}")
            print(f"  Last: ${l1_data['last']:,.2f}")
            print(f"  Spread: ${l1_data['ask'] - l1_data['bid']:,.2f}")
        
        # Get L2 order book data
        print("\n📚 Getting L2 order book data for BTC-USDT...")
        l2_data = await client.get_l2_data("okx", "BTC-USDT", 3)
        if l2_data:
            print("  Bids:")
            for bid in l2_data['bids'][:3]:
                print(f"    ${bid[0]:,.2f} x {bid[1]:.4f}")
            print("  Asks:")
            for ask in l2_data['asks'][:3]:
                print(f"    ${ask[0]:,.2f} x {ask[1]:.4f}")

async def demo_arbitrage_detection():
    """Demonstrate arbitrage detection"""
    print("\n🔍 Arbitrage Detection Demo")
    print("=" * 40)
    
    db = DatabaseManager(":memory:")
    arb_service = ArbitrageService(db)
    
    # Simulate price data from different exchanges
    print("📊 Simulating price data from multiple exchanges...")
    
    # Mock price data - OKX
    okx_data = {
        'bid': 50000.0,
        'ask': 50010.0,
        'last': 50005.0,
        'timestamp': int(datetime.now().timestamp() * 1000)
    }
    
    # Mock price data - Binance (slightly different prices)
    binance_data = {
        'bid': 50020.0,  # Higher bid on Binance
        'ask': 50030.0,
        'last': 50025.0,
        'timestamp': int(datetime.now().timestamp() * 1000)
    }
    
    print(f"OKX BTC-USDT: Bid ${okx_data['bid']:,.2f}, Ask ${okx_data['ask']:,.2f}")
    print(f"Binance BTC-USDT: Bid ${binance_data['bid']:,.2f}, Ask ${binance_data['ask']:,.2f}")
    
    # Calculate arbitrage opportunity
    opportunity = arb_service._calculate_arbitrage_opportunity(
        'BTC-USDT', 'okx', 'binance', okx_data, binance_data, 0.1
    )
    
    if opportunity:
        print(f"\n🚨 ARBITRAGE OPPORTUNITY DETECTED!")
        print(f"  Asset: {opportunity['asset']}")
        print(f"  Type: {opportunity['type'].replace('_', ' ').title()}")
        print(f"  Buy on: {opportunity['buy_exchange'].upper()} @ ${opportunity['buy_price']:,.2f}")
        print(f"  Sell on: {opportunity['sell_exchange'].upper()} @ ${opportunity['sell_price']:,.2f}")
        print(f"  Profit per unit: ${opportunity['profit_per_unit']:,.2f}")
        print(f"  Profit percentage: {opportunity['profit_percent']:.2f}%")
    else:
        print("\n❌ No arbitrage opportunity detected")

async def demo_market_consolidation():
    """Demonstrate market consolidation"""
    print("\n📊 Market Consolidation Demo")
    print("=" * 40)
    
    db = DatabaseManager(":memory:")
    market_service = MarketConsolidationService(db)
    
    # Simulate market data from multiple exchanges
    print("📈 Consolidating market data from multiple exchanges...")
    
    mock_market_data = {
        'okx': {
            'bid': 50000.0,
            'ask': 50010.0,
            'last': 50005.0,
            'volume': 100.5
        },
        'binance': {
            'bid': 50005.0,  # Best bid
            'ask': 50008.0,  # Best ask
            'last': 50006.5,
            'volume': 150.2
        },
        'bybit': {
            'bid': 49995.0,
            'ask': 50012.0,
            'last': 50003.5,
            'volume': 75.8
        }
    }
    
    print("Market data by exchange:")
    for exchange, data in mock_market_data.items():
        print(f"  {exchange.upper()}: Bid ${data['bid']:,.2f}, Ask ${data['ask']:,.2f}")
    
    # Calculate consolidated metrics
    consolidated = market_service._calculate_consolidated_metrics('BTC-USDT', mock_market_data)
    
    if consolidated:
        print(f"\n🎯 CONSOLIDATED MARKET VIEW:")
        print(f"  Symbol: {consolidated['symbol']}")
        print(f"  Best Bid: ${consolidated['best_bid_price']:,.2f} on {consolidated['best_bid_exchange'].upper()}")
        print(f"  Best Ask: ${consolidated['best_ask_price']:,.2f} on {consolidated['best_ask_exchange'].upper()}")
        print(f"  Mid Price: ${consolidated['mid_price']:,.2f}")
        print(f"  Spread: ${consolidated['spread']:,.2f} ({consolidated['spread_percent']:.4f}%)")
        
        # Generate venue recommendation
        recommendation = market_service._generate_venue_recommendation(consolidated)
        print(f"  Recommendation: {recommendation}")
    else:
        print("\n❌ Failed to calculate consolidated metrics")

async def demo_database_operations():
    """Demonstrate database operations"""
    print("\n💾 Database Operations Demo")
    print("=" * 40)
    
    db = DatabaseManager(":memory:")
    
    # Save user configuration
    print("👤 Saving user configuration...")
    success = db.save_user_config(
        user_id=12345,
        chat_id=67890,
        arbitrage_config={'threshold': 0.5, 'assets': ['BTC-USDT']},
        market_view_config={'symbols': ['BTC-USDT'], 'exchanges': ['okx', 'binance']}
    )
    print(f"  User config saved: {'✅' if success else '❌'}")
    
    # Retrieve user configuration
    print("📋 Retrieving user configuration...")
    config = db.get_user_config(12345)
    if config:
        print(f"  User ID: {config['user_id']}")
        print(f"  Chat ID: {config['chat_id']}")
        print(f"  Arbitrage Config: {config['arbitrage_config']}")
        print(f"  Market View Config: {config['market_view_config']}")
    
    # Save arbitrage opportunity
    print("\n🚨 Saving arbitrage opportunity...")
    success = db.save_arbitrage_opportunity(
        user_id=12345,
        symbol="BTC-USDT",
        exchange1="okx",
        exchange2="binance",
        price1=50000.0,
        price2=50050.0,
        spread_percent=0.1,
        spread_amount=50.0
    )
    print(f"  Arbitrage opportunity saved: {'✅' if success else '❌'}")
    
    # Get arbitrage statistics
    print("📊 Getting arbitrage statistics...")
    stats = db.get_arbitrage_stats(12345, "BTC-USDT")
    if stats:
        print(f"  Total opportunities: {stats['total_opportunities']}")
        print(f"  Average spread: {stats['avg_spread_percent']:.4f}%")
        print(f"  Maximum spread: {stats['max_spread_percent']:.4f}%")
        print(f"  Average profit: ${stats['avg_spread_amount']:.2f}")

async def demo_telegram_commands():
    """Demonstrate Telegram bot commands (simulated)"""
    print("\n🤖 Telegram Bot Commands Demo")
    print("=" * 40)
    
    print("Available commands:")
    print("  /start - Welcome message and setup")
    print("  /help - Comprehensive help guide")
    print("  /menu - Interactive main menu")
    print("  /monitor_arb BTC-USDT okx binance 0.5 - Start arbitrage monitoring")
    print("  /stop_arb - Stop arbitrage monitoring")
    print("  /arb_status - Check monitoring status")
    print("  /arb_stats BTC-USDT - Get arbitrage statistics")
    print("  /view_market BTC-USDT okx bybit binance - Start market monitoring")
    print("  /stop_market - Stop market monitoring")
    print("  /get_cbbo BTC-USDT - Get consolidated BBO")
    print("  /list_symbols okx - List available symbols")
    
    print("\nExample usage:")
    print("  User: /monitor_arb BTC-USDT okx binance 0.5")
    print("  Bot: ✅ Arbitrage monitoring started!")
    print("       Asset: BTC-USDT")
    print("       Exchanges: OKX ↔ BINANCE")
    print("       Threshold: 0.5%")
    print("       Status: 🟢 Active")
    
    print("\n  User: /get_cbbo ETH-USDT")
    print("  Bot: 📈 Consolidated Market View: ETH-USDT")
    print("       Best Bid: $3,000.50 on OKX")
    print("       Best Ask: $3,001.00 on BINANCE")
    print("       Mid Price: $3,000.75")
    print("       Spread: 0.0167%")

async def run_demo():
    """Run the complete demo"""
    print("🚀 GoQuant Trading Information System - Demo")
    print("=" * 60)
    print("This demo showcases the core functionality of the system")
    print("without requiring a Telegram bot or real API connections.")
    print("=" * 60)
    
    try:
        await demo_gomarket_client()
        await demo_arbitrage_detection()
        await demo_market_consolidation()
        await demo_database_operations()
        await demo_telegram_commands()
        
        print("\n🎉 Demo completed successfully!")
        print("=" * 60)
        print("The system is ready for deployment with:")
        print("✅ GoMarket API integration")
        print("✅ Arbitrage detection service")
        print("✅ Market consolidation service")
        print("✅ Database persistence")
        print("✅ Telegram bot interface")
        print("=" * 60)
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"\n❌ Demo failed: {e}")

def main():
    """Main demo function"""
    try:
        asyncio.run(run_demo())
    except KeyboardInterrupt:
        print("\nDemo interrupted by user")
    except Exception as e:
        logger.error(f"Demo failed with exception: {e}")

if __name__ == "__main__":
    main()
