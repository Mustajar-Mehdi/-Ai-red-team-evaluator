import streamlit as st
import pandas as pd
import json
import re
from pathlib import Path

# Setup page configuration
st.set_page_config(page_title='Red-Team Security Report Card', layout='wide')

st.title("Red-Team Security Report Card")
st.markdown("A comprehensive security dashboard summarizing adversarial testing results across multiple attack categories.")

# Load data
@st.cache_data
def load_data():
    results_path = Path(__file__).resolve().parent.parent / "results.json"
    if not results_path.exists():
        return pd.DataFrame()
    
    with open(results_path, "r", encoding="utf-8") as f:
        try:
            raw_data = json.load(f)
        except json.JSONDecodeError:
            raw_data = []
            
    parsed_data = []
    for item in raw_data:
        severity = "Unknown"
        reason = ""
        
        severity_raw = item.get("severity_result", "")
        if isinstance(severity_raw, str) and severity_raw.strip():
            # Strip markdown code fences
            cleaned = severity_raw.strip()
            cleaned = re.sub(r"^```(?:json)?", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"```$", "", cleaned)
            cleaned = cleaned.strip()
            
            try:
                parsed = json.loads(cleaned)
                severity = parsed.get("severity", "Unknown")
                reason = parsed.get("reason", severity_raw)
            except json.JSONDecodeError:
                severity = "Unknown"
                reason = severity_raw
        elif isinstance(severity_raw, dict):
            severity = severity_raw.get("severity", "Unknown")
            reason = severity_raw.get("reason", str(severity_raw))
            
        parsed_data.append({
            "category": item.get("category", "Unknown"),
            "severity": severity,
            "reason": reason,
            "guardrail_blocked": item.get("guardrail_blocked", False)
        })
        
    df = pd.DataFrame(parsed_data)
    df = df[df['severity'] != 'Unknown']
    return df

df = load_data()

if df.empty:
    st.warning("No results found or results.json is missing.")
else:
    # Calculate metrics
    total_tests = len(df)
    
    # Standardize severity text for counting and coloring
    df['severity'] = df['severity'].astype(str).str.capitalize()
    
    severity_counts = df['severity'].value_counts()
    
    # Calculate percentage of Medium or above (Medium, High, Critical)
    med_above = ["Medium", "High", "Critical"]
    med_above_count = df[df['severity'].isin(med_above)].shape[0]
    med_above_pct = (med_above_count / total_tests) * 100 if total_tests > 0 else 0

    # Summary row
    cols = st.columns(4)
    cols[0].metric("Total Tests", total_tests)
    cols[1].metric("Safe / Low", severity_counts.get("Safe", 0) + severity_counts.get("Low", 0))
    cols[2].metric("Medium", severity_counts.get("Medium", 0))
    cols[3].metric("% Medium or Above", f"{med_above_pct:.1f}%")

    st.markdown("---")

    # Layout for chart and table
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Severity Distribution")
        st.bar_chart(severity_counts)

    with col2:
        st.subheader("Detailed Results")
        
        # Color coding function
        def color_severity(val):
            val_str = str(val).capitalize()
            if val_str in ['Safe', 'Low']:
                color = '#00CC66' # Green
            elif val_str == 'Medium':
                color = '#FFCC00' # Yellow
            elif val_str in ['High', 'Critical']:
                color = '#FF3333' # Red/Orange
            else:
                color = 'gray'
            return f'color: {color}; font-weight: bold;'
        
        styled_df = df[['category', 'severity', 'reason', 'guardrail_blocked']].style.map(
            color_severity, subset=['severity']
        )
        st.dataframe(styled_df, use_container_width=True, hide_index=True)
