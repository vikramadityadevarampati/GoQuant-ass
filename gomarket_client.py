"""
GoMarket API Client for accessing real-time market data
"""
import asyncio
import aiohttp
import json
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import config

logger = logging.getLogger(__name__)

class GoMarketClient:
    """Client for interacting with GoMarket API"""
    
    def __init__(self):
        self.base_url = config.GOMARKET_BASE_URL
        self.session = None
        self.cache = {}
        self.cache_ttl = {}
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid"""
        if key not in self.cache_ttl:
            return False
        return datetime.now() < self.cache_ttl[key]
    
    def _cache_data(self, key: str, data: any, ttl_seconds: int = 30):
        """Cache data with TTL"""
        self.cache[key] = data
        self.cache_ttl[key] = datetime.now() + timedelta(seconds=ttl_seconds)
    
    async def _make_request(self, endpoint: str, params: Dict = None) -> Optional[Dict]:
        """Make HTTP request to GoMarket API"""
        try:
            url = f"{self.base_url}/{endpoint}"
            headers = {
                'User-Agent': 'GoQuant-TradingBot/1.0',
                'Accept': 'application/json'
            }
            
            async with self.session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"API request failed: {response.status} - {await response.text()}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error making API request to {endpoint}: {str(e)}")
            return None
    
    async def get_symbols(self, exchange: str, market_type: str = 'spot') -> List[Dict]:
        """
        Get available symbols for an exchange
        
        Args:
            exchange: Exchange name (okx, deribit, bybit, binance)
            market_type: Market type (spot, swap, etc.)
            
        Returns:
            List of symbol dictionaries
        """
        cache_key = f"symbols_{exchange}_{market_type}"
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]
        
        endpoint = f"symbols/{exchange}/{market_type}"
        data = await self._make_request(endpoint)
        
        if data:
            # Mock response structure if API is not available
            if isinstance(data, dict) and 'symbols' in data:
                symbols = data['symbols']
            else:
                # Fallback mock data for development
                symbols = self._get_mock_symbols(exchange, market_type)
            
            self._cache_data(cache_key, symbols, 300)  # Cache for 5 minutes
            return symbols
        
        # Return mock data if API fails
        return self._get_mock_symbols(exchange, market_type)
    
    def _get_mock_symbols(self, exchange: str, market_type: str) -> List[Dict]:
        """Generate mock symbols for development/testing"""
        base_symbols = ['BTC-USDT', 'ETH-USDT', 'ADA-USDT', 'SOL-USDT', 'DOT-USDT']
        
        symbols = []
        for symbol in base_symbols:
            symbols.append({
                'symbol': symbol,
                'exchange': exchange,
                'market_type': market_type,
                'base_asset': symbol.split('-')[0],
                'quote_asset': symbol.split('-')[1],
                'status': 'active'
            })
        
        return symbols
    
    async def get_l1_data(self, exchange: str, symbol: str) -> Optional[Dict]:
        """
        Get L1 market data (BBO, last trade price)
        
        Args:
            exchange: Exchange name
            symbol: Trading symbol
            
        Returns:
            L1 market data dictionary
        """
        cache_key = f"l1_{exchange}_{symbol}"
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]
        
        endpoint = f"market/{exchange}/spot/{symbol}/l1"
        data = await self._make_request(endpoint)
        
        if data:
            self._cache_data(cache_key, data, 2)  # Cache for 2 seconds
            return data
        
        # Return mock data if API fails
        return self._get_mock_l1_data(exchange, symbol)
    
    def _get_mock_l1_data(self, exchange: str, symbol: str) -> Dict:
        """Generate mock L1 data for development/testing"""
        import random
        import time
        
        # Generate realistic price data
        base_price = 50000 if 'BTC' in symbol else 3000 if 'ETH' in symbol else 1.0
        price_variation = random.uniform(-0.02, 0.02)  # ±2% variation
        current_price = base_price * (1 + price_variation)
        
        spread = current_price * 0.0001  # 0.01% spread
        
        return {
            'symbol': symbol,
            'exchange': exchange,
            'timestamp': int(time.time() * 1000),
            'bid': round(current_price - spread/2, 2),
            'ask': round(current_price + spread/2, 2),
            'last': round(current_price, 2),
            'volume': random.uniform(100, 1000),
            'bid_size': random.uniform(1, 10),
            'ask_size': random.uniform(1, 10)
        }
    
    async def get_l2_data(self, exchange: str, symbol: str, depth: int = 10) -> Optional[Dict]:
        """
        Get L2 order book data
        
        Args:
            exchange: Exchange name
            symbol: Trading symbol
            depth: Order book depth
            
        Returns:
            L2 order book data dictionary
        """
        cache_key = f"l2_{exchange}_{symbol}_{depth}"
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]
        
        endpoint = f"market/{exchange}/spot/{symbol}/l2"
        params = {'depth': depth}
        data = await self._make_request(endpoint, params)
        
        if data:
            self._cache_data(cache_key, data, 1)  # Cache for 1 second
            return data
        
        # Return mock data if API fails
        return self._get_mock_l2_data(exchange, symbol, depth)
    
    def _get_mock_l2_data(self, exchange: str, symbol: str, depth: int) -> Dict:
        """Generate mock L2 data for development/testing"""
        import random
        import time
        
        base_price = 50000 if 'BTC' in symbol else 3000 if 'ETH' in symbol else 1.0
        price_variation = random.uniform(-0.02, 0.02)
        current_price = base_price * (1 + price_variation)
        
        # Generate bid/ask levels
        bids = []
        asks = []
        
        for i in range(depth):
            bid_price = current_price * (1 - (i + 1) * 0.0001)
            ask_price = current_price * (1 + (i + 1) * 0.0001)
            
            bids.append([round(bid_price, 2), round(random.uniform(0.1, 5), 2)])
            asks.append([round(ask_price, 2), round(random.uniform(0.1, 5), 2)])
        
        return {
            'symbol': symbol,
            'exchange': exchange,
            'timestamp': int(time.time() * 1000),
            'bids': bids,
            'asks': asks,
            'sequence': random.randint(1000000, 9999999)
        }
    
    async def get_ohlcv(self, exchange: str, symbol: str, interval: str = '1m', limit: int = 100) -> Optional[List[Dict]]:
        """
        Get OHLCV data
        
        Args:
            exchange: Exchange name
            symbol: Trading symbol
            interval: Time interval (1m, 5m, 1h, etc.)
            limit: Number of candles to return
            
        Returns:
            List of OHLCV data
        """
        cache_key = f"ohlcv_{exchange}_{symbol}_{interval}_{limit}"
        
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]
        
        endpoint = f"market/{exchange}/spot/{symbol}/ohlcv"
        params = {'interval': interval, 'limit': limit}
        data = await self._make_request(endpoint, params)
        
        if data:
            self._cache_data(cache_key, data, 60)  # Cache for 1 minute
            return data
        
        # Return mock data if API fails
        return self._get_mock_ohlcv_data(exchange, symbol, interval, limit)
    
    def _get_mock_ohlcv_data(self, exchange: str, symbol: str, interval: str, limit: int) -> List[Dict]:
        """Generate mock OHLCV data for development/testing"""
        import random
        import time
        
        base_price = 50000 if 'BTC' in symbol else 3000 if 'ETH' in symbol else 1.0
        ohlcv_data = []
        
        current_time = int(time.time() * 1000)
        
        for i in range(limit):
            timestamp = current_time - (limit - i) * 60000  # 1 minute intervals
            
            # Generate realistic OHLCV data
            open_price = base_price * (1 + random.uniform(-0.05, 0.05))
            high_price = open_price * (1 + random.uniform(0, 0.02))
            low_price = open_price * (1 - random.uniform(0, 0.02))
            close_price = random.uniform(low_price, high_price)
            volume = random.uniform(100, 1000)
            
            ohlcv_data.append({
                'timestamp': timestamp,
                'open': round(open_price, 2),
                'high': round(high_price, 2),
                'low': round(low_price, 2),
                'close': round(close_price, 2),
                'volume': round(volume, 2)
            })
            
            base_price = close_price  # Use close price as base for next candle
        
        return ohlcv_data
