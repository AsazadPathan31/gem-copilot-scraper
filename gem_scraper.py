import os
import re
import sys
import time
from datetime import datetime
from playwright.sync_api import sync_playwright

DOWNLOAD_DIR = "gem_tenders_pool"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

TARGET_LIVE_URL = "https://bidplus.gem.gov.in/all-bids"
MAX_PAGES_TO_SCRAPE = 5  # Adjust this to change how many pages you want to crawl

def run_live_pipeline():
    with sync_playwright() as driver:
        # Open visible browser instance so you can watch it execute live
        browser_instance = driver.chromium.launch(headless=False)
        session_context = browser_instance.new_context(
            viewport={"width": 1366, "height": 768}
        )
        browser_page = session_context.new_page()
        
        print(f"\n[+] Navigating straight to live portal: {TARGET_LIVE_URL}")
        
        try:
            # Navigate to the portal and wait for basic DOM elements to settle
            browser_page.goto(TARGET_LIVE_URL, wait_until="domcontentloaded")
            
            current_page_num = 1
            
            while current_page_num <= MAX_PAGES_TO_SCRAPE:
                print(f"\n====================================================")
                print(f"📖 PROCESSING SCREEN VIEW: Page {current_page_num}")
                print(f"====================================================")
                
                print("[+] Waiting for GeM to render data rows and load security tokens...")
                browser_page.wait_for_selector("a.bid_no_hover", timeout=15000)
                
                # Identify all target link elements on the current view panel
                tender_links = browser_page.locator("a.bid_no_hover")
                total_bids = tender_links.count()
                
                print(f"[+] SUCCESS: Identified {total_bids} active tenders on Page {current_page_num}!")
                
                for index in range(total_bids):
                    current_link = tender_links.nth(index)
                    
                    # Extract raw Tender Bid text identifier
                    bid_id_text = current_link.text_content()
                    if not bid_id_text:
                        continue
                    bid_id_text = bid_id_text.strip().replace("/", "_").replace(":", "")
                    
                    filename = f"{bid_id_text}.pdf"
                    destination_path = os.path.join(DOWNLOAD_DIR, filename)
                    
                    # =================================================================
                    # 🔥 ADDED FEATURE 1: ACCURATE DATETIME EXPIRY CHECK
                    # =================================================================
                    try:
                        # GeM structures elements inside repeated structural block modules.
                        # We climb up from our current link instance to pull down its parent box card wrapper.
                        parent_card = browser_page.locator(".bid_no_hover/ancestor::div[contains(@class, 'block')] | div.border, div.card").nth(index)
                        
                        if parent_card.count() > 0 and parent_card.is_visible():
                            # Target the specific span class 'end_date' you provided inside this card wrapper
                            end_date_element = parent_card.locator("span.end_date")
                            
                            if end_date_element.count() > 0:
                                raw_date_text = end_date_element.text_content().strip()
                                # Clean up formatting inconsistencies
                                cleaned_date_str = re.sub(r'\s+', ' ', raw_date_text)
                                
                                try:
                                    # Convert the GeM portal string into a Python datetime object
                                    end_datetime = datetime.strptime(cleaned_date_str, "%d-%m-%Y %I:%M %p")
                                    current_datetime = datetime.now()
                                    
                                    # CRITICAL GATE: Skip download process immediately if the bid has ended!
                                    if current_datetime > end_datetime:
                                        print(f"  [-] [{index + 1}/{total_bids}] Expiry Gate Skip: {bid_id_text} ended on {cleaned_date_str}. Skipping.")
                                        continue
                                except ValueError:
                                    pass
                    except Exception as e:
                        print(f"  [⚠] Metadata pre-processing error for card index {index}: {e}")

                    # =================================================================
                    # CORE FILTER 2: DUPLICATE FILENAME REDUNDANCY CHECK
                    # =================================================================
                    if os.path.exists(destination_path):
                        print(f"  [-] [{index + 1}/{total_bids}] Already downloaded: {filename}")
                        continue
                    
                    print(f"\n[+] [{index + 1}/{total_bids}] Target acquired: {bid_id_text}")
                    print("      [鼠标] Triggering authentic session click to bypass anti-bot tokens...")
                    
                    try:
                        # Handle synchronous file download tracking (Clean Playwright standard syntax pattern)
                        with browser_page.expect_download(timeout=45000) as download_info:
                            current_link.click()
                            
                        download = download_info.value
                        print(f"      [⬇] Streaming download complete. Saving file...")
                        download.save_as(destination_path)
                        print(f"      [✔] File successfully locked into workspace: {destination_path}")
                    except Exception as download_fault:
                        print(f"      [⚠] File streaming error encountered: {download_fault}")
                    
                    # Polite human-like pause between clicks to minimize anti-bot triggers
                    time.sleep(2)
                
                # =================================================================
                # 🔥 ADDED FEATURE 2: NATIVE MULTI-PAGE PAGINATION ROUTING ENGINE
                # =================================================================
                if current_page_num >= MAX_PAGES_TO_SCRAPE:
                    print(f"\n[✔] Target scraping depth limit of {MAX_PAGES_TO_SCRAPE} pages hit. Completing task.")
                    break
                    
                print(f"\n[⏳] Advancing stream layout view. Searching for pagination controls...")
                
                # Look for the exact pagination anchor node tag provided in your HTML blueprint hint
                next_page_button = browser_page.locator("div#light-pagination a.next")
                
                if next_page_button.count() > 0 and next_page_button.is_visible():
                    print(f"      [➔] Clicking native 'Next' row link element on screen...")
                    
                    # Direct click pushes the transition along while natively assigning the system's dynamic tokens (?csrt=...)
                    next_page_button.click()
                    
                    current_page_num += 1
                    # Give the network and AJAX elements a short window to redraw the new tables cleanly
                    time.sleep(4)
                else:
                    print("      [-] End of feed reached: No visible 'Next' navigation element found inside footer context.")
                    break
                    
        except Exception as global_err:
            print(f"[!] Critical structural scraper interrupt: {global_err}")
        finally:
            print("\n[+] Closing automated browser execution environment safely.")
            browser_instance.close()

if __name__ == "__main__":
    run_live_pipeline()