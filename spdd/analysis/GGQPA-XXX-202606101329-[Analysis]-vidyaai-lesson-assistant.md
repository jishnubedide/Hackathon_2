# SPDD Analysis: VidyaAI Localized Lesson Assistant

## Original Business Requirement
```markdown
Project Concept: VidyaAI (Bilingual Localized Lesson Assistant)
Core Philosophy: A completely free, open-source web application designed for state-board and government school teachers. It reads standard textbook passages (English or Telugu) and leverages localized Small Language Models (SLMs) to instantly auto-generate customized classroom teaching resources, operating entirely offline if needed.
Expanded Features Set
1. Contextual "Local-Language" Simplifier
What it does: Standard textbooks often use complex phrasing. The teacher uploads an image or raw text from a chapter.
The AI Twist: The AI refines the text into two distinct outputs side-by-side:
Plain English (Level-appropriate): Strips complex jargon.
Janaranjaka Telugu (Colloquial Telugu): Converts formal textbook Telugu into conversational, easy-to-understand local dialects.
2. Auto-Quiz & Worksheet Engine
What it does: Automates the tedious task of creating lesson assessments.
The AI Twist: Based strictly on the uploaded chapter text (no outside hallucinations), the model generates:
Multiple Choice Questions (MCQs).
Fill in the blanks.
"True or False" conceptual checkpoints.
Export Option: A one-click button to compile these into a clean Markdown table format or a downloadable text file for physical printing.
3. Real-World Metaphor & Analogy Generator
What it does: Helps teachers explain abstract math or science rules using things rural or suburban students interact with daily.
The AI Twist: If a teacher inputs a topic like "Centrifugal Force," the tool generates localized analogies like:
Example output: "It’s like when you churn curd to separate butter at home..." or "It's how water flies off a spinning cycle wheel during the rainy season in our village."
4. Assistive Audio Narrator (TTS Integration)
What it does: Assists visually challenged teachers or students who learn better by listening.
The AI Twist: A mini-audio player component built into the dashboard that synthesizes the generated plain text into spoken audio using open-source Text-to-Speech (TTS) pipelines.
The SSPD Architecture & Tech Stack
To ensure this project aligns perfectly with a FOSS (Free and Open Source Software) hackathon evaluation, steer clear of paid APIs (OpenAI/Claude) and rely entirely on local/open-source execution:
UI Dashboard: Streamlit or Gradio (Fast Python-based frontends that can be built in a single day).
Local Inference Pipeline: Ollama running quantized models like Llama-3-8B-Instruct or Phi-3-mini locally on your MacBook.
Text Processing & Retrieval: LangChain or LlamaIndex to parse raw textbook data blocks.
Audio Synthesis: gTTS (Google TTS) or offline libraries like pyttsx3 / coqui-tts for local speech synthesis.
```

## Domain Concept Identification

### Existing Concepts (from codebase)
- None (This is a completely greenfield project).

### New Concepts Required
- **TextbookPassage**: The core text or image source uploaded by the teacher, acting as the primary contextual source of truth for the entire generation lifecycle.
- **SimplificationResult**: The generated dual side-by-side output containing a level-appropriate Plain English summary and a localized, conversational Janaranjaka Telugu translation.
- **AssessmentWorksheet**: A quiz object containing Multiple Choice Questions (MCQs), Fill-in-the-blanks, and True/False statements generated strictly from the TextbookPassage.
- **LessonMetaphor**: A localized, relatable rural/suburban analogy derived from an abstract scientific or mathematical concept in the passage.
- **AudioNarration**: The synthesized voice audio file of the simplified Plain English or Telugu text, managed for caching and dashboard playback.

### Key Business Rules
- **Offline First Option**: The application should rely on local models (Ollama with Llama-3-8B or Phi-3) and open-source packages to remain deployable and usable on consumer-grade laptops without API costs.
- **Strict Grounding / No Hallucinations**: Assessments must only cover concepts directly supported by the uploaded TextbookPassage, avoiding external knowledge injection.
- **Bilingual & Colloquial Output**: Simplification must render both English and Telugu side-by-side, translating formal textbook Telugu into accessible, colloquial, local dialects.
- **FOSS Stack**: Steering clear of paid proprietary APIs (like OpenAI, Claude) to align with Free and Open Source Software hackathon guidelines.

