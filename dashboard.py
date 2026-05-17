import streamlit as st
import requests
import pandas as pd

# Set up clean web page tab configurations
st.set_page_config(
    page_title="GeM Tender Copilot",
    page_icon="🤖",
    layout="wide"
)

# Application Top Branding Title
st.title("🤖 GeM Tender Copilot — Analytics Panel")
st.caption("Real-time bilingual AI data extractions from the official GeM portal repository.")

# Live Connection Status Indicator
st.sidebar.success("🟢 Production Cloud Live")
st.sidebar.markdown("---")
st.sidebar.markdown("### Dashboard Control")

# Refresh button inside the sidebar panel
if st.sidebar.button("🔄 Refresh Live Board"):
    st.rerun()

# Target endpoint to fetch data from our backend API instance
API_ENDPOINT = "http://127.0.0.1:8000/api/tenders"

try:
    # Fetch live rows over network loop
    response = requests.get(API_ENDPOINT, timeout=10)
    
    if response.status_code == 200:
        raw_data = response.json()
        
        if not raw_data:
            st.info("📂 Cloud database layer is currently empty. Run your `parse_tenders.py` script to populate entries!")
        else:
            # Process raw list elements into a clean, queryable Pandas Dataframe DataFrame
            processed_list = []
            for item in raw_data:
                # Format estimated value into localized currency strings for presentation display columns
                val = item.get("estimated_value")
                formatted_value = f"₹{val:,.2f}" if val else "Not Declared"
                
                processed_list.append({
                    "Tender ID": item.get("tender_id"),
                    "Item Procurement Category": item.get("item_category"),
                    "Total Calculated Units": f"{item.get('total_calculated_quantity'):,}",
                    "Estimated Budget": formatted_value,
                    "Startup Override Status": "🔴 Strict (No Relaxation)" if item.get("is_blocked_for_startups") else "🟢 Relaxations Active",
                    "Postal Zone Pin": item.get("consignee_location_postal_code", "Global")
                })
                
            df = pd.DataFrame(processed_list)
            
            # --- METRICS HUD HEADER GRID ---
            total_bids = len(df)
            strict_bids = len(df[df["Startup Override Status"].str.contains("Strict")])
            
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Extracted Tenders", total_bids)
            m2.metric("High-Risk Disqualifiers Caught", strict_bids)
            m3.metric("Monetization Potential", f"₹{total_bids * 500:,} Value")
            
            st.markdown("### Active Procurement Stream")
            
            # Render interactive structural data grid natively without a single line of raw HTML code
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )
            
            # Highlight target risk notification warning container flags underneath the table view panel
            st.markdown("---")
            st.markdown("#### 🚨 Critical Operational Alerts")
            for idx, row in df.iterrows():
                if "Strict" in row["Startup Override Status"]:
                    st.warning(
                        f"**Tender {row['Tender ID']} ({row['Item Procurement Category']})** strictly disables startup relaxation parameters! "
                        f"Young local MSMEs without 1 year of native performance verification documentation will face immediate technical rejection."
                    )
                    
    else:
        st.error(f"❌ Backend Server Error: Received code {response.status_code} from endpoint.")

except Exception as conn_err:
    st.error("❌ Pipeline Connection Dropped. Ensure your Uvicorn server is running locally on `http://127.0.0.1:8000`")
    st.info("To start the backend, run this command in your terminal window: `uvicorn app:app --reload`")