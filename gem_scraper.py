import asyncio
import os
from playwright.async_api import async_playwright

DOWNLOAD_DIR = "gem_tenders_pool"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

TARGET_LIVE_URL = "https://bidplus.gem.gov.in/all-bids"

async def run_live_pipeline():
    async with async_playwright() as driver:
        # Open visible browser instance so you can watch it execute
        browser_instance = await driver.chromium.launch(headless=False)
        session_context = await browser_instance.new_context(
            viewport={"width": 1366, "height": 768}
        )
        browser_page = await session_context.new_page()
        
        print(f"\n[+] Navigating straight to live portal: {TARGET_LIVE_URL}")
        
        try:
            # Open page and let scripts initial-load
            await browser_page.goto(TARGET_LIVE_URL, wait_until="domcontentloaded")
            
            print("[+] Waiting for GeM to render data rows and load security tokens...")
            # We target the specific class 'bid_no_hover' you provided to ensure rows are fully drawn
            await browser_page.wait_for_selector("a.bid_no_hover", timeout=15000)
            
            # Locate all elements matching your specific hint tag pattern
            tender_links = browser_page.locator("a.bid_no_hover")
            total_bids = await tender_links.count()
            
            print(f"[+] SUCCESS: Identified {total_bids} active tenders on the first page view!")
            
            for index in range(total_bids):
                # Target the link element sequentially
                current_link = tender_links.nth(index)
                
                # Extract the actual Bid ID (e.g., GEM/2026/B/7411017) to use as the file name
                bid_id_text = await current_link.text_content()
                bid_id_text = bid_id_text.strip().replace("/", "_").replace(":", "")
                
                filename = f"{bid_id_text}.pdf"
                destination_path = os.path.join(DOWNLOAD_DIR, filename)
                
                if os.path.exists(destination_path):
                    print(f"  [-] [{index + 1}/{total_bids}] Already downloaded: {filename}")
                    continue
                
                print(f"\n[+] [{index + 1}/{total_bids}] Target acquired: {bid_id_text}")
                print("      [🖱] Triggering authentic session click to bypass anti-bot tokens...")
                
                # Start waiting for the download event *before* clicking (Crucial Playwright pattern)
                async with browser_page.expect_download() as download_info:
                    # Click the link. This triggers GeM to open the PDF stream with its token intact
                    await current_link.click()
                    
                download = await download_info.value
                
                # Wait for the download process to complete and save the file locally
                print(f"      [⬇] Streaming download complete. Saving file...")
                await download.save_as(destination_path)
                print(f"      [✔] File successfully locked into workspace: {destination_path}")
                
                # Polite human-like delay between clicks to remain undetected
                await asyncio.sleep(2)
                
        except Exception as e:
            print(f"[!] System pipeline interruption error: {e}")
            
        finally:
            print("\n[+] Closing automated browser execution environment.")
            await browser_instance.close()

if __name__ == "__main__":
    asyncio.run(run_live_pipeline())