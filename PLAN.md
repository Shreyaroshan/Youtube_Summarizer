# Plan: Upgrading YouTube Summarizer with NLP & Performance Features

This document outlines the design and plan used to upgrade the YouTube Summarizer app into an advanced NLP insights platform.

## Key Goals
1. **⚡ Fast Queries (Latency Optimization)**
   - **Transcript Caching**: Cache transcript downloads via `@st.cache_data` to make subsequent lookups of the same video instant.
   - **Response Streaming**: Stream Ollama LLM responses character-by-character using `stream=True` and Streamlit's `st.write_stream` to make queries feel faster.
2. **🤖 NLP Chat (Conversational Video Q&A)**
   - Maintain a Q&A chat history in `st.session_state`.
   - Provide a chat interface using Streamlit's native `st.chat_message` inputs.
   - Feed the video transcript context directly to the system prompt of the local LLM.
3. **📊 Linguistic Insights**
   - **Summary Format Selectors**: Support Bullet Points, Detailed Study Notes, TL;DR, and Action Items.
   - **Language Translator**: Translate generated summaries/responses into Spanish, French, German, Hindi, Japanese, or Mandarin.
   - **Topic Tags (Keyword Extraction)**: Extract key topics automatically.
   - **Sentiment Analysis**: Estimate speaker tone and explain the sentiment.
4. **🎨 Modern Dashboard Layout**
   - Separate functionality into clean UI tabs:
     - `🎥 AI Summary`
     - `💬 Chat with Video`
     - `🏷️ NLP Insights & Sentiment`
     - `📝 Full Transcript` (Searchable)

---

## Code Architecture (`summarizer_app.py`)

- **State Management**: Uses `st.session_state` to store the active video ID, transcript text, summary text, sentiment labels, keywords list, and chat logs.
- **Transcript Extraction**: Integrates `YouTubeTranscriptApi` with a multi-language fallback list.
- **NLP Processing**: Integrates the `ollama` Python client to talk to the locally running model.

---

## How to Run & Verify

1. **Verify Ollama is Running**:
   Ensure you have the model pulled:
   ```bash
   ollama pull llama3
   ```
2. **Launch Streamlit App**:
   ```bash
   streamlit run Youtube_Summarizer/summarizer_app.py
   ```
3. **Verify the Features**:
   - Paste a YouTube URL and click **Analyze Video**.
   - Confirm the bullet points/notes stream live.
   - Switch to the **Chat** tab and ask specific questions about the video content.
   - Switch to the **NLP Insights** tab to see extracted keywords and tone metrics.
