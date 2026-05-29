import os
import io
import json
import pandas as pd
import streamlit as st
import altair as alt
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# 1. Credentials Setup
API_KEY_FROM_SCREENSHOT = ""
api_key = os.environ.get("GEMINI_API_KEY") or API_KEY_FROM_SCREENSHOT

# 2. Resilient API Connection
def is_503_error(exception):
    return "503" in str(exception) or "UNAVAILABLE" in str(exception).upper()

@retry(
    stop=stop_after_attempt(3), 
    wait=wait_exponential(multiplier=1, min=2, max=6),
    retry=retry_if_exception(is_503_error),
    reraise=True
)
def generate_visual_quotation(client_name, event_type, guest_count, total_budget, services_list, special_notes, custom_system_instruction):
    if not api_key:
        st.error("Authentication Error: Missing Gemini API Key.")
        return None
    
    client = genai.Client(api_key=api_key)
    services_str = ", ".join(services_list)

    prompt = f"""
    You are a financial parsing engine. Calculate a realistic commercial budget split for an event.
    Target Client: {client_name}
    Event Category: {event_type}
    Attendance: {guest_count} Pax
    Total Budget Ceiling: {total_budget} INR
    Requested Core & Special Modules: {services_str}
    Additional Creative Directives: {special_notes if special_notes else 'None'}

    CRITICAL RULE: Respond ONLY with a valid JSON object. Do not include markdown code blocks like ```json.
    Ensure all item costs add up exactly to {total_budget}. Include explicit itemized splits for core nodes, premium special add-ons selected, tax provisions (18% GST), and contingency structures.

    The JSON format must match this structure exactly:
    {{
        "client_summary": "Short 2-sentence corporate statement about the event proposal setup.",
        "breakdown": [
            {{"Service": "Venue Logistics & Setup", "Cost": 250000}},
            {{"Service": "Premium Grand Entry Feature", "Cost": 50000}}
        ],
        "terms": "Standard payment schedule: 50% advance allocation, balance post-delivery."
    }}
    """

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=custom_system_instruction,
            temperature=0.15,
        )
    )
    return response.text

# 3. Secure PDF Generator with Data Table Structures
def create_structural_pdf(json_data):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    story = []
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('DocTitle', parent=styles['Heading1'], fontSize=18, leading=22, textColor='#1B365D', spaceAfter=15)
    body_style = ParagraphStyle('DocBody', parent=styles['Normal'], fontSize=10, leading=14, textColor='#2C3E50', spaceAfter=10)
    
    story.append(Paragraph("Commercial Quotation & Financial Allocation Layout", title_style))
    story.append(Paragraph(json_data.get("client_summary", ""), body_style))
    story.append(Spacer(1, 15))
    
    table_data = [["Service Module / Cost Center", "Cost (INR)"]]
    for item in json_data.get("breakdown", []):
        table_data.append([item["Service"], f"Rs. {item['Cost']:,}"])
        
    fin_table = Table(table_data, colWidths=[330, 150])
    fin_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1B365D')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
    ]))
    
    story.append(fin_table)
    story.append(Spacer(1, 20))
    story.append(Paragraph("<b>Terms & Compliance Regulations:</b>", body_style))
    story.append(Paragraph(json_data.get("terms", ""), body_style))
    
    doc.build(story)
    buffer.seek(0)
    return buffer

