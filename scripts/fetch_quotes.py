import pandas as pd
from bitmex import bitmex
from datetime import datetime, timedelta
import time
from tqdm import tqdm
import os

def fetch_quotes(symbol="AAPLUSDT", days=1):
    client = bitmex(test=False)
    
    # We will fetch data starting from exactly 'days' ago
    now = datetime.utcnow()
    start_time = now - timedelta(days=days)
    
    all_quotes = []
    
    print(f"Fetching Quote data (OrderBook L1: Bid & Ask) for {symbol}")
    print(f"From {start_time.date()} to {now.date()}")
    
    batch_size = 500  # Max for quotes
    current_time = start_time
    
    # Max loop limit to prevent infinite runaways 
    # (BitMEX quotes can be high frequency, 1 day could have many quotes)
    for i in tqdm(range(200)):
        try:
            time.sleep(1.2)  # Respect rate limit
            data = client.Quote.Quote_get(
                symbol=symbol, 
                count=batch_size, 
                startTime=current_time,
                reverse=False
            ).result()[0]
            
            if not data:
                break
                
            all_quotes.extend(data)
            
            last_timestamp = data[-1]['timestamp']
            if last_timestamp >= now.replace(tzinfo=last_timestamp.tzinfo):
                break
                
            # Add 1 millisecond so we don't query the exact same timestamp again
            current_time = last_timestamp + timedelta(milliseconds=1)
            
        except Exception as e:
            print(f"Stopped due to error at {current_time}: {e}")
            break

    df = pd.DataFrame(all_quotes)
    if not df.empty:
        # Drop irrelevant columns or keep only price & size
        # Columns usually: timestamp, symbol, bidSize, bidPrice, askPrice, askSize
        df.drop_duplicates(subset=['timestamp'], inplace=True)
        df.set_index('timestamp', inplace=True)
        
        # Ensure our data folder exists
        os.makedirs("data/raw", exist_ok=True)
        filename = f"data/raw/{symbol}_quotes_last_{days}d.csv"
        df.to_csv(filename)
        print(f"Successfully saved {len(df)} quote snapshots to {filename}")
    else:
        print("No quotes found for this period.")

if __name__ == "__main__":
    fetch_quotes("AAPLUSDT", days=1)
