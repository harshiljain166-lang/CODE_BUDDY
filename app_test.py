"""Minimal diagnostic version - no custom CSS, no animations."""
import streamlit as st

st.set_page_config(page_title="Test", layout="wide")

st.title("Basic Test Page")
st.write("Agar ye text dikh raha hai, to Streamlit + browser sahi kaam kar rahe hain.")
st.write("Iska matlab problem custom CSS/animations mein hai, backend mein nahi.")

code = st.text_area("Test input", value="print('hello')")
if st.button("Test Button"):
    st.success(f"Button clicked! You typed: {code}")