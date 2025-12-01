import requests
from bs4 import BeautifulSoup
import re
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class ETFHandler:
    """
    Handler class for ETF composition and holdings retrieval.
    """
    
    def __init__(self, timeout=10, max_retries=2, pause=1.0):
        """
        Initialize ETFHandler with configuration parameters.
        
        Args:
            timeout (int): request timeout in seconds
            max_retries (int): number of retry attempts on failure
            pause (float): seconds to wait between retries
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.pause = pause
    
    
    def scrape_etf_holdings(self, ticker):
        """
        Scrape holdings from https://www.etf.com/{ticker}
        Uses Selenium to handle JavaScript-rendered content and click the Holdings menu.
        
        Args:
            ticker (str): ETF ticker symbol (e.g., 'SPY', 'QQQ')
            
        Returns:
            list[dict]: list of holding rows as dictionaries (column_name -> value)
                        empty list if no holdings table found or on error
        """
        url = f"https://www.etf.com/{ticker}"
        
        driver = None
        try:
            # Initialize Selenium webdriver with headless mode
            options = webdriver.ChromeOptions()
            options.add_argument("--headless")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument("user-agent=Mozilla/5.0 (compatible; ETFHoldingsScraper/1.0)")
            
            driver = webdriver.Chrome(options=options)
            driver.get(url)
            
            # Wait for and click the Holdings menu button (id: fp-menu-holdings)
            try:
                holdings_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "fp-menu-holdings"))
                )
                holdings_button.click()
                print(f"Clicked Holdings menu for {ticker}")
                
                # Wait for table to load after click
                time.sleep(2)
            except Exception as e:
                print(f"Could not click Holdings menu: {e}")
                return []
            
            # Parse the rendered HTML
            soup = BeautifulSoup(driver.page_source, "html.parser")
            
            # Find the holdings table
            table = None
            candidates = soup.find_all("table")
            for t in candidates:
                ths = [th.get_text(strip=True).lower() for th in t.find_all("th")]
                if any(x in " ".join(ths) for x in ("holding", "issuer", "ticker", "symbol", "weight", "%")):
                    table = t
                    break
            
            if not table:
                print(f"No holdings table found on {url} after clicking menu")
                return []
            
            # Extract headers
            headers_cells = [th.get_text(strip=True) for th in table.find_all("th")]
            rows = []
            for tr in table.find_all("tr"):
                tds = tr.find_all("td")
                if not tds:
                    continue
                values = []
                for td in tds:
                    text = " ".join(td.get_text(" ", strip=True).split())
                    if text.endswith("%"):
                        pct = text.rstrip("%").replace(",", "")
                        try:
                            text = str(float(pct))
                        except Exception:
                            pass
                    values.append(text)
                if headers_cells and len(headers_cells) <= len(values):
                    row = dict(zip(headers_cells, values[:len(headers_cells)]))
                elif headers_cells and len(headers_cells) > len(values):
                    padded = values + [None] * (len(headers_cells) - len(values))
                    row = dict(zip(headers_cells, padded))
                else:
                    row = {f"col_{i}": v for i, v in enumerate(values)}
                rows.append(row)
            
            # Clean column names
            cleaned = []
            for r in rows:
                nr = {}
                for k, v in r.items():
                    key = re.sub(r"[^0-9a-zA-Z_]+", "_", k).strip("_").lower() if isinstance(k, str) else k
                    nr[key] = v
                cleaned.append(nr)
            
            return cleaned
            
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return []
        finally:
            if driver:
                driver.quit()
