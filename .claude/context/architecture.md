# Podcastfy Architecture Deep Dive

## High-Level Pipeline Overview

```mermaid
flowchart TB
    subgraph Input["📥 INPUT SOURCES"]
        URL[URLs/Websites]
        PDF[PDF Files]
        YT[YouTube Videos]
        IMG[Images]
        TXT[Raw Text]
        TOPIC[Topic Query]
    end

    subgraph Extract["🔍 CONTENT EXTRACTION"]
        CE[ContentExtractor]
        WE[WebsiteExtractor<br/>Playwright + BeautifulSoup]
        PE[PDFExtractor<br/>PyMuPDF]
        YTE[YouTubeTranscriber<br/>youtube-transcript-api]
        TG[TopicGenerator<br/>Gemini + Google Search]
    end

    subgraph Generate["🧠 TRANSCRIPT GENERATION"]
        CG[ContentGenerator]
        LLM[LLM Backend<br/>gemini-2.5-flash default]
        STD[StandardStrategy<br/>Single-shot generation]
        LF[LongFormStrategy<br/>Chunked generation]
    end

    subgraph TTS["🔊 TEXT-TO-SPEECH"]
        TTSC[TextToSpeech]
        TTSF[TTSProviderFactory]
        OAI[OpenAI TTS<br/>tts-1-hd]
        EL[ElevenLabs<br/>eleven_multilingual_v2]
        EDGE[Edge TTS<br/>Free, no API]
        GEM[Gemini TTS<br/>Journey voices]
        GEMM[GeminiMulti TTS<br/>Multi-speaker]
    end

    subgraph Output["📤 OUTPUT"]
        TRANS[Transcript .txt]
        AUDIO[Podcast .mp3]
    end

    %% Flow
    URL --> CE
    PDF --> CE
    YT --> CE
    IMG --> CG
    TXT --> CG
    TOPIC --> CE

    CE --> WE
    CE --> PE
    CE --> YTE
    CE --> TG

    WE --> CG
    PE --> CG
    YTE --> CG
    TG --> CG

    CG --> LLM
    LLM --> STD
    LLM --> LF
    STD --> TRANS
    LF --> TRANS

    TRANS --> TTSC
    TTSC --> TTSF
    TTSF --> OAI
    TTSF --> EL
    TTSF --> EDGE
    TTSF --> GEM
    TTSF --> GEMM

    OAI --> AUDIO
    EL --> AUDIO
    EDGE --> AUDIO
    GEM --> AUDIO
    GEMM --> AUDIO
```

---

## 1. Content Extraction Phase

### Flow Diagram

```mermaid
flowchart LR
    subgraph Router["ContentExtractor.extract_content()"]
        direction TB
        SRC[Source Input] --> CHECK{Source Type?}
        CHECK -->|.pdf| PDF[PDFExtractor]
        CHECK -->|youtube.com/youtu.be| YT[YouTubeTranscriber]
        CHECK -->|other URL| WEB[WebsiteExtractor]
        CHECK -->|topic param| TOPIC[generate_topic_content]
    end

    PDF --> |PyMuPDF| TXTOUT[Clean Text]
    YT --> |youtube-transcript-api| TXTOUT
    WEB --> |Playwright→BS4| TXTOUT
    TOPIC --> |Gemini + Google Search| TXTOUT
```

### Component Details

| Extractor | Library | LLM Used | Context/Notes |
|-----------|---------|----------|---------------|
| **WebsiteExtractor** | Playwright + BeautifulSoup | None | Headless Chromium renders JS, then BS4 parses HTML. Removes script/nav/footer tags. Fallback to `requests` if async conflict. |
| **PDFExtractor** | PyMuPDF | None | Extracts all pages, normalizes Unicode (removes accents via NFKD). |
| **YouTubeTranscriber** | youtube-transcript-api | None | Fetches auto/manual captions, removes `[music]` tags. |
| **TopicGenerator** | google.genai | **gemini-2.5-flash** | Uses **Google Search grounding** for real-time web info on the topic. |

### Trade-offs

| Decision | Trade-off |
|----------|-----------|
| Playwright for websites | ✅ Handles JS-rendered content, bot detection<br/>❌ Slower than requests, requires browser install |
| PyMuPDF for PDFs | ✅ Fast, handles complex layouts<br/>❌ No OCR for scanned PDFs |
| YouTube Transcript API | ✅ Free, reliable<br/>❌ Only works if video has captions |
| Gemini for topic grounding | ✅ Real-time web search, grounded facts<br/>❌ Requires GEMINI_API_KEY, costs tokens |

