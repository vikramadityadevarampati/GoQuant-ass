"""
Multi-Exchange, Multi-Asset Arbitrage Detection Service
"""
import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Set
from datetime import datetime, timedelta
import config
from gomarket_client import GoMarketClient
from database import DatabaseManager

logger = logging.getLogger(__name__)

class ArbitrageService:
    """Service for detecting arbitrage opportunities across multiple exchanges"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.gomarket_client = None
        self.monitoring_tasks = {}
        self.active_monitors = {}
        self.price_cache = {}
        self.last_alert_time = {}
        
    async def start_monitoring(self, user_id: int, config: Dict) -> bool:
        """
        Start arbitrage monitoring for a user
        
        Args:
            user_id: Telegram user ID
            config: Monitoring configuration
            
        Returns:
            True if monitoring started successfully
        """
        try:
            if user_id in self.monitoring_tasks:
                await self.stop_monitoring(user_id)
            
            # Validate configuration
            if not self._validate_config(config):
                return False
            
            # Store active monitor configuration
            self.active_monitors[user_id] = config
            
            # Start monitoring task
            task = asyncio.create_task(self._monitor_arbitrage(user_id, config))
            self.monitoring_tasks[user_id] = task
            
            logger.info(f"Started arbitrage monitoring for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting arbitrage monitoring: {str(e)}")
            return False
    
    async def stop_monitoring(self, user_id: int) -> bool:
        """
        Stop arbitrage monitoring for a user
        
        Args:
            user_id: Telegram user ID
            
        Returns:
            True if monitoring stopped successfully
        """
        try:
            if user_id in self.monitoring_tasks:
                task = self.monitoring_tasks[user_id]
                task.cancel()
                del self.monitoring_tasks[user_id]
            
            if user_id in self.active_monitors:
                del self.active_monitors[user_id]
            
            logger.info(f"Stopped arbitrage monitoring for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping arbitrage monitoring: {str(e)}")
            return False
    
    def _validate_config(self, config: Dict) -> bool:
        """Validate monitoring configuration"""
        required_fields = ['assets', 'exchanges', 'threshold']
        
        for field in required_fields:
            if field not in config:
                logger.error(f"Missing required field in config: {field}")
                return False
        
        if not isinstance(config['assets'], list) or len(config['assets']) == 0:
            logger.error("Assets must be a non-empty list")
            return False
        
        if not isinstance(config['exchanges'], list) or len(config['exchanges']) < 2:
            logger.error("At least 2 exchanges must be specified")
            return False
        
        if not isinstance(config['threshold'], (int, float)) or config['threshold'] <= 0:
            logger.error("Threshold must be a positive number")
            return False
        
        return True
    
    async def _monitor_arbitrage(self, user_id: int, config: Dict):
        """Main arbitrage monitoring loop"""
        try:
            async with GoMarketClient() as client:
                self.gomarket_client = client
                
                while user_id in self.active_monitors:
                    try:
                        await self._check_arbitrage_opportunities(user_id, config)
                        await asyncio.sleep(config.get('update_interval', config.DEFAULT_UPDATE_INTERVAL))
                        
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"Error in arbitrage monitoring loop: {str(e)}")
                        await asyncio.sleep(5)  # Wait before retrying
                        
        except Exception as e:
            logger.error(f"Error in arbitrage monitoring: {str(e)}")
        finally:
            self.gomarket_client = None
    
    async def _check_arbitrage_opportunities(self, user_id: int, config: Dict):
        """Check for arbitrage opportunities"""
        try:
            assets = config['assets']
            exchanges = config['exchanges']
            threshold = config['threshold']
            
            for asset in assets:
                await self._check_asset_arbitrage(user_id, asset, exchanges, threshold)
                
        except Exception as e:
            logger.error(f"Error checking arbitrage opportunities: {str(e)}")
    
    async def _check_asset_arbitrage(self, user_id: int, asset: str, exchanges: List[str], threshold: float):
        """Check arbitrage opportunities for a specific asset"""
        try:
            # Get current prices from all exchanges
            prices = {}
            tasks = []
            
            for exchange in exchanges:
                task = asyncio.create_task(self._get_asset_price(exchange, asset))
                tasks.append((exchange, task))
            
            # Wait for all price requests
            for exchange, task in tasks:
                try:
                    price_data = await task
                    if price_data:
                        prices[exchange] = price_data
                except Exception as e:
                    logger.error(f"Error getting price for {asset} on {exchange}: {str(e)}")
            
            if len(prices) < 2:
                logger.warning(f"Insufficient price data for {asset}")
                return
            
            # Find arbitrage opportunities
            opportunities = self._find_arbitrage_opportunities(asset, prices, threshold)
            
            # Process and alert on opportunities
            for opportunity in opportunities:
                await self._process_arbitrage_opportunity(user_id, opportunity)
                
        except Exception as e:
            logger.error(f"Error checking asset arbitrage for {asset}: {str(e)}")
    
    async def _get_asset_price(self, exchange: str, asset: str) -> Optional[Dict]:
        """Get current price data for an asset on an exchange"""
        try:
            if not self.gomarket_client:
                return None
            
            # Try to get cached data first
            cached_data = self.db_manager.get_cached_market_data(exchange, asset, 'l1', 5)
            if cached_data:
                return cached_data
            
            # Get fresh data from GoMarket
            price_data = await self.gomarket_client.get_l1_data(exchange, asset)
            
            if price_data:
                # Cache the data
                self.db_manager.cache_market_data(exchange, asset, 'l1', price_data)
                return price_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting asset price: {str(e)}")
            return None
    
    def _find_arbitrage_opportunities(self, asset: str, prices: Dict[str, Dict], threshold: float) -> List[Dict]:
        """Find arbitrage opportunities from price data"""
        opportunities = []
        exchanges = list(prices.keys())
        
        # Compare all pairs of exchanges
        for i in range(len(exchanges)):
            for j in range(i + 1, len(exchanges)):
                exchange1 = exchanges[i]
                exchange2 = exchanges[j]
                
                price1_data = prices[exchange1]
                price2_data = prices[exchange2]
                
                # Check bid-ask arbitrage
                opportunity = self._calculate_arbitrage_opportunity(
                    asset, exchange1, exchange2, price1_data, price2_data, threshold
                )
                
                if opportunity:
                    opportunities.append(opportunity)
        
        return opportunities
    
    def _calculate_arbitrage_opportunity(self, asset: str, exchange1: str, exchange2: str,
                                       price1_data: Dict, price2_data: Dict, threshold: float) -> Optional[Dict]:
        """Calculate arbitrage opportunity between two exchanges"""
        try:
            # Get bid and ask prices
            bid1 = price1_data.get('bid', 0)
            ask1 = price1_data.get('ask', 0)
            bid2 = price2_data.get('bid', 0)
            ask2 = price2_data.get('ask', 0)
            
            if not all([bid1, ask1, bid2, ask2]):
                return None
            
            # Calculate potential arbitrage scenarios
            scenarios = [
                {
                    'type': 'buy_low_sell_high',
                    'buy_exchange': exchange1 if ask1 < ask2 else exchange2,
                    'sell_exchange': exchange2 if ask1 < ask2 else exchange1,
                    'buy_price': min(ask1, ask2),
                    'sell_price': max(bid1, bid2),
                    'profit_per_unit': max(bid1, bid2) - min(ask1, ask2)
                },
                {
                    'type': 'cross_exchange',
                    'buy_exchange': exchange1,
                    'sell_exchange': exchange2,
                    'buy_price': ask1,
                    'sell_price': bid2,
                    'profit_per_unit': bid2 - ask1
                },
                {
                    'type': 'cross_exchange_reverse',
                    'buy_exchange': exchange2,
                    'sell_exchange': exchange1,
                    'buy_price': ask2,
                    'sell_price': bid1,
                    'profit_per_unit': bid1 - ask2
                }
            ]
            
            # Find the best opportunity
            best_opportunity = None
            max_profit = 0
            
            for scenario in scenarios:
                if scenario['profit_per_unit'] > 0:
                    profit_percent = (scenario['profit_per_unit'] / scenario['buy_price']) * 100
                    
                    if profit_percent >= threshold and scenario['profit_per_unit'] > max_profit:
                        max_profit = scenario['profit_per_unit']
                        best_opportunity = {
                            'asset': asset,
                            'type': scenario['type'],
                            'buy_exchange': scenario['buy_exchange'],
                            'sell_exchange': scenario['sell_exchange'],
                            'buy_price': scenario['buy_price'],
                            'sell_price': scenario['sell_price'],
                            'profit_per_unit': scenario['profit_per_unit'],
                            'profit_percent': profit_percent,
                            'timestamp': datetime.now(),
                            'price1_data': price1_data,
                            'price2_data': price2_data
                        }
            
            return best_opportunity
            
        except Exception as e:
            logger.error(f"Error calculating arbitrage opportunity: {str(e)}")
            return None
    
    async def _process_arbitrage_opportunity(self, user_id: int, opportunity: Dict):
        """Process and handle arbitrage opportunity"""
        try:
            # Check if we should alert (avoid spam)
            alert_key = f"{user_id}_{opportunity['asset']}_{opportunity['buy_exchange']}_{opportunity['sell_exchange']}"
            now = datetime.now()
            
            if alert_key in self.last_alert_time:
                time_since_last = (now - self.last_alert_time[alert_key]).total_seconds()
                if time_since_last < 60:  # Don't alert more than once per minute
                    return
            
            # Save opportunity to database
            self.db_manager.save_arbitrage_opportunity(
                user_id=user_id,
                symbol=opportunity['asset'],
                exchange1=opportunity['buy_exchange'],
                exchange2=opportunity['sell_exchange'],
                price1=opportunity['buy_price'],
                price2=opportunity['sell_price'],
                spread_percent=opportunity['profit_percent'],
                spread_amount=opportunity['profit_per_unit']
            )
            
            # Update last alert time
            self.last_alert_time[alert_key] = now
            
            # Return opportunity for Telegram alerting
            return opportunity
            
        except Exception as e:
            logger.error(f"Error processing arbitrage opportunity: {str(e)}")
            return None
    
    def get_monitoring_status(self, user_id: int) -> Dict:
        """Get monitoring status for a user"""
        is_monitoring = user_id in self.active_monitors
        config = self.active_monitors.get(user_id, {})
        
        return {
            'is_monitoring': is_monitoring,
            'config': config,
            'task_running': user_id in self.monitoring_tasks
        }
    
    def get_all_monitoring_status(self) -> Dict:
        """Get monitoring status for all users"""
        status = {}
        for user_id in self.active_monitors:
            status[user_id] = self.get_monitoring_status(user_id)
        return status
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            # Cancel all monitoring tasks
            for user_id, task in self.monitoring_tasks.items():
                task.cancel()
            
            self.monitoring_tasks.clear()
            self.active_monitors.clear()
            self.price_cache.clear()
            self.last_alert_time.clear()
            
            logger.info("Arbitrage service cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up arbitrage service: {str(e)}")
