# 🔗 Ethereum Uniswap V3 Indexer

Live Ethereum swap event tracker for top Uniswap V3 pools.

## Features

- Real-time swap events from 7 top Uniswap V3 pools
- Displays recent swaps from the last ~2,000 blocks (~6.5 hours)
- Pool statistics showing swap counts and volumes
- Auto-refreshes every 30 seconds
- Manual refresh button available

## Tracked Pools

| Pool | Fee Tier |
|------|----------|
| USDC/WETH | 0.05% |
| USDC/WETH | 0.3% |
| USDT/WETH | 0.05% |
| USDC/USDT | 0.01% |
| WBTC/WETH | 0.3% |
| WBTC/USDC | 0.3% |
| WBTC/USDT | 0.3% |

## How It Works

The app connects to Ethereum RPC nodes and fetches `Swap` events from Uniswap V3 pool contracts. Events are decoded and displayed in real-time.

## Tech Stack

- **Streamlit** - Web UI
- **Web3.py** - Ethereum blockchain interaction
- **Pandas** - Data manipulation

## Deployment

This app is deployed on [Streamlit Community Cloud](https://streamlit.io/cloud).

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

## License

MIT
