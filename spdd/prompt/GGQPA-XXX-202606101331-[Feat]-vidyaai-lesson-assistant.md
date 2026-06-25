# VidyaAI Bilingual Localized Lesson Assistant

## Requirements
- **Core Goal**: Create a Free and Open-Source Software (FOSS) web application for state-board and government school teachers to simplify textbook passages (English or Hindi), generate strict context-grounded quizzes, provide localized analogies for rural/suburban students, supply speech narration, generate vocabulary flashcards with spaced repetition, create concept maps, and track student topic performance.
- **Scope**: Operate fully on local infrastructure using Ollama running quantized models (e.g., Llama-3-8B or Phi-3-mini) on consumer laptops, with a fallback to Google Gemini, gTTS for audio synthesis, and Firebase Firestore for optional feedback tracking.
- **User Value**: Streamline the creation of bilingual classroom resources, printable lesson assessments, and student-focused revision cards without incurring API costs.

## Entities
```mermaid
classDiagram
direction TB

class TextbookPassage {
    +str text_content
    +str image_path
}

class SimplificationResult {
    +str plain_english_text
    +str colloquial_hindi_text
}

class QuizQuestion {
    +str question_type
    +str question_text
    +list options
    +str correct_answer
    +str topic
}

class AssessmentWorksheet {
    +list questions
    +to_markdown() str
}

class LessonMetaphor {
    +str topic
    +str analogy_text
}

class AudioNarration {
    +str text_content
    +str language
    +str audio_path
}

class Flashcard {
    +str term
    +str definition
    +float next_review
    +int interval
    +int repetitions
    +float ef
    +review(quality) void
}

class ConceptNode {
    +str id
    +str label
    +list children
}

TextbookPassage "1" -- "1" SimplificationResult : generates
TextbookPassage "1" -- "1" AssessmentWorksheet : creates
TextbookPassage "1" -- "N" LessonMetaphor : provides
SimplificationResult "1" -- "N" AudioNarration : narrates
TextbookPassage "1" -- "N" Flashcard : extracts
TextbookPassage "1" -- "N" ConceptNode : maps
```

## Approach
1. **UI Dashboard (Streamlit)**:
   - Construct a single-page web app with distinct columns, navigation selectors, and cards.
   - Use two-column grids to showcase side-by-side Plain English and Janaranjaka Hindi simplifications.
   - Separate functionality into distinct navigation sections (Lesson Simplifier & TTS, Auto-Quiz Generator, Real-World Analogy Engine, Feedback, Flashcards & Mind Map, Weakness Mapping).
   - Maintain conversational parameters, generated outputs, audio cache tracks, and progress markers in session states to prevent page refreshes from wiping data.

2. **Local Inference & API Execution**:
   - Communicate with the local Ollama instance (defaulting to `http://localhost:11434`) using the standard client.
   - Support a Google Gemini cloud backend (e.g., `gemini-2.0-flash`) as an alternative backend, requiring an API key input in the sidebar.
   - Use system prompts with explicit formatting rules (such as JSON output schemas) and few-shot examples for colloquial translations, quiz structures, and concept relationships.

3. **Audio Synthesis Pipeline**:
   - Integrate `gTTS` (Google Text-to-Speech) for high-quality English (en) and Hindi (hi) synthesis, writing files locally.
   - Maintain cached audio files in a local `.temp_audio/` directory based on SHA-256 text and language hashes to prevent redundant synthesis API calls.

4. **Document and Image Parsing**:
   - Extract text content from `.txt` and `.pdf` files natively using Python libraries like `pypdf`.
   - Provide an optional OCR feature using `Pillow` and `pytesseract` that degrades gracefully if system-level Tesseract is not installed.

5. **Flashcard Spaced Repetition (SM-2)**:
   - Extract key terminology and definitions using local/cloud LLMs.
   - Implement the SM-2 algorithm to adjust intervals based on recall quality scores (0 to 5).
   - Persist flashcard statistics and review intervals to local storage.

6. **Feedback System**:
   - Store user-provided feedback (name, email, comments, timestamp) into a Firestore database when a firebase config file is present.

7. **Weakness Mapping**:
   - Track quiz attempt results by question topic and display success metrics to identify concepts requiring review.

## Structure
### Dependencies
1. `app.py` (Streamlit entrypoint) depends on `services.llm_service`, `services.tts_service`, `services.parser_service`, and `services.firebase_service`.
2. `services.llm_service` depends on `ollama` Python client and `google-genai` client.
3. `services.tts_service` depends on `gtts` and `hashlib`.
4. `services.parser_service` depends on `pypdf`, `PIL` (Pillow), and optionally `pytesseract`.
5. `services.firebase_service` depends on `firebase-admin` SDK.

