import streamlit as st
import pandas as pd
from datetime import date

st.set_page_config(page_title="Diamond Village Bank", page_icon="💎", layout="wide")

# --- DIAMOND BEAUTY ---
st.markdown("""
<style>
.stApp { background: linear-gradient(135deg, #0f2027, #203a43, #2c5364); }
h1, h2, h3, p, label { color: white !important; }
div[data-testid="stMetric"] { background: white; padding: 15px; border-radius: 15px; }
div[data-testid="stMetric"] label, div[data-testid="stMetric"] div { color: #0f2027 !important; }
.stButton>button { background: linear-gradient(90deg, #00d2ff, #3a7bd5); color: white; border-radius: 20px; border: none; font-weight: bold; padding: 10px 25px; }
input { border-radius: 10px !important; }
section[data-testid="stSidebar"] { background: #0f2027 !important; }
section[data-testid="stSidebar"] * { color: white !important; }
</style>
""", unsafe_allow_html=True)
# --- USERS ---
USERS = {
    "admin": {"password": "admin123!", "role": "admin", "name": "ADMIN"},
    "namakando": {"password": "1234", "role": "member", "name": "Namakando"},
}

# --- DATA ---
if "members" not in st.session_state:
    st.session_state.members = [
        {"Name": "Namakando", "Phone": "0977", "Savings": 500, "Loan": 3300, "Joined": "2026-01-01"},
    ]
if "savings_log" not in st.session_state:
    st.session_state.savings_log = [{"Name": "Namakando", "Amount": 500, "Date": "2026-01-01"}]
if "loan_log" not in st.session_state:
    st.session_state.loan_log = [{"Name": "Namakando", "Amount": 3300, "Date": "2026-01-01", "Type": "Loan Given"}]

# --- LOGIN ---
if "logged" not in st.session_state:
    st.session_state.logged = False

if not st.session_state.logged:
    st.title("💎 Diamond Village Bank")
    st.subheader("Login")
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")
    if st.button("Login", use_container_width=True):
        if u in USERS and USERS[u]["password"] == p:
            st.session_state.logged = True
            st.session_state.user = u
            st.session_state.role = USERS[u]["role"]
            st.session_state.name = USERS[u]["name"]
            st.rerun()
        else:
            st.error("Wrong username or password")
    st.stop()

# --- SIDEBAR ---
st.sidebar.title(f"💎 Diamond")
st.sidebar.write(f"Logged in as: **{st.session_state.name}** ({st.session_state.role})")
menu = st.sidebar.radio("Go to", ["Dashboard", "Members", "Savings", "Loans", "Reports"])
if st.sidebar.button("Logout"):
    st.session_state.logged = False
    st.rerun()

# --- DASHBOARD ---
if menu == "Dashboard":
    st.title("📊 Dashboard")
    df = pd.DataFrame(st.session_state.members)
    total_sav = int(df["Savings"].sum()) if len(df)>0 else 0
    total_loan = int(df["Loan"].sum()) if len(df)>0 else 0
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Members", len(df))
    c2.metric("Total Savings", f"K{total_sav}")
    c3.metric("Total Loans Out", f"K{total_loan}")
    st.subheader("Savings vs Loans per Member")
    if len(df)>0:
        chart_df = df.set_index("Name")[["Savings", "Loan"]]
        st.bar_chart(chart_df)
    st.subheader("All Members")
    st.dataframe(df, use_container_width=True)
    # --- MEMBERS ---
if menu == "Members":
    st.title("👥 Members")
    df = pd.DataFrame(st.session_state.members)
    # Search
    search = st.text_input("🔍 Search member by name")
    if search:
        df = df[df["Name"].str.contains(search, case=False, na=False)]
    st.dataframe(df, use_container_width=True)

    st.subheader("Member Details - Click to View")
    if len(st.session_state.members) > 0:
        names = [m["Name"] for m in st.session_state.members]
        sel = st.selectbox("Choose member", names)
        m = [x for x in st.session_state.members if x["Name"] == sel][0]
        st.write(f"**Name:** {m['Name']} | **Phone:** {m['Phone']} | **Joined:** {m['Joined']}")
        st.write(f"**Savings:** K{m['Savings']} | **Loan Balance:** K{m['Loan']}")
        st.write("**Savings History:**")
        s_hist = [x for x in st.session_state.savings_log if x["Name"] == sel]
        st.dataframe(pd.DataFrame(s_hist), use_container_width=True)
        st.write("**Loan History:**")
        l_hist = [x for x in st.session_state.loan_log if x["Name"] == sel]
        st.dataframe(pd.DataFrame(l_hist), use_container_width=True)

    if st.session_state.role == "admin":
        st.subheader("➕ Add New Member")
        with st.form("add_member"):
            n = st.text_input("Full Name")
            ph = st.text_input("Phone")
            if st.form_submit_button("Add Member"):
                if n:
                    st.session_state.members.append({"Name": n, "Phone": ph, "Savings": 0, "Loan": 0, "Joined": str(date.today())})
                    st.success(f"{n} added!")
                    st.rerun()
                else:
                    st.error("Enter name")
        st.subheader("✏️ Edit / Delete Member")
        if len(st.session_state.members) > 0:
            del_name = st.selectbox("Select member to delete", [m["Name"] for m in st.session_state.members], key="del")
            if st.button("Delete Member"):
                st.session_state.members = [m for m in st.session_state.members if m["Name"] != del_name]
                st.success("Deleted")
                st.rerun()
    else:
        st.info("Members can only view. Only Admin can add/edit.")

