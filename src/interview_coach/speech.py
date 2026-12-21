"""Speech seams. STT and TTS are separate interfaces so a real deployment can
plug Whisper/Deepgram in for transcription and any TTS for prompts without
touching coaching logic. The offline implementations treat text as the
transcript, which keeps demos and tests deterministic and key-free.
See docs/ARCHITECTURE.md for the WebSocket streaming design built on these."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Protocol, runtime_checkable

@dataclass(frozen=True)
class Transcript:
    text: str; confidence: float = 1.0; language: str = "en"; is_final: bool = True

@dataclass(frozen=True)
class SpeechOutput:
    text: str; audio_ref: str = ""   # empty offline; a URL/bytes ref with real TTS

@runtime_checkable
class SpeechToText(Protocol):
    def transcribe(self, audio_ref: str) -> Transcript: ...

@runtime_checkable
class TextToSpeech(Protocol):
    def synthesize(self, text: str) -> SpeechOutput: ...

class OfflineTextSTT:
    """Demo STT: the 'audio reference' already is the transcript text."""
    def transcribe(self, audio_ref: str) -> Transcript:
        return Transcript(text=(audio_ref or "").strip())

class OfflineTextTTS:
    """Demo TTS: returns the prompt text with a [spoken] marker, no audio."""
    def synthesize(self, text: str) -> SpeechOutput:
        return SpeechOutput(text=f"[spoken] {text}")

class SpeechPipeline:
    """Composes one STT + one TTS. String-in/string-out helpers preserve the
    original demo API; *_detailed expose the typed results."""
    def __init__(self, stt=None, tts=None):
        self.stt = stt or OfflineTextSTT(); self.tts = tts or OfflineTextTTS()
    def transcribe_detailed(self, audio_ref: str) -> Transcript: return self.stt.transcribe(audio_ref)
    def synthesize_detailed(self, text: str) -> SpeechOutput: return self.tts.synthesize(text)
    def transcribe(self, audio_ref: str) -> str: return self.transcribe_detailed(audio_ref).text
    def synthesize(self, text: str) -> str: return self.synthesize_detailed(text).text

class TextPipeline(SpeechPipeline):
    """Back-compat name for the offline pipeline."""
