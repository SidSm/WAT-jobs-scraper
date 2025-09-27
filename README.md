# Job Monitor

A simple Python application that monitors job listings on workandtravel.czech-us.cz and sends Telegram notifications when changes are detected.

## Features

- Automatically scrapes all job listings from the website
- Detects changes using MD5 hash comparison
- Sends Telegram notifications when job data changes
- Runs continuously with configurable check intervals
- Handles errors and retries automatically

## Requirements

- Python 3.7+
- Chrome browser
- ChromeDriver
- Telegram bot

## Installation

1. Clone or download the project files
2. Install required Python packages:
```bash
pip install selenium beautifulsoup4 requests
```
3. Download ChromeDriver from https://chromedriver.chromium.org/
4. Make sure ChromeDriver is in your system PATH

## Telegram Bot Setup

1. Create a new bot:
   - Message @BotFather on Telegram
   - Send `/newbot`
   - Choose a name and username for your bot
   - Save the bot token

2. Get your chat ID:
   - Run the chat ID finder script: `python chat_id_finder.py`
   - Send a message to your bot
   - Copy the chat ID from the output

3. Test your setup:
   - Run the test script: `python telegram_test.py`
   - Enter your bot token and chat ID
   - Verify the connection works

## Configuration

Set your Telegram credentials using environment variables:

```bash
export TELEGRAM_BOT_TOKEN="your_bot_token_here"
export TELEGRAM_CHAT_ID="your_chat_id_here"
```

Or edit the script directly to include your credentials.

## Usage

### Single Check
Run the monitor once to test:
```bash
python simple_job_monitor.py
# Choose option 1
```

### Continuous Monitoring
Run the monitor continuously (checks every hour):
```bash
python simple_job_monitor.py
# Choose option 2
```

### Find Chat ID
Get the chat ID for your Telegram account:
```bash
python chat_id_finder.py
```

### Test Telegram Connection
Verify your Telegram bot setup:
```bash
python telegram_test.py
```

## How It Works

1. The script opens the job listings website using Selenium
2. Clicks the "Load more" button until all jobs are loaded
3. Extracts job data (title, company, location, price, status)
4. Calculates an MD5 hash of all job data
5. Compares with the previously stored hash
6. Sends a Telegram notification if changes are detected
7. Waits for the specified interval and repeats

## Files Created

- `last_jobs_hash.txt` - Stores the hash from the last check
- `jobs.json` - Latest scraped job data (optional)
- `jobs.csv` - Latest scraped job data in CSV format (optional)

## Notification Types

- **First run**: "Job Monitor Started" - Confirms the monitor is working
- **Changes detected**: "Job Changes Detected!" - Something changed in the job listings
- **Errors**: "Job Monitor Error" - Technical issues occurred

## Troubleshooting

### Selenium Issues
- Make sure ChromeDriver version matches your Chrome browser version
- Ensure ChromeDriver is in your system PATH
- Try running with `headless=False` to see what's happening

### Telegram Issues
- Verify you've sent a message to your bot first
- Check that your bot token and chat ID are correct
- Use the test script to diagnose connection issues

### Website Changes
- The website structure may change, requiring updates to the scraping logic
- Check the browser console for JavaScript errors
- Verify the CSS selectors are still correct

## Customization

### Change Check Interval
Modify the `check_interval_hours` parameter in the monitoring function:
```python
monitor_jobs_continuously(BOT_TOKEN, CHAT_ID, WEBSITE_URL, check_interval_hours=2)
```

### Modify Job Criteria
Edit the job extraction logic in `extract_job_data()` to focus on specific job types or locations.

### Add More Notification Details
Modify the `format_telegram_message()` function to include more specific information about what changed.

## License

This project is for educational and personal use only. Please respect the website's terms of service and robots.txt when scraping.

## Disclaimer

This tool is provided as-is. The authors are not responsible for any issues that may arise from its use. Always check the target website's terms of service before scraping.