## Strategic Approach

### Solution Direction
- **UI Architecture**: Develop a single-page web dashboard using **Streamlit**. Streamlit’s column layout makes displaying translation columns side-by-side straightforward and clean.
- **Service Layer**: Implement a modular Python backend:
  - `llm_service.py` to handle prompt engineering and interface with local Ollama instances.
  - `tts_service.py` to handle gTTS (Google TTS) generation and cached MP3 playback.
  - `parser_service.py` to handle textbook file parser functions (PDF/Text/OCR extraction).
- **Control & Data Flow**: 
  1. File/text input uploaded via Streamlit interface.
  2. Extracted text is stored in application state as a `TextbookPassage`.
  3. `llm_service` generates `SimplificationResult`, which is rendered side-by-side.
  4. Teacher triggers worksheet and analogy generation on-demand, which are displayed as formatted markdown tables and lists.
  5. Narration audio generated via TTS is streamed through the native `st.audio` player.

### Key Design Decisions
- **Streamlit vs. Gradio**: We recommend **Streamlit** due to its rich grid layout support (for side-by-side text cards), built-in audio players, markdown tables, download buttons, and ease of state management.
- **Direct HTTP Ollama Calls vs. LangChain**: For simple single-prompt generation tasks, direct Ollama client calls are preferred to avoid the performance and library overhead of LangChain, keeping codebase dependencies lightweight.
- **Bilingual Colloquial Prompting**: Standard quantized SLMs have limited colloquial dialect vocabulary. We will use carefully crafted few-shot system prompts containing custom Telugu dialect examples to guide the local model's output quality.

### Alternatives Considered
- **Offline OCR (pytesseract)**: Adding hard dependencies on local system libraries (like Tesseract OCR) can make setup difficult on some machines. We will treat OCR as an optional plugin, prioritizing copy-pasted text inputs or plain text/PDF uploads.
- **Local Offline TTS (pyttsx3)**: While fully offline, pyttsx3 voice quality is highly robotic, especially for regional languages like Telugu. We will use `gTTS` as the default online synthesis tool but construct the module to easily plug in local synthesizers like `pyttsx3` or `coqui-tts`.

## Risk & Gap Analysis

### Requirement Ambiguities
- **Image Upload Integration**: Does the user expect fully-featured local OCR for images out of the box? Providing local OCR requires system dependencies. We must make OCR optional and handle missing libraries gracefully.
- **Passage Size Limits**: Large chapters can exceed local SLM context boundaries. We need to introduce input size limits or slice text sections for processing.

### Edge Cases
- **Ollama Offline/Missing Model**: If the teacher starts the web app without having Ollama running or the specific model pulled, the application will crash. We will implement startup checks that guide the user on how to run Ollama and pull `llama3`/`phi3`.
- **Poor Local Inference Performance**: Run-times on low-resource hardware might be high. We must use visual loading indicators (spinners) and stream tokens where possible to assure the user the task is in progress.

### Technical Risks
- **Telugu Dialect Accuracy**: Small models (e.g., Phi-3-mini) may output standard formal Telugu instead of conversational/colloquial local dialects. Mitigation: Few-shot prompting and system context reinforcement.
- **Lack of Local Audio Hardware**: Server deployment might cause audio compilation path issues. Mitigation: Cache generated audio files in a local `.temp` directory and serve them statically.

### Acceptance Criteria Coverage
| AC# | Description | Addressable? | Gaps/Notes |
|-----|-------------|--------------|------------|
| 1   | Contextual "Local-Language" Simplifier: dual side-by-side plain English and colloquial Telugu translation | Yes | Easily done with Streamlit columns. Prompt engineering needs few-shot examples. |
| 2   | Auto-Quiz & Worksheet Engine: MCQ, Fill-in-the-blanks, True/False worksheets in Markdown or downloadable text format | Yes | Can use standard prompt structure and Streamlit `st.download_button`. |
| 3   | Real-World Metaphor & Analogy Generator: topic input and localized rural/suburban analogies | Yes | System prompt needs constraints to enforce localized/suburban Indian analogies (e.g., curd churning). |
| 4   | Assistive Audio Narrator: Synthesize plain text to spoken audio with built-in dashboard player | Yes | Can use gTTS writing to temporary mp3 files, rendered via `st.audio`. |
