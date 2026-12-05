import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from donna.commands import COMMAND_CATALOG, Commands
from donna.history import History
from donna.lip_sync import LipSync
from donna.speech_to_text import SpeechToText
from donna.text_to_speech import TextToSpeech

BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "audio"
VOICE_PATH = BASE_DIR / "voices" / "es_AR-daniela-high.onnx"
DB_PATH = BASE_DIR / "donna.db"

logger = logging.getLogger("donna")

app = FastAPI(title="Donna API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

stt = SpeechToText()
commands = Commands()
tts = TextToSpeech(VOICE_PATH, AUDIO_DIR)
lip_sync = LipSync()
history = History(DB_PATH, COMMAND_CATALOG)

app.mount("/audio", StaticFiles(directory=AUDIO_DIR), name="audio")


def elapsed_ms(start, end):
    return round((end - start) * 1000)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/ask")
def ask(audio: UploadFile):
    start = time.perf_counter()

    # 1. Speech to text. If it fails, the audio is not valid (empty, not audio...).
    try:
        question = stt.transcribe(audio.file)
    except Exception as exc:
        fail(start, "", "stt", exc)
        raise HTTPException(
            status_code=400,
            detail="No se pudo procesar el audio. Comprueba que sea un archivo de audio válido.",
        )
    after_stt = time.perf_counter()

    # 2. Command + text to speech. If it fails, it is a server problem.
    try:
        result = commands.execute(question)
        filename, alignments = tts.synthesize(result["answer"])
    except Exception as exc:
        fail(start, question, "tts", exc, t_stt_ms=elapsed_ms(start, after_stt))
        raise HTTPException(
            status_code=500,
            detail="Donna no pudo generar la respuesta. Inténtalo de nuevo.",
        )
    after_tts = time.perf_counter()

    visemes = lip_sync.visemes(alignments, tts.sample_rate)
    end = time.perf_counter()

    history.add(
        question,
        result["answer"],
        filename,
        elapsed_ms(start, after_stt),
        elapsed_ms(after_stt, after_tts),
        elapsed_ms(start, end),
        command=result["command"],
    )

    return {
        "question": question,
        "answer": result["answer"],
        "audio_url": f"/audio/{filename}",
        "visemes": visemes,
        "action": result["action"],
        "command": result["command"],
    }


def fail(start, question, stage, exc, t_stt_ms=None):
    """Logs the error in the console and saves it in the history."""
    logger.exception("Error in stage %s", stage)
    history.add(
        question,
        "",
        None,
        t_stt_ms,
        None,
        elapsed_ms(start, time.perf_counter()),
        status="error",
        error=f"{stage}: {exc}",
    )


@app.get("/api/history")
def get_history(limit: int = Query(20, ge=1, le=100)):
    return history.latest(limit)