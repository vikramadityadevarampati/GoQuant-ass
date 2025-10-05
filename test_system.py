"""
Test script for GoQuant Trading Information System
"""
import asyncio
import sys
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_imports():
    """Test that all modules can be imported"""
    try:
        import config
        import database
        import gomarket_client
        import arbitrage_service
        import market_consolidation_service
        import telegram_bot
        logger.info("✅ All modules imported successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Import test failed: {e}")
        return False

async def test_database():
    """Test database operations"""
    try:
        from database import DatabaseManager
        
        # Use in-memory database for testing
        db = DatabaseManager(":memory:")
        
        # Test user config operations
        success = db.save_user_config(12345, 67890, {"test": "config"})
        if not success:
            raise Exception("Failed to save user config")
        
        config = db.get_user_config(12345)
        if not config:
            raise Exception("Failed to retrieve user config")
        
        # Test arbitrage opportunity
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
        if not success:
            raise Exception("Failed to save arbitrage opportunity")
        
        opportunities = db.get_arbitrage_opportunities(12345)
        if len(opportunities) == 0:
            raise Exception("Failed to retrieve arbitrage opportunities")
        
        logger.info("✅ Database operations test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        return False

async def test_gomarket_client():
    """Test GoMarket client functionality"""
    try:
        from gomarket_client import GoMarketClient
        
        async with GoMarketClient() as client:
            # Test symbol discovery
            symbols = await client.get_symbols("okx", "spot")
            if not symbols:
                raise Exception("Failed to get symbols")
            
            # Test L1 data
            l1_data = await client.get_l1_data("okx", "BTC-USDT")
            if not l1_data:
                raise Exception("Failed to get L1 data")
            
            # Test L2 data
            l2_data = await client.get_l2_data("okx", "BTC-USDT", 5)
            if not l2_data:
                raise Exception("Failed to get L2 data")
        
        logger.info("✅ GoMarket client test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ GoMarket client test failed: {e}")
        return False

async def test_arbitrage_service():
    """Test arbitrage service functionality"""
    try:
        from database import DatabaseManager
        from arbitrage_service import ArbitrageService
        
        db = DatabaseManager(":memory:")
        arb_service = ArbitrageService(db)
        
        # Test configuration validation
        valid_config = {
            'assets': ['BTC-USDT'],
            'exchanges': ['okx', 'binance'],
            'threshold': 0.5
        }
        
        if not arb_service._validate_config(valid_config):
            raise Exception("Valid config was rejected")
        
        # Test invalid configuration
        invalid_config = {
            'assets': [],
            'exchanges': ['okx'],
            'threshold': 0.5
        }
        
        if arb_service._validate_config(invalid_config):
            raise Exception("Invalid config was accepted")
        
        logger.info("✅ Arbitrage service test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Arbitrage service test failed: {e}")
        return False

async def test_market_consolidation_service():
    """Test market consolidation service functionality"""
    try:
        from database import DatabaseManager
        from market_consolidation_service import MarketConsolidationService
        
        db = DatabaseManager(":memory:")
        market_service = MarketConsolidationService(db)
        
        # Test configuration validation
        valid_config = {
            'symbols': ['BTC-USDT'],
            'exchanges': ['okx', 'binance']
        }
        
        if not market_service._validate_config(valid_config):
            raise Exception("Valid config was rejected")
        
        # Test CBBO calculation with mock data
        mock_market_data = {
            'okx': {'bid': 50000.0, 'ask': 50010.0},
            'binance': {'bid': 50005.0, 'ask': 50008.0}
        }
        
        consolidated = market_service._calculate_consolidated_metrics('BTC-USDT', mock_market_data)
        if not consolidated:
            raise Exception("Failed to calculate consolidated metrics")
        
        if consolidated['best_bid_price'] != 50005.0:
            raise Exception("Incorrect best bid price")
        
        if consolidated['best_ask_price'] != 50008.0:
            raise Exception("Incorrect best ask price")
        
        logger.info("✅ Market consolidation service test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Market consolidation service test failed: {e}")
        return False

async def test_arbitrage_calculation():
    """Test arbitrage opportunity calculation"""
    try:
        from arbitrage_service import ArbitrageService
        from database import DatabaseManager
        
        db = DatabaseManager(":memory:")
        arb_service = ArbitrageService(db)
        
        # Mock price data
        price1_data = {'bid': 50000.0, 'ask': 50010.0}
        price2_data = {'bid': 50020.0, 'ask': 50030.0}
        
        # Test arbitrage calculation
        opportunity = arb_service._calculate_arbitrage_opportunity(
            'BTC-USDT', 'okx', 'binance', price1_data, price2_data, 0.1
        )
        
        if not opportunity:
            raise Exception("Failed to detect arbitrage opportunity")
        
        if opportunity['profit_percent'] < 0.1:
            raise Exception("Profit percentage below threshold")
        
        logger.info("✅ Arbitrage calculation test passed")
        return True
        
    except Exception as e:
        logger.error(f"❌ Arbitrage calculation test failed: {e}")
        return False

async def run_all_tests():
    """Run all tests"""
    logger.info("🧪 Starting GoQuant Trading System Tests")
    logger.info("=" * 50)
    
    tests = [
        ("Import Test", test_imports),
        ("Database Test", test_database),
        ("GoMarket Client Test", test_gomarket_client),
        ("Arbitrage Service Test", test_arbitrage_service),
        ("Market Consolidation Test", test_market_consolidation_service),
        ("Arbitrage Calculation Test", test_arbitrage_calculation)
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        logger.info(f"Running {test_name}...")
        try:
            result = await test_func()
            if result:
                passed += 1
                logger.info(f"✅ {test_name} PASSED")
            else:
                failed += 1
                logger.error(f"❌ {test_name} FAILED")
        except Exception as e:
            failed += 1
            logger.error(f"❌ {test_name} FAILED with exception: {e}")
        
        logger.info("-" * 30)
    
    logger.info("=" * 50)
    logger.info(f"📊 Test Results: {passed} passed, {failed} failed")
    
    if failed == 0:
        logger.info("🎉 All tests passed! System is ready for deployment.")
        return True
    else:
        logger.error("❌ Some tests failed. Please check the errors above.")
        return False

def main():
    """Main test function"""
    try:
        result = asyncio.run(run_all_tests())
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        logger.info("Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Test suite failed with exception: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
