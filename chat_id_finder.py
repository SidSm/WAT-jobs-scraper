import requests
import time
import json
import os

from datetime import datetime
from dotenv import load_dotenv

load_dotenv()
class TelegramChatIdFinder:
    def __init__(self, bot_token):
        """Initialize with your bot token"""
        self.bot_token = bot_token
        self.base_url = f"https://api.telegram.org/bot{bot_token}"
        self.last_update_id = 0
        
    def test_bot_connection(self):
        """Test if the bot token is valid"""
        try:
            response = requests.get(f"{self.base_url}/getMe", timeout=10)
            if response.status_code == 200:
                bot_info = response.json()
                if bot_info.get('ok'):
                    bot_data = bot_info.get('result', {})
                    print(f"✅ Bot connected successfully!")
                    print(f"🤖 Bot name: {bot_data.get('first_name')}")
                    print(f"👤 Username: @{bot_data.get('username')}")
                    print(f"🆔 Bot ID: {bot_data.get('id')}")
                    return True
                else:
                    print(f"❌ Bot connection failed: {bot_info}")
                    return False
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def get_updates(self):
        """Get new messages from Telegram"""
        try:
            params = {
                'offset': self.last_update_id + 1,
                'timeout': 10,
                'limit': 100
            }
            
            response = requests.get(f"{self.base_url}/getUpdates", params=params, timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    return data.get('result', [])
                else:
                    print(f"❌ API Error: {data}")
                    return []
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting updates: {e}")
            return []
    
    def process_message(self, update):
        """Process a single message update"""
        try:
            # Extract message info
            message = update.get('message', {})
            chat = message.get('chat', {})
            user = message.get('from', {})
            text = message.get('text', '')
            date = message.get('date', 0)
            
            # Convert timestamp to readable format
            message_time = datetime.fromtimestamp(date).strftime('%Y-%m-%d %H:%M:%S')
            
            # Print chat ID and user info
            print(f"\n📨 NEW MESSAGE RECEIVED!")
            print(f"🕐 Time: {message_time}")
            print(f"🆔 CHAT ID: {chat.get('id')}")
            print(f"👤 User: {user.get('first_name', '')} {user.get('last_name', '')}")
            print(f"🏷️ Username: @{user.get('username', 'No username')}")
            print(f"💬 Message: {text}")
            print(f"🔢 User ID: {user.get('id')}")
            
            # Chat type info
            chat_type = chat.get('type', 'unknown')
            print(f"📋 Chat type: {chat_type}")
            
            if chat_type == 'group':
                print(f"👥 Group title: {chat.get('title', 'Unknown')}")
            elif chat_type == 'supergroup':
                print(f"👥 Supergroup title: {chat.get('title', 'Unknown')}")
            elif chat_type == 'channel':
                print(f"📢 Channel title: {chat.get('title', 'Unknown')}")
            
            print("-" * 50)
            
        except Exception as e:
            print(f"❌ Error processing message: {e}")
    
    def listen_for_messages(self):
        """Continuously listen for new messages"""
        print(f"👂 Listening for messages...")
        print(f"💡 Send any message to your bot to see the chat ID")
        print(f"⏹️ Press Ctrl+C to stop\n")
        
        message_count = 0
        
        try:
            while True:
                updates = self.get_updates()
                
                if updates:
                    for update in updates:
                        message_count += 1
                        self.process_message(update)
                        
                        # Update the last_update_id to avoid processing the same message again
                        self.last_update_id = max(self.last_update_id, update.get('update_id', 0))
                
                # Small delay to avoid hitting rate limits
                time.sleep(1)
                
        except KeyboardInterrupt:
            print(f"\n⏹️ Stopped listening")
            print(f"📊 Total messages processed: {message_count}")
        except Exception as e:
            print(f"\n❌ Error in main loop: {e}")

def main():
    print("🤖 TELEGRAM CHAT ID FINDER")
    print("=" * 40)
    print("This script helps you find chat IDs for your Telegram bot")
    print()
    
    # Get bot token
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')

    
    if not bot_token:
        print("❌ Bot token is required!")
        return
    
    # Create finder instance
    finder = TelegramChatIdFinder(bot_token)
    
    # Test connection
    print("\n🧪 Testing bot connection...")
    if not finder.test_bot_connection():
        print("❌ Bot connection failed. Please check your token.")
        return
    
    print("\n" + "=" * 50)
    print("📱 INSTRUCTIONS:")
    print("1. Start the listener below")
    print("2. Send a message to your bot from any chat")
    print("3. The chat ID will be displayed here")
    print("4. Use that chat ID in your job monitor script")
    print("=" * 50)
    
    input("\nPress Enter to start listening...")
    
    # Start listening
    finder.listen_for_messages()

if __name__ == "__main__":
    main()