"""A simple web page for DPDP Shield. The user's text is never saved or logged."""

import streamlit as st

from detector import detect
from redactor import mask, redact

MAX_CHARACTERS = 10000

# ---------- Title and warning ----------

st.title("DPDP Shield")
st.warning(
    "This is a learning prototype, not a legal compliance tool. "
    "It can miss personal data. Use made-up data only."
)

# ---------- Inputs ----------

with st.form("scan_form"):
    text = st.text_area("Text to scan", max_chars=MAX_CHARACTERS, height=200)
    choice = st.radio("How to hide the data", ["Mask", "Redact"], horizontal=True)
    scan_clicked = st.form_submit_button("Scan")

# ---------- Results ----------

if scan_clicked:
    if text.strip() == "":
        st.warning("Please enter some text to scan.")
    else:
        findings = detect(text)

        if not findings:
            st.info(
                "Nothing was found. This does not prove the text is safe, "
                "because the tool can miss personal data."
            )
        else:
            st.subheader("Findings")
            rows = []
            for finding in findings:
                rows.append({"Type": finding["type"], "Matched text": finding["text"]})
            st.dataframe(rows, hide_index=True)

            if choice == "Mask":
                cleaned_text = mask(text, findings)
            else:
                cleaned_text = redact(text, findings)

            st.subheader("Cleaned text")
            st.code(cleaned_text, language=None, wrap_lines=True)
