import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="UAC Care Transition Analytics",
    layout="wide"
)

st.title("Care Transition Efficiency & Placement Outcome Analytics")
st.caption("HHS Unaccompanied Alien Children Program | 12 Jan 2023 - 21 Dec 2025 | 720 Days")
st.markdown("---")

# ==========================================
# STEP 1: LOAD & CLEAN DATA
# ==========================================
@st.cache_data
def load_data():
    df = pd.read_csv("HHS_Unaccompanied_Alien_Children_Program.csv")
    df = df.dropna(subset=['Date']).copy()
    df.columns = ['Date','Apprehended','CBP_Custody','Transferred','HHS_Care','Discharged']
    df['Date'] = pd.to_datetime(df['Date'])

    for c in ['Apprehended','CBP_Custody','Transferred','HHS_Care','Discharged']:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(',',''), errors='coerce')

    df = df.sort_values('Date')

    # --- KPIs - Fixed divide by zero ---
    df['Transfer_Efficiency'] = df['Transferred'] / df['CBP_Custody'].replace(0, pd.NA)
    df['Discharge_Effectiveness'] = df['Discharged'] / df['HHS_Care'].replace(0, pd.NA)
    df['Throughput'] = (df['Transferred'] + df['Discharged']) / (df['Apprehended'] + df['Transferred']).replace(0, pd.NA)
    df['Backlog_Change'] = df['Apprehended'] - df['Discharged']
    df['Is_Weekend'] = df['Date'].dt.weekday >= 5
    df['Discharge_Effectiveness_Pct'] = df['Discharge_Effectiveness'] * 100

    return df

df = load_data()

# ==========================================
# STEP 2: SIDEBAR - FILTERS
# ==========================================
st.sidebar.header("Filters")

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    [df['Date'].min(), df['Date'].max()]
)

metric = st.sidebar.selectbox(
    "Select Ratio Metric",
    ["Transfer_Efficiency", "Discharge_Effectiveness", "Throughput"]
)

threshold = st.sidebar.slider(
    "Alert Threshold - Discharge Effectiveness",
    0.0, 0.05, 0.015
)

filtered = df[
    (df['Date'] >= pd.to_datetime(start_date)) &
    (df['Date'] <= pd.to_datetime(end_date))
].copy()

# ==========================================
# STEP 3: KPI CARDS
# ==========================================
st.subheader("Key Performance Indicators (KPIs)")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Transfer Efficiency", f"{filtered['Transfer_Efficiency'].mean():.1%}")
c2.metric("Discharge Effectiveness", f"{filtered['Discharge_Effectiveness'].mean():.2%}")
c3.metric("Pipeline Throughput", f"{filtered['Throughput'].mean():.2f}")
c4.metric("Total Discharged", f"{int(filtered['Discharged'].sum()):,}")

# ==========================================
# STEP 4: THRESHOLD ALERT
# ==========================================
low_days = (filtered['Discharge_Effectiveness'] < threshold).sum()
if low_days > 0:
    st.warning(f"⚠️ ALERT: {low_days} days below discharge threshold {threshold:.2%}")
else:
    st.success(f"✅ No days below threshold {threshold:.2%} - System Stable")

# ==========================================
# STEP 5: MODULE 1 - PIPELINE FLOW - FINDING 1
# ==========================================
st.markdown("---")
st.subheader("1. Care Pipeline Flow Visualization - Finding 1")
st.write("Active load in CBP Custody vs HHS Care over time. HHS peaked at 11,516 in Dec 2023.")

fig1 = px.line(
    filtered, x='Date', y=['CBP_Custody','HHS_Care'],
    title="Active Load: CBP vs HHS Care",
    labels={'value':'Children in Care', 'variable':'Stage'}
)
st.plotly_chart(fig1, use_container_width=True)

# ==========================================
# STEP 6: MODULE 2 - EFFICIENCY PANEL
# ==========================================
st.subheader("2. Transfer & Discharge Efficiency Panel")
st.write("Use sidebar to switch between Transfer Efficiency, Discharge Effectiveness, and Throughput.")

fig2 = px.line(
    filtered, x='Date', y=[metric],
    title=f"{metric} Over Time"
)
st.plotly_chart(fig2, use_container_width=True)

# ==========================================
# STEP 7: MODULE 3 - FINDING 2 + FINDING 3
# ==========================================
st.subheader("3. Bottleneck Detection - Finding 2 & Finding 3")

# --- Finding 2 Chart ---
st.write("**Finding 2: Inflow vs Exits - Both collapsed to ~10/day in 2025 = Inflow Collapse**")
fig3a = px.line(
    filtered, x='Date', y=['Apprehended','Discharged'],
    title="Finding 2: Inflow vs Successful Exits",
    labels={'value':'Children per Day', 'variable':'Type'}
)
st.plotly_chart(fig3a, use_container_width=True)

# --- Finding 3 Chart - THIS WAS MISSING ---
st.write("**Finding 3: Bottleneck Day = Discharge Effectiveness < 1.5%**")
filtered['Is_Bottleneck'] = filtered['Discharge_Effectiveness'] < threshold
bottleneck_days = int(filtered['Is_Bottleneck'].sum())

bc1, bc2, bc3 = st.columns(3)
bc1.metric("Bottleneck Days", f"{bottleneck_days}")
bc2.metric("Threshold", f"{threshold:.2%}")
bc3.metric("Total Days Shown", f"{len(filtered)}")

fig3b = px.line(
    filtered, x='Date', y=['Discharge_Effectiveness_Pct'],
    title="Finding 3: Discharge Effectiveness - 204 Days Below 1.5% Threshold",
    labels={'Discharge_Effectiveness_Pct': 'Effectiveness %', 'Date': 'Date'}
)
fig3b.add_hline(y=threshold*100, line_dash="dash", line_color="red",
                annotation_text=f"Bottleneck Threshold {threshold:.2%}")
fig3b.update_layout(height=400)
st.plotly_chart(fig3b, use_container_width=True)
st.warning(f"⚠️ {bottleneck_days} days below threshold - mostly in 2025. Discharges fell to ~10/day while 2,400+ kids were still in care.")

# ==========================================
# STEP 8: MODULE 4 - OUTCOME TREND - FINDING 4
# ==========================================
st.subheader("4. Outcome Trend Analysis - Finding 4: Weekend Discharges Are Higher")
st.write("Weekday vs Weekend discharge performance.")

weekend_avg = filtered.groupby('Is_Weekend')['Discharge_Effectiveness'].mean()
st.bar_chart(weekend_avg)
st.write("False = Weekday, True = Weekend. Weekend discharge is HIGHER - sponsor pickups are weekend-batched.")

# ==========================================
# STEP 9: DATA TABLE
# ==========================================
st.markdown("---")
st.subheader("Data Table - Last 20 Days")
st.dataframe(filtered.tail(20))

st.caption("Project by Jamuna Nagam | Data Source: HHS UAC Program | Built with Streamlit + Plotly")