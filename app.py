from services.parser_service import ParserService
from services.tts_service import TTSService
from services.llm_service import LLMService
from services.firebase_service import FirebaseService
from models import TextbookPassage, SimplificationResult, AssessmentWorksheet
import os
import datetime
import streamlit as st
import json

# Set page config at the very beginning
st.set_page_config(
    page_title="VidyaAI: Localized Bilingual Lesson Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Initialize Services
if 'llm_service' not in st.session_state or not all(
    hasattr(
        st.session_state['llm_service'],
        method) for method in [
            'load_user_progress',
            'extract_simple_concept_pairs',
            'record_quiz_response',
        'get_topic_stats']):
    st.session_state['llm_service'] = LLMService()
if 'tts_service' not in st.session_state:
    st.session_state['tts_service'] = TTSService()
if 'parser_service' not in st.session_state:
    st.session_state['parser_service'] = ParserService()
if 'firebase_service' not in st.session_state:
    st.session_state['firebase_service'] = FirebaseService()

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
if 'hindi_audio' not in st.session_state:
    st.session_state['hindi_audio'] = None
if 'flashcards' not in st.session_state:
    st.session_state['flashcards'] = []
if 'current_card_index' not in st.session_state:
    st.session_state['current_card_index'] = 0
if 'show_definition' not in st.session_state:
    st.session_state['show_definition'] = False
if 'concept_root' not in st.session_state:
    st.session_state['concept_root'] = None
if 'quiz_submitted' not in st.session_state:
    st.session_state['quiz_submitted'] = False
if 'concept_pairs' not in st.session_state:
    st.session_state['concept_pairs'] = None
# Load persisted progress if any
progress = st.session_state['llm_service'].load_user_progress()
if progress:
    from models import Flashcard
    st.session_state['flashcards'] = [Flashcard(**fc) for fc in progress.get('flashcards', [])]
    st.session_state['current_card_index'] = progress.get('current_card_index', 0)
    st.session_state['show_definition'] = progress.get('show_definition', False)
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
# Backend selector
backend_choice = st.sidebar.radio("LLM Backend", ["Ollama (local)", "Google Gemini"], index=0)
if backend_choice == "Google Gemini":
    google_api_key = st.sidebar.text_input("Google API Key", type="password")
    google_model_name = st.sidebar.text_input(
        "Gemini Model Name",
        value="gemini-2.0-flash",
        help="Valid names: gemini-2.0-flash, gemini-1.5-flash-latest, gemini-1.5-pro-latest")
    if google_api_key:
        # Initialize LLMService with Google Gemini and custom model name
        st.session_state['llm_service'] = LLMService(google_api_key=google_api_key, google_model_name=google_model_name)
        st.session_state['google_model_name'] = google_model_name
        st.sidebar.success("Google Gemini backend configured.")
    else:
        st.sidebar.warning("Please enter a Google API Key to use Gemini.")
    # Disable Ollama settings UI when using Gemini
    st.sidebar.info("Ollama settings are disabled when using Google Gemini.")
else:
    # Ollama configuration
    ollama_url = st.sidebar.text_input("Ollama Base URL", value="http://localhost:11434")
    st.session_state['llm_service'].base_url = ollama_url
    st.session_state['llm_service'].client.host = ollama_url
    # Ensure LLMService is using Ollama (no Google key)
    if hasattr(st.session_state['llm_service'], 'google_api_key') and st.session_state['llm_service'].google_api_key:
        st.session_state['llm_service'] = LLMService()
# Verify Connection
is_online = st.session_state['llm_service'].check_ollama_status()

if backend_choice == "Google Gemini":
    selected_model = st.session_state.get('google_model_name', 'gemini-2.0-flash')
    st.sidebar.success("Google Gemini model selected.")
else:
    if is_online:
        st.sidebar.markdown('<div class="status-badge status-online">● Ollama Online</div>', unsafe_allow_html=True)
        # Fetch available models
        available_models = st.session_state['llm_service'].get_available_models()
        selected_model = st.sidebar.selectbox("Local Language Model", available_models, index=0)
    else:
        st.sidebar.markdown('<div class="status-badge status-offline">● Ollama Offline</div>', unsafe_allow_html=True)
        st.sidebar.warning(
            "Could not reach local Ollama. Please launch Ollama app on your Mac and pull a model (e.g. `llama3` or `phi3`).")
        selected_model = st.sidebar.selectbox("Local Language Model", ["llama3", "phi3"], index=0)

# Sidebar utilities
st.sidebar.markdown("---")
st.sidebar.markdown("<h3 style='color: #818cf8;'>🧹 Cache Manager</h3>", unsafe_allow_html=True)
if st.sidebar.button("Clear Synthesized Speech Cache"):
    st.session_state['tts_service'].clear_cache()
    st.session_state['english_audio'] = None
    st.session_state['hindi_audio'] = None
    st.sidebar.success("Cache cleared successfully!")

# ----------------- HEADER SECTION -----------------
st.markdown("<h1 class='title-gradient'>VidyaAI</h1>", unsafe_allow_html=True)
st.markdown(
    "<p class='subtitle'>Bilingual Localized Lesson Assistant for Government School Teachers</p>",
    unsafe_allow_html=True)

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
selected_section = st.selectbox(
    "🧭 Navigate",
    [
        "📖 Lesson Simplifier \u0026 TTS",
        "📝 Auto-Quiz Generator",
        "🌾 Real-World Analogy Engine",
        "🗣️ Feedback",
        "📇 Flashcards \u0026 🗺️ Mind Map",
        "📊 Weakness Mapping"
    ],
    index=0,
    help="Only the selected section will execute; other sections remain idle."
)

# ----- SECTION: LESSON SIMPLIFIER & TTS -----
if selected_section == "📖 Lesson Simplifier \u0026 TTS":
    st.markdown("### 1. Upload or Paste Textbook Content")

    col_input, col_file = st.columns([2, 1])

    with col_input:
        text_input = st.text_area(
            "Paste chapter text or paragraph here (up to 15,000 characters):",
            value=st.session_state['textbook_passage'],
            height=200,
            placeholder="E.g., Photosynthesis is the process by which green plants and certain other organisms transform light energy into chemical energy..."
        )
        if text_input != st.session_state['textbook_passage']:
            st.session_state['textbook_passage'] = text_input
            # Clear old outputs when input changes
            st.session_state['simplification_result'] = None
            st.session_state['english_audio'] = None
            st.session_state['hindi_audio'] = None
            st.session_state['worksheet'] = None
            st.session_state['analogies'] = {}
            st.session_state['flashcards'] = []
            st.session_state['current_card_index'] = 0
            st.session_state['show_definition'] = False
            st.session_state['concept_root'] = None
            st.session_state['concept_pairs'] = None

    with col_file:
        st.markdown("**Or upload a lesson file:**")
        uploaded_file = st.file_uploader(
            "Upload .txt, .pdf, or image (Max file size: 200MB. Note: The parsed text should be within the 15,000 character limit for optimal LLM generation)",
            type=[
                "txt",
                "pdf",
                "jpg",
                "jpeg",
                "png"])
        if uploaded_file is not None:
            try:
                with st.spinner("Parsing uploaded file..."):
                    file_bytes = uploaded_file.read()
                    parsed_text = st.session_state['parser_service'].parse_file(file_bytes, uploaded_file.name)
                    st.session_state['textbook_passage'] = parsed_text
                    st.success("File parsed successfully!")
                    st.rerun()
            except Exception as e:
                st.error(f"Error reading file: {e}")

    if st.session_state['textbook_passage'].strip():
        # Character warning safeguard
        if len(st.session_state['textbook_passage']) > 15000:
            st.warning(
                "⚠️ Warning: Uploaded passage exceeds 15,000 characters. Local inference might be slower. We recommend splitting it into smaller parts.")

        trigger_simplify = st.button("✨ Simplify & Translate Lesson", type="primary")

        if trigger_simplify:
            using_google = (backend_choice == "Google Gemini")
            if not is_online and not using_google:
                st.error("Ollama service is offline. Please start Ollama before generating.")
            else:
                with st.spinner("Simplifying textbook text (Plain English & Janaranjaka Hindi)..."):
                    result = st.session_state['llm_service'].simplify_text(
                        st.session_state['textbook_passage'],
                        selected_model
                    )
                    st.session_state['simplification_result'] = result
                    # Reset audio files
                    st.session_state['english_audio'] = None
                    st.session_state['hindi_audio'] = None

        if st.session_state['simplification_result'] is not None:
            res = st.session_state['simplification_result']

            st.markdown("---")
            st.markdown("### 2. Simplified Resource Output")

            col_en, col_hi = st.columns(2)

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
                # Start TTS button (generates and caches audio)
                if st.button("▶️ Start TTS (English)"):
                    if not st.session_state.get('english_audio'):
                        with st.spinner("Generating English narration..."):
                            try:
                                audio_file = st.session_state['tts_service'].synthesize_audio(
                                    res.plain_english_text,
                                    "english"
                                )
                                st.session_state['english_audio'] = audio_file
                            except Exception as e:
                                st.error(f"Audio error: {str(e)}")
                    else:
                        st.success("English audio already generated.")
                # Play audio button (only shows if audio exists)
                if st.session_state.get('english_audio') and os.path.exists(st.session_state['english_audio']):
                    if st.button("🔊 Play Audio (English)"):
                        st.audio(st.session_state['english_audio'])

            with col_hi:
                st.markdown(
                    f"""
                    <div class="glass-card">
                        <div class="card-title">🇮🇳 Janaranjaka Hindi (Colloquial)</div>
                        <div class="card-content">{res.colloquial_hindi_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Start TTS button (generates and caches audio)
                if st.button("▶️ Start TTS (Hindi)"):
                    if not st.session_state.get('hindi_audio'):
                        with st.spinner("Generating Hindi narration..."):
                            try:
                                audio_file = st.session_state['tts_service'].synthesize_audio(
                                    res.colloquial_hindi_text,
                                    "hindi"
                                )
                                st.session_state['hindi_audio'] = audio_file
                            except Exception as e:
                                st.error(f"Audio error: {str(e)}")
                    else:
                        st.success("Hindi audio already generated.")
                # Play audio button (only shows if audio exists)
                if st.session_state.get('hindi_audio') and os.path.exists(st.session_state['hindi_audio']):
                    if st.button("🔊 Play Audio (Hindi)"):
                        st.audio(st.session_state['hindi_audio'])

# ----- SECTION: AUTO-QUIZ GENERATOR -----
elif selected_section == "📝 Auto-Quiz Generator":
    st.markdown("### Generate Classroom Assessment Worksheet")
    st.write("Automatically create questions based strictly on the uploaded textbook context.")

    if not st.session_state['textbook_passage'].strip():
        st.info("Please enter or upload a textbook passage in the first tab to generate questions.")
    else:
        generate_quiz_btn = st.button("📝 Generate Worksheet Questions", type="primary")

        if generate_quiz_btn:
            using_google = (backend_choice == "Google Gemini")
            if not is_online and not using_google:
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
                        selected_model,
                        num_questions=15
                    )
                    st.session_state['worksheet'] = worksheet
                    st.session_state['quiz_submitted'] = False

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
                            <strong>Question {idx} ({q.question_type})</strong> | <span style="color: #94a3b8; font-size: 0.9em;">Topic: {q.topic}</span><br/>
                            {q.question_text}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    if q.question_type == "MCQ":
                        selected_opt = st.radio(
                            f"Select answer for Q{idx}:",
                            q.options,
                            key=f"q_{idx}_radio",
                            disabled=st.session_state['quiz_submitted']
                        )
                        if st.session_state['quiz_submitted']:
                            is_correct = str(selected_opt).strip().lower() == str(q.correct_answer).strip().lower()
                            if is_correct:
                                st.success(f"✅ Correct! Answer: {q.correct_answer}")
                            else:
                                err_msg = (
                                    f"❌ Incorrect. Your answer: {selected_opt} | "
                                    f"Correct Answer: {q.correct_answer}"
                                )
                                st.error(err_msg)
                    elif q.question_type == "True/False":
                        selected_tf = st.radio(
                            f"Select True or False for Q{idx}:",
                            ["True", "False"],
                            key=f"q_{idx}_tf",
                            disabled=st.session_state['quiz_submitted']
                        )
                        if st.session_state['quiz_submitted']:
                            is_correct = str(selected_tf).strip().lower() == str(q.correct_answer).strip().lower()
                            if is_correct:
                                st.success(f"✅ Correct! Answer: {q.correct_answer}")
                            else:
                                err_msg = (
                                    f"❌ Incorrect. Your answer: {selected_tf} | "
                                    f"Correct Answer: {q.correct_answer}"
                                )
                                st.error(err_msg)
                    else:  # Fill-in-the-blank
                        ans_input = st.text_input(
                            f"Your answer for Q{idx}:",
                            key=f"q_{idx}_text",
                            disabled=st.session_state['quiz_submitted']
                        )
                        if st.session_state['quiz_submitted']:
                            is_correct = str(ans_input).strip().lower() == str(q.correct_answer).strip().lower()
                            if is_correct:
                                st.success(f"✅ Correct! Answer: {q.correct_answer}")
                            else:
                                st.error(f"❌ Incorrect. Your answer: {ans_input} | Correct Answer: {q.correct_answer}")

                    st.markdown("<br/>", unsafe_allow_html=True)

            if not st.session_state['quiz_submitted']:
                if st.button("🏁 Submit Quiz / Grade Answers", type="primary"):
                    # Score the quiz and record responses
                    total_correct = 0
                    for idx, q in enumerate(sheet.questions, 1):
                        if q.question_type == "MCQ":
                            user_ans = st.session_state.get(f"q_{idx}_radio")
                        elif q.question_type == "True/False":
                            user_ans = st.session_state.get(f"q_{idx}_tf")
                        else:
                            user_ans = st.session_state.get(f"q_{idx}_text", "").strip()

                        is_correct = (str(user_ans).strip().lower() == str(q.correct_answer).strip().lower())
                        if is_correct:
                            total_correct += 1
                        st.session_state['llm_service'].record_quiz_response(q.topic, is_correct)
                    st.session_state['quiz_submitted'] = True
                    st.session_state['llm_service'].save_user_progress(
                        st.session_state['flashcards'],
                        st.session_state['current_card_index'],
                        st.session_state['llm_service'].get_topic_stats()
                    )
                    st.success(
                        f"🎉 Quiz graded! Score: {total_correct}/{len(sheet.questions)} ({int(total_correct / len(sheet.questions) * 100)}%)")
                    st.rerun()
            else:
                if st.button("🔄 Reset Quiz & Retake"):
                    st.session_state['quiz_submitted'] = False
                    st.rerun()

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

# ----- SECTION: METAPHOR ENGINE -----
elif selected_section == "🌾 Real-World Analogy Engine":
    st.markdown("### Real-World Localized Analogy Generator")
    st.write("Input abstract math or science rules to get analogies rooted in rural/suburban Indian settings.")

    topic_to_explain = st.text_input(
        "Abstract topic or formula to explain (e.g., Centrifugal Force, Gravity, Fraction addition):",
        placeholder="Enter a topic..."
    )

    if topic_to_explain.strip():
        generate_analogy_btn = st.button("🌾 Generate Localized Analogies", type="primary")

        if generate_analogy_btn:
            using_google = (backend_choice == "Google Gemini")
            if not is_online and not using_google:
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

# ----- SECTION: FEEDBACK -----
elif selected_section == "🗣️ Feedback":
    st.markdown("### We value your feedback!")
    with st.form("feedback_form"):
        user_name = st.text_input("Name (optional)")
        user_email = st.text_input("Email (optional)")
        feedback_text = st.text_area(
            "Your feedback",
            height=200,
            placeholder="Share your thoughts, suggestions, or bugs you encountered...")
        submit_btn = st.form_submit_button("Submit Feedback")
        if submit_btn:
            if feedback_text.strip():
                try:
                    # Prepare data payload
                    data = {
                        "name": user_name.strip() or None,
                        "email": user_email.strip() or None,
                        "feedback": feedback_text.strip(),
                        "timestamp": datetime.datetime.now().isoformat()
                    }
                    st.session_state['firebase_service'].add_feedback(data)
                    st.success("✅ Thank you! Your feedback has been recorded.")
                except Exception as e:
                    st.error(f"Failed to submit feedback: {e}")
            else:
                st.warning("Feedback cannot be empty.")

# ----- SECTION: FLASHCARDS & MIND MAP -----
elif selected_section == "📇 Flashcards \u0026 🗺️ Mind Map":
    st.markdown("### 📇 Flashcard Spaced Repetition & 🗺️ Interactive Mind Map")
    st.write("Extract key terminology for flashcard study or visualize concepts hierarchically in a dynamic mind map.")

    if not st.session_state['textbook_passage'].strip():
        st.info("Please enter or upload a textbook passage in the first tab to use these features.")
    else:
        col_fc, col_mm = st.columns(2)

        with col_fc:
            st.markdown("#### 📇 AI Flashcard Generator (SM-2)")
            if st.button("✨ Extract & Generate Flashcards", key="gen_fc_btn"):
                with st.spinner("Extracting terminology and definitions..."):
                    cards = st.session_state['llm_service'].generate_flashcards(
                        st.session_state['textbook_passage'],
                        selected_model
                    )
                    st.session_state['flashcards'] = cards
                    st.session_state['current_card_index'] = 0
                    st.session_state['show_definition'] = False

            if st.session_state['flashcards']:
                cards = st.session_state['flashcards']
                idx = st.session_state['current_card_index']

                # Boundary check
                if idx >= len(cards):
                    st.success("🎉 You've reviewed all flashcards!")
                    if st.button("Restart Review"):
                        st.session_state['current_card_index'] = 0
                        st.session_state['show_definition'] = False
                        st.rerun()
                else:
                    card = cards[idx]

                    st.markdown(f"**Card {idx + 1} of {len(cards)}**")

                    # Modern glass card styling for the flashcard
                    card_html = f"""
                    <div class="glass-card" style="min-height: 200px; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center;">
                        <div style="font-size: 1.1em; color: #818cf8; font-weight: bold; margin-bottom: 10px;">Term</div>
                        <div style="font-size: 1.5em; font-weight: 600; color: #f1f5f9;">{card.term}</div>
                    """
                    if st.session_state['show_definition']:
                        card_html += f"""
                        <hr style="width: 80%; border-color: rgba(255,255,255,0.1); margin: 20px 0;"/>
                        <div style="font-size: 1.1em; color: #c084fc; font-weight: bold; margin-bottom: 10px;">Definition</div>
                        <div style="font-size: 1.25em; color: #e2e8f0;">{card.definition}</div>
                        """
                    card_html += "</div>"

                    st.markdown(card_html, unsafe_allow_html=True)

                    if not st.session_state['show_definition']:
                        if st.button("👀 Reveal Definition / Flip Card", key=f"reveal_{idx}", use_container_width=True):
                            st.session_state['show_definition'] = True
                            st.rerun()
                    else:
                        st.markdown("**Rate how well you recalled this:**")
                        c_forgot, c_hard, c_good, c_easy = st.columns(4)
                        with c_forgot:
                            if st.button("🔴 Forgot", key=f"forgot_{idx}", use_container_width=True):
                                card.review(0)
                                st.session_state['current_card_index'] += 1
                                st.session_state['show_definition'] = False
                                st.session_state['llm_service'].save_user_progress(
                                    st.session_state['flashcards'],
                                    st.session_state['current_card_index'],
                                    st.session_state['llm_service'].get_topic_stats()
                                )
                                st.rerun()
                        with c_hard:
                            if st.button("🟠 Hard", key=f"hard_{idx}", use_container_width=True):
                                card.review(2)
                                st.session_state['current_card_index'] += 1
                                st.session_state['show_definition'] = False
                                st.session_state['llm_service'].save_user_progress(
                                    st.session_state['flashcards'],
                                    st.session_state['current_card_index'],
                                    st.session_state['llm_service'].get_topic_stats()
                                )
                                st.rerun()
                        with c_good:
                            if st.button("🟡 Good", key=f"good_{idx}", use_container_width=True):
                                card.review(4)
                                st.session_state['current_card_index'] += 1
                                st.session_state['show_definition'] = False
                                st.session_state['llm_service'].save_user_progress(
                                    st.session_state['flashcards'],
                                    st.session_state['current_card_index'],
                                    st.session_state['llm_service'].get_topic_stats()
                                )
                                st.rerun()
                        with c_easy:
                            if st.button("🟢 Easy", key=f"easy_{idx}", use_container_width=True):
                                card.review(5)
                                st.session_state['current_card_index'] += 1
                                st.session_state['show_definition'] = False
                                st.session_state['llm_service'].save_user_progress(
                                    st.session_state['flashcards'],
                                    st.session_state['current_card_index'],
                                    st.session_state['llm_service'].get_topic_stats()
                                )
                                st.rerun()

                    stats_msg = (
                        f"*Card Stats:* Reps: `{card.repetitions}` | "
                        f"Interval: `{card.interval}` days | "
                        f"Ease Factor: `{card.ef:.2f}`"
                    )
                    st.markdown(stats_msg)
            else:
                st.info("Click 'Extract & Generate Flashcards' to generate card decks using AI.")

        with col_mm:
            st.markdown("#### 🗺️ Concept Mind Map (Simple List)")
            if st.button("🗺️ Generate Concept Map", key="gen_mm_btn"):
                with st.spinner("Extracting concepts..."):
                    pairs = st.session_state['llm_service'].extract_simple_concept_pairs(
                        st.session_state['textbook_passage'],
                        selected_model
                    )
                    st.session_state['concept_pairs'] = pairs

            if st.session_state.get('concept_pairs'):
                pairs = st.session_state['concept_pairs']

                # Group by parent
                grouped = {}
                for item in pairs:
                    p = item["parent"]
                    c = item["child"]
                    if p not in grouped:
                        grouped[p] = []
                    grouped[p].append(c)

                # Build bullet list
                md_list = []
                for parent, children in grouped.items():
                    md_list.append(f"- **{parent}**")
                    for child in children:
                        md_list.append(f"  - {child}")

                markdown_content = "\n".join(md_list)

                # Format bullet list beautifully inside a card
                st.markdown(
                    f"""
                    <div class="glass-card" style="padding: 20px; border-radius: 12px; margin-top: 10px;">
                        <div class="card-title">Concept Hierarchy Outline</div>
                        <div class="card-content" style="white-space: pre-wrap;">{markdown_content}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # Export options
                json_str = json.dumps(pairs, indent=2)

                st.markdown("###### 💾 Export concept map:")
                c_dl_md, c_dl_json = st.columns(2)
                with c_dl_md:
                    st.download_button(
                        label="Download Outline (.md)",
                        data=markdown_content,
                        file_name="concept_map.md",
                        mime="text/markdown",
                        key="dl_mm_md"
                    )
                with c_dl_json:
                    st.download_button(
                        label="Download Relationships (.json)",
                        data=json_str,
                        file_name="concept_map.json",
                        mime="application/json",
                        key="dl_mm_json"
                    )
            else:
                st.info("Click 'Generate Concept Map' to extract and list key concept connections.")

# ----- SECTION: WEAKNESS MAPPING -----
elif selected_section == "📊 Weakness Mapping":
    st.markdown("### 📊 Topic-Level Weakness Mapping & Insights")
    st.write("Track student quiz results by concept area to target revision and remedial teaching effectively.")

    stats = st.session_state['llm_service'].get_topic_stats()

    if not stats:
        st.info("💡 **No quiz data available yet.** Please generate a quiz under 'Auto-Quiz Generator', answer the questions, and click 'Submit Quiz' to populate this dashboard.")
    else:
        st.markdown("#### 🔍 Student Conceptual Breakdown")

        # Display summary counts
        total_ans = sum(s['total'] for s in stats.values())
        total_corr = sum(s['correct'] for s in stats.values())
        overall_pct = int(total_corr / total_ans * 100) if total_ans > 0 else 0

        col_s1, col_s2, col_s3 = st.columns(3)
        with col_s1:
            st.metric("Total Answers Tracked", total_ans)
        with col_s2:
            st.metric("Total Correct Answers", total_corr)
        with col_s3:
            st.metric("Overall Student Accuracy", f"{overall_pct}%")

        st.markdown("---")

        # Breakdown by Topic
        for topic, item in stats.items():
            t_total = item['total']
            t_correct = item['correct']
            t_pct = int(t_correct / t_total * 100) if t_total > 0 else 0

            # Progress bar color logic
            if t_pct >= 80:
                color = "green"
                status_icon = "🟢"
                advice = "🏆 Mastered! The student has a strong grasp of this sub-topic."
            elif t_pct >= 50:
                color = "orange"
                status_icon = "🟡"
                advice = "⚠️ Minor Gaps. Review flashcards or try another worksheet check."
            else:
                color = "red"
                status_icon = "🔴"
                advice = "🚨 High Priority! The student is struggling with this concept. Try explaining with a localized analogy."

            # Render topic card
            st.markdown(
                f"""
                <div class="glass-card" style="margin-bottom: 15px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-size: 1.15em; font-weight: 600; color: #818cf8;">{status_icon} {topic}</span>
                        <span style="font-weight: bold; color: #e2e8f0;">{t_correct}/{t_total} Correct ({t_pct}%)</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            # Streamlit progress bar
            st.progress(t_pct / 100)

            st.markdown(f"*{advice}*")

            # Action button for remediation
            if t_pct < 80:
                if st.button(f"🌾 Generate Refresher Analogy for '{topic}'", key=f"remedial_{topic}"):
                    with st.spinner(f"Generating localized analogy for {topic}..."):
                        context_info = st.session_state['textbook_passage']
                        refresher_analogy = st.session_state['llm_service'].generate_analogy(
                            topic,
                            context_info,
                            selected_model
                        )
                        st.session_state['analogies'][topic] = refresher_analogy
                        st.success(f"Analogy generated for {topic}! View it in the 'Real-World Analogy Engine' tab.")

            st.markdown("<br/>", unsafe_allow_html=True)
