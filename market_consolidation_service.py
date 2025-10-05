"""
Consolidated Market View & Venue Signaling Service
"""
import asyncio
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import config
from gomarket_client import GoMarketClient
from database import DatabaseManager

logger = logging.getLogger(__name__)

class MarketConsolidationService:
    """Service for consolidating market data across exchanges and identifying best venues"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.gomarket_client = None
        self.monitoring_tasks = {}
        self.active_monitors = {}
        self.consolidated_data = {}
        self.last_update_time = {}
        
    async def start_monitoring(self, user_id: int, config: Dict) -> bool:
        """
        Start consolidated market monitoring for a user
        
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
            task = asyncio.create_task(self._monitor_consolidated_market(user_id, config))
            self.monitoring_tasks[user_id] = task
            
            logger.info(f"Started consolidated market monitoring for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error starting consolidated market monitoring: {str(e)}")
            return False
    
    async def stop_monitoring(self, user_id: int) -> bool:
        """
        Stop consolidated market monitoring for a user
        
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
            
            logger.info(f"Stopped consolidated market monitoring for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error stopping consolidated market monitoring: {str(e)}")
            return False
    
    def _validate_config(self, config: Dict) -> bool:
        """Validate monitoring configuration"""
        required_fields = ['symbols', 'exchanges']
        
        for field in required_fields:
            if field not in config:
                logger.error(f"Missing required field in config: {field}")
                return False
        
        if not isinstance(config['symbols'], list) or len(config['symbols']) == 0:
            logger.error("Symbols must be a non-empty list")
            return False
        
        if not isinstance(config['exchanges'], list) or len(config['exchanges']) == 0:
            logger.error("At least one exchange must be specified")
            return False
        
        return True
    
    async def _monitor_consolidated_market(self, user_id: int, config: Dict):
        """Main consolidated market monitoring loop"""
        try:
            async with GoMarketClient() as client:
                self.gomarket_client = client
                
                while user_id in self.active_monitors:
                    try:
                        await self._update_consolidated_data(user_id, config)
                        await asyncio.sleep(config.get('update_interval', config.BBO_UPDATE_INTERVAL))
                        
                    except asyncio.CancelledError:
                        break
                    except Exception as e:
                        logger.error(f"Error in consolidated market monitoring loop: {str(e)}")
                        await asyncio.sleep(5)  # Wait before retrying
                        
        except Exception as e:
            logger.error(f"Error in consolidated market monitoring: {str(e)}")
        finally:
            self.gomarket_client = None
    
    async def _update_consolidated_data(self, user_id: int, config: Dict):
        """Update consolidated market data"""
        try:
            symbols = config['symbols']
            exchanges = config['exchanges']
            
            for symbol in symbols:
                await self._update_symbol_consolidated_data(symbol, exchanges, user_id)
                
        except Exception as e:
            logger.error(f"Error updating consolidated data: {str(e)}")
    
    async def _update_symbol_consolidated_data(self, symbol: str, exchanges: List[str], user_id: int):
        """Update consolidated data for a specific symbol"""
        try:
            # Get market data from all exchanges
            market_data = {}
            tasks = []
            
            for exchange in exchanges:
                task = asyncio.create_task(self._get_exchange_market_data(exchange, symbol))
                tasks.append((exchange, task))
            
            # Wait for all market data requests
            for exchange, task in tasks:
                try:
                    data = await task
                    if data:
                        market_data[exchange] = data
                except Exception as e:
                    logger.error(f"Error getting market data for {symbol} on {exchange}: {str(e)}")
            
            if not market_data:
                logger.warning(f"No market data available for {symbol}")
                return
            
            # Calculate consolidated metrics
            consolidated = self._calculate_consolidated_metrics(symbol, market_data)
            
            if consolidated:
                # Store in database
                self.db_manager.save_consolidated_market_view(
                    symbol=symbol,
                    best_bid_exchange=consolidated['best_bid_exchange'],
                    best_bid_price=consolidated['best_bid_price'],
                    best_ask_exchange=consolidated['best_ask_exchange'],
                    best_ask_price=consolidated['best_ask_price'],
                    mid_price=consolidated['mid_price']
                )
                
                # Update in-memory cache
                self.consolidated_data[symbol] = consolidated
                self.last_update_time[symbol] = datetime.now()
                
                # Return consolidated data for potential alerts
                return consolidated
            
        except Exception as e:
            logger.error(f"Error updating symbol consolidated data for {symbol}: {str(e)}")
            return None
    
    async def _get_exchange_market_data(self, exchange: str, symbol: str) -> Optional[Dict]:
        """Get market data for a symbol on an exchange"""
        try:
            if not self.gomarket_client:
                return None
            
            # Try to get cached data first
            cached_data = self.db_manager.get_cached_market_data(exchange, symbol, 'l1', 5)
            if cached_data:
                return cached_data
            
            # Get fresh data from GoMarket
            market_data = await self.gomarket_client.get_l1_data(exchange, symbol)
            
            if market_data:
                # Cache the data
                self.db_manager.cache_market_data(exchange, symbol, 'l1', market_data)
                return market_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting exchange market data: {str(e)}")
            return None
    
    def _calculate_consolidated_metrics(self, symbol: str, market_data: Dict[str, Dict]) -> Optional[Dict]:
        """Calculate consolidated market metrics"""
        try:
            if not market_data:
                return None
            
            # Find best bid and best ask across all exchanges
            best_bid_price = 0
            best_bid_exchange = None
            best_ask_price = float('inf')
            best_ask_exchange = None
            
            for exchange, data in market_data.items():
                bid = data.get('bid', 0)
                ask = data.get('ask', 0)
                
                if bid > best_bid_price:
                    best_bid_price = bid
                    best_bid_exchange = exchange
                
                if ask < best_ask_price and ask > 0:
                    best_ask_price = ask
                    best_ask_exchange = exchange
            
            if not best_bid_exchange or not best_ask_exchange:
                return None
            
            # Calculate mid price
            mid_price = (best_bid_price + best_ask_price) / 2
            
            # Calculate spread
            spread = best_ask_price - best_bid_price
            spread_percent = (spread / mid_price) * 100
            
            consolidated = {
                'symbol': symbol,
                'best_bid_exchange': best_bid_exchange,
                'best_bid_price': best_bid_price,
                'best_ask_exchange': best_ask_exchange,
                'best_ask_price': best_ask_price,
                'mid_price': mid_price,
                'spread': spread,
                'spread_percent': spread_percent,
                'timestamp': datetime.now(),
                'exchanges_data': market_data
            }
            
            return consolidated
            
        except Exception as e:
            logger.error(f"Error calculating consolidated metrics: {str(e)}")
            return None
    
    def get_consolidated_market_view(self, symbol: str) -> Optional[Dict]:
        """Get current consolidated market view for a symbol"""
        try:
            # Try to get from cache first
            if symbol in self.consolidated_data:
                last_update = self.last_update_time.get(symbol)
                if last_update and (datetime.now() - last_update).total_seconds() < 30:
                    return self.consolidated_data[symbol]
            
            # Get from database
            return self.db_manager.get_consolidated_market_view(symbol)
            
        except Exception as e:
            logger.error(f"Error getting consolidated market view: {str(e)}")
            return None
    
    def get_all_consolidated_views(self) -> Dict[str, Dict]:
        """Get all current consolidated market views"""
        try:
            views = {}
            for symbol in self.consolidated_data:
                views[symbol] = self.get_consolidated_market_view(symbol)
            return views
        except Exception as e:
            logger.error(f"Error getting all consolidated views: {str(e)}")
            return {}
    
    def get_venue_signals(self, symbol: str) -> Optional[Dict]:
        """Get venue signaling information for a symbol"""
        try:
            consolidated = self.get_consolidated_market_view(symbol)
            if not consolidated:
                return None
            
            return {
                'symbol': symbol,
                'best_bid_venue': consolidated['best_bid_exchange'],
                'best_bid_price': consolidated['best_bid_price'],
                'best_ask_venue': consolidated['best_ask_exchange'],
                'best_ask_price': consolidated['best_ask_price'],
                'mid_price': consolidated['mid_price'],
                'spread_percent': consolidated['spread_percent'],
                'timestamp': consolidated['timestamp'],
                'recommendation': self._generate_venue_recommendation(consolidated)
            }
            
        except Exception as e:
            logger.error(f"Error getting venue signals: {str(e)}")
            return None
    
    def _generate_venue_recommendation(self, consolidated: Dict) -> str:
        """Generate venue recommendation based on consolidated data"""
        try:
            spread_percent = consolidated['spread_percent']
            
            if spread_percent < 0.01:
                return "Tight spread - Good liquidity conditions"
            elif spread_percent < 0.05:
                return "Normal spread - Standard market conditions"
            elif spread_percent < 0.1:
                return "Wide spread - Consider timing"
            else:
                return "Very wide spread - High volatility or low liquidity"
                
        except Exception as e:
            logger.error(f"Error generating venue recommendation: {str(e)}")
            return "Unable to generate recommendation"
    
    def get_monitoring_status(self, user_id: int) -> Dict:
        """Get monitoring status for a user"""
        is_monitoring = user_id in self.active_monitors
        config = self.active_monitors.get(user_id, {})
        
        return {
            'is_monitoring': is_monitoring,
            'config': config,
            'task_running': user_id in self.monitoring_tasks,
            'monitored_symbols': list(self.consolidated_data.keys()) if is_monitoring else []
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
            self.consolidated_data.clear()
            self.last_update_time.clear()
            
            logger.info("Market consolidation service cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up market consolidation service: {str(e)}")
