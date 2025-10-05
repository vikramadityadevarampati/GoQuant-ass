"""
Setup script for GoQuant Trading Information System
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        sys.exit(1)

def create_env_file():
    """Create .env file if it doesn't exist"""
    env_file = Path(".env")
    env_example = Path("env_example.txt")
    
    if not env_file.exists() and env_example.exists():
        shutil.copy(env_example, env_file)
        print("✅ Created .env file from template")
        print("⚠️  Please edit .env file with your Telegram bot token and chat ID")
    elif env_file.exists():
        print("✅ .env file already exists")
    else:
        print("⚠️  No .env template found, please create .env file manually")

def create_directories():
    """Create necessary directories"""
    directories = ["logs", "data", "cache"]
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print("✅ Created necessary directories")

def check_telegram_bot():
    """Check if Telegram bot token is configured"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not token or token == 'YOUR_BOT_TOKEN_HERE':
            print("⚠️  Telegram bot token not configured")
            print("   Please set TELEGRAM_BOT_TOKEN in your .env file")
            return False
        else:
            print("✅ Telegram bot token configured")
            return True
    except ImportError:
        print("⚠️  python-dotenv not installed, cannot check token")
        return False

def run_tests():
    """Run basic tests"""
    print("🧪 Running basic tests...")
    try:
        # Test imports
        import config
        import database
        import gomarket_client
        import arbitrage_service
        import market_consolidation_service
        import telegram_bot
        print("✅ All modules imported successfully")
        
        # Test database initialization
        db = database.DatabaseManager(":memory:")  # Use in-memory database for testing
        print("✅ Database initialization test passed")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    return True

def main():
    """Main setup function"""
    print("🚀 Setting up GoQuant Trading Information System...")
    print("=" * 50)
    
    # Check Python version
    check_python_version()
    
    # Install requirements
    install_requirements()
    
    # Create directories
    create_directories()
    
    # Create .env file
    create_env_file()
    
    # Check Telegram bot configuration
    check_telegram_bot()
    
    # Run tests
    if run_tests():
        print("✅ All tests passed")
    else:
        print("❌ Some tests failed")
    
    print("=" * 50)
    print("🎉 Setup completed!")
    print("\nNext steps:")
    print("1. Edit .env file with your Telegram bot token and chat ID")
    print("2. Create a Telegram bot using @BotFather")
    print("3. Run the application: python main.py")
    print("\nFor help, see README.md or run: python main.py --help")

if __name__ == "__main__":
    main()
