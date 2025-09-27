import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests
import job_availability

class JobScraper:
    def __init__(self, headless=True):
        """Initialize the job scraper with Chrome WebDriver"""
        self.driver = None
        self.setup_driver(headless)
        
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
                    print(f"Extracted job {i+1}: {job_data['title']} - {job_data['company']}")
                
            except Exception as e:
                print(f"Error extracting data from job item {i+1}: {e}")
                continue
                
        return jobs
    def save_to_json(self, jobs, filename='jobs.json'):
        """Save job data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(jobs, f, indent=2, ensure_ascii=False)
        print(f"Saved {len(jobs)} jobs to {filename}")
    
    def save_to_csv(self, jobs, filename='jobs.csv'):
        """Save job data to CSV file"""
        import csv
        
        if not jobs:
            print("No jobs to save")
            return
            
        fieldnames = ['title', 'company', 'location', 'price', 'status', 'url', 'expectations']
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for job in jobs:
                # Convert expectations list to string for CSV
                job_copy = job.copy()
                job_copy['expectations'] = '; '.join(job.get('expectations', []))
                writer.writerow(job_copy)
                
        print(f"Saved {len(jobs)} jobs to {filename}")
    
    def print_summary(self, jobs):
        """Print a summary of scraped jobs"""
        print(f"\n=== JOB SCRAPING SUMMARY ===")
        print(f"Total jobs found: {len(jobs)}")
        
        if jobs:
            print(f"\nSample jobs:")
            for i, job in enumerate(jobs[:5]):  # Show first 5 jobs
                print(f"\n{i+1}. {job['title']}")
                print(f"   Company: {job['company']}")
                print(f"   Location: {job['location']}")
                print(f"   Price: {job['price']}")
                print(f"   Status: {job['status']}")
                print(f"   URL: {job['url']}")
                if job['expectations']:
                    print(f"   Expectations: {', '.join(job['expectations'])}")
    
    def scrape_jobs(self, url, save_json=True, save_csv=True):
        """Main method to scrape all jobs from the website"""
        try:
            # Load all jobs by clicking load more button
            self.load_all_jobs(url)
            
            # Extract job data
            jobs = self.extract_job_data()

            if jobs:
                checker = job_availability.JobAvailabilityChecker(jobs)
                # Check all jobs
                results = checker.check_all_jobs()
                
                # Print detailed results
                checker.print_results(results)
            
            # Save results
            if save_json:
                self.save_to_json(jobs)
            if save_csv:
                self.save_to_csv(jobs)
            
            # Print summary
            #self.print_summary(jobs)
            
            return jobs
            
        except Exception as e:
            print(f"Error during scraping: {e}")
            return []
        
    def close(self):
        """Close the webdriver"""
        if self.driver:
            self.driver.quit()

# Usage example
if __name__ == "__main__":
    # Replace with the actual URL
    website_url = "https://workandtravel.czech-us.cz/?_gl=1*xdoj6b*_gcl_aw*R0NMLjE3NTg5NjEyNjkuQ2p3S0NBandsdDdHQmhBdkVpd0FLYWwwY20tSHlodVhuOUVLWEQ2Sk1JcGZ6NmZKUU1WdTBhbV9nNjh2c0xiLW12V3QxMmsxblV5ekFSb0NqdlVRQXZEX0J3RQ..*_gcl_au*MTU2NDA4Nzc2Ni4xNzU4OTYxMjcy*FPAU*NDI2NzI2MjY4LjE3NTczNjQ3MDE"  # Update this with the correct URL
    
    # Create scraper instance
    scraper = JobScraper(headless=False)  # Set to True to run without GUI
    
    try:
        # Scrape jobs
        jobs = scraper.scrape_jobs(website_url)
        
        print(f"\nScraping completed! Found {len(jobs)} jobs.")
        
    except Exception as e:
        print(f"Scraping failed: {e}")
    
    finally:
        # Always close the driver
        scraper.close()