---

## 2. Transcript Generation Phase

### Flow Diagram

```mermaid
flowchart TB
    subgraph Init["ContentGenerator.__init__()"]
        CFG[Load config.yaml]
        CONV[Load conversation_config.yaml]
        LLMB[Initialize LLMBackend]
    end

    subgraph Backend["LLMBackend Selection"]
        LLMB --> CHECK{Model Type?}
        CHECK -->|is_local=True| LOCAL[Llamafile<br/>localhost:8080]
        CHECK -->|gemini in name| GEMINI[ChatGoogleGenerativeAI]
        CHECK -->|other| LITE[ChatLiteLLM<br/>100+ models]
    end

    subgraph Strategy["Strategy Pattern"]
        GEN[generate_qa_content] --> STRAT{longform?}
        STRAT -->|False| STD[StandardContentStrategy]
        STRAT -->|True| LF[LongFormContentStrategy]
    end

    subgraph Standard["Standard Generation"]
        STD --> PROMPT1[Load prompt from<br/>LangChain Hub]
        PROMPT1 --> CHAIN1[prompt | llm | parser]
        CHAIN1 --> INVOKE1[Single invoke]
        INVOKE1 --> CLEAN1[clean_tss_markup]
    end

    subgraph LongForm["Long-Form Generation"]
        LF --> CHUNK[chunk_content<br/>by sentences]
        CHUNK --> LOOP[For each chunk]
        LOOP --> ENHANCE[enhance_prompt_params<br/>+ context from prev]
        ENHANCE --> INVOKE2[chain.invoke]
        INVOKE2 --> ACCUM[Accumulate context]
        ACCUM --> LOOP
        LOOP --> STITCH[stitch_conversations]
        STITCH --> CLEAN2[fix_alternating_tags]
    end

    CLEAN1 --> OUT[Transcript Output]
    CLEAN2 --> OUT
```

### LLM Configuration

| Parameter | Default Value | Location | Purpose |
|-----------|---------------|----------|---------|
| `llm_model` | `gemini-2.5-flash` | config.yaml | Main transcript generation |
| `meta_llm_model` | `gemini-2.5-flash` | config.yaml | Cleaning/rewriting (deprecated path) |
| `max_output_tokens` | 8192 | config.yaml | Output length limit |
| `temperature` | 1.0 | conversation_config.yaml (`creativity`) | Generation randomness |
| `presence_penalty` | 0.75 | Hardcoded | Encourage diverse content |
| `frequency_penalty` | 0.75 | Hardcoded | Avoid repetition |

### Prompt Templates (LangChain Hub)

| Template | Commit | Use Case |
|----------|--------|----------|
| `souzatharsis/podcastfy_multimodal_cleanmarkup` | `b2365f11` | Standard generation |
| `souzatharsis/podcastfy_longform` | `acfdbc91` | Long-form generation |
| `souzatharsis/podcastfy_longform_clean` | `8c110a0b` | Transcript cleaning (deprecated) |
| `souzatharsis/podcast_rewriter` | `8ee296fb` | Transcript rewriting (deprecated) |

### Context Passed to LLM

```yaml
prompt_params:
  input_text: "<extracted content from sources>"
  conversation_style: "engaging, fast-paced, enthusiastic"
  roles_person1: "main summarizer"
  roles_person2: "questioner/clarifier"
  dialogue_structure: "Introduction, Main Content Summary, Conclusion"
  podcast_name: "PODCASTIFY"
  podcast_tagline: "Your Personal Generative AI Podcast"
  output_language: "English"
  engagement_techniques: "rhetorical questions, anecdotes, analogies, humor"
  user_instructions: "<custom instructions if any>"
  # For images:
  image_path_0: "<base64 or path>"
  # For longform:
  instruction: "<part-specific instructions>"
  context: "<conversation so far>"
```

### Long-Form Chunking Strategy

```mermaid
flowchart LR
    INPUT[Input Content] --> CALC[Calculate chunk_size]
    CALC --> SPLIT[Split by sentences]
    SPLIT --> C1[Chunk 1: Intro]
    SPLIT --> C2[Chunk 2..N-1: Middle]
    SPLIT --> CN[Chunk N: Conclusion]
    
    C1 -->|"Generate + store context"| CTX1[Context = Response1]
    CTX1 --> C2
    C2 -->|"Generate + append"| CTX2[Context += Response2]
    CTX2 --> CN
    CN -->|"Final + goodbye"| FINAL[Stitch all parts]
```