### Layered Architecture
- **View Layer**: `app.py` coordinates widgets, handles triggers, manages UI layouts, and interacts with session states.
- **Service Layer**:
  - `services/llm_service.py`: Encapsulates Ollama & Gemini requests, system prompt templates, progress saving/loading, and quiz tracking.
  - `services/tts_service.py`: Directs gTTS file creation and caches audio.
  - `services/parser_service.py`: Controls document loading and OCR parsing.
  - `services/firebase_service.py`: Integrates Firestore feedback storage.
- **Model Layer**: `models.py` contains basic dataclasses representing structured domain assets including `Flashcard` and `ConceptNode`.

## Operations

### Create Domain Models - `models.py`
1. **Responsibility**: Model the structured representation of business concepts.
2. **Classes**:
   - `TextbookPassage` (dataclass):
     - `text_content`: str
     - `image_path`: Optional[str]
   - `SimplificationResult` (dataclass):
     - `plain_english_text`: str
     - `colloquial_hindi_text`: str
   - `QuizQuestion` (dataclass):
     - `question_type`: str (e.g., "MCQ", "Fill-in-the-blank", "True/False")
     - `question_text`: str
     - `options`: list[str] (empty for non-MCQ)
     - `correct_answer`: str
     - `topic`: str
   - `AssessmentWorksheet` (dataclass):
     - `questions`: list[QuizQuestion]
     - Method `to_markdown(self) -> str`: Iterates over `questions`, formatting them into a structured Markdown printable sheet containing tables for MCQs and simple sections for other types, plus an answer key at the bottom.
   - `Flashcard` (dataclass):
     - `term`: str
     - `definition`: str
     - `next_review`: Optional[float] (Unix timestamp)
     - `interval`: int
     - `repetitions`: int
     - `ef`: float
     - Method `review(self, quality: int) -> None`: Implements the SM-2 algorithm to adjust `repetitions`, `interval`, `ef`, and calculates the `next_review` timestamp based on user feedback quality.
   - `ConceptNode` (dataclass):
     - `id`: str
     - `label`: str
     - `children`: list[ConceptNode]

### Create LLM Service - `services/llm_service.py`
1. **Responsibility**: Standardize and orchestrate local Ollama prompts, Gemini API requests, progress persistence, and parsing.
2. **Methods**:
   - `check_ollama_status(url: str) -> bool`: Verifies connection to the local Ollama daemon.
   - `simplify_text(text: str, model: str) -> SimplificationResult`:
     - System prompt guidelines: Refine text. Output side-by-side versions. Strip jargon from English. Use Janaranjaka Hindi (Colloquial, easy dialects).
     - Returns a populated `SimplificationResult`.
   - `generate_quiz(text: str, model: str, num_questions: int) -> AssessmentWorksheet`:
     - System prompt guidelines: Strictly limit quiz generation to facts explicitly mentioned in the provided text. Request structured format containing MCQs, Fill-in-the-blanks, and True/False questions, including a specific topic label for each.
     - Parses the output to construct `QuizQuestion` objects and returns `AssessmentWorksheet`.
   - `generate_analogy(topic: str, context_text: str, model: str) -> str`:
     - System prompt guidelines: Generate localized analogies explaining the scientific or mathematical topic using elements common in rural or suburban Indian household environments (e.g., curd churning, cycle wheels, agricultural processes).
   - `generate_flashcards(text: str, model: str) -> list[Flashcard]`:
     - Extractor method that uses LLM to identify important vocabulary words and definitions from the textbook passage, returning a list of `Flashcard` objects.
   - `extract_simple_concept_pairs(text: str, model: str) -> list[dict]`:
     - Extractor method using LLM to output key concept connections (parent-child relationship pairs) in a JSON schema structure for hierarchical visualization.
   - `record_quiz_response(topic: str, is_correct: bool) -> None`:
     - Tracks correct vs total quiz responses by topic.
   - `get_topic_stats() -> dict`:
     - Returns the tracked correct and total attempts count for each topic.
   - `save_user_progress(flashcards: list, current_index: int, topic_stats: dict) -> None`:
     - Serializes and saves review history, flashcard progress, and topic metrics into a local `data/user_progress.json` file.
   - `load_user_progress() -> dict`:
     - Loads cached review states, flashcards, and topic statistics from the local progress file if it exists.

