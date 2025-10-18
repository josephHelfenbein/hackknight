"""
Technical Indicators - Calculate common trading indicators
Implements EMA, RSI, and MACD calculations
"""

import numpy as np
from typing import Dict


def calculate_ema(prices: np.ndarray, period: int) -> float:
    """
    Calculate Exponential Moving Average
    
    Args:
        prices: Array of price values (oldest to newest)
        period: Number of periods for EMA (e.g., 20, 50)
    
    Returns:
        Current EMA value
    """
    if len(prices) < period:
        # Not enough data, return simple average
        return float(np.mean(prices))
    
    # EMA calculation
    # EMA = (Price_today * K) + (EMA_yesterday * (1 - K))
    # where K = 2 / (period + 1)
    
    prices = np.array(prices, dtype=float)
    
    # Start with SMA for the first EMA value
    ema = np.mean(prices[:period])
    
    # Smoothing factor
    k = 2 / (period + 1)
    
    # Calculate EMA for remaining prices
    for price in prices[period:]:
        ema = (price * k) + (ema * (1 - k))
    
    return round(float(ema), 2)


def calculate_rsi(prices: np.ndarray, period: int = 14) -> float:
    """
    Calculate Relative Strength Index
    
    Args:
        prices: Array of price values (oldest to newest)
        period: Number of periods for RSI (typically 14)
    
    Returns:
        Current RSI value (0-100)
    """
    if len(prices) < period + 1:
        return 50.0  # Neutral RSI if not enough data
    
    prices = np.array(prices, dtype=float)
    
    # Calculate price changes
    deltas = np.diff(prices)
    
    # Separate gains and losses
    gains = np.where(deltas > 0, deltas, 0)
    losses = np.where(deltas < 0, -deltas, 0)
    
    # Calculate average gains and losses
    avg_gain = np.mean(gains[:period])
    avg_loss = np.mean(losses[:period])
    
    # Calculate subsequent values using smoothed averages
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    
    # Avoid division by zero
    if avg_loss == 0:
        return 100.0
    
    # Calculate RS and RSI
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return round(float(rsi), 1)


def calculate_macd(prices: np.ndarray, 
                   fast_period: int = 12, 
                   slow_period: int = 26, 
                   signal_period: int = 9) -> Dict[str, float]:
    """
    Calculate MACD (Moving Average Convergence Divergence)
    
    Args:
        prices: Array of price values (oldest to newest)
        fast_period: Fast EMA period (default 12)
        slow_period: Slow EMA period (default 26)
        signal_period: Signal line EMA period (default 9)
    
    Returns:
        Dict with 'value' (MACD line), 'signal' (signal line), 'histogram'
    """
    if len(prices) < slow_period + signal_period:
        # Not enough data for MACD
        return {
            "value": 0.0,
            "signal": 0.0,
            "histogram": 0.0
        }
    
    prices = np.array(prices, dtype=float)
    
    # Calculate fast and slow EMAs
    fast_ema = _calculate_ema_series(prices, fast_period)
    slow_ema = _calculate_ema_series(prices, slow_period)
    
    # MACD line = Fast EMA - Slow EMA
    macd_line = fast_ema - slow_ema
    
    # Signal line = EMA of MACD line
    signal_line = _calculate_ema_series(macd_line, signal_period)
    
    # Histogram = MACD line - Signal line
    histogram = macd_line - signal_line
    
    # Return the most recent values
    return {
        "value": round(float(macd_line[-1]), 2),
        "signal": round(float(signal_line[-1]), 2),
        "histogram": round(float(histogram[-1]), 2)
    }


def _calculate_ema_series(prices: np.ndarray, period: int) -> np.ndarray:
    """
    Calculate EMA series for all prices (helper function for MACD)
    
    Args:
        prices: Array of price values
        period: EMA period
    
    Returns:
        Array of EMA values
    """
    prices = np.array(prices, dtype=float)
    
    # Smoothing factor
    k = 2 / (period + 1)
    
    # Initialize EMA array
    ema = np.zeros(len(prices))
    
    # Start with SMA
    ema[period - 1] = np.mean(prices[:period])
    
    # Calculate EMA for remaining prices
    for i in range(period, len(prices)):
        ema[i] = (prices[i] * k) + (ema[i - 1] * (1 - k))
    
    return ema


# Command-line testing
if __name__ == "__main__":
    import json
    
    # Test data: AAPL closing prices (sample)
    test_prices = np.array([
        170.0, 171.5, 170.8, 172.3, 173.1, 172.5, 174.0, 175.2, 174.8,
        176.0, 175.5, 177.0, 176.8, 178.5, 177.9, 179.0, 178.5, 180.2,
        179.8, 181.0, 180.5, 182.3, 181.8, 183.0, 182.5, 184.2, 183.8,
        185.0, 184.5, 186.0, 185.5, 187.2, 186.8, 188.0, 187.5, 189.0,
        188.5, 190.2, 189.8, 191.0, 190.5, 192.3, 191.8, 193.0, 192.5,
        194.2, 193.8, 195.0, 194.5, 196.0
    ])
    
    print("Testing Technical Indicators")
    print("=" * 50)
    
    # Test EMA
    print("\nEMA-20:")
    ema_20 = calculate_ema(test_prices, 20)
    print(f"  Value: ${ema_20}")
    
    print("\nEMA-50:")
    ema_50 = calculate_ema(test_prices, 50)
    print(f"  Value: ${ema_50}")
    
    # Test RSI
    print("\nRSI-14:")
    rsi = calculate_rsi(test_prices, 14)
    print(f"  Value: {rsi}")
    print(f"  Signal: {'Overbought' if rsi > 70 else 'Oversold' if rsi < 30 else 'Neutral'}")
    
    # Test MACD
    print("\nMACD:")
    macd = calculate_macd(test_prices)
    print(json.dumps(macd, indent=2))
    print(f"  Signal: {'Bullish' if macd['histogram'] > 0 else 'Bearish'}")
    
    print("\n" + "=" * 50)
    print("All tests completed!")

