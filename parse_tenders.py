import os
import json
import pdfplumber
from google import genai
from google.genai import types

# =====================================================================
# CONFIGURATION: Paste your free Gemini API Key from AI Studio below
# =====================================================================
GEMINI_API_KEY = "AIzaSyARYMvTK-K4XWl1GtIBcCjd4fTmwgJLl6Y"

# Initialize Google GenAI client
if GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE" or not GEMINI_API_KEY:
    print("[-] CRITICAL ERROR: Please paste your valid Gemini API key on line 9!")
    exit()
else:
    client = genai.Client(api_key=GEMINI_API_KEY)

SOURCE_DIR = "gem_tenders_pool"
OUTPUT_DIR = "parsed_tenders_data"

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

def process_pool():
    if not os.path.exists(SOURCE_DIR):
        print(f"[-] Source directory '{SOURCE_DIR}' not found. Please run your scraper script first.")
        return

    pdf_files = [f for f in os.listdir(SOURCE_DIR) if f.endswith('.pdf')]
    print(f"[+] Identified {len(pdf_files)} tenders in pool. Initializing production Gemini engine...")
    
    for file in pdf_files:
        full_path = os.path.join(SOURCE_DIR, file)
        base_name = os.path.splitext(file)[0]
        json_output_path = os.path.join(OUTPUT_DIR, f"{base_name}.json")
        
        if os.path.exists(json_output_path):
            print(f"  [-] Already parsed data exists for: {file}")
            continue
            
        print(f"\n[+] Extracting strings from: {file}")
        bilingual_text = extract_bilingual_text(full_path)
        
        if not bilingual_text:
            print("  [-] Could not extract meaningful characters from PDF. Skipping.")
            continue
            
        print("    [🧠] Analyzing document via Gemini active endpoint...")
        structured_json = parse_bilingual_text_with_gemini(bilingual_text, file)
        
        if structured_json:
            with open(json_output_path, "w", encoding="utf-8") as out_file:
                json.dump(structured_json, out_file, indent=4, ensure_ascii=False)
            print(f"    [✔] Saved clean data structure to: {json_output_path}")

if __name__ == "__main__":
    process_pool()