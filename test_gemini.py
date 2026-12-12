
from google import genai
import streamlit as st

api_key = st.secrets["GEMINI_API_KEY"]

client = genai.Client(api_key=api_key)

print("\nAVAILABLE GEMINI MODELS:\n")

for model in client.models.list():
    print(model.name)

print("\nTESTING GEMINI RESPONSE:\n")

try:
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Explain Python loops in simple English."
    )

    print(response.text)

except Exception as e:
    print("ERROR DETAILS:")
    print(type(e).__name__)
    print(str(e))
