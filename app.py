import os
import streamlit as st

# Set page config at the very beginning
st.set_page_config(
    page_title="VidyaAI: Localized Bilingual Lesson Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

from models import TextbookPassage, SimplificationResult, AssessmentWorksheet
from services.llm_service import LLMService
from services.tts_service import TTSService
from services.parser_service import ParserService

# Initialize Services
if 'llm_service' not in st.session_state:
    st.session_state['llm_service'] = LLMService()
if 'tts_service' not in st.session_state:
    st.session_state['tts_service'] = TTSService()
if 'parser_service' not in st.session_state:
    st.session_state['parser_service'] = ParserService()

# Initialize state variables
if 'textbook_passage' not in st.session_state:
    st.session_state['textbook_passage'] = ""
if 'simplification_result' not in st.session_state:
    st.session_state['simplification_result'] = None
if 'worksheet' not in st.session_state:
    st.session_state['worksheet'] = None
if 'analogies' not in st.session_state:
    st.session_state['analogies'] = {}
if 'english_audio' not in st.session_state:
    st.session_state['english_audio'] = None
if 'telugu_audio' not in st.session_state:
    st.session_state['telugu_audio'] = None

# Custom CSS for modern glassmorphism & premium UI aesthetics
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

    /* Global fonts and backgrounds */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }

    /* Main Container Padding */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    /* Title Styling */
    .title-gradient {
        background: linear-gradient(135deg, #818cf8 0%, #c084fc 50%, #f472b6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }
    
    .subtitle {
        font-size: 1.15rem;
        color: #94a3b8;
        margin-bottom: 2rem;
    }

    /* Glassmorphism Cards */
    .glass-card {
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }

    .glass-card:hover {
        border-color: rgba(129, 140, 248, 0.3);
        box-shadow: 0 8px 32px 0 rgba(129, 140, 248, 0.08);
        transform: translateY(-2px);
    }

    /* Card Titles */
    .card-title {
        font-size: 1.25rem;
        font-weight: 600;
        color: #818cf8;
        margin-bottom: 14px;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .card-content {
        font-size: 1rem;
        line-height: 1.6;
        color: #e2e8f0;
    }

    /* Status indicators */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 500;
    }

    .status-online {
        background-color: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.3);
    }

    .status-offline {
        background-color: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
    }

    /* Styled blocks for quizzes */
    .quiz-question-box {
        background: rgba(30, 41, 59, 0.3);
        border-left: 4px solid #c084fc;
        padding: 16px;
        border-radius: 0 8px 8px 0;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR CONFIG -----------------
st.sidebar.markdown("<h2 style='text-align: center; color: #818cf8;'>⚙️ Settings</h2>", unsafe_allow_html=True)

ollama_url = st.sidebar.text_input("Ollama Base URL", value="http://localhost:11434")
st.session_state['llm_service'].base_url = ollama_url
st.session_state['llm_service'].client.host = ollama_url

# Verify Connection
is_online = st.session_state['llm_service'].check_ollama_status()

if is_online:
    st.sidebar.markdown('<div class="status-badge status-online">● Ollama Online</div>', unsafe_allow_html=True)
    # Fetch available models
    available_models = st.session_state['llm_service'].get_available_models()
    selected_model = st.sidebar.selectbox("Local Language Model", available_models, index=0)
else:
    st.sidebar.markdown('<div class="status-badge status-offline">● Ollama Offline</div>', unsafe_allow_html=True)
    st.sidebar.warning("Could not reach local Ollama. Please launch Ollama app on your Mac and pull a model (e.g. `llama3` or `phi3`).")
    selected_model = st.sidebar.selectbox("Local Language Model", ["llama3", "phi3"], index=0)

# Sidebar utilities
st.sidebar.markdown("---")
st.sidebar.markdown("<h3 style='color: #818cf8;'>🧹 Cache Manager</h3>", unsafe_allow_html=True)
if st.sidebar.button("Clear Synthesized Speech Cache"):
    st.session_state['tts_service'].clear_cache()
    st.session_state['english_audio'] = None
    st.session_state['telugu_audio'] = None
    st.sidebar.success("Cache cleared successfully!")

# ----------------- HEADER SECTION -----------------
st.markdown("<h1 class='title-gradient'>VidyaAI</h1>", unsafe_allow_html=True)
st.markdown("<p class='subtitle'>Bilingual Localized Lesson Assistant for Government School Teachers</p>", unsafe_allow_html=True)

# Connection Setup Check Overlay
if not is_online:
    st.info(
        "👋 **First time setting up?** VidyaAI runs completely free and locally using Ollama on your computer. "
        "To get started:\n"
        "1. Install [Ollama](https://ollama.com) on your MacBook.\n"
        "2. Run `ollama run llama3` or `ollama run phi3` in your Terminal to download a model.\n"
        "3. Once Ollama is running, refresh this page or check the status in the sidebar."
    )

# ----------------- MAIN UI TABS -----------------
tab1, tab2, tab3 = st.tabs([
    "📖 Lesson Simplifier & TTS",
    "📝 Auto-Quiz Generator",
    "🌾 Real-World Analogy Engine"
])

# ----------------- TAB 1: SIMPLIFIER & TTS -----------------
with tab1:
    st.markdown("### 1. Upload or Paste Textbook Content")
    
    col_input, col_file = st.columns([2, 1])
    
    with col_input:
        text_input = st.text_area(
            "Paste chapter text or paragraph here:",
            value=st.session_state['textbook_passage'],
            height=200,
            placeholder="E.g., Photosynthesis is the process by which green plants and certain other organisms transform light energy into chemical energy..."
        )
        if text_input != st.session_state['textbook_passage']:
            st.session_state['textbook_passage'] = text_input
            # Clear old outputs when input changes
            st.session_state['simplification_result'] = None
            st.session_state['english_audio'] = None
            st.session_state['telugu_audio'] = None
            st.session_state['worksheet'] = None
            st.session_state['analogies'] = {}

    with col_file:
        st.markdown("**Or upload a lesson file:**")
        uploaded_file = st.file_uploader("Upload .txt, .pdf, or image", type=["txt", "pdf", "jpg", "jpeg", "png"])
        if uploaded_file is not None:
            try:
                with st.spinner("Parsing uploaded file..."):
                    file_bytes = uploaded_file.read()
                    parsed_text = st.session_state['parser_service'].parse_file(file_bytes, uploaded_file.name)
                    st.session_state['textbook_passage'] = parsed_text
                    st.success("File parsed successfully!")
                    st.rerun()
            except Exception as e:
                st.error(f"Error reading file: {str(e)}")

    if st.session_state['textbook_passage'].strip():
        # Character warning safeguard
        if len(st.session_state['textbook_passage']) > 4000:
            st.warning("⚠️ Warning: Uploaded passage exceeds 4,000 characters. Local inference might be slower. We recommend splitting it into smaller parts.")

        trigger_simplify = st.button("✨ Simplify & Translate Lesson", type="primary")

        if trigger_simplify:
            if not is_online:
                st.error("Ollama service is offline. Please start Ollama before generating.")
            else:
                with st.spinner("Simplifying textbook text (Plain English & Janaranjaka Telugu)..."):
                    result = st.session_state['llm_service'].simplify_text(
                        st.session_state['textbook_passage'],
                        selected_model
                    )
                    st.session_state['simplification_result'] = result
                    # Reset audio files
                    st.session_state['english_audio'] = None
                    st.session_state['telugu_audio'] = None

        if st.session_state['simplification_result'] is not None:
            res = st.session_state['simplification_result']
            
            st.markdown("---")
            st.markdown("### 2. Simplified Resource Output")
            
            col_en, col_te = st.columns(2)
            
            with col_en:
                st.markdown(
                    f"""
                    <div class="glass-card">
                        <div class="card-title">🇬🇧 Plain English Summary</div>
                        <div class="card-content">{res.plain_english_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                # Audio narration English
                if st.button("🔊 Play Audio (English)"):
                    with st.spinner("Generating English narration..."):
                        try:
                            audio_file = st.session_state['tts_service'].synthesize_audio(
                                res.plain_english_text,
                                "english"
                            )
                            st.session_state['english_audio'] = audio_file
                        except Exception as e:
                            st.error(f"Audio error: {str(e)}")
                
                if st.session_state['english_audio'] and os.path.exists(st.session_state['english_audio']):
                    st.audio(st.session_state['english_audio'])

            with col_te:
                st.markdown(
                    f"""
                    <div class="glass-card">
                        <div class="card-title">🇮🇳 Janaranjaka Telugu (Colloquial)</div>
                        <div class="card-content">{res.colloquial_telugu_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                # Audio narration Telugu
                if st.button("🔊 Play Audio (Telugu)"):
                    with st.spinner("Generating Telugu narration..."):
                        try:
                            audio_file = st.session_state['tts_service'].synthesize_audio(
                                res.colloquial_telugu_text,
                                "telugu"
                            )
                            st.session_state['telugu_audio'] = audio_file
                        except Exception as e:
                            st.error(f"Audio error: {str(e)}")
                
                if st.session_state['telugu_audio'] and os.path.exists(st.session_state['telugu_audio']):
                    st.audio(st.session_state['telugu_audio'])

# ----------------- TAB 2: AUTO-QUIZ GENERATOR -----------------
with tab2:
    st.markdown("### Generate Classroom Assessment Worksheet")
    st.write("Automatically create questions based strictly on the uploaded textbook context.")

    if not st.session_state['textbook_passage'].strip():
        st.info("Please enter or upload a textbook passage in the first tab to generate questions.")
    else:
        generate_quiz_btn = st.button("📝 Generate Worksheet Questions", type="primary")

        if generate_quiz_btn:
            if not is_online:
                st.error("Ollama service is offline. Please start Ollama before generating.")
            else:
                with st.spinner("Generating questions strictly from textbook passage..."):
                    # Truncate passage if excessively long to avoid long processing
                    passage_for_quiz = st.session_state['textbook_passage']
                    if len(passage_for_quiz) > 3500:
                        st.warning("Passage is long; truncating to 3500 characters for quiz generation.")
                        passage_for_quiz = passage_for_quiz[:3500]
                    worksheet = st.session_state['llm_service'].generate_quiz(
                        passage_for_quiz,
                        selected_model
                    )
                    st.session_state['worksheet'] = worksheet

        if st.session_state['worksheet'] is not None:
            sheet = st.session_state['worksheet']
            
            st.markdown("---")
            st.markdown("### Interactive Worksheet Preview")
            
            # Show preview
            for idx, q in enumerate(sheet.questions, 1):
                with st.container():
                    st.markdown(
                        f"""
                        <div class="quiz-question-box">
                            <strong>Question {idx} ({q.question_type})</strong><br/>
                            {q.question_text}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                    
                    if q.question_type == "MCQ":
                        selected_opt = st.radio(
                            f"Select answer for Q{idx}:",
                            q.options,
                            key=f"q_{idx}_radio"
                        )
                        st.markdown(f"*Correct Answer:* **{q.correct_answer}**")
                    elif q.question_type == "True/False":
                        selected_tf = st.radio(
                            f"Select True or False for Q{idx}:",
                            ["True", "False"],
                            key=f"q_{idx}_tf"
                        )
                        st.markdown(f"*Correct Answer:* **{q.correct_answer}**")
                    else:  # Fill-in-the-blank
                        ans_input = st.text_input(f"Your answer for Q{idx}:", key=f"q_{idx}_text")
                        st.markdown(f"*Correct Answer:* **{q.correct_answer}**")
                    
                    st.markdown("<br/>", unsafe_allow_html=True)

            # Export options
            st.markdown("### Export options")
            markdown_content = sheet.to_markdown()
            
            col_export_md, col_export_txt = st.columns(2)
            
            with col_export_md:
                st.download_button(
                    label="💾 Download as Markdown (.md)",
                    data=markdown_content,
                    file_name="vidyaai_assessment.md",
                    mime="text/markdown"
                )
            
            with col_export_txt:
                st.download_button(
                    label="📄 Download as Plain Text (.txt)",
                    data=markdown_content,  # Markdown looks clean in text too
                    file_name="vidyaai_assessment.txt",
                    mime="text/plain"
                )

# ----------------- TAB 3: METAPHOR ENGINE -----------------
with tab3:
    st.markdown("### Real-World Localized Analogy Generator")
    st.write("Input abstract math or science rules to get analogies rooted in rural/suburban Indian settings.")

    topic_to_explain = st.text_input(
        "Abstract topic or formula to explain (e.g., Centrifugal Force, Gravity, Fraction addition):",
        placeholder="Enter a topic..."
    )

    if topic_to_explain.strip():
        generate_analogy_btn = st.button("🌾 Generate Localized Analogies", type="primary")

        if generate_analogy_btn:
            if not is_online:
                st.error("Ollama service is offline. Please start Ollama before generating.")
            else:
                with st.spinner(f"Generating localized analogies for '{topic_to_explain}'..."):
                    context_info = st.session_state['textbook_passage']
                    analogy_result = st.session_state['llm_service'].generate_analogy(
                        topic_to_explain,
                        context_info,
                        selected_model
                    )
                    st.session_state['analogies'][topic_to_explain] = analogy_result

        if topic_to_explain in st.session_state['analogies']:
            st.markdown("---")
            st.markdown(f"### Localized Analogies for *{topic_to_explain}*")
            st.markdown(
                f"""
                <div class="glass-card">
                    <div class="card-content">{st.session_state['analogies'][topic_to_explain]}</div>
                </div>
                """,
                unsafe_allow_html=True
            )
