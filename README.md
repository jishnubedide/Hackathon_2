# VidyaAI: Bilingual Localized Lesson Assistant 🎓

VidyaAI is a **Free and Open-Source Software (FOSS)** web application designed specifically for state-board and government school teachers in India. It simplifies complex textbook passages (English or Hindi), generates strictly context-grounded classroom assessments, provides localized analogies rooted in rural/suburban environments, and synthesizes audio narrations. 

Additionally, the app supports vocabulary flashcards powered by the **SM-2 Spaced Repetition algorithm**, concept hierarchy mapping, student weakness diagnostics, and user feedback tracking.

---

## 🌟 Key Features

1. **📖 Lesson Simplifier & Text-to-Speech (TTS)**
   - Translates and simplifies complex academic text into **Plain English** and **Janaranjaka Hindi** (colloquial, easy-to-understand dialects) side-by-side.
   - Provides audio narration for both languages, cached locally to save bandwidth.

2. **📝 Auto-Quiz Generator**
   - Automatically builds assessments featuring Multiple Choice Questions (MCQ), Fill-in-the-blanks (`___`), and True/False checkpoints.
   - Ensures strict alignment and context-grounding: questions are strictly limited to facts explicitly mentioned in the text.
   - Exporatble to printable Markdown (.md) or Plain Text (.txt) formats.

3. **🌾 Real-World Analogy Engine**
   - Translates abstract scientific, logical, or mathematical concepts into localized analogies common in rural Indian households (e.g., curd churning, cycle wheels, agricultural scales).

4. **📇 Flashcards & Concept Maps**
   - Automatically extracts vocabulary terms and definitions.
   - Includes an interactive spaced repetition interface using the standard **SM-2 algorithm** (Forgot, Hard, Good, Easy ratings) to optimize student retention.
   - Generates hierarchical parent-child conceptual outlines and maps.

5. **📊 Weakness Mapping & Remediation**
   - Measures quiz attempt history by sub-topic.
   - Pinpoints conceptual gaps and provides color-coded master status ratings.
   - Offers single-click remedial analogy generations for low-performing topics.

6. **🗣️ Feedback Integration**
   - An optional feedback intake module that records teacher inputs, names, emails, and ratings directly into a cloud **Firebase Firestore** collection.

---

## 🏗️ Architecture & Project Structure

The project follows a clean, layered architecture separating user interfaces, services, and models:

```
Hackathon_2/
├── app.py                      # Streamlit view layer, UI layouts, and state management
├── models.py                   # Data layer containing business models (Flashcards, Quizzes, etc.)
├── requirements.txt            # Project library dependencies
├── pyrightconfig.json          # Static type-checking configuration
├── .flake8                     # Flake8 style-checking settings
├── .gitlab-ci.yml              # GitLab CI/CD pipeline configuration
├── data/
│   └── user_progress.json      # Local progress caching (Spaced repetition stats)
└── services/
    ├── llm_service.py          # Local Ollama and Google Gemini client orchestration
    ├── tts_service.py          # gTTS synthesis and file caching manager
    ├── parser_service.py       # PDF/TXT parsing and PIL/Tesseract OCR document reader
    └── firebase_service.py     # Firestore feedback integration module
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10 or higher.
- [Ollama](https://ollama.com) installed locally on your system.

### 1. Clone & Set Up Environment
Activate the virtual environment and install the required dependencies:
```bash
# Navigate to the project folder
cd Hackathon_2

# Activate virtual environment
source .venv/bin/activate

# Install libraries
pip install -r requirements.txt
```

### 2. Configure Local LLM (Ollama)
Ensure the Ollama application is launched and running. Pull the required models in your terminal:
```bash
ollama pull llama3
```

### 3. Run the App
Launch the Streamlit web dashboard:
```bash
streamlit run app.py
```
Open `http://localhost:8501/` in your browser.

---

## ⚙️ Configuration & Options

- **LLM Backends**:
  - **Ollama (local)**: Runs locally on your laptop without internet or subscription costs (defaults to `llama3` or `phi3`).
  - **Google Gemini**: Select Gemini in the sidebar, input your Google API Key, and use cloud models (e.g., `gemini-2.0-flash`).
- **Tesseract OCR (Optional)**:
  - If you wish to parse screenshots or images of textbook pages, install Tesseract OCR on your system. On macOS:
    ```bash
    brew install tesseract
    ```
- **Firebase Feedback (Optional)**:
  - Place a `firebase_config.json` file in the project root to enable the optional feedback submission form.

---

## 🔄 GitLab CI/CD Pipeline

The project features a continuous integration pipeline defined in [.gitlab-ci.yml](file:///Users/jishnu/Desktop/Hackathon_2/.gitlab-ci.yml) consisting of three stages:

1. **Lint Stage (`lint`)**:
   - Runs `flake8` for PEP8 compliance.
   - Runs `pyright` to perform static type verification.
2. **Security Stage (`security`)**:
   - Runs `bandit` to identify security vulnerabilities (configured with secure SHA-256 hashing constraints).
3. **Test Stage (`test`)**:
   - Runs compilation checks (`py_compile`) across all python files.
