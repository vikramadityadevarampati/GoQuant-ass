"""
Main entry point for the GoQuant Trading Information System
"""
import asyncio
import logging
import signal
import sys
from datetime import datetime
import config
from telegram_bot import GoQuantTelegramBot
from database import DatabaseManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class GoQuantTradingSystem:
    """Main application class"""
    
    def __init__(self):
        self.bot = None
        self.db_manager = None
        self.running = False
        
    async def initialize(self):
        """Initialize the trading system"""
        try:
            logger.info("Initializing GoQuant Trading Information System...")
            
            # Initialize database
            self.db_manager = DatabaseManager()
            logger.info("Database initialized")
            
            # Initialize Telegram bot
            self.bot = GoQuantTelegramBot()
            await self.bot.initialize()
            logger.info("Telegram bot initialized")
            
            # Cleanup old data
            self.db_manager.cleanup_old_data()
            logger.info("Old data cleaned up")
            
            logger.info("GoQuant Trading Information System initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing system: {str(e)}")
            raise
    
    async def start(self):
        """Start the trading system"""
        try:
            if not self.bot:
                await self.initialize()
            
            self.running = True
            logger.info("Starting GoQuant Trading Information System...")
            
            # Start the bot
            await self.bot.start()
            
            logger.info("GoQuant Trading Information System started successfully")
            
        except Exception as e:
            logger.error(f"Error starting system: {str(e)}")
            raise
    
    async def stop(self):
        """Stop the trading system"""
        try:
            if self.running:
                logger.info("Stopping GoQuant Trading Information System...")
                self.running = False
                
                if self.bot:
                    await self.bot.stop()
                
                logger.info("GoQuant Trading Information System stopped successfully")
                
        except Exception as e:
            logger.error(f"Error stopping system: {str(e)}")
    
    async def run(self):
        """Run the trading system (blocking)"""
        try:
            await self.start()
            
            # Keep the system running
            while self.running:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, stopping system...")
        except Exception as e:
            logger.error(f"Error in system run loop: {str(e)}")
        finally:
            await self.stop()

def setup_signal_handlers(system):
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, initiating shutdown...")
        asyncio.create_task(system.stop())
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

async def main():
    """Main function"""
    try:
        # Create and setup system
        system = GoQuantTradingSystem()
        setup_signal_handlers(system)
        
        # Run the system
        await system.run()
        
    except Exception as e:
        logger.error(f"Fatal error in main: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    # Check if required environment variables are set
    if not config.TELEGRAM_BOT_TOKEN or config.TELEGRAM_BOT_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        logger.error("TELEGRAM_BOT_TOKEN not set. Please set it in your environment or .env file")
        sys.exit(1)
    
    # Run the application
    asyncio.run(main())
