import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.linear_model import LinearRegression
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.platypus import Table
from reportlab.lib.styles import getSampleStyleSheet
import io

st.set_page_config(page_title="Corporate Finance Dashboard", layout="wide")

# ---------------- DARK THEME CSS ----------------
st.markdown("""
<style>
body {
    background-color: #0E1117;
}
.block-container {
    padding-top: 2rem;
}
h1, h2, h3 {
    color: #4CAF50;
}
</style>
""", unsafe_allow_html=True)

st.title("Personal Finance Tracker")

# ---------------- SIDEBAR ----------------
st.sidebar.header("💼 Financial Settings")

income = st.sidebar.number_input("Monthly Income (₹)", min_value=0, value=50000)

st.sidebar.subheader("Category Budgets")

food_budget = st.sidebar.number_input("Food Budget", value=5000)
transport_budget = st.sidebar.number_input("Transport Budget", value=2000)
shopping_budget = st.sidebar.number_input("Shopping Budget", value=4000)
entertainment_budget = st.sidebar.number_input("Entertainment Budget", value=3000)
rent_budget = st.sidebar.number_input("Rent Budget", value=10000)

budget_dict = {
    "Food": food_budget,
    "Transport": transport_budget,
    "Shopping": shopping_budget,
    "Entertainment": entertainment_budget,
    "Rent": rent_budget
}

# ---------------- CSV INSTRUCTIONS ----------------
with st.expander("📌 Click here to see required CSV format"):

    st.markdown("""
    Your CSV file must contain the following columns:

    • **Date** → Format: YYYY-MM-DD  
    • **Category** → Example: Food, Rent, Transport  
    • **Amount** → Numeric values only (No ₹ symbol)

    Example format:

    Date,Category,Amount  
    2026-01-01,Food,250  
    2026-01-05,Rent,10000  
    2026-02-01,Transport,500  
    """)

    sample_csv = """Date,Category,Amount
2026-01-01,Food,250
2026-01-05,Rent,10000
2026-02-01,Transport,500
"""

    st.download_button(
        label="📥 Download CSV Template",
        data=sample_csv,
        file_name="expense_template.csv",
        mime="text/csv"
    )

uploaded_file = st.file_uploader("Upload Expense CSV File", type=["csv"])

if uploaded_file:

    df = pd.read_csv(uploaded_file)

    # Remove extra spaces in column names
    df.columns = df.columns.str.strip()

    # Check required columns
    if not {"Date","Category","Amount"}.issubset(df.columns):
        st.error("❌ CSV must contain Date, Category, Amount columns.")
        st.stop()

    # ---------------- SAFE DATE CONVERSION ----------------
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

    if df['Date'].isnull().any():
        st.error("❌ Some dates are invalid. Please use YYYY-MM-DD format and remove empty rows.")
        st.stop()

    # ---------------- SAFE AMOUNT CONVERSION ----------------
    df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')

    if df['Amount'].isnull().any():
        st.error("❌ Amount column must contain only numbers. Remove ₹ symbols or text.")
        st.stop()

    df['Month'] = df['Date'].dt.month

    total_expense = df['Amount'].sum()
    savings = income - total_expense
    savings_percent = (savings / income) * 100

    category_spending = df.groupby("Category")["Amount"].sum()
    monthly = df.groupby("Month")["Amount"].sum()

    # ---------------- TABS ----------------
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview","📈 Analytics","🔮 Prediction","📄 Report"])

    # ---------------- OVERVIEW ----------------
    with tab1:
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Expense", f"₹ {total_expense:,.2f}")
        col2.metric("Savings", f"₹ {savings:,.2f}")
        col3.metric("Savings %", f"{savings_percent:.2f}%")

        fig_bar = px.bar(
            category_spending,
            x=category_spending.index,
            y=category_spending.values,
            title="Category Spending",
            color=category_spending.values,
            color_continuous_scale="greens"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        fig_pie = px.pie(
            values=category_spending.values,
            names=category_spending.index,
            title="Expense Distribution"
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ---------------- ANALYTICS ----------------
    with tab2:

        budget_df = pd.DataFrame({
            "Actual": category_spending,
            "Budget": pd.Series(budget_dict)
        }).fillna(0)

        st.dataframe(budget_df)

        for cat in budget_df.index:
            if budget_df.loc[cat, "Actual"] > budget_df.loc[cat, "Budget"]:
                st.warning(f"Overspending in {cat}")

        fig_line = px.line(
            monthly,
            x=monthly.index,
            y=monthly.values,
            markers=True,
            title="Monthly Spending Trend"
        )
        st.plotly_chart(fig_line, use_container_width=True)

        score = savings_percent * 0.6
        st.progress(int(score))

    # ---------------- PREDICTION ----------------
    with tab3:

        if len(monthly) > 1:
            X = np.array(range(len(monthly))).reshape(-1,1)
            y = monthly.values

            model = LinearRegression()
            model.fit(X,y)

            next_month = model.predict([[len(monthly)]])[0]

            st.subheader("Next Month Expense Forecast")
            st.success(f"Predicted Expense: ₹ {next_month:,.2f}")
        else:
            st.info("Need at least 2 months data for prediction.")

    # ---------------- REPORT ----------------
    with tab4:

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()

        elements.append(Paragraph("Personal Finance Report", styles['Title']))
        elements.append(Spacer(1, 0.3*inch))

        report_data = [
            ["Total Expense", f"₹ {total_expense:,.2f}"],
            ["Savings", f"₹ {savings:,.2f}"],
            ["Savings %", f"{savings_percent:.2f}%"]
        ]

        table = Table(report_data)
        elements.append(table)

        doc.build(elements)

        st.download_button(
            label="Download PDF Report",
            data=buffer.getvalue(),
            file_name="Finance_Report.pdf",
            mime="application/pdf"
        )

else:
    st.info("Upload a CSV file to start.")