### Create TTS Service - `services/tts_service.py`
1. **Responsibility**: Manage audio generation and cache MP3 outputs.
2. **Methods**:
   - `synthesize_audio(text: str, language: str) -> str`:
     - Generates a SHA-256 hash of the text + language combination. Maps English to `en` and Hindi to `hi`.
     - Checks if `.temp_audio/{hash}.mp3` exists. If not, runs `gTTS(text=text, lang=language)` and saves the result to the cache directory.
     - Returns the absolute file path of the MP3 file.
   - `clear_cache()`: Empties the cache directory.

### Create Parser Service - `services/parser_service.py`
1. **Responsibility**: Parse textbook raw inputs.
2. **Methods**:
   - `parse_file(uploaded_file) -> str`:
     - Identifies file extension.
     - If `.txt`, decodes text.
     - If `.pdf`, reads pages using `pypdf` and extracts text content.
     - If image format (`.png`, `.jpg`, `.jpeg`), attempts OCR using PIL and `pytesseract`. If `pytesseract` imports fail or Tesseract is missing, raises a clear dependency error asking the user to copy-paste the text or install Tesseract.

### Create Firebase Service - `services/firebase_service.py`
1. **Responsibility**: Manage Firebase applications and document addition.
2. **Methods**:
   - `__init__(self)`: Checks for `firebase_config.json` in root and initializes `firebase_admin` app and Firestore client.
   - `add_feedback(data: dict) -> None`: Validates feedback text presence and adds a feedback document containing name, email, feedback content, and timestamp to the `feedback` collection.

### Create Streamlit Dashboard - `app.py`
1. **Responsibility**: Main UI dashboard container and state manager.
2. **Layout Logic**:
   - Title: "VidyaAI - Bilingual Localized Lesson Assistant"
   - Sidebar:
     - LLM Backend selection (Ollama local vs Google Gemini).
     - Ollama base URL input and model selection dropdown (defaults: `llama3`, `phi3`).
     - Connection status indicator.
     - Google Gemini API key and model selection inputs (active when Gemini backend chosen).
     - Cache clearing button for synthesized audio speech.
   - Navigation selector dropdown in main panel:
     - **📖 Lesson Simplifier & TTS**:
       - Text area and file uploader. Character validation check.
       - "Simplify & Translate Lesson" button.
       - Outputs side-by-side: Plain English & Janaranjaka Hindi blocks.
       - Audio synthesis activation and playback buttons for each translation.
     - **📝 Auto-Quiz Generator**:
       - Button to generate questions strictly from the passage context.
       - Interactive quiz review: MCQ radio choices, True/False buttons, and Fill-in-the-blank inputs.
       - Scoring grading submission that records topic-level statistics.
       - Export options to download the assessment sheet as Markdown or text.
     - **🌾 Real-World Analogy Engine**:
       - Topic concept input and analogy generator utilizing rural-Indian settings.
     - **🗣️ Feedback**:
       - Form inputting name, email, and feedback remarks persisting into Firestore.
     - **📇 Flashcards & Mind Map**:
       - Interactive AI Flashcard Generator utilizing the SM-2 algorithm. Render flashcards with card flip effects (Reveal Definition), scoring metrics buttons (Forgot, Hard, Good, Easy) adjusting retention rates, and statistics printout.
       - Concept map outline listing parent-child relationships with export controls.
     - **📊 Weakness Mapping**:
       - Display summary stats: total answers tracked, total correct answers, and conceptual breakdowns with advice guidelines per topic.

## Norms
1. **Typing Standards**: Implement explicit type hint annotations for all service functions and return types.
2. **State Storage**: Store inputs, simplified text results, worksheet questions, and generated analogies in `st.session_state` to survive Streamlit widget interactions.
3. **Audio Cache Management**: Initialize a folder named `.temp_audio/` at app start to cache MP3s. Add the folder path to `.gitignore` to prevent committing audio artifacts.
4. **Imports**: Keep system dependencies safe. Import `pytesseract` inside a try-except block to guarantee runtime compatibility for users without local Tesseract binaries.

## Safeguards
1. **No External Paid Keys Forced**: Support Ollama local operation by default to avoid online subscription costs.
2. **Connection Health Check**: Display a configuration instructions warning overlay if Ollama status returns offline.
3. **Input Range Checking**: Warn the teacher if input text exceeds 15,000 characters to avoid local model limitations.
4. **Context Constraints**: Force strict grounding in LLM system templates to ensure generated quizzes do not incorporate external knowledge beyond the provided textbook passage.
