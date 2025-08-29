import streamlit as st
from datetime import datetime
from uuid import uuid4

from ui.theme import inject_theme
from ui.layout import twocol
from ui.components import (
    header,
    text_input_block,
    voice_tone_style,
    history_panel,
    generate_button,
    clear_history_button,
)

from services.style.t5_service import transform_text
from services.tts.gtts_service import synth_to_file
from core.history_repo import HistoryRepo
from core.models import HistoryItem
from utils.paths import ensure_dirs

st.set_page_config(page_title="Echoverse", layout="wide")
inject_theme()
ensure_dirs()

# Repo + in-memory cache (optional)
repo = HistoryRepo()
if "history" not in st.session_state:
    st.session_state.history = repo.load()

header()
left, right = twocol()

with left:
    text = text_input_block()
    voice, tone, style = voice_tone_style()

    st.markdown('<div class="ev-card ev-primary">', unsafe_allow_html=True)
    generate = generate_button("🎧 Generate Audio")
    st.markdown("</div>", unsafe_allow_html=True)

    if generate:
        if not text.strip():
            st.warning("Please provide some text or upload a .txt file.")
        else:
            # 1) style transfer (free local model)
            with st.spinner("Transforming text with free local AI (T5-small)…"):
                styled = transform_text(text, style)

            # 2) speech synthesis (free gTTS)
            with st.spinner("Generating speech (gTTS)…"):
                mp3_path = synth_to_file(styled)

            # 3) persist history
            item = HistoryItem(
                id=uuid4().hex,
                text_input=text,
                text_styled=styled,
                voice=voice,
                tone=tone,
                style=style,
                audio_path=mp3_path,
                created_at=datetime.utcnow(),
            )
            st.session_state.history.insert(0, item)
            repo.save_all(st.session_state.history)

            # 4) immediate playback
            st.success("Done! Playing the latest audio ↓")
            st.audio(mp3_path)

with right:
    history_panel(st.session_state.history)
    if st.session_state.history and clear_history_button():
        repo.clear()
        st.session_state.history = []
        st.toast("History cleared.")
        st.rerun()
