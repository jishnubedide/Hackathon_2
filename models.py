from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class TextbookPassage:
    text_content: str
    image_path: Optional[str] = None

@dataclass
class SimplificationResult:
    plain_english_text: str
    colloquial_telugu_text: str

@dataclass
class QuizQuestion:
    question_type: str  # "MCQ", "Fill-in-the-blank", "True/False"
    question_text: str
    options: List[str] = field(default_factory=list)
    correct_answer: str = ""

@dataclass
class AssessmentWorksheet:
    questions: List[QuizQuestion] = field(default_factory=list)

    def to_markdown(self) -> str:
        """
        Formats the questions into a clean, printable Markdown assessment.
        """
        if not self.questions:
            return "No questions available in this worksheet."

        md_lines = ["# Classroom Assessment Worksheet\n", "Name: ________________________  Date: ______________\n"]

        # Group by question type for better organization
        mcqs = [q for q in self.questions if q.question_type == "MCQ"]
        fitbs = [q for q in self.questions if q.question_type == "Fill-in-the-blank"]
        tfs = [q for q in self.questions if q.question_type == "True/False"]

        if mcqs:
            md_lines.append("## Section A: Multiple Choice Questions")
            for idx, q in enumerate(mcqs, 1):
                md_lines.append(f"{idx}. {q.question_text}")
                for opt_idx, opt in enumerate(q.options):
                    letter = chr(65 + opt_idx)  # A, B, C, D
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

        # Add Answer Key at the end
        md_lines.append("---")
        md_lines.append("## Answer Key (For Teachers)")
        global_idx = 1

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
