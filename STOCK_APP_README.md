# Stock Analysis Web App

A browser-based stock analysis application that uses free APIs to gather and visualize historical stock market data.

## Features

- **Real-time Stock Data**: Fetch historical stock prices using Alpha Vantage API
- **Interactive Charts**: Visualize price movements and trading volumes with Chart.js
- **Technical Analysis**: View 7-day and 30-day moving averages
- **Key Metrics**: Track current price, period highs/lows, and trading volumes
- **Multiple Time Ranges**: Analyze daily, weekly, or monthly data
- **Responsive Design**: Works on desktop and mobile devices
- **Local Storage**: API key is saved securely in your browser

## How to Use

### 1. Get a Free API Key

1. Visit [Alpha Vantage](https://www.alphavantage.co/support/#api-key)
2. Enter your email to receive a free API key
3. Copy the API key provided

### 2. Open the App

Simply open `stock-analysis.html` in your web browser (Chrome, Firefox, Safari, or Edge).

### 3. Configure Your API Key

1. Paste your Alpha Vantage API key in the "API Key Setup" section
2. Click "Save API Key" - it will be stored locally in your browser
3. You only need to do this once

### 4. Analyze Stocks

1. Enter a stock symbol (e.g., AAPL, MSFT, GOOGL, TSLA)
2. Select a time range (Daily, Weekly, or Monthly)
3. Click "Analyze" or press Enter
4. View the charts and metrics

## API Limitations

**Free Tier (Alpha Vantage):**
- 25 API requests per day
- 5 requests per minute
- No credit card required

## Supported Stock Symbols

The app works with any valid stock symbol from:
- US Stock Markets (NYSE, NASDAQ)
- Major international exchanges

**Popular Examples:**
- AAPL (Apple)
- MSFT (Microsoft)
- GOOGL (Google)
- AMZN (Amazon)
- TSLA (Tesla)
- META (Meta/Facebook)
- NVDA (Nvidia)

## Metrics Explained

- **Current Price**: Latest closing price
- **Period High/Low**: Highest and lowest prices in the selected time range
- **Average Volume**: Mean trading volume over the period
- **7-Day MA**: 7-day moving average (short-term trend)
- **30-Day MA**: 30-day moving average (long-term trend)

## Troubleshooting

**"Invalid stock symbol"**
- Check the symbol spelling
- Try searching online for the correct ticker symbol

**"API rate limit reached"**
- Wait 1 minute before making another request
- Free tier allows 5 requests per minute

**"No data received"**
- Verify your API key is correct
- Check your internet connection
- Some symbols may not be available

## Technical Details

**Technologies Used:**
- HTML5, CSS3, JavaScript (ES6+)
- Chart.js for data visualization
- Alpha Vantage API for stock data
- Local Storage API for key management

**Browser Requirements:**
- Modern browser with JavaScript enabled
- Internet connection for API requests
- Local Storage support

## Privacy & Security

- Your API key is stored locally in your browser only
- No data is sent to any third-party servers except Alpha Vantage
- The app runs entirely in your browser (client-side)
- No server-side components or databases

## Future Enhancements (Optional)

- Compare multiple stocks side-by-side
- Export data to CSV
- Additional technical indicators (RSI, MACD, Bollinger Bands)
- Save favorite stocks
- Price alerts
- Dark mode

## License

Free to use and modify for personal or educational purposes.
