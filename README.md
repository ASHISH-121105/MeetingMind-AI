# 🧠 MeetingMind AI

An intelligent, hybrid-architecture meeting assistant that automates speech-to-text transcription, Hindi/Hinglish translation, and structured Minutes of Meeting (MoM) generation. 

Built with Flask, this application dynamically switches between a **100% Offline Edge deployment** for strict data privacy and a **Lightweight Cloud API deployment** for scalable web hosting.

## ✨ Key Features

* **Hybrid Execution Engine:** Seamlessly detects the deployment environment and routes processing either locally or through the cloud.
* **Audio Transcription:** Converts meeting audio into highly accurate text using OpenAI's Whisper architecture.
* **Smart Translation:** Automatically detects Hindi or Hinglish (mixed Hindi-English) and translates the transcript to professional English.
* **Automated MoM Generation:** Uses Llama 3.1 to extract action items, decisions, and pending issues into a structured table.
* **Document Export:** Instantly generates downloadable `.txt` and formatted `.docx` Word documents of both the transcript and the MoM.

---

## 🏗️ Architecture: The Dual-Mode System

MeetingMind AI was engineered to solve the "Cloud RAM bottleneck" standard in AI deployments. 

### 1. Cloud Production Mode (Render / SaaS)
* **Trigger:** Activated automatically by the presence of a `GROQ_API_KEY`.
* **Engine:** Bypasses local models and routes transcription (Whisper V3 Turbo) and LLM generation (Llama 3.1 8B Instant) through the Groq Cloud API.
* **Benefit:** Allows the heavy AI application to run lightning-fast on lightweight, free-tier cloud servers (like Render's 512MB RAM tier) without crashing.

### 2. Local Privacy Mode (Edge / Enterprise)
* **Trigger:** Activated automatically when no API key is present.
* **Engine:** Runs 100% offline using `llama-cpp-python` (Llama 3.1 8B GGUF), `faster-whisper`, and HuggingFace translation models.
* **Benefit:** Zero data leaves the local machine, making it perfect for confidential corporate environments and air-gapped systems.

---

## 🚀 Quick Start (Cloud/API Mode)

To run this project locally using the high-speed Groq API:

### 1. Clone the repository
```bash
git clone [https://github.com/your-username/MeetingMind-AI.git](https://github.com/your-username/MeetingMind-AI.git)
cd MeetingMind-AI