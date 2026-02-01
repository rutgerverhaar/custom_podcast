# Podcastfy - Open Source NotebookLM Alternative

> **Deep dive:** See `.claude/architecture.md` for full flow diagrams, LLM context details, and trade-offs.

## What It Does
Converts **multimodal content** (URLs, PDFs, YouTube, images, raw text, topics) → **conversational podcast audio** using LLM + TTS.

## Pipeline
```
Input → ContentExtractor → ContentGenerator (LLM) → Transcript → TextToSpeech → MP3
```

## Core Files
| File | Purpose |
|------|---------|
| `podcastfy/client.py` | Main entry: `generate_podcast()` function + CLI |
| `podcastfy/content_generator.py` | LLM generates Q&A dialogue (Strategy pattern: Standard vs LongForm) |
| `podcastfy/text_to_speech.py` | Converts transcript to audio via provider factory |
| `podcastfy/content_parser/content_extractor.py` | Routes to: WebsiteExtractor, PDFExtractor, YouTubeTranscriber |
| `podcastfy/tts/factory.py` | Creates TTS provider: openai, elevenlabs, edge, gemini, geminimulti |

## Config Files
- `podcastfy/config.yaml` - LLM model (`gemini-2.5-flash`), prompts (LangChain Hub), extractor settings
- `podcastfy/conversation_config.yaml` - Podcast style, voices, creativity, output dirs

## LLM Context (what gets sent to the model)
```yaml
input_text: "<extracted content>"
conversation_style: "engaging, fast-paced, enthusiastic"
roles_person1: "main summarizer"
roles_person2: "questioner/clarifier"
dialogue_structure: "Introduction, Main Content Summary, Conclusion"
podcast_name: "PODCASTIFY"
output_language: "English"
engagement_techniques: "rhetorical questions, anecdotes, analogies, humor"
```

## Usage
```python
from podcastfy.client import generate_podcast
audio = generate_podcast(urls=["https://..."], tts_model="openai")
```

## Key Options
| Option | Values | Default |
|--------|--------|---------|
| `tts_model` | openai, elevenlabs, edge, gemini, geminimulti | openai |
| `llm_model_name` | gemini-2.5-flash, or any LiteLLM model | gemini-2.5-flash |
| `longform` | True/False | False (short 2-5 min) |
| `transcript_only` | True/False | False |
| `is_local` | True/False | False (uses Llamafile if True) |

## Output
- Transcripts: `data/transcripts/transcript_*.txt`
- Audio: `data/audio/podcast_*.mp3`
- Format: `<Person1>dialogue</Person1><Person2>dialogue</Person2>`
