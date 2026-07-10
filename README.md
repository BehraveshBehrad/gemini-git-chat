# 🔀 Gemini Git-Chat: Context Hygiene for LLM Debugging Loops

An architectural MVP designed to eliminate **context dilution** and "hallucination loops" during deep coding and debugging sessions with LLMs. By introducing a Git-inspired **Branch, Squash, and Merge** interaction model, this wrapper keeps the Gemini context window pristine, saving tokens and preserving model reasoning efficiency.

---

## 💡 The Problem & The Solution

### The Friction Point
When an LLM generates a bug in a codebase, developers often spend the next 20–100 messages troubleshooting. During this loop, the chat history becomes contaminated with broken code iterations, compounding apologetic text, and irrelevant paths. The model begins reading its own past mistakes, leading to context degradation, degraded performance, and high token consumption.

### The Git-Chat Approach
This prototype breaks the debugging lifecycle into an isolated state machine:
1. **Trunk (Main):** The clean, high-level structural conversation track.
2. **Branch (Sandbox):** An isolated message array created the moment a bug appears. All messy trial-and-error happens here.
3. **Squash & Merge:** When fixed, Gemini audits the branch delta, extracts a structured JSON schema (`summary`, `root_cause`, `resolution`, `latest_working_code`), appends a *single clean commit block* to the main trunk, and discards the chaotic sandbox memory.

---

## 🛠️ Architecture Blueprint

The system splits concerns across three clean layers containerized via Docker:

* **Presentation (Streamlit):** Coordinates state-driven UI view shifts between Trunk and Sandbox.
* **State Engine (`engine.py`):** Handles array isolation, pointers, and fork/merge logic.
* **LLM Client (`client.py`):** Interfaces with the `google-genai` SDK and utilizes **Structured Outputs** to strictly enforce the merge schema.

---

## 🚀 Quick Start (Local Docker Sandbox)

### 1. Prerequisites
Ensure you have [Docker and Docker Compose](https://docs.docker.com/get-docker/) installed.

### 2. Environment Setup
Create a `.env` file in the root directory and insert your Gemini API key:
```env
GEMINI_API_KEY=your_actual_api_key_here