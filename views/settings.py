import json
import zipfile
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from components.layout import page_header, section_header, money


def _workbook_backup(service):
    payload={ws.title: service.repo.records(ws.title, force_refresh=True) for ws in service.repo.spreadsheet.worksheets()}
    stamp=datetime.now(ZoneInfo("Asia/Jakarta")).strftime("%Y%m%d_%H%M%S")
    out=BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("VIREMONT_backup.json",json.dumps({"created_at":datetime.now(ZoneInfo("Asia/Jakarta")).isoformat(),"format_version":1,"sheets":payload},ensure_ascii=False,indent=2))
        df=service.dataframe()
        csv=df.to_csv(index=False).encode("utf-8-sig") if not df.empty else b""
        archive.writestr("transactions.csv",csv)
    return out.getvalue(),stamp


def render_settings(service):
    page_header("Settings", "Account safety, data exports, and maintenance tools.")
    section_header("Data export", "Download a copy of your finance records for safekeeping")
    df=service.dataframe()
    a,b,c=st.columns(3)
    with a:
        csv=df.to_csv(index=False).encode("utf-8-sig") if not df.empty else b""
        st.download_button("Download transactions CSV",csv,"VIREMONT_transactions.csv","text/csv",use_container_width=True)
    with b:
        output=BytesIO()
        with pd.ExcelWriter(output,engine="openpyxl") as writer:
            (df if not df.empty else pd.DataFrame()).to_excel(writer,index=False,sheet_name="Transactions")
            pd.DataFrame([{"Wallet":k,"Balance":v} for k,v in service.balances().items()]).to_excel(writer,index=False,sheet_name="Wallets")
            pd.DataFrame(service.repo.records("Budgets")).to_excel(writer,index=False,sheet_name="Budgets")
            pd.DataFrame(service.repo.records("Goals")).to_excel(writer,index=False,sheet_name="Goals")
        st.download_button("Download Excel report",output.getvalue(),"VIREMONT_finance_report.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",use_container_width=True)
    with c:
        try:
            backup,stamp=_workbook_backup(service)
            st.download_button("Download full backup",backup,f"VIREMONT_backup_{stamp}.zip","application/zip",use_container_width=True)
        except Exception as exc: st.error(f"Backup unavailable: {exc}")
    st.caption("The full backup contains JSON snapshots of the workbook worksheets and a transaction CSV. Store it somewhere private.")
    with st.expander("Verify a backup file before recovery"):
        uploaded = st.file_uploader("Choose a VIREMONT backup ZIP", type=["zip"], key="backup_verify_upload")
        if uploaded is not None:
            try:
                with zipfile.ZipFile(uploaded) as archive:
                    if "VIREMONT_backup.json" not in archive.namelist():
                        raise ValueError("Backup manifest is missing.")
                    manifest = json.loads(archive.read("VIREMONT_backup.json"))
                    if manifest.get("format_version") != 1 or not isinstance(manifest.get("sheets"), dict):
                        raise ValueError("Unsupported or malformed backup format.")
                    st.success(f"Backup structure valid · created {manifest.get('created_at','unknown')} · {len(manifest['sheets'])} worksheets.")
                    st.caption("This is a structural check only. It does not restore or modify Google Sheets.")
            except Exception as exc:
                st.error(f"Backup verification failed: {exc}")
    st.divider(); section_header("Workbook health", "Check that the expected Google Sheets structure is available")
    if st.button("Verify workbook",use_container_width=False):
        try: service.initialize(); st.success("Workbook structure verified.")
        except Exception as exc: st.error(f"Workbook check failed: {exc}")
    st.divider(); section_header("Recent audit activity", "A record of important changes made in VIREMONT")
    logs=service.repo.records("AuditLogs",force_refresh=True)
    if logs:
        recent=logs[-30:][::-1]
        st.dataframe(pd.DataFrame(recent),use_container_width=True,hide_index=True)
    else: st.info("No audit events recorded yet.")
    st.divider()
    st.warning("Security reminder: never share your Google service-account key, password hash, TOTP secret, or private finance workbook. Backup files contain sensitive financial information.")
    st.info("Restore is intentionally not offered as a one-click operation in this build. A mistaken restore could overwrite valid ledger history. Keep the exported backup as a recovery copy and verify it before any manual recovery.")
