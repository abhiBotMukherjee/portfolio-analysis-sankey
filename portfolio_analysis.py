import pandas as pd
import requests
from datetime import datetime, timedelta
import jwt

def read_portfolio(file_path='portfolio.csv'):
    """
    Read portfolio data from a CSV file.
    
    Args:
        file_path (str): Path to the portfolio.csv file
        
    Returns:
        pd.DataFrame: Portfolio data
    """
    df = pd.read_csv(file_path)
    return df

def make_api_call(api_url, secret_key, algorithm='HS256', payload=None):
    """
    Make an API call with JWT token authentication.
    
    Args:
        api_url (str): The API endpoint URL
        secret_key (str): Secret key for JWT signing
        algorithm (str): JWT algorithm to use
        payload (dict): Custom payload data for the token
        
    Returns:
        dict: API response as JSON
    """
    if payload is None:
        payload = {}
    
    payload.setdefault('exp', datetime.utcnow() + timedelta(hours=1))
    payload.setdefault('iat', datetime.utcnow())
    
    token = jwt.encode(payload, secret_key, algorithm=algorithm)
    headers = {'Authorization': f'Bearer {token}'}
    
    response = requests.get(api_url, headers=headers)
    response.raise_for_status()
    
    return response.json()

def main():
    # Example usage
    portfolio_df = read_portfolio('test_portfolio.csv')
    print("Portfolio Data:")
    print(portfolio_df)
    

if __name__ == '__main__':
    main()