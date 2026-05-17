import os
import subprocess
import sys
import time

SOURCE_DIR = "gem_tenders_pool"

def run_script(script_name):
    """
    Executes a local python script natively using the virtual environment interpreter 
    and guarantees a strict blocking wait until the script fully closes.
    """
    print(f"\n==================================================================")
    print(f"🚀 PIPELINE ACTIVATION: Launching {script_name}...")
    print(f"==================================================================")
    
    # Ensure we use the exact Python executable from your local venv
    venv_python = os.path.join(os.path.dirname(__file__), "venv", "Scripts", "python.exe")
    
    # Fallback to standard python if venv folder structural paths are named differently
    if not os.path.exists(venv_python):
        venv_python = sys.executable

    # Run the target child process with native stdout pass-through to avoid pipe premature drops
    process = subprocess.Popen(
        [venv_python, script_name],
        stdout=None,  # Sending directly to terminal console instead of a pipe buffer
        stderr=None,  # Keeps the console interactive and non-blocking for threads
        text=True
    )

    # CRITICAL FIX: Explicitly block the entire pipeline execution here.
    # This loop forces Python to sleep until the process poll registers an official exit.
    while process.poll() is None:
        time.sleep(0.5)

    # Final enforcement lock to capture the final exit status code cleanly
    rc = process.wait()
    return rc

def start_one_click_automation():
    start_time = time.time()
    print("🔥 INITIALIZING GEM COPILOT FULL PRODUCTION AUTOMATION ENGINE 🔥")
    
    # 1. Run the Scraper to pull down new PDFs from GeM website
    # The pipeline WILL freeze completely here until your scraper browser closes down.
    scraper_rc = run_script("gem_scraper.py")
    if scraper_rc != 0:
        print("[-] Pipeline halted: Scraper encountered an error or was forced shut.")
        return
        
    print("\n[+] Step 1 Complete: PDF download cycle processed successfully.")
    
    # 2. Safety Verification Step: Wait briefly to let Windows flush the file locks
    print("[⏳] Verifying downloaded files on disk...")
    time.sleep(2) 
    
    if os.path.exists(SOURCE_DIR):
        pdf_files = [f for f in os.listdir(SOURCE_DIR) if f.endswith('.pdf')]
        print(f"[✔] File System Check: Identified {len(pdf_files)} target tender documents.")
        if len(pdf_files) == 0:
            print("[-] Warning: Scraper exited but no PDFs found. Halted parser invocation.")
            return
    else:
        print(f"[-] Source directory '{SOURCE_DIR}' missing. Halted parser invocation.")
        return
    
    # 3. Automatically launch the AI Parser to analyze data and sync to Supabase Cloud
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