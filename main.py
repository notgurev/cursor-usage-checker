# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "selenium",
#     "webdriver-manager",
# ]
# ///

"""
Cursor Usage Checker - Standalone Python Script

This script fetches your Cursor AI usage information from the billing dashboard
using Selenium with headless Chrome to handle dynamic content.
"""

import sys
import os
import argparse
import subprocess
import time
import contextlib
import logging
import glob
from io import StringIO
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# Suppress Selenium logging
logging.getLogger('selenium').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
logging.getLogger('WDM').setLevel(logging.CRITICAL)


def find_latest_cookies_file():
    """Find the most recent cookies file matching *cookies*.txt pattern"""
    # Get the directory where main.py is located
    script_dir = os.path.dirname(os.path.abspath(__file__))
    # Search in the script directory
    pattern = os.path.join(script_dir, '*cookies*.txt')
    matching_files = glob.glob(pattern)
    
    if not matching_files:
        return None
    
    # Return the file with the most recent modification time
    return max(matching_files, key=os.path.getmtime)


def find_chrome_path():
    """Find Chrome browser executable path"""
    possible_paths = [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',  # macOS
        '/usr/bin/google-chrome',  # Linux
        '/usr/bin/chromium-browser',  # Linux
        'google-chrome',  # PATH
        'chromium-browser',  # PATH
        'chrome',  # PATH
    ]

    for path in possible_paths:
        if os.path.exists(path) or subprocess.run(['which', path],
                                                capture_output=True).returncode == 0:
            return path

    return None


def load_cookies(driver, cookies_file):
    """Load cookies from Netscape format file"""
    if not os.path.exists(cookies_file):
        print(f"Error: {cookies_file} not found")
        sys.exit(1)

    with open(cookies_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                parts = line.split('\t')
                if len(parts) >= 7:
                    cookie = {
                        'domain': parts[0],
                        'httpOnly': parts[1] == 'TRUE',
                        'path': parts[2],
                        'secure': parts[3] == 'TRUE',
                        'expiry': int(float(parts[4])) if parts[4] and parts[4] != '0' else None,
                        'name': parts[5],
                        'value': parts[6]
                    }
                    try:
                        # Suppress stderr to avoid stacktrace output
                        with contextlib.redirect_stderr(StringIO()):
                            driver.add_cookie(cookie)
                    except Exception:
                        # Silently skip invalid cookies (like session cookies with expiry=0)
                        pass


def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Fetch Cursor AI usage information from the billing dashboard'
    )
    parser.add_argument(
        '--cookies',
        type=str,
        default=None,
        help='Path to cookies file (default: auto-detect most recent *cookies*.txt file)'
    )
    args = parser.parse_args()
    
    # If cookies file not specified, find the most recent one
    if args.cookies:
        cookies_file = args.cookies
    else:
        cookies_file = find_latest_cookies_file()
        if not cookies_file:
            print("Error: No cookies file found matching pattern *cookies*.txt", file=sys.stderr)
            sys.exit(1)
        print(f"Using cookies file: {cookies_file}", file=sys.stderr)
    
    # Check if cookies file exists
    if not os.path.exists(cookies_file):
        print(f"Error: {cookies_file} not found", file=sys.stderr)
        sys.exit(1)

    # Find Chrome
    chrome_path = find_chrome_path()
    if not chrome_path:
        print("Error: Chrome or Chromium browser is required but not found")
        print("Please install Google Chrome or Chromium browser")
        sys.exit(1)

    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--log-level=3')  # Suppress Chrome logs
    chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
    chrome_options.binary_location = chrome_path

    driver = None
    try:
        # Suppress ChromeDriverManager output
        with contextlib.redirect_stderr(StringIO()):
            service = Service(ChromeDriverManager().install())
            service.log_path = os.devnull  # Suppress chromedriver logs
        
        # Suppress Selenium warnings during driver initialization
        with contextlib.redirect_stderr(StringIO()):
            driver = webdriver.Chrome(service=service, options=chrome_options)

        # Navigate to cursor.com first
        driver.get('https://cursor.com')

        # Load cookies
        load_cookies(driver, cookies_file)

        # Navigate to billing page
        driver.get('https://cursor.com/dashboard?tab=billing')

        # Wait for the page to load and content to appear
        time.sleep(5)

        # Check if we're still on the correct page (might be redirected if cookies are invalid)
        current_url = driver.current_url
        
        # Check for signs that we're not authenticated
        if 'login' in current_url or 'sign-in' in current_url or 'signin' in current_url:
            print("Error: Redirected to login page. Cookies may be expired or invalid.", file=sys.stderr)
            print(f"Warning: Возможно, куки устарели. Обновите файл {cookies_file} и попробуйте снова.", file=sys.stderr)
            sys.exit(1)

        # Extract usage data
        try:
            # Find the table containing 'Item' in headers
            try:
                table = driver.find_element(By.XPATH, "//table[.//th[contains(text(), 'Item')]]")
            except:
                # Fallback to finding any table if the specific header isn't found exactly as expected
                try:
                    table = driver.find_element(By.TAG_NAME, "table")
                except Exception as e:
                    print("Error: Could not find usage table on the page", file=sys.stderr)
                    print(f"Warning: Возможно, куки устарели или страница изменилась. Обновите файл {cookies_file} и попробуйте снова.", file=sys.stderr)
                    sys.exit(1)

            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")
            
            if not rows:
                print("Error: Could not find usage table rows", file=sys.stderr)
                print(f"Warning: Возможно, куки устарели. Обновите файл {cookies_file} и попробуйте снова.", file=sys.stderr)
                sys.exit(1)

            print(f"{'Item':<30} {'Tokens':<25} {'Cost':<20}")
            print("-" * 75)

            found_data = False
            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) >= 3:
                    found_data = True
                    # Extract text and clean up newlines
                    item = cells[0].text.strip().replace('\n', ' ')
                    tokens = cells[1].text.strip().replace('\n', ' ')
                    cost = cells[2].text.strip().replace('\n', ' ')
                    
                    # Highlight Total row's Cost cell with bold, make other rows dim
                    if 'Total' in item:
                        bold_start = '\033[1m'
                        bold_end = '\033[0m'
                        cost_formatted = f"{bold_start}{cost}{bold_end}"
                        print(f"{item:<30} {tokens:<25} {cost_formatted:<20}")
                    else:
                        dim_start = '\033[2m'
                        dim_end = '\033[0m'
                        print(f"{dim_start}{item:<30} {tokens:<25} {cost:<20}{dim_end}")
            
            if not found_data:
                print("Error: Found table rows but could not extract cells", file=sys.stderr)
                print(f"Warning: Возможно, куки устарели или структура страницы изменилась. Обновите файл {cookies_file} и попробуйте снова.", file=sys.stderr)
                sys.exit(1)

        except Exception as e:
            print(f"Error extracting data: {e}", file=sys.stderr)
            print(f"Warning: Возможно, куки устарели. Обновите файл {cookies_file} и попробуйте снова.", file=sys.stderr)
            sys.exit(1)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    main()

