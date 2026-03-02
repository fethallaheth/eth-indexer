import streamlit as st
import sqlite3
import pandas as pd
import time
import os
from web3 import Web3
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="Ethereum Uniswap V3 Indexer",
    page_icon="🔗",
    layout="wide"
)

# ============= CONFIG =============
RPC_URLS = [
    "https://eth.llamarpc.com",
    "https://rpc.ankr.com/eth",
    "https://ethereum.publicnode.com",
]

POOL_ADDRESSES = [
    ("0x88e6A0c2ddd26FEEb64F039a2c41296fcb3f5640", "USDC/WETH 0.05%"),
    ("0x8ad599c3a0ff1de082011efddc58f1908eb6e6d8", "USDC/WETH 0.3%"),
    ("0x11b815efB8f581194ae79006d24E0d814B7697F6", "USDT/WETH 0.05%"),
    ("0x3416cF6C708Da44DB2624D63ea0AAef7113527C6", "USDC/USDT 0.01%"),
    ("0xCBCdF9626bC03E24f779434178A73a0B4bad62eD", "WBTC/WETH 0.3%"),
    ("0x99ac8cA7087fA4A2A1FB6357269965A2014ABc35", "WBTC/USDC 0.3%"),
    ("0x9Db9e0e53058C89e5B94e29621a205198648425B", "WBTC/USDT 0.3%"),
]

SWAP_ABI = {
    "anonymous": False,
    "inputs": [
        {"indexed": True, "name": "sender", "type": "address"},
        {"indexed": True, "name": "recipient", "type": "address"},
        {"indexed": False, "name": "amount0", "type": "int256"},
        {"indexed": False, "name": "amount1", "type": "int256"},
        {"indexed": False, "name": "sqrtPriceX96", "type": "uint160"},
        {"indexed": False, "name": "liquidity", "type": "uint128"},
        {"indexed": False, "name": "tick", "type": "int24"}
    ],
    "name": "Swap",
    "type": "event"
}

