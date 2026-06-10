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