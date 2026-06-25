from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TextbookPassage:
    text_content: str
    image_path: Optional[str] = None


@dataclass
class SimplificationResult:
    plain_english_text: str
    colloquial_hindi_text: str


@dataclass
class QuizQuestion:
    question_type: str  # "MCQ", "Fill-in-the-blank", "True/False"
    question_text: str
    options: List[str] = field(default_factory=list)
    correct_answer: str = ""
    topic: str = "General"


@dataclass
class AssessmentWorksheet:
    questions: List[QuizQuestion] = field(default_factory=list)

    def to_markdown(self) -> str:
        """Formats the questions into a printable markdown worksheet."""
        if not self.questions:
            return "No questions available in this worksheet."
        md_lines = ["# Classroom Assessment Worksheet\n", "Name: ________________________  Date: ______________\n"]
        mcqs = [q for q in self.questions if q.question_type == "MCQ"]
        fitbs = [q for q in self.questions if q.question_type == "Fill-in-the-blank"]
        tfs = [q for q in self.questions if q.question_type == "True/False"]
        if mcqs:
            md_lines.append("## Section A: Multiple Choice Questions")
            for idx, q in enumerate(mcqs, 1):
                md_lines.append(f"{idx}. {q.question_text}")
                for opt_idx, opt in enumerate(q.options):
                    letter = chr(65 + opt_idx)
                    md_lines.append(f"   - [ ] {letter}) {opt}")
                md_lines.append("")
        if fitbs:
            md_lines.append("## Section B: Fill in the Blanks")
            for idx, q in enumerate(fitbs, 1):
                md_lines.append(f"{idx}. {q.question_text}")
                md_lines.append("")
        if tfs:
            md_lines.append("## Section C: True or False Checkpoints")
            for idx, q in enumerate(tfs, 1):
                md_lines.append(f"{idx}. [   ] {q.question_text}")
                md_lines.append("")
        md_lines.append("---")
        md_lines.append("## Answer Key (For Teachers)")
        if mcqs:
            md_lines.append("### Section A answers:")
            for idx, q in enumerate(mcqs, 1):
                md_lines.append(f"{idx}. {q.correct_answer}")
            md_lines.append("")
        if fitbs:
            md_lines.append("### Section B answers:")
            for idx, q in enumerate(fitbs, 1):
                md_lines.append(f"{idx}. {q.correct_answer}")
            md_lines.append("")
        if tfs:
            md_lines.append("### Section C answers:")
            for idx, q in enumerate(tfs, 1):
                md_lines.append(f"{idx}. {q.correct_answer}")
            md_lines.append("")
        return "\n".join(md_lines)


@dataclass
class Flashcard:
    term: str
    definition: str
    next_review: Optional[float] = None  # Unix timestamp
    interval: int = 0
    repetitions: int = 0
    ef: float = 2.5

    def review(self, quality: int) -> None:
        import time
        quality = max(0, min(5, quality))
        if quality >= 3:
            if self.repetitions == 0:
                self.interval = 1
            elif self.repetitions == 1:
                self.interval = 6
            else:
                self.interval = int(round(self.interval * self.ef))
            self.repetitions += 1
        else:
            self.repetitions = 0
            self.interval = 1
        self.ef = self.ef + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        if self.ef < 1.3:
            self.ef = 1.3
        self.next_review = time.time() + (self.interval * 86400)


@dataclass
class ConceptNode:
    id: str
    label: str
    children: List['ConceptNode'] = field(default_factory=list)
