import streamlit as env_streamlit
from src.engine import SessionStateEngine
from src.client import GeminiClient

# Initialize Streamlit Page Configurations
env_streamlit.set_page_config(
    page_title="Gemini Git-Chat MVP",
    page_icon="🔀",
    layout="wide"
)

# Enforce instantiation of Singletons in Session State
if "engine" not in env_streamlit.session_state:
    env_streamlit.session_state.engine = SessionStateEngine()
if "client" not in env_streamlit.session_state:
    env_streamlit.session_state.client = GeminiClient()

engine: SessionStateEngine = env_streamlit.session_state.engine
client: GeminiClient = env_streamlit.session_state.client

# --- UI HEADER AND CONTROLS ---
env_streamlit.title("🔀 Gemini Git-Chat Dashboard")
env_streamlit.caption(
    "An MVP preventing context dilution by allowing developers to branch chat contexts, "
    "debug messily, and squash-merge structured resolutions back into the main timeline."
)

env_streamlit.markdown("---")

# Sidebar Status Panel & Control Buttons
with env_streamlit.sidebar:
    env_streamlit.header("Branch Control Panel")
    
    if not engine.is_branched:
        env_streamlit.success("🟢 Active Track: **MAIN TRUNK**")
        env_streamlit.info("Use the main trunk for standard development. Branch out when a complex bug breaks execution.")
        
        branch_name = env_streamlit.text_input("New Branch Name", value="bugfix-issue-1")
        if env_streamlit.button("🚀 Create Debugging Branch", use_container_width=True):
            engine.fork_branch(branch_name)
            env_streamlit.rerun()
    else:
        env_streamlit.warning(f"🟡 Active Track: **BRANCH ({engine.active_branch_name})**")
        env_streamlit.markdown("---")
        
        # Merge action triggers structured squash extraction
        if env_streamlit.button("📥 Squash & Merge to Main", type="primary", use_container_width=True):
            with env_streamlit.spinner("Gemini is auditing branch delta and generating structural merge commit..."):
                delta = engine.extract_branch_delta()
                try:
                    squash_payload = client.generate_squash_summary(delta)
                    engine.merge_back_to_trunk(squash_payload)
                    env_streamlit.toast("Branch merged successfully!", icon="✅")
                    env_streamlit.rerun()
                except Exception as e:
                    env_streamlit.error(f"Error during structural extraction: {e}")
                    
        # Abort action discards changes
        if env_streamlit.button("🗑️ Abort Branch (Discard Logs)", type="secondary", use_container_width=True):
            engine.abort_branch()
            env_streamlit.toast("Branch discarded.", icon="ℹ️")
            env_streamlit.rerun()

# --- RENDER CHAT TIMELINE ---
# Display messages from the active framework view
active_history = engine.get_active_history()

# Visually isolate workspace if inside a branched state
if engine.is_branched:
    env_streamlit.markdown(
        "<div style='background-color: #fff7e6; padding: 15px; border-radius: 8px; border-left: 5px solid #ffa940; margin-bottom: 20px;'>"
        "🚧 <strong>Sandbox Active:</strong> You are inside an isolated debugging branch. "
        "Chat logs here will be squashed into a clean summary upon merging. "
        "The main trunk context remains untouched."
        "</div>", 
        unsafe_allow_html=True
    )

# Render conversation timeline logs
for message in active_history:
    with env_streamlit.chat_message(message["role"]):
        # Handle printing multi-part content logs cleanly
        env_streamlit.markdown(message["parts"][0])

# --- CHAT INPUT HANDLING ---
if prompt := env_streamlit.chat_input("Ask Gemini or document the error..."):
    # Render user contribution on-screen instantly
    with env_streamlit.chat_message("user"):
        env_streamlit.markdown(prompt)
        
    # Commit input payload directly to active backend tracking engine
    engine.append_message(role="user", text_content=prompt)
    
    # Request stream window update from client container frame
    with env_streamlit.chat_message("model"):
        response_placeholder = env_streamlit.empty()
        full_response = ""
        
        # Gather active conversational view matrix arrays
        current_context = engine.get_active_history()
        
        try:
            for chunk in client.stream_chat(current_context):
                full_response += chunk
                response_placeholder.markdown(full_response + "▌")
            response_placeholder.markdown(full_response)
            
            # Commit full completed AI turn response back to state engine
            engine.append_message(role="model", text_content=full_response)
        except Exception as e:
            env_streamlit.error(f"API Connection Error: {e}")