import json
import logging
import hashlib
from typing import List, Tuple, Optional, Dict, Any
import urllib.request
import urllib.error
import urllib.parse
import os

import ollama
try:
    from google import genai as genai_client
    from google.genai import types as genai_types
    _genai_available = True
except ImportError:
    genai_client = None
    genai_types = None
    _genai_available = False
from models import SimplificationResult, QuizQuestion, AssessmentWorksheet, Flashcard

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(
            self,
            base_url: str = "http://localhost:11434",
            google_api_key: Optional[str] = None,
            google_model_name: Optional[str] = None) -> None:
        self.base_url = base_url
        # Initialize Ollama client with a generous timeout (e.g., 300 seconds) to avoid hanging on long local requests.
        self.client = ollama.Client(host=base_url, timeout=300)
        # Google Gemini configuration
        self.google_api_key = google_api_key
        self.use_google = bool(google_api_key)
        # Use provided model name or default
        self.google_model_name = google_model_name or "gemini-2.0-flash"
        self._genai_client = None
        if self.use_google:
            if not _genai_available or genai_client is None:
                logger.error("Google Gemini requested but google-genai package is not installed. Run: pip install google-genai")
                self.use_google = False
            else:
                self._genai_client = genai_client.Client(api_key=self.google_api_key)
        # Initialize caches
        self._quiz_cache: Dict[Tuple[str, str, int], str] = {}
        self._simplify_cache: Dict[Tuple[str, str], SimplificationResult] = {}
        self._flashcard_cache: Dict[Tuple[str, str], List[Flashcard]] = {}
        self._concept_graph_cache: Dict[Any, Any] = {}
        self._simple_pair_cache: Dict[Any, Any] = {}
        self.topic_stats: Dict[str, Dict[str, int]] = {}

    def _google_chat(self, system_prompt: str, user_content: str, temperature: float = 0.3) -> str:
        """Helper to invoke Google Gemini via the new google-genai SDK."""
        if not _genai_available or self._genai_client is None or genai_types is None:
            raise RuntimeError("google-genai is not available. Run: pip install google-genai")

        # Try primary model then fallbacks
        models_to_try = [self.google_model_name]
        for fb in ["gemini-2.0-flash", "gemini-1.5-flash-latest", "gemini-1.5-pro-latest"]:
            if fb not in models_to_try:
                models_to_try.append(fb)

        last_error = None
        for model_name in models_to_try:
            try:
                response = self._genai_client.models.generate_content(
                    model=model_name,
                    contents=user_content,
                    config=genai_types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=temperature,
                    )
                )
                if model_name != self.google_model_name:
                    logger.info(f"Using fallback Gemini model: {model_name}")
                return response.text or ""
            except Exception as e:
                err_str = str(e)
                if "404" in err_str or "not found" in err_str.lower():
                    logger.warning(f"Gemini model '{model_name}' not found, trying next...")
                    last_error = e
                    continue
                logger.error(f"Google Gemini error with model '{model_name}': {e}")
                raise

        raise RuntimeError(
            f"All Gemini models failed. Last error: {last_error}. "
            "Please check your API key and model name."
        )

    def check_ollama_status(self) -> bool:
        """Verifies if the local Ollama service is reachable."""
        try:
            parsed = urllib.parse.urlparse(self.base_url)
            if parsed.scheme not in ("http", "https"):
                return False
            host = parsed.netloc or parsed.path
            import http.client
            if parsed.scheme == "https":
                conn = http.client.HTTPSConnection(host, timeout=2)
            else:
                conn = http.client.HTTPConnection(host, timeout=2)
            conn.request("GET", "/api/tags")
            response = conn.getresponse()
            status = response.status == 200
            conn.close()
            return status
        except Exception:
            return False

    def get_available_models(self) -> List[str]:
        """Fetches the list of models pulled locally in Ollama."""
        try:
            models_response = self.client.list()
            return [model.get('name') or model.get('model') for model in models_response.get('models', []) if model]
        except Exception as e:
            logger.error(f"Error fetching models: {e}")
            return ["llama3", "phi3"]

    def simplify_text_bulk(self, texts: List[str], model: str) -> List[SimplificationResult]:
        """Processes multiple texts in chunks, returning results."""
        return [self.simplify_text(text, model) for text in texts]

    def simplify_text(self, text: str, model: str) -> SimplificationResult:
        """Simplifies the textbook passage into plain English and colloquial Hindi side‑by‑side."""
        if len(text) > 15000:
            # Split into manageable chunks and return first result
            return self.simplify_text_bulk(self._chunk_text(text, 15000), model)[0]

        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cache_key = (text_hash, model)
        if cache_key in self._simplify_cache:
            return self._simplify_cache[cache_key]

        system_prompt = (
            "You are a localized education helper. Simplify the user's textbook passage.\n"
            "Deliver two simplified outputs:\n"
            "1. Plain English (Level‑appropriate): Simplify complex sentences, remove academic jargon, and keep it clear for students.\n"
            "2. Janaranjaka Hindi (Colloquial Hindi): Translate or convert the textbook passage into conversational, easy‑to‑understand Hindi spoken in daily life (like in a rural or suburban Indian village). Avoid formal, academic Sanskritized words. Instead, use simple, common words that kids can relate to easily.\n"
            "Respond ONLY with a JSON object matching this schema: {\"plain_english\": ..., \"colloquial_hindi\": ...}. No extra text.")
        user_content = f"Passage to simplify:\n{text}"
        # Attempt Google Gemini first
        if self.use_google:
            try:
                raw = self._google_chat(system_prompt, user_content)
                # Strip markdown JSON fences if present
                raw = raw.strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                data = json.loads(raw)
                result = SimplificationResult(
                    plain_english_text=data.get("plain_english", "No English translation generated."),
                    colloquial_hindi_text=data.get("colloquial_hindi", "No Hindi translation generated.")
                )
                self._simplify_cache[cache_key] = result
                return result
            except Exception as e:
                logger.error(f"Google Gemini simplify error: {e}")
                # Don't fall through to Ollama — the model name would be wrong
                return SimplificationResult(
                    plain_english_text=f"⚠️ Google Gemini error: {str(e)}",
                    colloquial_hindi_text="Google Gemini error — please check your API key in the sidebar."
                )
        # Ollama path (only when not using Google)
        try:
            response = self.client.chat(
                model=model,
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
                options={"temperature": 0.3},
            )
            raw_content = response["message"]["content"] if response else ""
            data = json.loads(raw_content) if raw_content else {}
            result = SimplificationResult(
                plain_english_text=data.get("plain_english", ""),
                colloquial_hindi_text=data.get("colloquial_hindi", "")
            )
            self._simplify_cache[cache_key] = result
            return result
        except Exception as e:
            logger.error(f"Error simplifying text with Ollama: {e}")
            return SimplificationResult(
                plain_english_text=f"⚠️ Ollama error: {str(e)}",
                colloquial_hindi_text="Ollama error. Is Ollama running? Check the sidebar status."
            )

    def generate_quiz(self, text: str, model: str, num_questions: int = 15) -> AssessmentWorksheet:
        """Generate a quiz with a given number of questions, ensuring a fallback if LLM fails."""
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cache_key = (text_hash, model, num_questions)
        if cache_key in self._quiz_cache:
            raw_json = self._quiz_cache[cache_key]
        else:
            system_prompt = (
                "You are an assessment worksheet generator. Based strictly on the textbook passage provided, "
                f"generate exactly {num_questions} questions total. Do not introduce outside information or make up facts. "
                "Each question must have a 'topic' field specifying the precise sub‑concept of the passage it assesses. "
                "Generate three types of questions: MCQ (4 options), Fill‑in‑the‑blank (use ___), and True/False.\n"
                "Respond ONLY with a JSON object matching this schema: {\"questions\": [{\"question_type\": ..., \"question_text\": ..., \"options\": [...], \"correct_answer\": ..., \"topic\": ...}]}. No extra text."
            )
            user_content = f"Textbook passage:\n{text}"
            raw_json = ""
            if self.use_google:
                try:
                    raw_json = self._google_chat(system_prompt, user_content)
                    # Strip markdown fences
                    raw_json = raw_json.strip()
                    if raw_json.startswith("```"):
                        raw_json = raw_json.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                except Exception as e:
                    logger.error(f"Google Gemini quiz generation error: {e}")
                    # Don't fall through to Ollama — return error quiz
                    return AssessmentWorksheet(questions=[QuizQuestion(
                        question_type="True/False",
                        question_text=f"⚠️ Google Gemini error: {str(e)}",
                        options=[], correct_answer="N/A", topic="Error"
                    )])
            else:
                try:
                    response = self.client.chat(
                        model=model,
                        messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
                        options={"temperature": 0.2, "max_tokens": 2048},
                        format="json",
                    )
                    if response and response.get("message") and response["message"].get("content"):
                        raw_json = response["message"]["content"]
                except Exception as e:
                    logger.error(f"Ollama quiz generation error: {e}")
            self._quiz_cache[cache_key] = raw_json
        try:
            data = json.loads(raw_json) if raw_json else {"questions": []}
        except Exception as e:
            logger.error(f"Failed to parse quiz JSON: {e}")
            data = {"questions": []}
        # If no questions were generated, create placeholder questions
        if not data.get("questions"):
            placeholder_qs = []
            for i in range(1, num_questions + 1):
                placeholder_qs.append({
                    "question_type": "True/False",
                    "question_text": f"Placeholder question {i}: True or False?",
                    "options": [],
                    "correct_answer": "True",
                    "topic": "Placeholder"
                })
            data["questions"] = placeholder_qs
        questions_list = [
            QuizQuestion(
                question_type=item.get("question_type", "MCQ"),
                question_text=item.get("question_text", ""),
                options=item.get("options", []),
                correct_answer=item.get("correct_answer", ""),
                topic=item.get("topic", "General")
            )
            for item in data.get("questions", [])
        ]
        return AssessmentWorksheet(questions=questions_list)

    def _chunk_text(self, text: str, max_len: int = 3000) -> List[str]:
        """Return a list of text chunks, each <= max_len characters."""
        return [text[i:i + max_len] for i in range(0, len(text), max_len)]

    # Flashcard helpers
    def generate_flashcards(self, text: str, model: str) -> List[Flashcard]:
        """Public wrapper for extracting flashcards."""
        return self.extract_flashcards(text, model)

    def extract_flashcards(self, text: str, model: str) -> List[Flashcard]:
        """Extracts key vocabulary and definitions from the text and returns them as Flashcard objects."""
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cache_key = (text_hash, model)
        if cache_key in self._flashcard_cache:
            return self._flashcard_cache[cache_key]

        system_prompt = (
            "You are a vocabulary extractor. Analyze the provided textbook passage and extract "
            "the most important key terms, academic concepts, or vocabulary words, along with "
            "clear, level-appropriate definitions for students.\n"
            "Respond ONLY with a JSON object matching this schema: "
            "{\"flashcards\": [{\"term\": \"term name\", \"definition\": \"simple explanation of term\"}]}. "
            "No extra conversational text."
        )
        user_content = f"Textbook passage:\n{text}"

        raw_json = ""
        if self.use_google:
            try:
                raw_json = self._google_chat(system_prompt, user_content)
                raw_json = raw_json.strip()
                if raw_json.startswith("```"):
                    raw_json = raw_json.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            except Exception as e:
                logger.error(f"Google Gemini flashcard error: {e}")
                return [Flashcard(term="⚠️ Error", definition=f"Google Gemini error: {str(e)}")]
        else:
            try:
                response = self.client.chat(
                    model=model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
                    options={"temperature": 0.3},
                    format="json"
                )
                if response and response.get("message") and response["message"].get("content"):
                    raw_json = response["message"]["content"]
            except Exception as e:
                logger.error(f"Ollama flashcard error: {e}")

        flashcards = []
        if raw_json:
            try:
                data = json.loads(raw_json)
                for item in data.get("flashcards", []):
                    term = item.get("term", "").strip()
                    definition = item.get("definition", "").strip()
                    if term and definition:
                        flashcards.append(Flashcard(term=term, definition=definition))
            except Exception as e:
                logger.error(f"Error parsing flashcards JSON: {e}")

        if not flashcards:
            flashcards.append(Flashcard(term="No flashcards generated",
                                        definition="Try generating again or check your LLM connection."))

        self._flashcard_cache[cache_key] = flashcards
        return flashcards

    def extract_simple_concept_pairs(self, text: str, model: str) -> List[Dict[str, str]]:
        """Extracts parent-child concept pairs from the text for mind map visualization."""
        text_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cache_key = (text_hash, model)
        if cache_key in self._simple_pair_cache:
            return self._simple_pair_cache[cache_key]

        system_prompt = (
            "You are a conceptual mapping tool. Analyze the provided textbook passage "
            "and extract parent-child relationship pairs between concepts to form a hierarchical mind map.\n"
            "For example, if the passage is about Photosynthesis, the parent might be 'Photosynthesis' "
            "and the children might be 'Light Reaction' and 'Dark Reaction'. Keep definitions brief.\n"
            "Respond ONLY with a JSON object matching this schema: "
            "{\"pairs\": [{\"parent\": \"parent concept\", \"child\": \"child concept\"}]}. "
            "No extra conversational text."
        )
        user_content = f"Textbook passage:\n{text}"

        raw_json = ""
        if self.use_google:
            try:
                raw_json = self._google_chat(system_prompt, user_content)
                raw_json = raw_json.strip()
                if raw_json.startswith("```"):
                    raw_json = raw_json.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            except Exception as e:
                logger.error(f"Google Gemini concept map error: {e}")
                return [{"parent": "⚠️ Error", "child": f"Google Gemini error: {str(e)}"}]
        else:
            try:
                response = self.client.chat(
                    model=model,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_content}],
                    options={"temperature": 0.3},
                    format="json"
                )
                if response and response.get("message") and response["message"].get("content"):
                    raw_json = response["message"]["content"]
            except Exception as e:
                logger.error(f"Ollama concept map error: {e}")

        pairs = []
        if raw_json:
            try:
                data = json.loads(raw_json)
                for item in data.get("pairs", []):
                    parent = item.get("parent", "").strip()
                    child = item.get("child", "").strip()
                    if parent and child:
                        pairs.append({"parent": parent, "child": child})
            except Exception as e:
                logger.error(f"Error parsing concept pairs JSON: {e}")

        # Fallback placeholder if none extracted
        if not pairs:
            pairs.append({"parent": "Textbook Passage", "child": "Placeholder concept"})

        self._simple_pair_cache[cache_key] = pairs
        return pairs

    def generate_analogy(self, topic: str, context_text: str, model: str) -> str:
        """
        Generates real-world metaphors/analogies for abstract concepts, tailored
        to rural and suburban Indian school children.
        """
        system_prompt = (
            "You are a rural school science and math teacher. Explain the topic/concept provided "
            "using relatable everyday analogies that rural or suburban students in India see daily "
            "(e.g., churning curd to make butter, drawing water from a well, cycle wheels in rainy weather, "
            "balancing grocery scales, playing marbles/gilli-danda, shadows on classroom walls, etc.).\n"
            "Avoid complex Western analogies (like ski lifts, subways, or blenders). "
            "Use warm, storytelling-based explanations. Render the output in clean, formatted Markdown."
        )

        user_content = f"Topic to explain: {topic}\n\nContext context (if helpful):\n{context_text}"

        if self.use_google:
            try:
                return self._google_chat(system_prompt, user_content, temperature=0.7)
            except Exception as e:
                logger.error(f"Google Gemini analogy error: {e}")

        try:
            response = self.client.chat(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                options={"temperature": 0.7}
            )
            return response["message"]["content"]
        except Exception as e:
            logger.error(f"Error generating analogy: {e}")
            return f"Failed to generate analogy. Error: {str(e)}"

    def record_quiz_response(self, topic: str, is_correct: bool) -> None:
        """Records quiz answers to calculate weaknesses by topic."""
        if not topic:
            topic = "General"
        if topic not in self.topic_stats:
            self.topic_stats[topic] = {"total": 0, "correct": 0}
        self.topic_stats[topic]["total"] += 1
        if is_correct:
            self.topic_stats[topic]["correct"] += 1

    def get_topic_stats(self) -> Dict[str, Dict[str, int]]:
        """Returns the accumulated quiz statistics by topic."""
        return self.topic_stats

    def save_user_progress(self, flashcards: List[Flashcard], current_index: int, topic_stats: dict) -> None:
        """Save flashcard progress and topic stats to a local JSON file.
        The file is stored at `data/user_progress.json` relative to the project root.
        """
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
        os.makedirs(data_dir, exist_ok=True)
        serialized = [
            {
                "term": fc.term,
                "definition": fc.definition,
                "next_review": fc.next_review,
                "interval": fc.interval,
                "repetitions": fc.repetitions,
                "ef": fc.ef,
            }
            for fc in flashcards
        ]
        progress = {
            "flashcards": serialized,
            "current_card_index": current_index,
            "show_definition": False,
            "topic_stats": topic_stats,
        }
        file_path = os.path.join(data_dir, "user_progress.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)

    def load_user_progress(self) -> dict:
        """Load persisted user progress if the JSON file exists.
        Returns a dictionary with keys: flashcards, current_card_index, show_definition, topic_stats.
        """
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
        file_path = os.path.join(data_dir, "user_progress.json")
        if not os.path.exists(file_path):
            return {}
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.topic_stats = data.get("topic_stats", {})
                return data
        except Exception as e:
            logger.error(f"Error loading user progress: {e}")
            return {}