**Chunk size calculation:**
- `max_num_chunks`: 8 (default)
- `min_chunk_size`: 600 chars (default)
- Algorithm ensures each chunk ≥ min_size while limiting total chunks

### Trade-offs

| Decision | Trade-off |
|----------|-----------|
| Gemini as default LLM | ✅ Good quality, multimodal, cost-effective<br/>❌ Requires Google API key |
| LiteLLM for other models | ✅ Supports 100+ models (OpenAI, Anthropic, etc.)<br/>❌ Each requires its own API key |
| Local LLM (Llamafile) | ✅ Free, private, no API<br/>❌ No multimodal, quality varies |
| Single prompt template from Hub | ✅ Easy to iterate/version<br/>❌ Dependency on external service |
| Long-form chunking | ✅ Can handle books, long transcripts<br/>❌ More LLM calls, higher cost/latency |

---

## 3. Text-to-Speech Phase

### Flow Diagram

```mermaid
flowchart TB
    subgraph Input["Transcript Input"]
        TRANS["&lt;Person1&gt;...&lt;/Person1&gt;<br/>&lt;Person2&gt;...&lt;/Person2&gt;"]
    end

    subgraph Factory["TTSProviderFactory.create()"]
        SEL{Provider?}
        SEL -->|openai| OAI[OpenAITTS]
        SEL -->|elevenlabs| EL[ElevenLabsTTS]
        SEL -->|edge| EDGE[EdgeTTS]
        SEL -->|gemini| GEM[GeminiTTS]
        SEL -->|geminimulti| GEMM[GeminiMultiTTS]
    end

    subgraph SingleSpeaker["Single-Speaker Flow"]
        OAI --> SPLIT[split_qa into pairs]
        EL --> SPLIT
        EDGE --> SPLIT
        GEM --> SPLIT
        SPLIT --> LOOP[For each Person1/Person2]
        LOOP --> GEN1[generate_audio<br/>voice1 for Person1]
        LOOP --> GEN2[generate_audio<br/>voice2 for Person2]
        GEN1 --> MERGE[_merge_audio_files<br/>pydub]
        GEN2 --> MERGE
    end

    subgraph MultiSpeaker["Multi-Speaker Flow (GeminiMulti)"]
        GEMM --> CHUNK[chunk_text<br/>≤1300 bytes]
        CHUNK --> MARKUP[Build MultiSpeakerMarkup<br/>turns per speaker]
        MARKUP --> SYNTH[synthesize_speech<br/>Google Cloud TTS]
        SYNTH --> COMBINE[Combine chunks]
    end

    MERGE --> OUT[podcast.mp3]
    COMBINE --> OUT
```

### TTS Provider Comparison

| Provider | Model | Voices | API Required | Cost | Quality | Notes |
|----------|-------|--------|--------------|------|---------|-------|
| **OpenAI** | `tts-1-hd` | echo, shimmer, alloy, fable, onyx, nova | OPENAI_API_KEY | $15/1M chars | ⭐⭐⭐⭐ | Good quality, consistent |
| **ElevenLabs** | `eleven_multilingual_v2` | Chris, Jessica + custom | ELEVENLABS_API_KEY | $0.30/1K chars | ⭐⭐⭐⭐⭐ | Best quality, expensive |
| **Edge** | Microsoft Neural | en-US-JennyNeural, en-US-EricNeural | None (free) | Free | ⭐⭐⭐ | Good for testing, rate limits |
| **Gemini** | Journey voices | en-US-Journey-D, en-US-Journey-O | GEMINI_API_KEY | Low | ⭐⭐⭐⭐ | Good, multilingual |
| **GeminiMulti** | `en-US-Studio-MultiSpeaker` | R, S | GEMINI_API_KEY | Low | ⭐⭐⭐⭐⭐ | Natural conversation flow |

### Voice Configuration (conversation_config.yaml)

```yaml
text_to_speech:
  default_tts_model: "openai"
  openai:
    default_voices:
      question: "echo"      # Person1
      answer: "shimmer"     # Person2
    model: "tts-1-hd"
  elevenlabs:
    default_voices:
      question: "Chris"
      answer: "Jessica"
    model: "eleven_multilingual_v2"
  # ... etc
```

