# Cursor Usage Checker

This script fetches your Cursor AI usage information from the billing dashboard using a headless browser to handle dynamic content generation.

## Usage

1. Export your browser cookies to `cookies.txt` in Netscape format
2. Run the script: `uv run main.py` or `make run`, or install via `make add-zsh-alias` and run `cursor-usage`

## Requirements

- [uv](https://github.com/astral-sh/uv) - Fast Python package installer
- Google Chrome or Chromium browser
- Valid `cookies.txt` file with authentication cookies for cursor.com

The script uses uv's embedded metadata to automatically manage all dependencies.

## Cookies Format

The `cookies.txt` file should be in Netscape format. You can export it from your browser's developer tools or use browser extensions like "Export Cookies" for Chrome/Firefox.

Example cookies.txt format:

```
# Netscape HTTP Cookie File
.cursor.com TRUE / FALSE 1704067200 auth_token your_auth_token_here
```

## Output

The script will output the "Total" usage information from your Cursor billing dashboard, similar to:

```
Total
53,7 млн
8,37 $
Included
```

This includes:

- Total usage amount
- Cost information
- Billing status

## How it works

The script uses uv's embedded metadata feature:

1. Dependencies are declared inline in the script header
2. `uv run` automatically creates a temporary virtual environment
3. Installs the correct Python version and all dependencies
4. Runs the script with all dependencies available
5. Uses Selenium with headless Chrome to:
   - Load your authentication cookies
   - Navigate to the Cursor billing dashboard
   - Wait for the dynamic content to load
   - Extract the Total usage information from the page
6. Displays the results

This approach handles modern web applications that generate content dynamically with JavaScript.

## Adding Dependencies

To add new dependencies to the script:

```bash
uv add package-name --script fetch_cursor.py
```

This will automatically update the embedded metadata in the script.
