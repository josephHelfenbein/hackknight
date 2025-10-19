"""
Sentiment Analysis - Analyzes sentiment of news headlines
Simple keyword-based approach for trading signals
"""

from typing import List


def analyze_sentiment(headlines: List[str]) -> float:
    """
    Analyze sentiment of news headlines using keyword matching
    
    Args:
        headlines: List of headline strings
    
    Returns:
        Sentiment score from -1.0 (very bearish) to 1.0 (very bullish)
    """
    if not headlines:
        return 0.0
    
    # Define positive (bullish) keywords
    positive_keywords = [
        "surge", "rally", "beat", "upgrade", "bullish", "gains", "gain",
        "rise", "rises", "rising", "soar", "soars", "jump", "jumps",
        "strong", "strength", "growth", "record", "high", "higher",
        "boost", "boosts", "positive", "optimistic", "confidence",
        "outperform", "exceeds", "exceeding", "momentum", "buyback"
    ]
    
    # Define negative (bearish) keywords
    negative_keywords = [
        "drop", "drops", "fall", "falls", "falling", "miss", "misses",
        "downgrade", "bearish", "losses", "loss", "decline", "declines",
        "plunge", "plunges", "weak", "weakness", "concern", "concerns",
        "worried", "worry", "risk", "risks", "slide", "slides",
        "underperform", "disappoints", "below", "cut", "cuts"
    ]
    
    total_score = 0.0
    headline_count = 0
    
    for headline in headlines:
        headline_lower = headline.lower()
        headline_score = 0
        
        # Count positive keywords
        for keyword in positive_keywords:
            if keyword in headline_lower:
                headline_score += 1
        
        # Count negative keywords
        for keyword in negative_keywords:
            if keyword in headline_lower:
                headline_score -= 1
        
        # Only count headlines that have sentiment signals
        if headline_score != 0:
            headline_count += 1
            total_score += headline_score
    
    # Calculate average sentiment
    if headline_count == 0:
        return 0.0  # Neutral if no sentiment keywords found
    
    # Normalize to -1.0 to 1.0 range
    # Most headlines have 1-3 keywords, so we divide by 3 to normalize
    avg_score = total_score / headline_count
    normalized_score = max(-1.0, min(1.0, avg_score / 3.0))
    
    return round(normalized_score, 2)


def get_sentiment_label(score: float) -> str:
    """
    Convert sentiment score to human-readable label
    
    Args:
        score: Sentiment score from -1.0 to 1.0
    
    Returns:
        Label describing the sentiment
    """
    if score >= 0.6:
        return "Very Bullish"
    elif score >= 0.3:
        return "Bullish"
    elif score >= 0.1:
        return "Slightly Bullish"
    elif score <= -0.6:
        return "Very Bearish"
    elif score <= -0.3:
        return "Bearish"
    elif score <= -0.1:
        return "Slightly Bearish"
    else:
        return "Neutral"


# Command-line testing
if __name__ == "__main__":
    print("Testing Sentiment Analysis")
    print("=" * 60)
    
    # Test Case 1: Bullish headlines
    print("\nTest 1: Bullish Headlines")
    bullish_headlines = [
        "Apple stock surges on strong earnings beat",
        "AAPL gains momentum as analysts upgrade targets",
        "Record iPhone sales drive Apple stock to new high"
    ]
    score = analyze_sentiment(bullish_headlines)
    print(f"Headlines: {bullish_headlines}")
    print(f"Score: {score}")
    print(f"Label: {get_sentiment_label(score)}")
    
    # Test Case 2: Bearish headlines
    print("\nTest 2: Bearish Headlines")
    bearish_headlines = [
        "Tesla stock plunges on disappointing delivery numbers",
        "TSLA falls as analysts downgrade amid concerns",
        "Weak demand causes Tesla shares to drop"
    ]
    score = analyze_sentiment(bearish_headlines)
    print(f"Headlines: {bearish_headlines}")
    print(f"Score: {score}")
    print(f"Label: {get_sentiment_label(score)}")
    
    # Test Case 3: Mixed headlines
    print("\nTest 3: Mixed Headlines")
    mixed_headlines = [
        "Nvidia beats expectations but guidance disappoints",
        "NVDA stock rises despite market concerns",
        "Strong GPU sales offset by AI chip shortages"
    ]
    score = analyze_sentiment(mixed_headlines)
    print(f"Headlines: {mixed_headlines}")
    print(f"Score: {score}")
    print(f"Label: {get_sentiment_label(score)}")
    
    # Test Case 4: Neutral headlines (no keywords)
    print("\nTest 4: Neutral Headlines")
    neutral_headlines = [
        "Apple announces new product event date",
        "AAPL schedules quarterly earnings call",
        "Company releases statement on operations"
    ]
    score = analyze_sentiment(neutral_headlines)
    print(f"Headlines: {neutral_headlines}")
    print(f"Score: {score}")
    print(f"Label: {get_sentiment_label(score)}")
    
    # Test Case 5: Empty list
    print("\nTest 5: Empty Headlines")
    score = analyze_sentiment([])
    print(f"Score: {score}")
    print(f"Label: {get_sentiment_label(score)}")
    
    print("\n" + "=" * 60)
    print("All sentiment tests completed!")