# --- SAVINGS ---
if menu == "Savings":
    st.title("💰 Savings")
    if st.session_state.role == "admin":
        names = [m["Name"] for m in st.session_state.members]
        with st.form("add_sav"):
            who = st.selectbox("Member", names)
            amt = st.number_input("Amount (K)", min_value=1, step=10)
            if st.form_submit_button("Add Savings"):
                for m in st.session_state.members:
                    if m["Name"] == who:
                        m["Savings"] += int(amt)
                st.session_state.savings_log.append({"Name": who, "Amount": int(amt), "Date": str(date.today())})
                st.success(f"K{amt} savings added for {who}")
                st.rerun()
    else:
        st.write(f"Your Savings: **K{[m['Savings'] for m in st.session_state.members if m['Name']==st.session_state.name][0] if any(m['Name']==st.session_state.name for m in st.session_state.members) else 0}**")
    st.subheader("Savings History")
    st.dataframe(pd.DataFrame(st.session_state.savings_log), use_container_width=True)
    # --- LOANS ---
if menu == "Loans":
    st.title("🏦 Loans")
    if st.session_state.role == "admin":
        names = [m["Name"] for m in st.session_state.members]
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Give Loan")
            with st.form("give_loan"):
                who = st.selectbox("Member", names, key="loan_who")
                amt = st.number_input("Loan Amount (K)", min_value=1, step=100, key="loan_amt")
                if st.form_submit_button("Give Loan"):
                    for m in st.session_state.members:
                        if m["Name"] == who:
                            m["Loan"] += int(amt)
                    st.session_state.loan_log.append({"Name": who, "Amount": int(amt), "Date": str(date.today()), "Type": "Loan Given"})
                    st.success(f"Loan K{amt} given to {who}")
                    st.rerun()
        with col2:
            st.subheader("Repay Loan")
            with st.form("repay_loan"):
                who2 = st.selectbox("Member", names, key="repay_who")
                amt2 = st.number_input("Repayment Amount (K)", min_value=1, step=50, key="repay_amt")
                if st.form_submit_button("Record Repayment"):
                    for m in st.session_state.members:
                        if m["Name"] == who2:
                            m["Loan"] = max(0, m["Loan"] - int(amt2))
                    st.session_state.loan_log.append({"Name": who2, "Amount": int(amt2), "Date": str(date.today()), "Type": "Repayment"})
                    st.success(f"K{amt2} repayment from {who2}")
                    st.rerun()
        # Loan Calculator
        st.subheader("🧮 Loan Calculator")
        la = st.number_input("Loan amount", value=1000, step=100)
        months = st.number_input("Months to repay", value=3, step=1)
        interest = st.number_input("Interest % total", value=10, step=1)
        total_pay = la + (la * interest / 100)
        st.write(f"Total to pay back: **K{total_pay:.0f}** | Per month: **K{total_pay/months:.0f}**")
    else:
        my_loan = [m["Loan"] for m in st.session_state.members if m["Name"]==st.session_state.name]
        st.write(f"Your Loan Balance: **K{my_loan[0] if my_loan else 0}**")
    st.subheader("Loan History")
    st.dataframe(pd.DataFrame(st.session_state.loan_log), use_container_width=True)

# --- REPORTS ---
if menu == "Reports":
    st.title("📄 Monthly Report")
    df = pd.DataFrame(st.session_state.members)
    total_sav = int(df["Savings"].sum()) if len(df)>0 else 0
    total_loan = int(df["Loan"].sum()) if len(df)>0 else 0
    st.write(f"**Date:** {date.today()}")
    st.write(f"**Total Members:** {len(df)}")
    st.write(f"**Total Savings:** K{total_sav}")
    st.write(f"**Total Loans Out:** K{total_loan}")
    st.write(f"**Cash in Hand (Savings - Loans):** K{total_sav - total_loan}")
    st.subheader("Full Member List")
    st.dataframe(df, use_container_width=True)
    # Download CSV
    csv = df.to_csv(index=False).encode('utf-8')
    st.download_button("⬇️ Download Report as CSV", csv, "diamond_report.csv", "text/csv")
    st.info("Tip: Open the CSV in Excel to print it.")
