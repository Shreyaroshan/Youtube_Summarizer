import streamlit as st
from streamlit_lottie import st_lottie
import requests
from youtube_transcript_api import YouTubeTranscriptApi
import ollama
import re

# Set Streamlit page config
st.set_page_config(
    page_title="EchoSummarizer Pro - AI YouTube Insights",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load custom styling with Google Fonts
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Outfit:wght@400;600;800&display=swap" rel="stylesheet">
<style>
    /* Global Styles */
    .main-title {
        font-family: 'Outfit', 'Inter', sans-serif;
        font-weight: 800;
        background: linear-gradient(90deg, #FF4B4B 0%, #FF8F00 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        margin-bottom: 0.2rem;
        padding-bottom: 0.2rem;
    }
    .sub-title {
        font-family: 'Inter', sans-serif;
        color: #B0B3B8;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Insights Cards & Badges */
    .insights-card {
        background-color: #262730;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #4A4D5A;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        margin-bottom: 1.5rem;
    }
    
    .sentiment-badge {
        display: inline-block;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.95rem;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sentiment-Positive { background-color: rgba(40, 167, 69, 0.15); color: #2ecc71; border: 1px solid #2ecc71; }
    .sentiment-Neutral { background-color: rgba(241, 196, 15, 0.15); color: #f1c40f; border: 1px solid #f1c40f; }
    .sentiment-Negative { background-color: rgba(231, 76, 60, 0.15); color: #e74c3c; border: 1px solid #e74c3c; }
    
    .keyword-tag {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        margin: 0.25rem;
        border-radius: 12px;
        background-color: #1E1E1E;
        color: #FF8F00;
        border: 1px solid #FF8F00;
        font-size: 0.85rem;
        font-weight: 500;
    }
    
    /* Button transition and styling */
    .stButton>button {
        transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
        border-radius: 8px !important;
        font-weight: 600 !important;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(255, 75, 75, 0.25);
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #0E1117;
        border-right: 1px solid #262730;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session States
if 'current_video_id' not in st.session_state:
    st.session_state.current_video_id = None
if 'transcript' not in st.session_state:
    st.session_state.transcript = ""
if 'summary' not in st.session_state:
    st.session_state.summary = ""
if 'keywords' not in st.session_state:
    st.session_state.keywords = []
if 'sentiment' not in st.session_state:
    st.session_state.sentiment = "Neutral"
if 'sentiment_desc' not in st.session_state:
    st.session_state.sentiment_desc = ""
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []
if 'error_msg' not in st.session_state:
    st.session_state.error_msg = ""

# Function to load Lottie animation
@st.cache_data
def load_lottieurl(url):
    try:
        r = requests.get(url)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None

# Function to extract YouTube video ID
def get_video_id(url):
    if "v=" in url:
        return url.split("v=")[1].split("&")[0]
    elif "youtu.be/" in url:
        return url.split("youtu.be/")[1].split("?")[0]
    elif "youtube.com/embed/" in url:
        return url.split("youtube.com/embed/")[1].split("?")[0]
    elif "youtube.com/shorts/" in url:
        return url.split("youtube.com/shorts/")[1].split("?")[0]
    else:
        return None

# Cache transcripts to avoid repeated fetch API calls
@st.cache_data(show_spinner=False)
def get_transcript(video_id):
    try:
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        return " ".join([item['text'] for item in transcript])
    except Exception as e:
        # Fallback to list of transcripts to check if other language transcripts are available
        try:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            # Fetch first available transcript (often auto-generated)
            transcript = transcript_list.find_transcript(['en', 'es', 'fr', 'de', 'hi']).fetch()
            return " ".join([item['text'] for item in transcript])
        except Exception:
            raise Exception("Could not retrieve a transcript for this video. Transcripts may be disabled or unavailable in supported languages.")

# Check local Ollama installation & get models
@st.cache_data(ttl=10)  # Short caching so changes in local models refresh easily
def check_ollama():
    try:
        models = ollama.list()
        model_names = [m['name'] for m in models.get('models', [])]
        return True, model_names
    except Exception:
        return False, []

# Load Lottie animation
lottie_url = "https://assets2.lottiefiles.com/packages/lf20_bdlrkrqv.json"
lottie_animation = load_lottieurl(lottie_url)

# Check Ollama Status
ollama_running, available_models = check_ollama()

# Sidebar Navigation & Configuration
st.sidebar.markdown("<h2 style='text-align: center;'>🔖 Configuration</h2>", unsafe_allow_html=True)

# Select/Input Model
if ollama_running:
    st.sidebar.success("✅ Ollama is running locally")
    default_model = "llama3:latest" if "llama3:latest" in available_models else (available_models[0] if available_models else "llama3")
    selected_model = st.sidebar.selectbox("Select local AI Model", available_models, index=available_models.index(default_model) if default_model in available_models else 0)
else:
    st.sidebar.error("❌ Ollama is offline or not installed")
    st.sidebar.markdown("""
    **To fix this:**
    1. Install [Ollama](https://ollama.com)
    2. Start the Ollama app
    3. Run `ollama pull llama3`
    """)
    selected_model = st.sidebar.text_input("Enter model manually (e.g. llama3)", value="llama3")

# Summary Style Selection
summary_style = st.sidebar.selectbox(
    "Summary Format",
    ["Bullet Points", "Detailed Study Notes", "Quick TL;DR (Short Summary)", "Action Items & Takeaways"]
)

# Target Language Selector (NLP Translation)
target_language = st.sidebar.selectbox(
    "Translate Output To",
    ["English", "Spanish", "French", "German", "Hindi", "Japanese", "Mandarin"]
)

st.sidebar.markdown("---")
# About section in Sidebar
st.sidebar.subheader("Tech Stack & Details")
st.sidebar.write("""
- **NLP Processing:** LLaMA 3 (Local LLM) / Ollama
- **Streamlit Frontend**
- **YouTube Transcript API**
""")

# App Heading
st.markdown("<h1 class='main-title'>🎥 EchoSummarizer Pro</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-title'>Supercharge YouTube video comprehension using NLP, live response streaming, and interactive Q&A.</p>", unsafe_allow_html=True)

# Input Video section
col_url, col_btn = st.columns([4, 1])
with col_url:
    url = st.text_input("Enter YouTube Video URL:", placeholder="e.g. https://www.youtube.com/watch?v=dQw4w9WgXcQ", label_visibility="collapsed")
with col_btn:
    analyze_click = st.button("🚀 Analyze Video", use_container_width=True)

# Actions on Analyze click
if analyze_click:
    video_id = get_video_id(url)
    if video_id:
        try:
            st.session_state.error_msg = ""
            with st.spinner("Step 1: Extracting transcript..."):
                transcript = get_transcript(video_id)
            
            # Check if this is a new video; if so, clear previous chat and states
            if st.session_state.current_video_id != video_id:
                st.session_state.current_video_id = video_id
                st.session_state.transcript = transcript
                st.session_state.summary = ""
                st.session_state.keywords = []
                st.session_state.sentiment = "Neutral"
                st.session_state.sentiment_desc = ""
                st.session_state.chat_history = []
                
        except Exception as e:
            st.session_state.error_msg = f"Error: {str(e)}"
    else:
        st.session_state.error_msg = "❗ Invalid YouTube URL. Please enter a valid video link."

# Show errors if any
if st.session_state.error_msg:
    st.error(st.session_state.error_msg)

# Display Dashboard tabs if video is successfully loaded
if st.session_state.current_video_id:
    
    # Calculate video insights stats
    word_count = len(st.session_state.transcript.split())
    reading_time = max(1, round(word_count / 225)) # average reading speed is 225 WPM
    
    # Quick metadata summary panel
    st.markdown(f"""
    <div style='background-color: #1a1c23; border-radius: 8px; padding: 10px 20px; border-left: 5px solid #FF8F00; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center;'>
        <span><strong>Video ID:</strong> <code>{st.session_state.current_video_id}</code></span>
        <span><strong>Transcript Words:</strong> {word_count} words</span>
        <span><strong>Estimated Read Time:</strong> ~{reading_time} mins</span>
    </div>
    """, unsafe_allow_html=True)
    
    # Set up Dashboard tabs
    tab_summary, tab_chat, tab_insights, tab_transcript = st.tabs([
        "🎥 AI Summary", 
        "💬 Chat with Video", 
        "🏷️ NLP Insights & Sentiment", 
        "📝 Full Transcript"
    ])
    
    # ------------------ TAB 1: AI SUMMARY ------------------
    with tab_summary:
        st.subheader("Summarization Dashboard")
        
        # Trigger streaming summary if not yet generated OR if summary style / language changes
        # Use simple trigger to check if we need to run Ollama
        run_generation = False
        if not st.session_state.summary:
            run_generation = True
            
        if run_generation:
            # Setup Prompt
            prompt_style_mapping = {
                "Bullet Points": "Summarize the YouTube transcript in detailed, well-structured bullet points highlighting key concepts.",
                "Detailed Study Notes": "Provide comprehensive study notes based on the YouTube transcript. Use structured markdown formatting, bold text, headings, and lists to make it professional.",
                "Quick TL;DR (Short Summary)": "Provide a high-level, extremely concise TL;DR summary of 2-3 sentences max summarizing the core objective of the video.",
                "Action Items & Takeaways": "Identify all action items, tutorials/instructions, tips, and key lessons mentioned in the YouTube video transcript. Highlight takeaways."
            }
            base_prompt = prompt_style_mapping.get(summary_style, "Summarize this transcript.")
            
            # NLP translation layer if not English
            if target_language != "English":
                base_prompt += f" Write your response entirely in {target_language}."
                
            try:
                placeholder = st.empty()
                with st.spinner(f"Ollama AI generating {summary_style} in {target_language} (Streaming live)..."):
                    response_stream = ollama.chat(
                        model=selected_model,
                        messages=[
                            {"role": "system", "content": base_prompt},
                            {"role": "user", "content": st.session_state.transcript}
                        ],
                        stream=True
                    )
                    
                    # Streaming implementation
                    summary_output = ""
                    for chunk in response_stream:
                        chunk_text = chunk['message']['content']
                        summary_output += chunk_text
                        placeholder.markdown(summary_output + "▌")
                        
                    # Save to state and update container final markdown
                    st.session_state.summary = summary_output
                    placeholder.markdown(st.session_state.summary)
            except Exception as e:
                st.error(f"Failed to generate summary with Ollama: {e}. Please check your Ollama console or connection.")
        else:
            # Simply display the cached summary
            st.markdown(st.session_state.summary)
            
            # Button to force re-generation if user changed settings
            if st.button("🔄 Regenerate Summary", key="regen_summary_btn"):
                st.session_state.summary = ""
                st.rerun()

    # ------------------ TAB 2: CHAT WITH VIDEO ------------------
    with tab_chat:
        st.subheader("💬 Chat with this YouTube Video")
        st.info("Ask specific questions about the video content. The AI assistant will answer based strictly on the transcript.")
        
        # Display chat history
        chat_container = st.container()
        with chat_container:
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
        
        # Input for Chat Q&A
        if user_query := st.chat_input("Ask: 'What did the speaker say about Python libraries?' or 'Summarize the ending...'", key="chat_query_input"):
            # Display user query
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(user_query)
            st.session_state.chat_history.append({"role": "user", "content": user_query})
            
            # Prepare chat model prompt
            # To handle long transcript context gracefully, grab the first 12,000 characters (approx 2000-3000 words)
            context_transcript = st.session_state.transcript[:16000]
            if len(st.session_state.transcript) > 16000:
                context_transcript += "\n[Transcript truncated to save LLM context window size...]"
                
            system_prompt = (
                "You are an expert Q&A AI assistant. You have access to a YouTube video transcript. "
                "Your task is to answer the user's questions as accurately and directly as possible based strictly on the transcript below. "
                "If the answers are not mentioned in the transcript, say politely that the video did not cover this topic.\n\n"
                f"### VIDEO TRANSCRIPT CONTEXT:\n{context_transcript}"
            )
            
            # Build history list
            messages = [{"role": "system", "content": system_prompt}]
            # Keep context window reasonable by using the last 6 messages of history
            for hist in st.session_state.chat_history[-6:]:
                messages.append({"role": hist["role"], "content": hist["content"]})
                
            # Stream response
            with chat_container:
                with st.chat_message("assistant"):
                    placeholder = st.empty()
                    try:
                        stream_response = ollama.chat(
                            model=selected_model,
                            messages=messages,
                            stream=True
                        )
                        assistant_response = ""
                        for chunk in stream_response:
                            assistant_response += chunk['message']['content']
                            placeholder.markdown(assistant_response + "▌")
                        placeholder.markdown(assistant_response)
                        st.session_state.chat_history.append({"role": "assistant", "content": assistant_response})
                    except Exception as e:
                        placeholder.markdown(f"❌ Error during chat query: {e}")
            st.rerun()
            
        # Button to clear chat history
        if len(st.session_state.chat_history) > 0:
            if st.button("🗑️ Clear Chat History", key="clear_chat_btn"):
                st.session_state.chat_history = []
                st.rerun()

    # ------------------ TAB 3: NLP INSIGHTS & SENTIMENT ------------------
    with tab_insights:
        st.subheader("📊 Semantic Insights & NLP Analysis")
        
        # Trigger background analysis of sentiment and keywords if not present
        if not st.session_state.keywords or st.session_state.sentiment == "Neutral" and not st.session_state.sentiment_desc:
            with st.spinner("Extracting NLP key topics and parsing sentiment..."):
                analysis_prompt = (
                    "You are a linguistic analyzer. Analyze this YouTube transcript. Provide exactly two structured lines:\n"
                    "1. KEYWORDS: List exactly 6-8 relevant key topics/technologies/terms mentioned in the video, separated by commas.\n"
                    "2. SENTIMENT: Write exactly one word (Positive, Neutral, or Negative) describing the overall speaker sentiment, followed by a colon and a 1-sentence explanation of why.\n\n"
                    f"Transcript Summary:\n{st.session_state.transcript[:10000]}"
                )
                try:
                    response = ollama.chat(
                        model=selected_model,
                        messages=[
                            {"role": "system", "content": "You output only clean requested labels."},
                            {"role": "user", "content": analysis_prompt}
                        ]
                    )
                    content = response['message']['content']
                    
                    # NLP parsing
                    keywords = []
                    sentiment = "Neutral"
                    sentiment_desc = "Neutral or balanced tone."
                    
                    for line in content.split("\n"):
                        if "KEYWORDS:" in line.upper():
                            k_parts = line.split(":", 1)
                            if len(k_parts) > 1:
                                keywords = [k.strip().replace("#", "").strip() for k in k_parts[1].split(",") if k.strip()]
                        elif "SENTIMENT:" in line.upper():
                            s_parts = line.split(":", 1)
                            if len(s_parts) > 1:
                                raw_desc = s_parts[1].strip()
                                for val in ["Positive", "Neutral", "Negative"]:
                                    if val.upper() in raw_desc.upper():
                                        sentiment = val
                                        sentiment_desc = raw_desc
                                        break
                                        
                    st.session_state.keywords = keywords
                    st.session_state.sentiment = sentiment
                    st.session_state.sentiment_desc = sentiment_desc
                except Exception as e:
                    st.warning(f"Unable to auto-generate keywords/sentiment tags: {e}")
        
        # UI Presentation of Insights
        st.markdown("<div class='insights-card'>", unsafe_allow_html=True)
        st.write("### 🏷️ Top Video Keywords & Topics")
        if st.session_state.keywords:
            tags_html = "".join([f"<span class='keyword-tag'>#{kw}</span>" for kw in st.session_state.keywords])
            st.markdown(tags_html, unsafe_allow_html=True)
        else:
            st.write("*No keywords extracted yet or Ollama timed out.*")
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("<div class='insights-card'>", unsafe_allow_html=True)
        st.write("### 🎭 Sentiment & Tone Analysis")
        st.markdown(f"<span class='sentiment-badge sentiment-{st.session_state.sentiment}'>{st.session_state.sentiment} Sentiment</span>", unsafe_allow_html=True)
        st.write(st.session_state.sentiment_desc if st.session_state.sentiment_desc else "The tone of the speech was determined to be neutral and informative.")
        st.markdown("</div>", unsafe_allow_html=True)
        
        # NLP reading speed analytics
        st.markdown("<div class='insights-card'>", unsafe_allow_html=True)
        st.write("### 📈 Readability Stats")
        col_c1, col_c2, col_c3 = st.columns(3)
        col_c1.metric("Word Count", f"{word_count}")
        col_c2.metric("Reading Speed", "Medium (~225 WPM)")
        col_c3.metric("Speech Pace", f"~{round(word_count / 150)} min speaking time")
        st.markdown("</div>", unsafe_allow_html=True)

    # ------------------ TAB 4: FULL TRANSCRIPT ------------------
    with tab_transcript:
        st.subheader("📝 Searchable Video Transcript")
        
        search_query = st.text_input("🔍 Search for keywords inside transcript:", placeholder="e.g. library, python, code")
        
        if search_query.strip():
            # NLP match highlighter
            clean_query = search_query.strip().lower()
            sentences = re.split(r'(?<=[.!?])\s+', st.session_state.transcript)
            matches = [s for s in sentences if clean_query in s.lower()]
            
            if matches:
                st.success(f"Found {len(matches)} matching sentence(s) in video transcript:")
                for match in matches:
                    # Highlight keyword in HTML
                    highlighted_sentence = re.sub(
                        f"({re.escape(clean_query)})", 
                        r"<mark style='background-color: #FF8F00; color: #1E1E1E; padding: 2px 4px; border-radius: 4px;'>\1</mark>", 
                        match, 
                        flags=re.IGNORECASE
                    )
                    st.markdown(f"- ... {highlighted_sentence} ...", unsafe_allow_html=True)
            else:
                st.warning("No matches found for that query.")
        else:
            st.markdown("""
            <div style='background-color: #121214; padding: 1.5rem; border-radius: 8px; border: 1px solid #262730; height: 400px; overflow-y: scroll;'>
            """ + st.session_state.transcript + """
            </div>
            """, unsafe_allow_html=True)

else:
    # Placeholder layout when no URL is analysed
    st.info("💡 Enter a YouTube link above and click **Analyze Video** to unlock AI summaries, keyword generation, and full chatbot Q&A!")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div class='insights-card' style='text-align: center; min-height: 200px;'>
            <h3>⚡ Perceived Fast Queries</h3>
            <p>Immediate feedback using text streaming and cached loading structures.</p>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class='insights-card' style='text-align: center; min-height: 200px;'>
            <h3>💬 Chat with Video (RAG)</h3>
            <p>Direct conversational interface containing absolute transcript context for instant lookups.</p>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class='insights-card' style='text-align: center; min-height: 200px;'>
            <h3>🏷️ NLP Analysis</h3>
            <p>Linguistic parsing to extract keyword tags and speaker tone sentiment.</p>
        </div>
        """, unsafe_allow_html=True)
    
    if lottie_animation:
        st_lottie(lottie_animation, height=300)
