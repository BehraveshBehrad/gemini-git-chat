# 📑 Technical Documentation: Git-Chat State & Context Management Engine

This document provides a comprehensive technical overview of the architecture, data schemas, state transitions, and API implementation patterns driving the `gemini-git-chat` context hygiene utility.

---

## 🏗️ System Architecture & Separation of Concerns

The application is built using strict **Separation of Concerns (SoC)** design principles, divided into three decoupled layers containerized via Docker:

1. **Presentation Layer (`src/app.py`):** A state-driven user interface built on Streamlit. It isolates UI layout rendering from state logic and dynamically shifts visual workspaces based on whether a development branch is active.
2. **State & Orchestration Layer (`src/engine.py`):** The algorithmic engine of the application. It acts as an in-memory Git controller, tracking conversation logs, managing array pointers, and handling deep cloning and mutation isolation.
3. **LLM Client Layer (`src/client.py`):** A dedicated interface wrapper for the official `google-genai` SDK. It manages payload type conversions and executes schema-enforced JSON extractions.

---

## 🔀 Core State Machine & Context Lifecycle

The engine operates as a deterministic finite-state machine with two primary operational tracks: the **Main Trunk** and the **Isolated Branch**.


```
   [ User inputs normal prompt ]
                 │
                 ▼
         ┌───────────────┐
         │  Main Trunk   │ ◄───────────────────────────────┐
         └───────┬───────┘                                 │
                 │                                         │
   [ Bug Encounters / User Forks ]                         │
                 │                                         │
                 ▼                                         │
         ┌───────────────┐                                 │
         │ Debug Branch  │ ───► [ Squash & Merge Commit ] ─┘
         └───────────────┘       (Gemini abstracts logs,
        (Messy trial-&-error      injects structured JSON,
         isolated from Trunk)     purges branch memory)
```

### 1. Initialization (Trunk Execution)
Upon instantiation, `SessionStateEngine` initializes an empty array (`main_history`). Conversations flow naturally in this state. The presentation layer continuously polls `get_active_history()`, which returns the main log list.

### 2. Forking (`fork_branch`)
When a bug occurs and the user triggers a branch operation:
* The system captures the current length of the conversation (`branch_point_index`).
* It creates an isolated, explicit deep copy of `main_history` and assigns it to `active_branch_history`.
* The `is_branched` status boolean is toggled to `True`. 
* Subsequent user or model text additions are safely appended *only* to `active_branch_history`.

### 3. Squash and Merge (`merge_back_to_trunk`)
When a fix is achieved and the merge operation is invoked:
* The engine isolates the "dirty delta" (all conversational messages appended since `branch_point_index`).
* This delta is routed to the LLM client, where `gemini-3.1-flash-lite` parses the messy troubleshooting chat.
* The API returns a strictly validated Pydantic data container (`SquashSummary`).
* The engine reads this parsed container, formats it into a single markdown log, and appends it to `main_history` as an official system update.
* Finally, `active_branch_history` memory is cleared, and `is_branched` resets to `False`.

---

## 📊 Data Schema Definitions

To ensure seamless alignment with Google's upstream API requirements, all conversational data structures map natively to the SDK formats while maintaining serialized efficiency.

### 1. In-Flight Conversation Tokens (Standard History Array)
Both tracking history chains store payloads as lists of dictionaries containing roles and message parts:

```json
[
  {
    "role": "user",
    "parts": ["Initialize a basic FastAPI app configuration with a standard health check endpoint."]
  },
  {
    "role": "model",
    "parts": [
      "
http://googleusercontent.com/immersive_entry_chip/0

---

## 🔧 Operational Configuration & Parameters

System performance, cost tracking, and extraction fidelity are controlled via key constants defined within `src/client.py`:

| Parameter Configuration | Native Setting | Architecture & Engineering Justification |
| :--- | :--- | :--- |
| **Model Type** | `gemini-3.1-flash-lite` | Selected for extreme speed, ultra-low transactional latency, and precise compliance with strict Pydantic JSON schema constraints under heavy rate cycles. |
| **Generation Temperature** | `0.1` | Forced near-zero temperature values to maximize extraction fidelity, minimize hallucination risks, and enforce deterministic code compilation during squash logic. |
| **System Instruction** | *Embedded String* | Dictates a clear system persona that explicitly forces the backend model to act as a git parser rather than a conversational partner during merging. |
| **Application Port** | `8501` | The default container boundary port exposed through Docker configurations to route Streamlit networking traffic cleanly. |

---
## ⚠️ Edge Case Handling & Thread Safety

* **Empty Branch Merges:** If a user initializes a branch and clicks "Merge" without typing any messages, `extract_branch_delta` evaluates to an empty list. `client.py` gracefully catches this scenario and returns an initialized dummy `SquashSummary` to prevent empty context exceptions.
* **State Isolation:** Because user operations depend on independent Streamlit session states (`env_streamlit.session_state.engine`), multiple runtime instances operate in separate memories. This ensures the application is completely thread-safe across different browser windows.
* **The Abort Safety Valve:** Implemented the `abort_branch()` method to allow a developer to discard an entire troubleshooting loop immediately. This resets the internal pointers back to the main trunk without executing an API call or modifying the pristine history list.
```