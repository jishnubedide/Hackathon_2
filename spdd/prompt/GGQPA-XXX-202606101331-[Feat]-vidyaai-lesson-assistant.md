# VidyaAI Bilingual Localized Lesson Assistant

## Requirements
- **Core Goal**: Create a Free and Open-Source Software (FOSS) web application for state-board and government school teachers to simplify textbook passages (English or Telugu), generate strict context-grounded quizzes, provide localized analogies for rural/suburban students, and supply speech narration.
- **Scope**: Operate fully on local infrastructure using Ollama running quantized models (e.g., Llama-3-8B or Phi-3-mini) on consumer laptops, with gTTS for audio synthesis.
- **User Value**: Streamline the creation of bilingual classroom resources and printable lesson assessments without incurring API costs.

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
    +str colloquial_telugu_text
}

class QuizQuestion {
    +str question_type
    +str question_text
    +list options
    +str correct_answer
}

class AssessmentWorksheet {
    +list questions
    +to_markdown() str
    +to_text() str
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

TextbookPassage "1" -- "1" SimplificationResult : generates
TextbookPassage "1" -- "1" AssessmentWorksheet : creates
TextbookPassage "1" -- "N" LessonMetaphor : provides
SimplificationResult "1" -- "N" AudioNarration : narrates
```

## Approach
1. **UI Dashboard (Streamlit)**:
   - Construct a single-page web app with distinct columns and cards.
   - Use two-column grids to showcase the side-by-side Plain English and Janaranjaka Telugu simplifications.
   - Maintain conversational parameters and outputs in `st.session_state` to prevent re-runs from wiping data or triggering redundant LLM calls.

2. **Local Inference Execution**:
   - Communicate with the local Ollama instance (defaulting to `http://localhost:11434`) using the standard `ollama` Python package or native HTTP requests.
   - Construct system prompts containing explicit instructions and few-shot examples for translation into colloquial local Telugu dialects.
   - Control generation parameters (e.g., lower temperature for quiz generation to ensure strict grounding, higher temperature for creative metaphors).

3. **Audio Synthesis Pipeline**:
   - Integrate `gTTS` (Google Text-to-Speech) for high-quality English and Telugu synthesis, writing to temporary files.
   - Maintain cached audio files in a local `.temp_audio/` directory based on md5 text hashes to prevent redundant synthesis API calls.

4. **Document and Image Parsing**:
   - Extract text content from `.txt` and `.pdf` files natively using Python libraries like `pypdf`.
   - Provide an optional OCR feature using `Pillow` and `pytesseract` that degrades gracefully if system-level Tesseract is not installed.

## Structure
### Dependencies
1. `app.py` (Streamlit entrypoint) depends on `services.llm_service`, `services.tts_service`, and `services.parser_service`.
2. `services.llm_service` depends on the `ollama` Python client.
3. `services.tts_service` depends on `gtts` and `hashlib`.
4. `services.parser_service` depends on `pypdf`, `PIL` (Pillow), and optionally `pytesseract`.

### Layered Architecture
- **View Layer**: `app.py` coordinates widgets, handles triggers, manages UI layouts, and interacts with session states.
- **Service Layer**:
  - `services/llm_service.py`: Encapsulates Ollama requests and system prompt templates.
  - `services/tts_service.py`: Directs gTTS file creation and caches audio.
  - `services/parser_service.py`: Controls document loading and OCR parsing.
- **Model Layer**: `models.py` contains basic dataclasses representing structured domain assets.

## Operations

### Create Domain Models - `models.py`
1. **Responsibility**: Model the structured representation of business concepts.
2. **Classes**:
   - `TextbookPassage` (dataclass):
     - `text_content`: str
     - `image_path`: Optional[str]
   - `SimplificationResult` (dataclass):
     - `plain_english_text`: str
     - `colloquial_telugu_text`: str
   - `QuizQuestion` (dataclass):
     - `question_type`: str (e.g., "MCQ", "Fill-in-the-blank", "True/False")
     - `question_text`: str
     - `options`: list[str] (empty for non-MCQ)
     - `correct_answer`: str
   - `AssessmentWorksheet` (dataclass):
     - `questions`: list[QuizQuestion]
     - Method `to_markdown(self) -> str`: Iterates over `questions`, formatting them into a structured Markdown printable sheet containing tables for MCQs and simple sections for other types.

### Create LLM Service - `services/llm_service.py`
1. **Responsibility**: Standardize and orchestrate local Ollama prompts and parses.
2. **Methods**:
   - `check_ollama_status(url: str) -> bool`: Verifies connection to the local Ollama daemon.
   - `simplify_text(text: str, model: str) -> SimplificationResult`:
     - System prompt guidelines: Refine text. Output side-by-side versions. Strip jargon from English. Use Janaranjaka Telugu (Colloquial, easy dialects).
     - Returns a populated `SimplificationResult`.
   - `generate_quiz(text: str, model: str) -> AssessmentWorksheet`:
     - System prompt guidelines: Strictly limit quiz generation to facts explicitly mentioned in the provided text. Request structured format (e.g., JSON or structured block markers) containing MCQs, Fill-in-the-blanks, and True/False questions.
     - Parses the output to construct `QuizQuestion` objects and returns `AssessmentWorksheet`.
   - `generate_analogy(topic: str, context_text: str, model: str) -> str`:
     - System prompt guidelines: Generate 2-3 localized analogies explaining the scientific or mathematical topic using elements common in rural or suburban Indian household environments (e.g., curd churning, cycle wheels, agricultural processes).

### Create TTS Service - `services/tts_service.py`
1. **Responsibility**: Manage audio generation and cache MP3 outputs.
2. **Methods**:
   - `synthesize_audio(text: str, language: str) -> str`:
     - Generates an md5 hash of the text + language combination.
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

### Create Streamlit Dashboard - `app.py`
1. **Responsibility**: Main UI dashboard container.
2. **Layout Logic**:
   - Title: "VidyaAI - Bilingual Localized Lesson Assistant"
   - Sidebar:
     - Ollama Service URL input.
     - Model selection dropdown (defaults: `llama3`, `phi3`).
     - Connection status indicator (green check if online, red warning if offline).
   - Main Panel tabs:
     - **Tab 1: Simplify Lesson**:
       - Text input box & file uploader.
       - "Simplify Text" trigger button.
       - Displays result in a two-column UI layout (Plain English & Janaranjaka Telugu).
       - Places a play button (`st.button` with speaker emoji) under each text block that dynamically renders `st.audio` when clicked.
     - **Tab 2: Worksheet Generator**:
       - "Generate Worksheet" button.
       - Renders worksheet items sequentially.
       - Provides a download button for the compiled Markdown sheet (`st.download_button`).
     - **Tab 3: Metaphor & Analogy Engine**:
       - Input field for topic/concept.
       - "Generate Analogies" button.
       - Prints localized analogies in formatted text cards.

## Norms
1. **Typing Standards**: Implement explicit type hint annotations for all service functions and return types.
2. **State Storage**: Store inputs, simplified text results, worksheet questions, and generated analogies in `st.session_state` to survive Streamlit widget interactions.
3. **Audio Cache Management**: Initialize a folder named `.temp_audio/` at app start to cache MP3s. Add the folder path to `.gitignore` to prevent committing audio artifacts.
4. **Imports**: Keep system dependencies safe. Import `pytesseract` inside a try-except block to guarantee runtime compatibility for users without local Tesseract binaries.

## Safeguards
1. **No External Paid Keys**: Do not write code importing `openai`, `anthropic`, `google-generativeai`, or requiring online translation APIs.
2. **Connection Health Check**: Display a clear configuration instructions overlay if Ollama status returns `False` on the target port.
3. **Input Range Checking**: Warn the teacher if input text exceeds 4,000 characters, suggesting splitting the text into smaller sections to avoid local model context limitations.
4. **Context Constraints**: Force strict grounding in LLM system templates to ensure generated quizzes do not incorporate external knowledge beyond the provided textbook passage.