POOL_ABI = [
    {"inputs": [], "name": "token0", "outputs": [{"internalType": "address", "name": "", "type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "token1", "outputs": [{"internalType": "address", "name": "", "type": "address"}], "stateMutability": "view", "type": "function"}
]

ERC20_ABI = [
    {"inputs": [], "name": "decimals", "outputs": [{"internalType": "uint8", "name": "", "type": "uint8"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "symbol", "outputs": [{"internalType": "string", "name": "", "type": "string"}], "stateMutability": "view", "type": "function"}
]


# ============= FUNCTIONS =============
def get_w3():
    """Get a working Web3 connection."""
    for url in RPC_URLS:
        try:
            w3 = Web3(Web3.HTTPProvider(url, request_kwargs={'timeout': 30}))
            if w3.is_connected():
                return w3
        except:
            continue
    return None


@st.cache_resource(ttl=3600)
def get_pool_info(_w3, pool_address):
    """Get pool token info with caching."""
    try:
        pool = _w3.eth.contract(address=pool_address, abi=POOL_ABI)
        token0_addr = pool.functions.token0().call()
        token1_addr = pool.functions.token1().call()

        token0 = _w3.eth.contract(address=token0_addr, abi=ERC20_ABI)
        token1 = _w3.eth.contract(address=token1_addr, abi=ERC20_ABI)

        return {
            'token0_symbol': token0.functions.symbol().call(),
            'token1_symbol': token1.functions.symbol().call(),
            'token0_decimals': token0.functions.decimals().call(),
            'token1_decimals': token1.functions.decimals().call(),
        }
    except:
        return None


def fetch_recent_swaps(w3, pool_address, pool_info, blocks_back=2000):
    """Fetch recent swaps for a pool."""
    try:
        latest = w3.eth.block_number
        from_block = latest - blocks_back
        swap_sig = w3.keccak(text="Swap(address,address,int256,int256,uint160,uint128,int24)")

        contract = w3.eth.contract(address=pool_address, abi=[SWAP_ABI])

        raw_logs = w3.eth.get_logs({
            'address': pool_address,
            'fromBlock': hex(from_block),
            'toBlock': hex(latest),
            'topics': [swap_sig]
        })

        swaps = []
        for log in raw_logs:
            decoded = contract.events.Swap().process_log(log)

            amount0 = abs(decoded.args.amount0) / (10 ** pool_info['token0_decimals'])
            amount1 = abs(decoded.args.amount1) / (10 ** pool_info['token1_decimals'])

            swaps.append({
                'pool_address': pool_address,
                'block_number': log['blockNumber'],
                'tx_hash': log['transactionHash'].hex(),
                'sender': decoded.args.sender,
                'recipient': decoded.args.recipient,
                'amount0': amount0,
                'amount1': amount1,
                'token0_symbol': pool_info['token0_symbol'],
                'token1_symbol': pool_info['token1_symbol'],
            })

        return swaps
    except Exception as e:
        st.error(f"Error fetching swaps: {str(e)[:100]}")
        return []


# ============= MAIN UI =============
st.title("🔗 Ethereum Uniswap V3 Indexer")
st.markdown("Live swap events from top Uniswap V3 pools")

# Add refresh button
col1, col2 = st.columns([3, 1])
with col2:
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# Get Web3 connection
w3 = get_w3()
if not w3:
    st.error("❌ Failed to connect to Ethereum RPC. Please try again later.")
    st.stop()

# Show current block
latest_block = w3.eth.block_number
col1.metric("Current Block", f"{latest_block:,}")

st.markdown("---")

# Fetch data for all pools
st.subheader("📊 Recent Swaps (Last 2,000 Blocks)")

with st.spinner("Fetching swap events..."):
    all_swaps = []
    pool_names = {}

    for pool_addr, pool_name in POOL_ADDRESSES:
        pool_names[pool_addr] = pool_name
        pool_info = get_pool_info(w3, Web3.to_checksum_address(pool_addr))

        if pool_info:
            swaps = fetch_recent_swaps(w3, Web3.to_checksum_address(pool_addr), pool_info, blocks_back=2000)
            all_swaps.extend(swaps)

    # Sort by block number
    all_swaps.sort(key=lambda x: x['block_number'], reverse=True)

if all_swaps:
    st.success(f"✅ Found {len(all_swaps):,} recent swaps")

    # Create DataFrame
    df = pd.DataFrame(all_swaps)
    df['Pool'] = df['pool_address'].map(pool_names)
    df['Tx Hash'] = df['tx_hash'].str[:10] + '...'
    df['Sender'] = df['sender'].str[:10] + '...'
    df['Amount0'] = df['amount0'].apply(lambda x: f"{x:.4f}")
    df['Amount1'] = df['amount1'].apply(lambda x: f"${x:.2f}" if df['token1_symbol'].iloc[0] in ['USDC', 'USDT'] else f"{x:.4f}")

    display_df = df[['Pool', 'block_number', 'Tx Hash', 'Sender', 'token0_symbol', 'Amount0', 'token1_symbol', 'Amount1']]
    display_df.columns = ['Pool', 'Block', 'Tx Hash', 'Sender', 'Token0', 'Amount0', 'Token1', 'Amount1']

    st.dataframe(display_df.head(100), width='stretch', hide_index=True)

    # Pool stats
    st.markdown("---")
    st.subheader("🏆 Pool Stats (Last 2,000 Blocks)")

    pool_stats = df.groupby('Pool').agg({
        'block_number': 'count',
        'amount1': 'sum'
    }).reset_index()
    pool_stats.columns = ['Pool', 'Swaps', 'Volume']
    pool_stats['Volume'] = pool_stats['Volume'].apply(lambda x: f"${x:,.0f}")
    pool_stats = pool_stats.sort_values('Swaps', ascending=False)

    st.dataframe(pool_stats, width='stretch', hide_index=True)
else:
    st.info("No swaps found. Click Refresh to try again.")

# Auto-refresh every 30 seconds
st.markdown("---")
st.caption("Auto-refreshes every 30 seconds | Data from last ~2,000 blocks (~6.5 hours)")
time.sleep(30)
st.rerun()