# 4. Core Layout & Custom CSS Interventions
st.set_page_config(page_title="ApexQuant Suite", page_icon="📊", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #F8FAFC; }
    h1, h2, h3 { color: #1B365D !important; font-family: 'Helvetica Neue', sans-serif; font-weight: 700; }
    .metric-card {
        background-color: #FFFFFF; padding: 20px; border-radius: 8px;
        border-left: 5px solid #1B365D; box-shadow: 0 1px 3px rgba(0,0,0,0.05); margin-bottom: 15px;
    }
    .metric-value { font-size: 22px; font-weight: bold; color: #2C3E50; }
    .metric-label { font-size: 11px; text-transform: uppercase; color: #7F8C8D; letter-spacing: 0.5px; }
    div[data-testid="stSidebarUserContent"] { padding-top: 2rem; }
    .stSidebar { background-color: #1E293B !important; }
    .stSidebar h2 { color: #FFFFFF !important; }
    .stSidebar [data-testid="stMarkdownContainer"] p { color: #E2E8F0 !important; }
    </style>
""", unsafe_allow_html=True)

# Upgraded Premium App Header
st.title("💼 ApexQuant: Premium B2B Event Cost Architect")
st.caption("Strategic Financial Allocation & Intelligent Resource Distribution Engine.")
st.markdown("---")

# Sidebar Directives Box
st.sidebar.markdown("## ⚙️ Core Directives")
system_prompt_input = st.sidebar.text_area(
    "System Constraints", 
    value="You are a strict financial calculation endpoint. You assign precise financial splits based on real-world event operations. Keep descriptions formal and accurate.",
    height=150
)
st.sidebar.markdown("---")
st.sidebar.caption("🏢 ApexQuant Enterprise Framework v2.5")

col1, col2 = st.columns([1, 1.3])

with col1:
    st.subheader("📋 Core Parameters")
    client_name = st.text_input("Client Organization Account", value="Acme Global Industries")
    event_type = st.selectbox("Strategic Event Framework", ["Corporate Conference", "Product Launch Gala", "Luxury Wedding", "Exhibition / Trade Fair"])
    
    c1, c2 = st.columns(2)
    with c1:
        guest_count = st.number_input("Target Attendance (Pax)", min_value=10, value=250)
    with c2:
        total_budget = st.number_input("Budget Ceiling (INR)", min_value=10000, value=500000, step=50000)
        
    st.markdown("**Target Operational Nodes:**")
    v_mgt = st.checkbox("Venue Infrastructure & Scenography", value=True)
    cat = st.checkbox("Gourmet Hospitality Management", value=True)
    av = st.checkbox("Advanced AV & Automation Systems", value=True)
    
    st.markdown("**✨ Premium Add-on Integrations:**")
    addons_selected = st.multiselect(
        "Select Special Experience Elements:",
        [
            "Grand Cinematic Entry Feature",
            "Cold Pyros / Stage Sparklers & Crackers FX",
            "360-Degree Interactive Video Booth",
            "Dual-Operator Drone Aerial Coverage",
            "Red Carpet Walkway & Custom Media Backdrop",
            "Live Interactive Audience Voting Walls",
            "VIP Lounge Architecture & Dedicated Stewardship"
        ],
        default=["Grand Cinematic Entry Feature", "Cold Pyros / Stage Sparklers & Crackers FX"]
    )
    
    selected_services = []
    if v_mgt: selected_services.append("Primary Venue Design & Logistics")
    if cat: selected_services.append("Gourmet Catering Infrastructure")
    if av: selected_services.append("High-End Sound & Lighting Automation")
    selected_services.extend(addons_selected)
    
    special_notes = st.text_area("Special Core Context", value="Require premium minimalistic setup layouts.")
    submit_button = st.button("📊 Construct Budget Analysis", type="primary", use_container_width=True)

with col2:
    st.subheader("📊 Live Budget Breakdown Analytics")
    
    m_c1, m_c2, m_c3 = st.columns(3)
    with m_c1: st.markdown(f"<div class='metric-card'><div class='metric-label'>Client Account</div><div class='metric-value' style='font-size:15px;'>{client_name}</div></div>", unsafe_allow_html=True)
    with m_c2: st.markdown(f"<div class='metric-card'><div class='metric-label'>Total Fund Pool</div><div class='metric-value'>₹{total_budget:,}</div></div>", unsafe_allow_html=True)
    with m_c3: st.markdown(f"<div class='metric-card'><div class='metric-label'>Planned Capacity</div><div class='metric-value'>{guest_count} Pax</div></div>", unsafe_allow_html=True)

    if submit_button and client_name and selected_services:
        with st.spinner("Executing mathematical split layers..."):
            raw_output = generate_visual_quotation(
                client_name, event_type, guest_count, total_budget, 
                selected_services, special_notes, system_prompt_input
            )
            if raw_output:
                try:
                    cleaned_json = raw_output.strip().replace("```json", "").replace("```", "")
                    st.session_state['visual_quotation'] = json.loads(cleaned_json)
                except Exception as parse_err:
                    st.error(f"Schema Error: Check that the prompt constraints align properly.")
                    
    if 'visual_quotation' in st.session_state:
        data = st.session_state['visual_quotation']
        
        st.info(data.get("client_summary", ""))
        df = pd.DataFrame(data.get("breakdown", []))
        
        st.markdown("### 🥧 Resource Allocation Matrix")
        # FIXED: Changed labelMaxWidth to labelLimit to fix the schema exception
        pie_chart = alt.Chart(df).mark_arc(innerRadius=60).encode(
            theta=alt.Theta(field="Cost", type="quantitative"),
            color=alt.Color(field="Service", type="nominal", scale=alt.Scale(scheme='tableau10')),
            tooltip=[alt.Tooltip('Service:N'), alt.Tooltip('Cost:Q', format=',')]
        ).properties(height=340).configure_legend(
            orient='right',
            labelLimit=240
        )
        st.altair_chart(pie_chart, use_container_width=True)
        
        st.markdown("### 🧾 Financial Itemization Ledger")
        display_df = df.copy()
        display_df['Cost (INR)'] = display_df['Cost'].apply(lambda x: f"₹{x:,}")
        st.dataframe(display_df[['Service', 'Cost (INR)']], use_container_width=True, hide_index=True)
        
        st.caption(f"**Compliance Directives:** {data.get('terms', '')}")
        
        st.markdown("---")
        pdf_data = create_structural_pdf(data)
        st.download_button(
            label="📥 Export Financial Breakdown PDF Blueprint", 
            data=pdf_data, 
            file_name=f"Financial_Analysis_{client_name.replace(' ', '_')}.pdf", 
            mime="application/pdf", 
            use_container_width=True
        )
    else:
        st.info("Awaiting parameters. Click 'Construct Budget Analysis' to execute model processing.")