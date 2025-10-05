"""
Telegram Bot for GoQuant Trading Information System
"""
import asyncio
import logging
from typing import Dict, List, Optional
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
import config
from database import DatabaseManager
from arbitrage_service import ArbitrageService
from market_consolidation_service import MarketConsolidationService
from gomarket_client import GoMarketClient

logger = logging.getLogger(__name__)

class GoQuantTelegramBot:
    """Main Telegram bot class for the GoQuant Trading Information System"""
    
    def __init__(self):
        self.db_manager = DatabaseManager()
        self.arbitrage_service = ArbitrageService(self.db_manager)
        self.market_service = MarketConsolidationService(self.db_manager)
        self.application = None
        self.active_chats = {}
        
    async def initialize(self):
        """Initialize the bot"""
        try:
            # Create application
            self.application = Application.builder().token(config.TELEGRAM_BOT_TOKEN).build()
            
            # Add handlers
            self._add_handlers()
            
            logger.info("Telegram bot initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing Telegram bot: {str(e)}")
            raise
    
    def _add_handlers(self):
        """Add command and message handlers"""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("menu", self.menu_command))
        
        # Arbitrage service commands
        self.application.add_handler(CommandHandler("monitor_arb", self.monitor_arbitrage_command))
        self.application.add_handler(CommandHandler("stop_arb", self.stop_arbitrage_command))
        self.application.add_handler(CommandHandler("arb_status", self.arbitrage_status_command))
        self.application.add_handler(CommandHandler("arb_stats", self.arbitrage_stats_command))
        
        # Market view commands
        self.application.add_handler(CommandHandler("view_market", self.view_market_command))
        self.application.add_handler(CommandHandler("stop_market", self.stop_market_command))
        self.application.add_handler(CommandHandler("get_cbbo", self.get_cbbo_command))
        self.application.add_handler(CommandHandler("list_symbols", self.list_symbols_command))
        
        # Callback query handler for inline buttons
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Message handler for text messages
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        try:
            user_id = update.effective_user.id
            chat_id = update.effective_chat.id
            
            # Save user configuration
            self.db_manager.save_user_config(user_id, chat_id)
            
            welcome_message = """
🤖 **Welcome to GoQuant Trading Information System!**

I'm your personal trading assistant that provides:
• 🔍 **Multi-exchange arbitrage detection**
• 📊 **Consolidated market views**
• 🎯 **Best venue signaling**
• 📈 **Real-time market data**

**Quick Start:**
• Use `/menu` to see all available commands
• Use `/help` for detailed instructions
• Use `/monitor_arb` to start arbitrage monitoring
• Use `/view_market` to get consolidated market data

**Supported Exchanges:**
• OKX SPOT
• Deribit SPOT  
• Bybit SPOT
• Binance SPOT

Let's get started! 🚀
            """
            
            keyboard = [
                [KeyboardButton("📊 Market View"), KeyboardButton("🔍 Arbitrage Monitor")],
                [KeyboardButton("📈 Get CBBO"), KeyboardButton("📋 List Symbols")],
                [KeyboardButton("ℹ️ Help"), KeyboardButton("⚙️ Settings")]
            ]
            reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
            
            await update.message.reply_text(welcome_message, parse_mode='Markdown', reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in start command: {str(e)}")
            await update.message.reply_text("❌ Error starting the bot. Please try again.")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        try:
            help_message = """
📖 **GoQuant Trading Bot - Help Guide**

**🔍 Arbitrage Monitoring:**
• `/monitor_arb <asset> <exchange1> <exchange2> <threshold>` - Start monitoring
• `/stop_arb` - Stop arbitrage monitoring
• `/arb_status` - Check monitoring status
• `/arb_stats <symbol>` - Get arbitrage statistics

**📊 Market View:**
• `/view_market <symbol> <exchange1> <exchange2> ...` - Start market monitoring
• `/stop_market` - Stop market monitoring
• `/get_cbbo <symbol>` - Get current consolidated BBO
• `/list_symbols <exchange>` - List available symbols

**⚙️ Configuration:**
• `/menu` - Show main menu
• `/help` - Show this help

**Examples:**
• `/monitor_arb BTC-USDT okx binance 0.5`
• `/view_market BTC-USDT okx bybit binance`
• `/get_cbbo ETH-USDT`
• `/list_symbols okx`

**Need help?** Contact support or check the documentation.
            """
            
            await update.message.reply_text(help_message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in help command: {str(e)}")
            await update.message.reply_text("❌ Error displaying help. Please try again.")
    
    async def menu_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /menu command"""
        try:
            user_id = update.effective_user.id
            
            # Get user status
            arb_status = self.arbitrage_service.get_monitoring_status(user_id)
            market_status = self.market_service.get_monitoring_status(user_id)
            
            menu_message = f"""
🎛️ **GoQuant Trading Bot - Main Menu**

**🔍 Arbitrage Monitoring:** {'🟢 Active' if arb_status['is_monitoring'] else '🔴 Inactive'}
**📊 Market View:** {'🟢 Active' if market_status['is_monitoring'] else '🔴 Inactive'}

**Quick Actions:**
            """
            
            keyboard = [
                [
                    InlineKeyboardButton("🔍 Start Arbitrage Monitor", callback_data="start_arb"),
                    InlineKeyboardButton("🛑 Stop Arbitrage Monitor", callback_data="stop_arb")
                ],
                [
                    InlineKeyboardButton("📊 Start Market View", callback_data="start_market"),
                    InlineKeyboardButton("🛑 Stop Market View", callback_data="stop_market")
                ],
                [
                    InlineKeyboardButton("📈 Get CBBO", callback_data="get_cbbo"),
                    InlineKeyboardButton("📋 List Symbols", callback_data="list_symbols")
                ],
                [
                    InlineKeyboardButton("📊 Arbitrage Stats", callback_data="arb_stats"),
                    InlineKeyboardButton("ℹ️ Help", callback_data="help")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(menu_message, parse_mode='Markdown', reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in menu command: {str(e)}")
            await update.message.reply_text("❌ Error displaying menu. Please try again.")
    
    async def monitor_arbitrage_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /monitor_arb command"""
        try:
            user_id = update.effective_user.id
            args = context.args
            
            if len(args) < 4:
                await update.message.reply_text(
                    "❌ **Usage:** `/monitor_arb <asset> <exchange1> <exchange2> <threshold>`\n"
                    "**Example:** `/monitor_arb BTC-USDT okx binance 0.5`",
                    parse_mode='Markdown'
                )
                return
            
            asset = args[0].upper()
            exchange1 = args[1].lower()
            exchange2 = args[2].lower()
            
            try:
                threshold = float(args[3])
            except ValueError:
                await update.message.reply_text("❌ Threshold must be a number (e.g., 0.5 for 0.5%)")
                return
            
            # Validate exchanges
            if exchange1 not in config.SUPPORTED_EXCHANGES or exchange2 not in config.SUPPORTED_EXCHANGES:
                await update.message.reply_text(
                    f"❌ Unsupported exchange. Supported: {', '.join(config.SUPPORTED_EXCHANGES.keys())}"
                )
                return
            
            # Create monitoring configuration
            config_dict = {
                'assets': [asset],
                'exchanges': [exchange1, exchange2],
                'threshold': threshold,
                'update_interval': config.DEFAULT_UPDATE_INTERVAL
            }
            
            # Start monitoring
            success = await self.arbitrage_service.start_monitoring(user_id, config_dict)
            
            if success:
                await update.message.reply_text(
                    f"✅ **Arbitrage monitoring started!**\n\n"
                    f"**Asset:** {asset}\n"
                    f"**Exchanges:** {exchange1.upper()} ↔ {exchange2.upper()}\n"
                    f"**Threshold:** {threshold}%\n"
                    f"**Status:** 🟢 Active\n\n"
                    f"You'll receive alerts when arbitrage opportunities are detected!",
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_text("❌ Failed to start arbitrage monitoring. Please try again.")
                
        except Exception as e:
            logger.error(f"Error in monitor_arbitrage_command: {str(e)}")
            await update.message.reply_text("❌ Error starting arbitrage monitoring. Please try again.")
    
    async def stop_arbitrage_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop_arb command"""
        try:
            user_id = update.effective_user.id
            
            success = await self.arbitrage_service.stop_monitoring(user_id)
            
            if success:
                await update.message.reply_text("🛑 **Arbitrage monitoring stopped!**")
            else:
                await update.message.reply_text("❌ No active arbitrage monitoring to stop.")
                
        except Exception as e:
            logger.error(f"Error in stop_arbitrage_command: {str(e)}")
            await update.message.reply_text("❌ Error stopping arbitrage monitoring. Please try again.")
    
    async def arbitrage_status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /arb_status command"""
        try:
            user_id = update.effective_user.id
            status = self.arbitrage_service.get_monitoring_status(user_id)
            
            if status['is_monitoring']:
                config = status['config']
                message = f"""
🟢 **Arbitrage Monitoring Status: ACTIVE**

**Assets:** {', '.join(config.get('assets', []))}
**Exchanges:** {', '.join(config.get('exchanges', []))}
**Threshold:** {config.get('threshold', 0)}%
**Update Interval:** {config.get('update_interval', 5)}s
**Task Running:** {'✅ Yes' if status['task_running'] else '❌ No'}
                """
            else:
                message = "🔴 **Arbitrage Monitoring Status: INACTIVE**"
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in arbitrage_status_command: {str(e)}")
            await update.message.reply_text("❌ Error getting arbitrage status. Please try again.")
    
    async def arbitrage_stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /arb_stats command"""
        try:
            user_id = update.effective_user.id
            symbol = context.args[0] if context.args else None
            
            stats = self.db_manager.get_arbitrage_stats(user_id, symbol)
            
            if stats['total_opportunities'] > 0:
                message = f"""
📊 **Arbitrage Statistics** {'for ' + symbol if symbol else ''}

**Period:** Last {stats['period_days']} days
**Total Opportunities:** {stats['total_opportunities']}
**Average Spread:** {stats['avg_spread_percent']}%
**Maximum Spread:** {stats['max_spread_percent']}%
**Minimum Spread:** {stats['min_spread_percent']}%
**Average Profit:** ${stats['avg_spread_amount']}
                """
            else:
                message = f"📊 **No arbitrage opportunities found** {'for ' + symbol if symbol else 'in the last ' + str(stats['period_days']) + ' days'}"
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in arbitrage_stats_command: {str(e)}")
            await update.message.reply_text("❌ Error getting arbitrage statistics. Please try again.")
    
    async def view_market_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /view_market command"""
        try:
            user_id = update.effective_user.id
            args = context.args
            
            if len(args) < 2:
                await update.message.reply_text(
                    "❌ **Usage:** `/view_market <symbol> <exchange1> <exchange2> ...`\n"
                    "**Example:** `/view_market BTC-USDT okx bybit binance`",
                    parse_mode='Markdown'
                )
                return
            
            symbol = args[0].upper()
            exchanges = [ex.lower() for ex in args[1:]]
            
            # Validate exchanges
            invalid_exchanges = [ex for ex in exchanges if ex not in config.SUPPORTED_EXCHANGES]
            if invalid_exchanges:
                await update.message.reply_text(
                    f"❌ Unsupported exchanges: {', '.join(invalid_exchanges)}\n"
                    f"Supported: {', '.join(config.SUPPORTED_EXCHANGES.keys())}"
                )
                return
            
            # Create monitoring configuration
            config_dict = {
                'symbols': [symbol],
                'exchanges': exchanges,
                'update_interval': config.BBO_UPDATE_INTERVAL
            }
            
            # Start monitoring
            success = await self.market_service.start_monitoring(user_id, config_dict)
            
            if success:
                await update.message.reply_text(
                    f"✅ **Market view monitoring started!**\n\n"
                    f"**Symbol:** {symbol}\n"
                    f"**Exchanges:** {', '.join([ex.upper() for ex in exchanges])}\n"
                    f"**Status:** 🟢 Active\n\n"
                    f"Use `/get_cbbo {symbol}` to get current consolidated data!",
                    parse_mode='Markdown'
                )
            else:
                await update.message.reply_text("❌ Failed to start market view monitoring. Please try again.")
                
        except Exception as e:
            logger.error(f"Error in view_market_command: {str(e)}")
            await update.message.reply_text("❌ Error starting market view monitoring. Please try again.")
    
    async def stop_market_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop_market command"""
        try:
            user_id = update.effective_user.id
            
            success = await self.market_service.stop_monitoring(user_id)
            
            if success:
                await update.message.reply_text("🛑 **Market view monitoring stopped!**")
            else:
                await update.message.reply_text("❌ No active market view monitoring to stop.")
                
        except Exception as e:
            logger.error(f"Error in stop_market_command: {str(e)}")
            await update.message.reply_text("❌ Error stopping market view monitoring. Please try again.")
    
    async def get_cbbo_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /get_cbbo command"""
        try:
            args = context.args
            
            if not args:
                await update.message.reply_text(
                    "❌ **Usage:** `/get_cbbo <symbol>`\n"
                    "**Example:** `/get_cbbo BTC-USDT`",
                    parse_mode='Markdown'
                )
                return
            
            symbol = args[0].upper()
            consolidated = self.market_service.get_consolidated_market_view(symbol)
            
            if consolidated:
                message = f"""
📈 **Consolidated Market View: {symbol}**

**Best Bid:** {consolidated['best_bid_price']} on {consolidated['best_bid_exchange'].upper()}
**Best Ask:** {consolidated['best_ask_price']} on {consolidated['best_ask_exchange'].upper()}
**Mid Price:** {consolidated['mid_price']}
**Spread:** {consolidated['spread_percent']:.4f}%

**Recommendation:** {self.market_service._generate_venue_recommendation(consolidated)}
**Last Updated:** {consolidated['timestamp']}
                """
            else:
                message = f"❌ **No consolidated data available for {symbol}**\n\nUse `/view_market {symbol} <exchanges>` to start monitoring."
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in get_cbbo_command: {str(e)}")
            await update.message.reply_text("❌ Error getting consolidated market data. Please try again.")
    
    async def list_symbols_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /list_symbols command"""
        try:
            args = context.args
            
            if not args:
                await update.message.reply_text(
                    "❌ **Usage:** `/list_symbols <exchange>`\n"
                    "**Example:** `/list_symbols okx`",
                    parse_mode='Markdown'
                )
                return
            
            exchange = args[0].lower()
            
            if exchange not in config.SUPPORTED_EXCHANGES:
                await update.message.reply_text(
                    f"❌ Unsupported exchange. Supported: {', '.join(config.SUPPORTED_EXCHANGES.keys())}"
                )
                return
            
            # Get symbols from GoMarket
            async with GoMarketClient() as client:
                symbols = await client.get_symbols(exchange, 'spot')
            
            if symbols:
                symbol_list = [symbol['symbol'] for symbol in symbols[:20]]  # Limit to first 20
                message = f"""
📋 **Available Symbols on {exchange.upper()}**

{chr(10).join(symbol_list)}

**Total:** {len(symbols)} symbols available
**Showing:** First 20 symbols
                """
            else:
                message = f"❌ **No symbols found for {exchange.upper()}**"
            
            await update.message.reply_text(message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error in list_symbols_command: {str(e)}")
            await update.message.reply_text("❌ Error listing symbols. Please try again.")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline button callbacks"""
        try:
            query = update.callback_query
            await query.answer()
            
            data = query.data
            user_id = update.effective_user.id
            
            if data == "start_arb":
                await query.edit_message_text(
                    "🔍 **Start Arbitrage Monitoring**\n\n"
                    "Use: `/monitor_arb <asset> <exchange1> <exchange2> <threshold>`\n"
                    "Example: `/monitor_arb BTC-USDT okx binance 0.5`",
                    parse_mode='Markdown'
                )
            elif data == "stop_arb":
                success = await self.arbitrage_service.stop_monitoring(user_id)
                if success:
                    await query.edit_message_text("🛑 **Arbitrage monitoring stopped!**")
                else:
                    await query.edit_message_text("❌ No active arbitrage monitoring to stop.")
            elif data == "start_market":
                await query.edit_message_text(
                    "📊 **Start Market View Monitoring**\n\n"
                    "Use: `/view_market <symbol> <exchange1> <exchange2> ...`\n"
                    "Example: `/view_market BTC-USDT okx bybit binance`",
                    parse_mode='Markdown'
                )
            elif data == "stop_market":
                success = await self.market_service.stop_monitoring(user_id)
                if success:
                    await query.edit_message_text("🛑 **Market view monitoring stopped!**")
                else:
                    await query.edit_message_text("❌ No active market view monitoring to stop.")
            elif data == "get_cbbo":
                await query.edit_message_text(
                    "📈 **Get Consolidated BBO**\n\n"
                    "Use: `/get_cbbo <symbol>`\n"
                    "Example: `/get_cbbo BTC-USDT`",
                    parse_mode='Markdown'
                )
            elif data == "list_symbols":
                await query.edit_message_text(
                    "📋 **List Available Symbols**\n\n"
                    "Use: `/list_symbols <exchange>`\n"
                    "Example: `/list_symbols okx`",
                    parse_mode='Markdown'
                )
            elif data == "arb_stats":
                await query.edit_message_text(
                    "📊 **Arbitrage Statistics**\n\n"
                    "Use: `/arb_stats <symbol>` (optional)\n"
                    "Example: `/arb_stats BTC-USDT`",
                    parse_mode='Markdown'
                )
            elif data == "help":
                await self.help_command(update, context)
                
        except Exception as e:
            logger.error(f"Error in button_callback: {str(e)}")
            await query.edit_message_text("❌ Error processing request. Please try again.")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        try:
            text = update.message.text
            user_id = update.effective_user.id
            
            if text == "📊 Market View":
                await self.view_market_command(update, context)
            elif text == "🔍 Arbitrage Monitor":
                await self.monitor_arbitrage_command(update, context)
            elif text == "📈 Get CBBO":
                await update.message.reply_text(
                    "📈 **Get Consolidated BBO**\n\n"
                    "Use: `/get_cbbo <symbol>`\n"
                    "Example: `/get_cbbo BTC-USDT`",
                    parse_mode='Markdown'
                )
            elif text == "📋 List Symbols":
                await update.message.reply_text(
                    "📋 **List Available Symbols**\n\n"
                    "Use: `/list_symbols <exchange>`\n"
                    "Example: `/list_symbols okx`",
                    parse_mode='Markdown'
                )
            elif text == "ℹ️ Help":
                await self.help_command(update, context)
            elif text == "⚙️ Settings":
                await self.menu_command(update, context)
            else:
                await update.message.reply_text(
                    "❓ **I didn't understand that command.**\n\n"
                    "Use `/help` for available commands or `/menu` for the main menu.",
                    parse_mode='Markdown'
                )
                
        except Exception as e:
            logger.error(f"Error in handle_message: {str(e)}")
            await update.message.reply_text("❌ Error processing message. Please try again.")
    
    async def send_arbitrage_alert(self, user_id: int, opportunity: Dict):
        """Send arbitrage opportunity alert to user"""
        try:
            # Get user chat ID
            user_config = self.db_manager.get_user_config(user_id)
            if not user_config:
                return
            
            chat_id = user_config['chat_id']
            
            message = f"""
🚨 **ARBITRAGE OPPORTUNITY DETECTED!**

**Asset:** {opportunity['asset']}
**Type:** {opportunity['type'].replace('_', ' ').title()}
**Buy on:** {opportunity['buy_exchange'].upper()} @ {opportunity['buy_price']}
**Sell on:** {opportunity['sell_exchange'].upper()} @ {opportunity['sell_price']}
**Profit:** {opportunity['profit_per_unit']:.4f} ({opportunity['profit_percent']:.2f}%)
**Time:** {opportunity['timestamp'].strftime('%H:%M:%S')}

⚡ **Act quickly - opportunities may disappear fast!**
            """
            
            await self.application.bot.send_message(chat_id, message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error sending arbitrage alert: {str(e)}")
    
    async def send_market_update(self, user_id: int, consolidated: Dict):
        """Send market update to user"""
        try:
            # Get user chat ID
            user_config = self.db_manager.get_user_config(user_id)
            if not user_config:
                return
            
            chat_id = user_config['chat_id']
            
            message = f"""
📊 **Market Update: {consolidated['symbol']}**

**Best Bid:** {consolidated['best_bid_price']} on {consolidated['best_bid_exchange'].upper()}
**Best Ask:** {consolidated['best_ask_price']} on {consolidated['best_ask_exchange'].upper()}
**Mid Price:** {consolidated['mid_price']}
**Spread:** {consolidated['spread_percent']:.4f}%

**Recommendation:** {self.market_service._generate_venue_recommendation(consolidated)}
**Updated:** {consolidated['timestamp'].strftime('%H:%M:%S')}
            """
            
            await self.application.bot.send_message(chat_id, message, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Error sending market update: {str(e)}")
    
    async def start(self):
        """Start the bot"""
        try:
            await self.initialize()
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            
            logger.info("Telegram bot started successfully")
            
        except Exception as e:
            logger.error(f"Error starting Telegram bot: {str(e)}")
            raise
    
    async def stop(self):
        """Stop the bot"""
        try:
            if self.application:
                await self.application.updater.stop()
                await self.application.stop()
                await self.application.shutdown()
            
            # Cleanup services
            await self.arbitrage_service.cleanup()
            await self.market_service.cleanup()
            
            logger.info("Telegram bot stopped successfully")
            
        except Exception as e:
            logger.error(f"Error stopping Telegram bot: {str(e)}")
    
    async def run(self):
        """Run the bot (blocking)"""
        try:
            await self.start()
            
            # Keep the bot running
            while True:
                await asyncio.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, stopping bot...")
        except Exception as e:
            logger.error(f"Error in bot run loop: {str(e)}")
        finally:
            await self.stop()
