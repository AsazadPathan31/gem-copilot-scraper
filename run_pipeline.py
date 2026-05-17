import os
import subprocess
import sys
import time

def run_script(script_name):
    """Executes a local python script natively using the virtual environment interpreter."""
    print(f"\n==================================================================")
    print(f"🚀 PIPELINE ACTIVATION: Launching {script_name}...")
    print(f"==================================================================")
    
    # Ensure we use the exact Python executable from your local venv
    venv_python = os.path.join(os.path.dirname(__file__), "venv", "Scripts", "python.exe")
    
    # Fallback to standard python if venv folder structural paths are named differently
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    # Run the target child process
    process = subprocess.Popen(
        [venv_python, script_name],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8"
    )

    # Stream the output line by line directly to your command prompt terminal in real-time
    while True:
        output = process.stdout.readline()
        if output == '' and process.poll() is not None:
            break
        if output:
            print(output.strip())
            
    rc = process.poll()
    return rc

def start_one_click_automation():
    start_time = time.time()
    print("🔥 INITIALIZING GEM COPILOT FULL PRODUCTION AUTOMATION ENGINE 🔥")
    
    # 1. Run the Scraper to pull down new PDFs from GeM website
    scraper_rc = run_script("gem_scraper.py")
    if scraper_rc != 0:
        print("[-] Pipeline halted: Scraper encountered an error or was forced shut.")
        return
        
    print("\n[+] Step 1 Complete: PDF download cycle processed successfully.")
    
    # 2. Automatically launch the AI Parser to analyze data and sync to Supabase Cloud
    parser_rc = run_script("parse_tenders.py")
    if parser_rc != 0:
        print("[-] Pipeline halted: AI parsing layer encountered an execution fault.")
        return
        
    end_time = time.time()
    elapsed = end_time - start_time
    print(f"\n✨ SUCCESS: Entire pipeline completed beautifully in {elapsed:.2f} seconds! ✨")
    print("[💡] Open or refresh your Streamlit dashboard browser tab to view live updates.")

if __name__ == "__main__":
    start_one_click_automation()