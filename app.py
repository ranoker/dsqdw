
import streamlit as st
import subprocess
import time

from models.manager import ModelManager
from config.settings import (
    LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    DEFAULT_CONTEXT_SIZE,
)


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AURORA AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# CUSTOM STYLE
# ==========================================

st.markdown("""
<style>
    .stApp {
        background: #111318;
        color: #E8EDF5;
    }

    [data-testid="stSidebar"] {
        background: #191D24;
        border-right: 1px solid #303641;
    }

    [data-testid="stChatMessage"] {
        border-radius: 14px;
        padding: 12px;
    }

    .aurora-title {
        font-size: 30px;
        font-weight: 750;
        letter-spacing: 2px;
        color: #71D9EC;
    }

    .aurora-subtitle {
        color: #929CAB;
        font-size: 13px;
    }

    .status-online {
        color: #4ADE80;
        font-weight: 600;
    }

    div[data-testid="stChatInput"] {
        border-radius: 16px;
    }

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# SESSION STATE
# ==========================================

if "aurora" not in st.session_state:
    st.session_state.aurora = None

if "generation_started" not in st.session_state:
    st.session_state.generation_started = False


# ==========================================
# HELPERS
# ==========================================

def get_gpu_info():

    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
        )

        if result.returncode != 0:
            return None

        line = result.stdout.strip().splitlines()[0]
        values = [v.strip() for v in line.split(",")]

        return {
            "name": values[0],
            "used": int(values[1]),
            "total": int(values[2]),
            "utilization": int(values[3]),
        }

    except Exception:
        return None


def start_aurora(model, mode):

    aurora = ModelManager()

    aurora.start_session(
        provider="local",
        model=model,
        mode=mode,
    )

    aurora.new_conversation()

    st.session_state.aurora = aurora


def stop_aurora():

    aurora = st.session_state.aurora

    if aurora is not None:
        try:
            aurora.stop_session()
        finally:
            st.session_state.aurora = None


# ==========================================
# STARTUP SCREEN
# ==========================================

def startup_screen():

    st.markdown(
        '<div class="aurora-title">✦ AURORA</div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="aurora-subtitle">'
        'YOUR LOCAL INTELLIGENCE WORKSPACE'
        '</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    st.subheader("Initialize workspace")

    with st.form("startup_form"):

        model = st.selectbox(
            "Local model",
            list(LOCAL_MODELS.keys()),
            index=(
                list(LOCAL_MODELS.keys()).index(DEFAULT_LOCAL_MODEL)
                if DEFAULT_LOCAL_MODEL in LOCAL_MODELS
                else 0
            ),
        )

        mode_label = st.radio(
            "Execution mode",
            ["Fast", "Deep Reasoning"],
            horizontal=True,
        )

        st.caption(
            f"Context window: {DEFAULT_CONTEXT_SIZE:,} tokens"
        )

        submitted = st.form_submit_button(
            "Start AURORA",
            use_container_width=True,
            type="primary",
        )

    if submitted:

        mode = (
            "fast"
            if mode_label == "Fast"
            else "deep"
        )

        try:
            with st.spinner("Loading local model..."):
                start_aurora(model, mode)

            st.rerun()

        except Exception as error:
            st.error(f"Initialization failed: {error}")


# ==========================================
# SIDEBAR
# ==========================================

def render_sidebar(aurora):

    with st.sidebar:

        st.markdown(
            '<div class="aurora-title">✦ AURORA</div>',
            unsafe_allow_html=True,
        )

        st.caption("LOCAL INTELLIGENCE WORKSPACE")

        st.divider()

        if st.button(
            "＋ New conversation",
            use_container_width=True,
        ):
            aurora.new_conversation()
            st.rerun()

        st.subheader("Recent conversations")

        conversations = aurora.list_conversations()

        active_id = aurora.conversation_manager.active_id

        for conversation in conversations:

            label = conversation["title"][:38]

            if conversation["id"] == active_id:
                label = "● " + label

            if st.button(
                label,
                key=f"conversation_{conversation['id']}",
                use_container_width=True,
            ):
                aurora.load_conversation(
                    conversation["id"]
                )
                st.rerun()

        st.divider()

        st.subheader("Active session")

        st.caption(f"Model: {aurora.active_model}")

        mode_label = (
            "Fast"
            if aurora.active_mode == "fast"
            else "Deep Reasoning"
        )

        st.caption(f"Mode: {mode_label}")

        st.caption(
            f"Context: {DEFAULT_CONTEXT_SIZE:,} tokens"
        )

        st.markdown(
            '<span class="status-online">● Server connected</span>',
            unsafe_allow_html=True,
        )

        gpu = get_gpu_info()

        if gpu:

            st.divider()

            st.subheader("GPU monitoring")

            st.caption(gpu["name"])

            st.metric(
                "VRAM usage",
                f"{gpu['used']} / {gpu['total']} MB",
            )

            st.progress(
                min(gpu["used"] / max(gpu["total"], 1), 1.0)
            )

            st.metric(
                "GPU utilization",
                f"{gpu['utilization']}%",
            )

        st.divider()

        if st.button(
            "End session",
            use_container_width=True,
        ):
            stop_aurora()
            st.rerun()


# ==========================================
# CHAT INTERFACE
# ==========================================

def render_chat(aurora):

    info = aurora.conversation_manager.get_active_info()

    st.title(
        info["title"] if info else "New conversation"
    )

    st.caption(
        f"{aurora.active_model} · "
        f"{aurora.active_mode.upper()} · "
        "Local inference"
    )

    messages = aurora.conversation_manager.active_data["messages"]

    if not messages:

        st.markdown(
            """
            <div style="
                text-align:center;
                padding:70px 10px 35px 10px;
            ">
                <div style="
                    font-size:48px;
                    color:#71D9EC;
                ">✦</div>
                <h2>How can I help you today?</h2>
                <p style="color:#929CAB;">
                    Research · Science · Mathematics · Programming
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for message in messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    prompt = st.chat_input(
        "Message AURORA..."
    )

    if prompt:

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):

            try:

                start_time = time.perf_counter()

                answer = st.write_stream(
                    aurora.generate_stream(prompt)
                )

                elapsed = time.perf_counter() - start_time

                st.caption(
                    f"Generation completed · {elapsed:.2f}s"
                )

            except Exception as error:

                st.error(
                    f"Generation failed: {error}"
                )


# ==========================================
# APPLICATION
# ==========================================

def main():

    aurora = st.session_state.aurora

    if aurora is None:
        startup_screen()
        return

    render_sidebar(aurora)
    render_chat(aurora)


if __name__ == "__main__":
    main()
