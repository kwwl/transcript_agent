import os

from dotenv import load_dotenv

load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")

LLM_MODEL = "openai/gpt-oss-120b"
TRANSCRIPTION_MODEL = "whisper-large-v3"
LANGUAGE = "fr"

AUDIO_EXTENSIONS = (".mp3", ".wav", ".m4a")
MAX_AUDIO_SIZE_MB = 25
TRANSCRIPTION_PATH = "output/transcription.txt"
SPECIFICATION_PATH = "output/cahier_des_charges.json"
SPECIFICATION_PROMPT_PATH = "prompts_system/specification_agent.txt"
