import os
import time
import math
import pandas as pd
from datetime import timedelta
from bitmex import bitmex
from dotenv import load_dotenv
from tqdm import tqdm

# Load environment variables (API credentials)
load_dotenv()

# Initialize BitMEX client from the PUBLIC endpoint (no API keys required!)
# Test=False connects to live BitMEX. 
client = bitmex(test=False)

def get_historical_data(symbol="AAPLUSDT", bin_size='1d'):
    """
    Fetches all historical OHLCV (bucketed trade) price data for a given symbol.
    Bin sizes can be '1m', '5m', '1h', '1d'.
    """
    print(f"Initializing fetch for {symbol} on {bin_size} timeframe...")
    
    # 1. Get the Oldest Data Point (first trade ever recorded for this symbol)
    try:
        oldest_data = client.Trade.Trade_getBucketed(
            symbol=symbol, binSize=bin_size, count=1, reverse=False
        ).result()[0]
    except Exception as e:
        print(f"Error fetching oldest point. Is '{symbol}' correct? API Error: {e}")
        return None
        
    if not oldest_data:
        print(f"No data returned for {symbol}.")
        return None
        
    oldest_point = oldest_data[0]['timestamp']
    
    # 2. Get the Newest Data Point (most recent trade)
    newest_data = client.Trade.Trade_getBucketed(
        symbol=symbol, binSize=bin_size, count=1, reverse=True
    ).result()[0]
    newest_point = newest_data[0]['timestamp']

    # Configuration for loop
    binsizes = {"1m": 1, "5m": 5, "1h": 60, "1d": 1440}
    batch_size = 750 # Max possible for BitMEX
    delta_min = (newest_point - oldest_point).total_seconds() / 60
    
    # Estimate total rounds to prevent infinite loops
    available_data = math.ceil(delta_min / binsizes[bin_size])
    rounds = math.ceil(available_data / batch_size)
    
    all_data = []

    print(f"Time range: {oldest_point} -> {newest_point}")
    print(f"Estimated points: {available_data}. Total API calls: {rounds}.")
    
    if rounds > 0:
        for round_num in tqdm(range(rounds + 1)):
            time.sleep(1.2)  # Generous sleep to prevent HTTP 429 limits
            
            # Calculate what time we should fetch from next
            new_time = oldest_point + timedelta(minutes=round_num * batch_size * binsizes[bin_size])
            
            if new_time > newest_point:
                break # We've fetched everything
                
            try:
                # Fetch maximum elements starting from `new_time`
                data = client.Trade.Trade_getBucketed(
                    symbol=symbol, 
                    binSize=bin_size, 
                    count=batch_size, 
                    startTime=new_time
                ).result()[0]
                
                if not data:
                    # Avoid getting stuck if API starts returning empty
                    break
                    
                all_data.extend(data)
            except Exception as e:
                print(f"Stopped due to error at {new_time}: {e}")
                # Note: For HTTP 429 you could also add logic to parse the the 
                # Retry-After headers, but sleep(1.2s) heavily mitigates this anyways.
                break

    print("Formatting DataFrame...")
    df = pd.DataFrame(all_data)
    
    if not df.empty:
        # Prevent any duplicate overlapping points
        df.drop_duplicates(subset=['timestamp'], inplace=True)
        # Use our timestamps to easily index our data
        df.set_index('timestamp', inplace=True)
        # Re-sort to guarantee oldest->newest flow
        df.sort_index(inplace=True)
        
        filename = f"{symbol}_{bin_size}.csv"
        df.to_csv(filename)
        print(f"Successfully saved {len(df)} records of {symbol} to {filename}")
        
    return df

if __name__ == "__main__":
    # You can change bin_size to '1m', '5m', '1h', or '1d'
    # E.g., '1m' is much more granular but takes much longer to download!
    symbol_to_fetch = "AAPLUSDT"
    
    # Let's fetch 1-hour candles as a start
    df = get_historical_data(symbol=symbol_to_fetch, bin_size='1h')
    
    if df is not None:
         print(df.tail(5)) # Let's show the final 5 lines!
