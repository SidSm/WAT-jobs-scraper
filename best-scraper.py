import time
import json
import hashlib
import requests
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import job_availability
from dotenv import load_dotenv

load_dotenv()

class JobScraper:
    def __init__(self, headless=True, telegram_bot_token=None, telegram_CHAT_IDS=None):
        """Initialize the job scraper with Chrome WebDriver and Telegram config"""
        self.driver = None
        self.setup_driver(headless)
        
        # Telegram configuration
        self.telegram_bot_token = telegram_bot_token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_CHAT_IDS = telegram_CHAT_IDS or os.getenv('TELEGRAM_CHAT_IDS')
        
        # File to store last hash
        self.hash_file = 'last_jobs_hash.txt'
        
    def setup_driver(self, headless=True):
        """Setup Chrome WebDriver with options"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--disable-extensions')
        chrome_options.add_argument('--disable-plugins')
        chrome_options.add_argument('--disable-images')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.driver.implicitly_wait(10)
        
    def load_all_jobs(self, url, max_clicks=50):
        """Load the webpage and click 'Load more' until all jobs are visible"""
        print(f"Loading webpage: {url}")
        self.driver.get(url)
        
        # Wait for page to load
        time.sleep(5)
        
        # Close any popups or cookie banners that might interfere
        try:
            # Common selectors for cookie banners and popups
            popup_selectors = [
                '[class*="cookie"]',
                '[class*="popup"]',
                '[class*="modal"]',
                '[class*="banner"]',
                'button[aria-label*="close"]',
                '.close-button'
            ]
            
            for selector in popup_selectors:
                try:
                    popup = self.driver.find_element(By.CSS_SELECTOR, selector)
                    if popup.is_displayed():
                        popup.click()
                        time.sleep(1)
                        break
                except:
                    continue
        except:
            pass
        
        clicks = 0
        consecutive_failures = 0
        max_consecutive_failures = 3
        
        while clicks < max_clicks and consecutive_failures < max_consecutive_failures:
            try:
                # Find the load more button container
                button_container = self.driver.find_element(By.CLASS_NAME, "js-jobs-buttons")
                
                # Check if the container is hidden (style="display: none;")
                container_style = button_container.get_attribute("style")
                if container_style and "display: none" in container_style:
                    print("Load more button is hidden - all jobs loaded!")
                    break
                
                # Find and click the load more button
                load_more_button = button_container.find_element(By.CLASS_NAME, "js-job-load-more")
                
                # Check if button is visible and clickable
                if load_more_button.is_displayed():
                    print(f"Clicking 'Load more' button (attempt {clicks + 1})")
                    
                    # Scroll to button to ensure it's in view
                    self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", load_more_button)
                    time.sleep(2)
                    
                    # Try multiple click methods
                    click_successful = False
                    try:
                        # Method 1: JavaScript click (most reliable)
                        self.driver.execute_script("arguments[0].click();", load_more_button)
                        print("Used JavaScript click")
                        click_successful = True
                    except Exception as e1:
                        print(f"JavaScript click failed: {e1}")
                        try:
                            # Method 2: Regular click
                            load_more_button.click()
                            print("Used regular click")
                            click_successful = True
                        except Exception as e2:
                            print(f"Regular click failed: {e2}")
                            try:
                                # Method 3: ActionChains click
                                from selenium.webdriver.common.action_chains import ActionChains
                                actions = ActionChains(self.driver)
                                actions.move_to_element(load_more_button).click().perform()
                                print("Used ActionChains click")
                                click_successful = True
                            except Exception as e3:
                                print(f"ActionChains click failed: {e3}")
                    
                    if click_successful:
                        # Wait for new jobs to load
                        time.sleep(4)
                        clicks += 1
                        consecutive_failures = 0
                    else:
                        consecutive_failures += 1
                        print(f"All click methods failed (failure {consecutive_failures}/{max_consecutive_failures})")
                        time.sleep(2)
                else:
                    print("Load more button not visible")
                    break
                    
            except Exception as e:
                consecutive_failures += 1
                print(f"Error finding/clicking load more button: {e} (failure {consecutive_failures}/{max_consecutive_failures})")
                time.sleep(2)
                
        print(f"Finished loading jobs after {clicks} successful clicks")
        
    def extract_job_data(self):
        """Extract job information from all loaded job items"""
        jobs = []
        
        # Get page source and parse with BeautifulSoup
        page_source = self.driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Find all job items
        job_items = soup.find_all('div', class_='grid__item')
        
        print(f"Found {len(job_items)} job items")
        
        for i, item in enumerate(job_items):
            try:
                job_data = {}
                
                # Find the main link/anchor tag
                link_element = item.find('a', class_=['item', 'item--super', 'item--not-in-stock'])
                if not link_element:
                    link_element = item.find('a', class_='item')
                
                if link_element:
                    # Extract job URL
                    job_data['url'] = link_element.get('href', '')
                    
                    # Extract title
                    title_element = link_element.find('span', class_='item__title')
                    job_data['title'] = title_element.get_text(strip=True) if title_element else 'N/A'
                    
                    # Extract location
                    location_element = link_element.find('span', class_='item__location')
                    if location_element:
                        # Remove the SVG element and get clean text
                        svg = location_element.find('svg')
                        if svg:
                            svg.decompose()
                        job_data['location'] = location_element.get_text(strip=True)
                    else:
                        job_data['location'] = 'N/A'
                    
                    # Extract price
                    price_element = link_element.find('span', class_='item__price')
                    job_data['price'] = price_element.get_text(strip=True) if price_element else 'N/A'
                    
                    # Extract company/employer
                    position_element = link_element.find('span', class_='item__position')
                    job_data['company'] = position_element.get_text(strip=True) if position_element else 'N/A'
                    
                    # Extract status/label if available
                    label_element = link_element.find('span', class_='item__label')
                    job_data['status'] = label_element.get_text(strip=True) if label_element else 'Available'
                    
                    # Extract additional expectations if available
                    expectation_element = link_element.find('span', class_='item__expectation')
                    if expectation_element:
                        expectation_lines = expectation_element.find_all('span', class_='item__expectation__line')
                        expectations = [line.get_text(strip=True) for line in expectation_lines]
                        job_data['expectations'] = expectations
                    else:
                        job_data['expectations'] = []
                    
                    jobs.append(job_data)
                
            except Exception as e:
                print(f"Error extracting data from job item {i+1}: {e}")
                continue
                
        return jobs
    
    def calculate_hash(self, jobs):
        """Calculate MD5 hash of the jobs data"""
        # Sort jobs by URL to ensure consistent ordering
        sorted_jobs = sorted(jobs, key=lambda x: x.get('url', ''))
        
        # Convert to JSON string and calculate hash
        jobs_string = json.dumps(sorted_jobs, sort_keys=True)
        return hashlib.md5(jobs_string.encode()).hexdigest()
    
    def load_last_hash(self):
        """Load the last hash from file"""
        try:
            with open(self.hash_file, 'r') as f:
                return f.read().strip()
        except FileNotFoundError:
            print("No previous hash found, this is the first run")
            return None
        except Exception as e:
            print(f"Error loading hash: {e}")
            return None
    
    def save_hash(self, hash_value):
        """Save the current hash to file"""
        try:
            with open(self.hash_file, 'w') as f:
                f.write(hash_value)
            print(f"Hash saved: {hash_value}")
        except Exception as e:
            print(f"Error saving hash: {e}")
    
    def send_telegram_message(self, message):
        """Send a message via Telegram bot"""
        if not self.telegram_bot_token or not self.telegram_CHAT_IDS:
            print("⚠️ Telegram credentials not configured")
            return False
        for chat_id in self.telegram_CHAT_IDS:
            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            data = {
                'chat_id': chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            
            try:
                response = requests.post(url, data=data, timeout=10)
                if response.status_code == 200:
                    print(f"✅ Telegram message sent successfully for {chat_id}")
                    
                else:
                    print(f"❌ Failed to send Telegram message: {response.status_code}, {response.text}")
            except Exception as e:
                print(f"❌ Error sending Telegram message: {e}")
                return False
        return True
        
    def scrape_and_check(self, url):
        """Scrape jobs and check if anything changed"""
        try:
            print(f"\n{'='*60}")
            print(f"🔍 Starting job check at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'='*60}")
            
            # Load all jobs by clicking load more button
            self.load_all_jobs(url)
            
            # Extract job data
            jobs = self.extract_job_data()
            
            if not jobs:
                print("❌ No jobs found")
                return False
            
            print(f"📊 Found {len(jobs)} jobs")
            
            # Calculate current hash
            current_hash = self.calculate_hash(jobs)
            print(f"🔐 Current hash: {current_hash}")
            
            # Load previous hash
            previous_hash = self.load_last_hash()
            
            if previous_hash is None:
                # First run
                self.save_hash(current_hash)
                message = f"🤖 <b>Job Monitor Started</b>\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n📊 Monitoring {len(jobs)} jobs\n🔐 Initial hash: {current_hash[:8]}..."
                self.send_telegram_message(message)
                print("✅ First run completed, hash saved")
                return True
            
            elif current_hash != previous_hash:
                # Changes detected
                self.save_hash(current_hash)
                message = f"🚨 <b>Job Changes Detected!</b>\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n📊 Total jobs: {len(jobs)}\n🔐 New hash: {current_hash[:8]}...\n🔗 <a href='{url}'>Check jobs</a>"
                self.send_telegram_message(message)
                print("🚨 CHANGES DETECTED! Telegram notification sent")
                return True
            
            else:
                # No changes
                print("✅ No changes detected")
                return False
                
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            error_message = f"❌ <b>Job Monitor Error</b>\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n🔥 Error: {str(e)[:100]}..."
            self.send_telegram_message(error_message)
            return False
    
    def close(self):
        """Close the webdriver"""
        if self.driver:
            self.driver.quit()

def monitor_jobs_continuously(bot_token, CHAT_IDS, url, check_interval_hours=1):
    """Continuously monitor jobs every hour"""
    print(f"🚀 Starting continuous job monitoring")
    print(f"⏰ Check interval: {check_interval_hours} hour(s)")
    print(f"🌐 URL: {url}")
    print(f"📱 Telegram configured: {'✅' if bot_token and CHAT_IDS else '❌'}")
    
    run_count = 0
    
    while True:
        scraper = None
        try:
            run_count += 1
            print(f"\n🔄 Check #{run_count} starting...")
            
            # Create new scraper instance for each check
            scraper = JobScraper(
                headless=False, 
                telegram_bot_token=bot_token, 
                telegram_CHAT_IDS=CHAT_IDS
            )
            
            # Scrape and check for changes
            scraper.scrape_and_check(url)
            
            # Close the scraper
            scraper.close()
            scraper = None
            
            # Wait before next check
            sleep_seconds = check_interval_hours * 3600
            print(f"⏰ Next check in {check_interval_hours} hour(s) at {(datetime.now().timestamp() + sleep_seconds)}")
            print(f"💤 Sleeping for {sleep_seconds} seconds...")
            time.sleep(sleep_seconds)
            
        except KeyboardInterrupt:
            print("\n⏹️ Monitoring stopped by user")
            break
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            print(f"⏰ Retrying in {check_interval_hours} hour(s)...")
            time.sleep(check_interval_hours * 3600)
        finally:
            # Always close the scraper
            if scraper:
                scraper.close()

if __name__ == "__main__":
    # Configuration
    WEBSITE_URL = "https://workandtravel.czech-us.cz/?_gl=1*xdoj6b*_gcl_aw*R0NMLjE3NTg5NjEyNjkuQ2p3S0NBandsdDdHQmhBdkVpd0FLYWwwY20tSHlodVhuOUVLWEQ2Sk1JcGZ6NmZKUU1WdTBhbV9nNjh2c0xiLW12V3QxMmsxblV5ekFSb0NqdlVRQXZEX0J3RQ..*_gcl_au*MTU2NDA4Nzc2Ni4xNzU4OTYxMjcy*FPAU*NDI2NzI2MjY4LjE3NTczNjQ3MDE"
    
    # Telegram configuration (set these or use environment variables)
    
    # Or use environment variables
    BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    CHAT_IDS = json.loads(os.getenv('TELEGRAM_CHAT_IDS'))
    
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE" or CHAT_IDS == "YOUR_CHAT_IDS_HERE":
        print("⚠️  Please set your Telegram credentials!")
        print("1. Replace BOT_TOKEN and CHAT_IDS in the script, OR")
        print("2. Set environment variables: TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_IDS")
        exit(1)
    
    print("🤖 Simple Job Monitor")
    print("📧 Creates MD5 hash of job data and sends Telegram notification on changes")
    
    # Test single run or continuous monitoring
    choice = input("\n1. Single check\n2. Continuous monitoring (every hour)\nChoose (1/2): ").strip()
    
    if choice == "1":
        # Single check
        scraper = JobScraper(headless=True, telegram_bot_token=BOT_TOKEN, telegram_CHAT_IDS=CHAT_IDS)
        try:
            scraper.scrape_and_check(WEBSITE_URL)
        finally:
            scraper.close()
    else:
        # Continuous monitoring
        monitor_jobs_continuously(BOT_TOKEN, CHAT_IDS, WEBSITE_URL, check_interval_hours=1)