### Multi-Speaker Chunking (GeminiMulti)

```mermaid
flowchart LR
    subgraph Limits["Google TTS Limits"]
        L1[Max 5000 bytes per request]
        L2[Max ~500 chars per turn]
    end

    TEXT[Full Transcript] --> CHUNK1[chunk_text<br/>≤1300 bytes per chunk]
    CHUNK1 --> SPLIT[split_qa per chunk]
    SPLIT --> TURN[split_turn_text<br/>≤500 chars]
    TURN --> MARKUP[MultiSpeakerMarkup.turns]
    MARKUP --> API[synthesize_speech]
    API --> AUDIO[Audio chunk]
    AUDIO --> MERGE[Merge all chunks]
```

### Trade-offs

| Decision | Trade-off |
|----------|-----------|
| Multiple TTS providers | ✅ Flexibility, cost options<br/>❌ Different quality/voice characteristics |
| Edge as free option | ✅ No API key needed, good for dev/testing<br/>❌ Rate limited, voice quality varies |
| GeminiMulti for conversations | ✅ Natural speaker transitions<br/>❌ Only English, limited voices |
| pydub for audio merging | ✅ Simple, works well<br/>❌ Requires ffmpeg installed |

---

## 4. Complete Data Flow Example

```mermaid
sequenceDiagram
    participant User
    participant Client as client.py
    participant CE as ContentExtractor
    participant CG as ContentGenerator
    participant LLM as Gemini LLM
    participant TTS as TextToSpeech
    participant Provider as TTS Provider

    User->>Client: generate_podcast(urls=["https://..."])
    Client->>CE: extract_content(url)
    CE->>CE: Detect URL type → WebsiteExtractor
    CE-->>Client: extracted_text
    
    Client->>CG: generate_qa_content(text, longform=False)
    CG->>CG: Load prompt from LangChain Hub
    CG->>LLM: chain.invoke(prompt_params)
    Note over LLM: Context: text + style + roles + structure
    LLM-->>CG: <Person1>...</Person1><Person2>...</Person2>
    CG->>CG: clean_tss_markup()
    CG-->>Client: transcript
    
    Client->>TTS: convert_to_speech(transcript, output_file)
    TTS->>Provider: TTSProviderFactory.create("openai")
    TTS->>Provider: split_qa(transcript)
    loop For each Q&A pair
        TTS->>Provider: generate_audio(Person1_text, voice="echo")
        TTS->>Provider: generate_audio(Person2_text, voice="shimmer")
    end
    TTS->>TTS: _merge_audio_files()
    TTS-->>Client: audio_file_path
    
    Client-->>User: "data/audio/podcast_xxx.mp3"
```

---

## 5. Configuration Files Reference

### config.yaml (System Config)
```yaml
content_generator:
  llm_model: "gemini-2.5-flash"
  max_output_tokens: 8192
  prompt_template: "souzatharsis/podcastfy_multimodal_cleanmarkup"
  prompt_commit: "b2365f11"
  longform_prompt_template: "souzatharsis/podcastfy_longform"
  longform_prompt_commit: "acfdbc91"

content_extractor:
  youtube_url_patterns: ["youtube.com", "youtu.be"]

website_extractor:
  unwanted_tags: [script, style, nav, footer, header, aside]
  timeout: 10
```

### conversation_config.yaml (Podcast Style)
```yaml
conversation_style: [engaging, fast-paced, enthusiastic]
roles_person1: "main summarizer"
roles_person2: "questioner/clarifier"
dialogue_structure: [Introduction, Main Content Summary, Conclusion]
podcast_name: "PODCASTIFY"
output_language: "English"
creativity: 1  # temperature
max_num_chunks: 8  # for longform
min_chunk_size: 600

text_to_speech:
  default_tts_model: "openai"
  ending_message: "See You Next Time!"
```

---

## 6. Key Architecture Decisions Summary

| Area | Decision | Why |
|------|----------|-----|
| **LLM** | Gemini 2.5 Flash default | Balance of cost, quality, multimodal |
| **Prompt Management** | LangChain Hub | Version control, easy iteration |
| **TTS** | Factory pattern with 5 providers | Flexibility for different use cases |
| **Long-form** | Chunking with context accumulation | Handle unlimited input length |
| **Extraction** | Playwright for websites | Handle modern JS-heavy sites |
| **Output Format** | `<Person1>/<Person2>` tags | Clean parsing for TTS split |
