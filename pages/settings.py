import streamlit as st
import pandas as pd
from io import BytesIO

def render_settings(service):
    st.title("Settings & Data")
    st.caption("Workbook setup, data export, and maintenance.")
    if st.button("Initialize / verify Google Sheets workbook"):
        try:
            service.initialize()
            st.success("Required worksheets are ready.")
        except Exception as exc:
            st.error(str(exc))
    st.subheader("Export transactions")
    df = service.dataframe()
    if not df.empty:
        csv = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Download CSV", csv, "virem ont_transactions.csv", "text/csv")
        output = BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Transactions")
            pd.DataFrame([{"wallet": k, "balance": v} for k, v in service.balances().items()]).to_excel(writer, index=False, sheet_name="Wallets")
        st.download_button("Download Excel report", output.getvalue(), "virem ont_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.warning("Do not share your spreadsheet, service-account key, password hash, or TOTP secret. Keep the Google Sheet private.")
