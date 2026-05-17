import os
import json
import pdfplumber
import requests  # Added to handle network requests to your FastAPI server
from google import genai
from google.genai import types

# =====================================================================
# CONFIGURATION: Paste your free Gemini API Key from AI Studio below
# =====================================================================
GEMINI_API_KEY = ""

# Initialize Google GenAI client
if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE" or not GEMINI_API_KEY:
    print("[-] CRITICAL ERROR: Please paste your valid Gemini API key on line 9!")
    exit()
else:
    client = genai.Client(api_key=GEMINI_API_KEY)

SOURCE_DIR = "gem_tenders_pool"
OUTPUT_DIR = "parsed_tenders_data"
API_URL = "http://127.0.0.1:8000/api/tenders"  # Target backend endpoint routing flag

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

def extract_bilingual_text(pdf_path, max_pages=15):
    """Extracts text using pdfplumber, cleanly preserving mixed Hindi & English formatting."""
    try:
        extracted_text = ""
        with pdfplumber.open(pdf_path) as pdf:
            pages_to_read = min(len(pdf.pages), max_pages)
            for i in range(pages_to_read):
                page_text = pdf.pages[i].extract_text()
                if page_text:
                    extracted_text += f"\n--- PAGE {i+1} ---\n" + page_text
        return extracted_text.strip()
    except Exception as e:
        print(f"[-] Local read warning for {os.path.basename(pdf_path)}: {e}")
        return ""

def parse_bilingual_text_with_gemini(raw_text, file_identifier):
    """Instructs Gemini to process mixed Hindi-English terms and respond with pure JSON."""
    if not raw_text:
        return None

    prompt = f"""
    You are an expert procurement auditor specializing in Indian Government GeM tenders. 
    The text provided below is BILINGUAL (a mix of Hindi in Devanagari script and English).
    
    Carefully read the main summary tables, technical parameters, and especially the 'Buyer Added Bid Specific Terms and Conditions' (ATC) sections.
    
    Extract specific data variables and return ONLY a valid JSON object matching the exact keys required.
    If a variable is missing or not mentioned in the text, set its value to null.

    Required JSON Keys & Extraction Logic:
    - tender_id: (Extract string ID e.g., GEM/2026/B/XXXX)
    - item_category: (What product or service is being procured? Translate to English if written in Hindi)
    - base_quantity: (The standard number/copies listed in the Consignee table, e.g., 7060)
    - quantity_accounting_unit: (Look at ATC packaging/accounting units, e.g., if it says 'accounting unit Thousand (1000 Number)', capture 1000. Default is 1)
    - consignee_location_postal_code: (Extract the 6-digit pin code of delivery location, e.g., 273012)
    - estimated_value: (Estimated Bid Value number in INR)
    - emd_required: (true or false, from EMD Detail section)
    - past_experience_years_required: (integer number of years, e.g., 1)
    - startup_exemption_allowed: (true or false. Set to true ONLY if it explicitly says Yes for Startup Relaxation)
    - mse_exemption_allowed: (true or false. Set to true ONLY if it explicitly says Yes for MSE Relaxation)
    - oem_authorization_mandatory: (true or false. Check if Manufacturer Authorization form or OEM certificate is required in ATC or Generic terms)
    - required_atc_declarations: (Array of strings listing specific custom files requested in ATC, e.g., ["Non-Bankruptcy Undertaking", "MII Local Content Declaration"])

    Bilingual Tender Raw Text from {file_identifier}:
    ---
    {raw_text}
    ---
    """
    
    try:
        # Use gemini-2.5-flash for accurate JSON structured outputs
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0
            ),
        )
        
        return json.loads(response.text.strip())
        
    except Exception as e:
        print(f"[-] Gemini AI parsing fault for {file_identifier}: {e}")
        return None

def fetch_existing_tender_ids():
    """Fetches already processed tender IDs from the FastAPI database to avoid re-parsing."""
    try:
        response = requests.get(API_URL, timeout=10)
        if response.status_code == 200:
            # Extract tender_id from the database records
            return {item.get("tender_id") for item in response.json() if item.get("tender_id")}
    except Exception as e:
        print(f"[⚠] Database Connection Check Failed: Assuming database is empty or unreachable. ({e})")
    return set()

def process_pool():
    if not os.path.exists(SOURCE_DIR):
        print(f"[-] Source directory '{SOURCE_DIR}' not found. Please run your scraper script first.")
        return

    pdf_files = [f for f in os.listdir(SOURCE_DIR) if f.endswith('.pdf')]
    print(f"[+] Identified {len(pdf_files)} tenders in pool. Fetching synced cloud data...")
    
    # NEW BLOCK: Query existing tender IDs from your Supabase DB via FastAPI
    synced_tender_ids = fetch_existing_tender_ids()
    if synced_tender_ids:
        print(f"[+] Found {len(synced_tender_ids)} active entries in your remote database cluster.")
    
    print("[+] Initializing production Gemini engine...")
    
    for file in pdf_files:
        full_path = os.path.join(SOURCE_DIR, file)
        base_name = os.path.splitext(file)[0]
        json_output_path = os.path.join(OUTPUT_DIR, f"{base_name}.json")
        
        # Guardrail 1: Check if local backup JSON file already exists
        if os.path.exists(json_output_path):
            print(f"  [-] Local Skip: Data file already exists on disk for: {file}")
            continue
            
        # Guardrail 2: Standardize file name back to Tender ID formatting (e.g., GEM_2026_B_7285853 -> GEM/2026/B/7285853)
        # This protects against cases where local JSON was deleted but the data is already live in Supabase
        derived_tender_id = base_name.replace("_", "/")
        if derived_tender_id in synced_tender_ids:
            print(f"  [-] Database Skip: {derived_tender_id} is already saved in your cloud PostgreSQL. Skipping.")
            continue
            
        print(f"\n[+] Extracting strings from: {file}")
        bilingual_text = extract_bilingual_text(full_path)
        
        if not bilingual_text:
            print("  [-] Could not extract meaningful characters from PDF. Skipping.")
            continue
            
        print("    [🧠] Analyzing document via Gemini active endpoint...")
        structured_json = parse_bilingual_text_with_gemini(bilingual_text, file)
        
        if structured_json:
            # Extra security step: Cross-check the actual ID returned by Gemini against our database list
            extracted_id = structured_json.get("tender_id")
            if extracted_id in synced_tender_ids:
                print(f"    [-] Post-Analysis Skip: AI confirmed {extracted_id} is already inside database.")
                continue

            # Existing logic: Save the backup file to your local disk
            with open(json_output_path, "w", encoding="utf-8") as out_file:
                json.dump(structured_json, out_file, indent=4, ensure_ascii=False)
            print(f"    [✔] Saved clean data structure to: {json_output_path}")

            # NEW BLOCK: Automatically push the extracted dataset directly to the database via FastAPI
            try:
                api_response = requests.post(API_URL, json=structured_json, timeout=15)
                if api_response.status_code == 200:
                    print("    [💾] Production Database Sync: SUCCESS! Record successfully saved in Cloud PostgreSQL.")
                else:
                    print(f"    [⚠] Database Sync Warning: {api_response.json().get('detail', 'Unknown handling error')}")
            except Exception as sync_err:
                print(f"    [⚠] Database Sync Connection Failed: Could not hit FastAPI interface engine. ({sync_err})")

if __name__ == "__main__":
    process_pool()