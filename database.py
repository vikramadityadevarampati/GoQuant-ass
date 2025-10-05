"""
Database layer for storing bot configurations, arbitrage opportunities, and market data
"""
import sqlite3
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import config

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manages SQLite database operations for the trading bot"""
    
    def __init__(self, db_path: str = config.DATABASE_PATH):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # User configurations table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS user_configs (
                        user_id INTEGER PRIMARY KEY,
                        chat_id INTEGER,
                        arbitrage_config TEXT,
                        market_view_config TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Arbitrage opportunities table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS arbitrage_opportunities (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        symbol TEXT,
                        exchange1 TEXT,
                        exchange2 TEXT,
                        price1 REAL,
                        price2 REAL,
                        spread_percent REAL,
                        spread_amount REAL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status TEXT DEFAULT 'active',
                        FOREIGN KEY (user_id) REFERENCES user_configs (user_id)
                    )
                ''')
                
                # Market data cache table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS market_data_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        exchange TEXT,
                        symbol TEXT,
                        data_type TEXT,
                        data TEXT,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(exchange, symbol, data_type)
                    )
                ''')
                
                # Consolidated market view table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS consolidated_market_view (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        symbol TEXT,
                        best_bid_exchange TEXT,
                        best_bid_price REAL,
                        best_ask_exchange TEXT,
                        best_ask_price REAL,
                        mid_price REAL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(symbol)
                    )
                ''')
                
                # Bot statistics table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS bot_statistics (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        metric_name TEXT,
                        metric_value REAL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {str(e)}")
            raise
    
    def get_connection(self) -> sqlite3.Connection:
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def save_user_config(self, user_id: int, chat_id: int, arbitrage_config: Dict = None, 
                        market_view_config: Dict = None) -> bool:
        """Save or update user configuration"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if user exists
                cursor.execute('SELECT user_id FROM user_configs WHERE user_id = ?', (user_id,))
                existing_user = cursor.fetchone()
                
                if existing_user:
                    # Update existing user
                    cursor.execute('''
                        UPDATE user_configs 
                        SET chat_id = ?, arbitrage_config = ?, market_view_config = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE user_id = ?
                    ''', (chat_id, json.dumps(arbitrage_config or {}), 
                          json.dumps(market_view_config or {}), user_id))
                else:
                    # Insert new user
                    cursor.execute('''
                        INSERT INTO user_configs (user_id, chat_id, arbitrage_config, market_view_config)
                        VALUES (?, ?, ?, ?)
                    ''', (user_id, chat_id, json.dumps(arbitrage_config or {}), 
                          json.dumps(market_view_config or {})))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving user config: {str(e)}")
            return False
    
    def get_user_config(self, user_id: int) -> Optional[Dict]:
        """Get user configuration"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM user_configs WHERE user_id = ?', (user_id,))
                row = cursor.fetchone()
                
                if row:
                    return {
                        'user_id': row[0],
                        'chat_id': row[1],
                        'arbitrage_config': json.loads(row[2]) if row[2] else {},
                        'market_view_config': json.loads(row[3]) if row[3] else {},
                        'created_at': row[4],
                        'updated_at': row[5]
                    }
                return None
                
        except Exception as e:
            logger.error(f"Error getting user config: {str(e)}")
            return None
    
    def save_arbitrage_opportunity(self, user_id: int, symbol: str, exchange1: str, 
                                 exchange2: str, price1: float, price2: float, 
                                 spread_percent: float, spread_amount: float) -> bool:
        """Save arbitrage opportunity"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO arbitrage_opportunities 
                    (user_id, symbol, exchange1, exchange2, price1, price2, spread_percent, spread_amount)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (user_id, symbol, exchange1, exchange2, price1, price2, spread_percent, spread_amount))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving arbitrage opportunity: {str(e)}")
            return False
    
    def get_arbitrage_opportunities(self, user_id: int, limit: int = 100) -> List[Dict]:
        """Get arbitrage opportunities for a user"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM arbitrage_opportunities 
                    WHERE user_id = ? AND status = 'active'
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (user_id, limit))
                
                rows = cursor.fetchall()
                opportunities = []
                
                for row in rows:
                    opportunities.append({
                        'id': row[0],
                        'user_id': row[1],
                        'symbol': row[2],
                        'exchange1': row[3],
                        'exchange2': row[4],
                        'price1': row[5],
                        'price2': row[6],
                        'spread_percent': row[7],
                        'spread_amount': row[8],
                        'timestamp': row[9],
                        'status': row[10]
                    })
                
                return opportunities
                
        except Exception as e:
            logger.error(f"Error getting arbitrage opportunities: {str(e)}")
            return []
    
    def get_arbitrage_stats(self, user_id: int, symbol: str = None, days: int = 7) -> Dict:
        """Get arbitrage statistics"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Base query
                query = '''
                    SELECT 
                        COUNT(*) as total_opportunities,
                        AVG(spread_percent) as avg_spread_percent,
                        MAX(spread_percent) as max_spread_percent,
                        MIN(spread_percent) as min_spread_percent,
                        AVG(spread_amount) as avg_spread_amount
                    FROM arbitrage_opportunities 
                    WHERE user_id = ? AND timestamp >= datetime('now', '-{} days')
                '''.format(days)
                
                params = [user_id]
                
                if symbol:
                    query += ' AND symbol = ?'
                    params.append(symbol)
                
                cursor.execute(query, params)
                row = cursor.fetchone()
                
                if row and row[0] > 0:
                    return {
                        'total_opportunities': row[0],
                        'avg_spread_percent': round(row[1], 4),
                        'max_spread_percent': round(row[2], 4),
                        'min_spread_percent': round(row[3], 4),
                        'avg_spread_amount': round(row[4], 2),
                        'period_days': days
                    }
                else:
                    return {
                        'total_opportunities': 0,
                        'avg_spread_percent': 0,
                        'max_spread_percent': 0,
                        'min_spread_percent': 0,
                        'avg_spread_amount': 0,
                        'period_days': days
                    }
                
        except Exception as e:
            logger.error(f"Error getting arbitrage stats: {str(e)}")
            return {}
    
    def save_consolidated_market_view(self, symbol: str, best_bid_exchange: str, 
                                    best_bid_price: float, best_ask_exchange: str, 
                                    best_ask_price: float, mid_price: float) -> bool:
        """Save consolidated market view data"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO consolidated_market_view 
                    (symbol, best_bid_exchange, best_bid_price, best_ask_exchange, best_ask_price, mid_price)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (symbol, best_bid_exchange, best_bid_price, best_ask_exchange, best_ask_price, mid_price))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving consolidated market view: {str(e)}")
            return False
    
    def get_consolidated_market_view(self, symbol: str) -> Optional[Dict]:
        """Get consolidated market view for a symbol"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM consolidated_market_view 
                    WHERE symbol = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                ''', (symbol,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'symbol': row[1],
                        'best_bid_exchange': row[2],
                        'best_bid_price': row[3],
                        'best_ask_exchange': row[4],
                        'best_ask_price': row[5],
                        'mid_price': row[6],
                        'timestamp': row[7]
                    }
                return None
                
        except Exception as e:
            logger.error(f"Error getting consolidated market view: {str(e)}")
            return None
    
    def cache_market_data(self, exchange: str, symbol: str, data_type: str, data: Dict) -> bool:
        """Cache market data"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO market_data_cache 
                    (exchange, symbol, data_type, data, timestamp)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ''', (exchange, symbol, data_type, json.dumps(data)))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error caching market data: {str(e)}")
            return False
    
    def get_cached_market_data(self, exchange: str, symbol: str, data_type: str, 
                             max_age_seconds: int = 30) -> Optional[Dict]:
        """Get cached market data if not too old"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT data, timestamp FROM market_data_cache 
                    WHERE exchange = ? AND symbol = ? AND data_type = ?
                    AND timestamp >= datetime('now', '-{} seconds')
                    ORDER BY timestamp DESC
                    LIMIT 1
                '''.format(max_age_seconds), (exchange, symbol, data_type))
                
                row = cursor.fetchone()
                if row:
                    return json.loads(row[0])
                return None
                
        except Exception as e:
            logger.error(f"Error getting cached market data: {str(e)}")
            return None
    
    def save_statistic(self, user_id: int, metric_name: str, metric_value: float) -> bool:
        """Save bot statistic"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO bot_statistics (user_id, metric_name, metric_value)
                    VALUES (?, ?, ?)
                ''', (user_id, metric_name, metric_value))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving statistic: {str(e)}")
            return False
    
    def cleanup_old_data(self, days: int = 30) -> bool:
        """Clean up old data"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Clean up old arbitrage opportunities
                cursor.execute('''
                    DELETE FROM arbitrage_opportunities 
                    WHERE timestamp < datetime('now', '-{} days')
                '''.format(days))
                
                # Clean up old market data cache
                cursor.execute('''
                    DELETE FROM market_data_cache 
                    WHERE timestamp < datetime('now', '-{} days')
                '''.format(days))
                
                # Clean up old statistics
                cursor.execute('''
                    DELETE FROM bot_statistics 
                    WHERE timestamp < datetime('now', '-{} days')
                '''.format(days))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error cleaning up old data: {str(e)}")
            return False
