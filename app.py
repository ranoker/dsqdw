import subprocess
import time

import streamlit as st

from config.settings import (
    LOCAL_MODELS,
    DEFAULT_LOCAL_MODEL,
    DEFAULT_CONTEXT_SIZE,
)
from models.manager import ModelManager


st.set_page_config(
    page_title="AURORA AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #111318; color: #E8EDF5; }
    [data-testid="stSidebar"] {
        background: #191D24;
        border-right: 1px solid #303641;
    }
    [data-testid="stChatMessage"] { border-radius: 14px; padding: 12px; }
    .aurora-title {
        font-size: 28px; font-weight: 750; letter-spacing: 2px;
        color: #71D9EC;
    }
    .aurora-subtitle { color: #929CAB; font-size: 12px; }
    #MainMenu, footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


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
        if result.returncode != 0 or not result.stdout.strip():
            return None
        values = [value.strip() for value in result.stdout.strip().splitlines()[0].split(",")]
        return {
            "name": values[0],
            "used": int(values[1]),
            "total": int(values[2]),
            "utilization": int(values[3]),
        }
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def stop_aurora():
    aurora = st.session_state.get("aurora")
    if aurora is not None:
        try:
            aurora.stop_session()
        finally:
            st.session_state.aurora = None


def change_model():
    aurora = st.session_state.aurora
    selected = st.session_state.model_choice
    try:
        with st.spinner(f"Loading {selected}..."):
            aurora.switch_model(selected)
        st.session_state.control_error = None
    except Exception as error:
        st.session_state.model_choice = aurora.active_model
        st.session_state.control_error = f"Model change failed: {error}"


def change_mode():
    aurora = st.session_state.aurora
    selected = st.session_state.mode_choice
    try:
        with st.spinner("Restarting local inference server..."):
            aurora.switch_mode(selected)
        st.session_state.control_error = None
    except Exception as error:
        st.session_state.mode_choice = aurora.active_mode
        st.session_state.control_error = f"Mode change failed: {error}"


def initialize():
    aurora = ModelManager()
    aurora.start_session(
        provider="local",
        model=DEFAULT_LOCAL_MODEL,
        mode="fast",
    )
    aurora.new_conversation()
    st.session_state.aurora = aurora
    st.session_state.model_choice = DEFAULT_LOCAL_MODEL
    st.session_state.mode_choice = "fast"
    st.session_state.control_error = None


def render_sidebar(aurora):
    with st.sidebar:
        st.markdown('<div class="aurora-title">✦ AURORA</div>', unsafe_allow_html=True)
        st.caption("LOCAL INTELLIGENCE WORKSPACE")
        st.divider()

        if st.button("＋ New conversation", use_container_width=True):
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
                aurora.load_conversation(conversation["id"])
                st.rerun()

        st.divider()
        st.subheader("Active session")
        st.caption(f"Model: {aurora.active_model}")
        st.caption(f"Mode: {'Fast' if aurora.active_mode == 'fast' else 'Deep Reasoning'}")
        st.caption(f"Context window: {DEFAULT_CONTEXT_SIZE:,} tokens")
        st.markdown(
            '<span style="color:#4ADE80;font-weight:600">● Local server connected</span>',
            unsafe_allow_html=True,
        )

        gpu = get_gpu_info()
        if gpu:
            st.divider()
            st.subheader("GPU monitoring")
            st.caption(gpu["name"])
            st.metric("VRAM usage", f"{gpu['used']} / {gpu['total']} MB")
            st.progress(min(gpu["used"] / max(gpu["total"], 1), 1.0))
            st.metric("GPU utilization", f"{gpu['utilization']}%")

        st.divider()
        if st.button("End session", use_container_width=True):
            stop_aurora()
            st.rerun()


def render_chat(aurora):
    info = aurora.conversation_manager.get_active_info()
    title = info["title"] if info else "New conversation"

    heading, model_col, mode_col = st.columns([3.2, 2.0, 1.45], vertical_alignment="center")
    with heading:
        st.markdown('<div class="aurora-title">✦ AURORA</div>', unsafe_allow_html=True)
        st.caption(title)
    with model_col:
        st.selectbox(
            "Model",
            options=list(LOCAL_MODELS.keys()),
            key="model_choice",
            on_change=change_model,
            label_visibility="collapsed",
        )
    with mode_col:
        st.radio(
            "Mode",
            options=["fast", "deep"],
            format_func=lambda value: "Fast" if value == "fast" else "Deep",
            key="mode_choice",
            horizontal=True,
            on_change=change_mode,
            label_visibility="collapsed",
        )

    st.caption(f"{aurora.active_model} · {aurora.active_mode.upper()} · Local inference")
    if st.session_state.get("control_error"):
        st.error(st.session_state.control_error)

    messages = aurora.conversation_manager.active_data["messages"]
    if not messages:
        st.markdown(
            """
            <div style="text-align:center;padding:58px 10px 30px">
              <div style="font-size:48px;color:#71D9EC">✦</div>
              <h2>How can I help you today?</h2>
              <p style="color:#929CAB">Research · Science · Mathematics · Programming</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Message AURORA...")
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            try:
                started = time.perf_counter()
                st.write_stream(aurora.generate_stream(prompt))
                elapsed = time.perf_counter() - started
                st.caption(f"Generation completed · {elapsed:.2f}s")
            except Exception as error:
                st.error(f"Generation failed: {error}")


def main():
    if "aurora" not in st.session_state:
        st.session_state.aurora = None

    if st.session_state.aurora is None:
        try:
            with st.spinner("Starting AURORA local workspace..."):
                initialize()
        except Exception as error:
            st.title("✦ AURORA")
            st.error(f"Initialization failed: {error}")
            st.info(
                "Check the model and llama-server paths in config/settings.py "
                "or configure LLAMA_SERVER_PATH in your .env file."
            )
            st.stop()

    aurora = st.session_state.aurora
    st.session_state.setdefault("model_choice", aurora.active_model)
    st.session_state.setdefault("mode_choice", aurora.active_mode)
    st.session_state.setdefault("control_error", None)

    render_sidebar(aurora)
    render_chat(aurora)


if __name__ == "__main__":
    main()
