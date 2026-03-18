import pandas as pd
from bitmex import bitmex
import os

def fetch_funding(symbol="AAPLUSDT"):
    client = bitmex(test=False)
    
    print(f"Fetching historical funding rates for {symbol}")
    
    all_funding = []
    
    try:
        # TradFi perpetual contracts might have daily or 8h funding
        # Because we only need historically a few months of funding, 500 epochs is plenty
        data = client.Funding.Funding_get(
            symbol=symbol, 
            count=500, 
            reverse=True
        ).result()[0]
        
        all_funding.extend(data)
    except Exception as e:
        print(f"Error fetching funding: {e}")

    df = pd.DataFrame(all_funding)
    if not df.empty:
        df.set_index('timestamp', inplace=True)
        df.sort_index(inplace=True)
        
        # Keep only relevant columns if desired, e.g., fundingRate, fundingRateDaily
        # but for safety we save all raw data to explore in notebook
        
        os.makedirs("data/raw", exist_ok=True)
        filename = f"data/raw/{symbol}_funding.csv"
        df.to_csv(filename)
        print(f"Successfully saved {len(df)} funding epochs to {filename}")
    else:
        print("No funding data found.")

if __name__ == "__main__":
    fetch_funding("AAPLUSDT")
