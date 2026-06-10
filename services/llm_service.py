import json
import logging
from typing import List, Tuple
import urllib.request
import urllib.error

import ollama
from models import SimplificationResult, QuizQuestion, AssessmentWorksheet

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        # Initialize Ollama client with a reasonable timeout (e.g., 120 seconds) to avoid hanging on long requests.
        self.client = ollama.Client(host=base_url, timeout=120)

    def check_ollama_status(self) -> bool:
        """
        Verifies if the local Ollama service is reachable.
        """
        try:
            # Send a direct ping to the Ollama version endpoint to check connectivity
            url = f"{self.base_url.rstrip('/')}/api/tags"
            with urllib.request.urlopen(url, timeout=2) as response:
                return response.status == 200
        except Exception:
            return False

    def get_available_models(self) -> List[str]:
        """
        Fetches the list of models pulled locally in Ollama.
        """
        try:
            models_response = self.client.list()
            # Extract model name safely, supporting possible key variations.
            return [model.get('name') or model.get('model') for model in models_response.get('models', []) if model]
        except Exception as e:
            logger.error(f"Error fetching models: {e}")
            return ["llama3", "phi3"]

    def simplify_text(self, text: str, model: str) -> SimplificationResult:
        """
        Simplifies the textbook passage into Level-appropriate Plain English and
        conversational Telugu side-by-side.
        """
        system_prompt = (
            "You are a localized education helper. Simplify the user's textbook passage. "
            "Deliver two simplified outputs:\n"
            "1. Plain English (Level-appropriate): Simplify complex sentences, remove academic jargon, keep it clear.\n"
            "2. Colloquial Telugu (Janaranjaka Telugu): Convert academic, textbook-heavy formal Telugu into "
            "conversational, easy-to-understand local dialects spoken in daily life.\n\n"
            "You must return your output strictly in JSON format matching this schema:\n"
            "{\n"
            '  "plain_english": "Simplified English version here",\n'
            '  "colloquial_telugu": "Conversational colloquial Telugu version here"\n'
            "}"
        )

        user_content = f"Passage to simplify:\n{text}"

        response = None
        try:
            response = self.client.chat(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                options={"temperature": 0.3},
                format="json"
            )
            data = json.loads(response["message"]["content"])
            return SimplificationResult(
                plain_english_text=data.get("plain_english", "No English translation generated."),
                colloquial_telugu_text=data.get("colloquial_telugu", "No Telugu translation generated.")
            )
        except Exception as e:
            logger.error(f"Error simplifying text: {e}")
            # Fallback to simple separation if JSON parsing fails
            raw_content = response["message"]["content"] if response is not None else str(e)
            return SimplificationResult(
                plain_english_text=f"Simplification error. Raw response:\n{raw_content}",
                colloquial_telugu_text="Translation error. Please check Ollama logs."
            )


    def generate_quiz(self, text: str, model: str) -> AssessmentWorksheet:
        """
        Generates MCQs, Fill in the blanks, and True/False questions based strictly
        on the textbook passage, avoiding hallucinations.
        """
        system_prompt = (
            "You are an assessment worksheet generator. Based strictly on the textbook passage provided, "
            "generate questions. Do not introduce outside information or make up facts. "
            "Generate three types of questions:\n"
            "- Multiple Choice Questions (MCQ) with exactly 4 options (A, B, C, D).\n"
            "- Fill-in-the-blank questions (use '___' inside the question_text).\n"
            "- True or False questions.\n\n"
            "You must respond strictly with a JSON object in this format:\n"
            "{\n"
            '  "questions": [\n'
            "    {\n"
            '      "question_type": "MCQ",\n'
            '      "question_text": "Question text here?",\n'
            '      "options": ["Option 1", "Option 2", "Option 3", "Option 4"],\n'
            '      "correct_answer": "Option 1"\n'
            "    },\n"
            "    {\n"
            '      "question_type": "Fill-in-the-blank",\n'
            '      "question_text": "Complete the blank: Light travels in a ___ line.",\n'
            '      "options": [],\n'
            '      "correct_answer": "straight"\n'
            "    },\n"
            "    {\n"
            '      "question_type": "True/False",\n'
            '      "question_text": "Plants produce their own food.",\n'
            '      "options": [],\n'
            '      "correct_answer": "True"\n'
            "    }\n"
            "  ]\n"
            "}"
        )

        user_content = f"Textbook passage:\n{text}"

        try:
            response = self.client.chat(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                options={"temperature": 0.2, "max_tokens": 500},
                format="json"
            )
            if not response or not response.get("message") or not response["message"].get("content"):
                raise ValueError("Empty response from LLM")
            data = json.loads(response["message"]["content"])
            questions_list = []
            for item in data.get("questions", []):
                questions_list.append(
                    QuizQuestion(
                        question_type=item.get("question_type", "MCQ"),
                        question_text=item.get("question_text", ""),
                        options=item.get("options", []),
                        correct_answer=item.get("correct_answer", "")
                    )
                )
            return AssessmentWorksheet(questions=questions_list)
        except Exception as e:
            logger.error(f"Error generating quiz: {e}")
            # Return empty worksheet or with error question
            return AssessmentWorksheet(
                questions=[QuizQuestion(
                    question_type="True/False",
                    question_text=f"Failed to generate assessment. Error: {str(e)}",
                    options=[],
                    correct_answer="N/A"
                )]
            )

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
