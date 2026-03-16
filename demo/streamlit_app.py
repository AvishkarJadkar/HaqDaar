import streamlit as st
import requests
import uuid

# Configuration
API_URL = "http://localhost:8000"

st.set_page_config(page_title="HaqDaar | AI Govt Schemes Agent", page_icon="🏛️", layout="centered")

# Initialize session state
if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())
    
if "messages" not in st.session_state:
    st.session_state.messages = []

st.title("🏛️ HaqDaar (हक़दार)")
st.caption("Your AI Assistant for Indian Government Schemes — Powered by Qwen Agent")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message("assistant" if msg["role"] == "assistant" else "user"):
        st.markdown(msg["content"])

# Quick demo buttons
st.markdown("### 🎯 Try these examples:")
cols = st.columns(3)
demo_text = None
if cols[0].button("👩 55yo widow (MH)", use_container_width=True):
    demo_text = "Majha navra gelyavar mala kahi milel ka? I am 55 years old from Maharashtra."
if cols[1].button("🏠 Need house (BPL)", use_container_width=True):
    demo_text = "Mera kachha ghar hai, naya ghar banane ke liye koi yojana hai kya? BPL ration card hai."
if cols[2].button("🌾 Crop damage", use_container_width=True):
    demo_text = "Pausamule majhya shetiche nuksan jhale. Kahi bharpai bhetel ka?"

# File upload section
st.markdown("### 📄 Upload Documents (Aadhaar/Death Cert)")
uploaded_file = st.file_uploader("Upload an image of your document", type=["jpg", "jpeg", "png"])

if uploaded_file:
    if st.button("🚀 Upload & Analyze"):
        with st.spinner("Uploading and analyzing document..."):
            try:
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                upload_resp = requests.post(f"{API_URL}/upload", files=files)
                upload_resp.raise_for_status()
                file_data = upload_resp.json()
                local_path = file_data.get("file_path")
                
                # Send a hidden message to the agent about the upload
                agent_trigger = f"[SYSTEM] User uploaded {uploaded_file.name} to {local_path}. Please verify it."
                
                response = requests.post(
                    f"{API_URL}/chat", 
                    json={"user_id": st.session_state.user_id, "message": agent_trigger},
                    timeout=60
                )
                response.raise_for_status()
                data = response.json()
                
                agent_text = data.get("response", "Document received and verified.")
                st.markdown(agent_text)
                st.session_state.messages.append({"role": "assistant", "content": agent_text})
                st.success(f"File uploaded: {uploaded_file.name}")
                
            except Exception as e:
                st.error(f"Upload failed: {e}")

# Chat input
user_input = st.chat_input("Type your message here...")

# Use demo text if a button was pressed
if demo_text:
    user_input = demo_text

if user_input:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
        
    # Call backend
    with st.chat_message("assistant"):
        with st.spinner("HaqDaar is thinking..."):
            try:
                response = requests.post(
                    f"{API_URL}/chat", 
                    json={"user_id": st.session_state.user_id, "message": user_input},
                    timeout=60  # Groq + tool calls can take a moment
                )
                response.raise_for_status()
                data = response.json()
                
                agent_text = data.get("response", "Sorry, I couldn't process that.")
                st.markdown(agent_text)
                st.session_state.messages.append({"role": "assistant", "content": agent_text})
                           
            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to backend. Is the FastAPI server running on port 8000?")
            except Exception as e:
                st.error(f"Error: {e}")
