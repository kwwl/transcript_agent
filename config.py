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
PDF_PATH = "output/cahier_des_charges.pdf"
FONT_PATH = "fonts/DejaVuSans.ttf"
FONT_BOLD_PATH = "fonts/DejaVuSans-Bold.ttf"
PROFILE_PROMPT_PATH = "prompts_system/profile_agent.txt"

# Fiche RagProfile : format du gestionnaire de RAG
PROFILE_DIR = "output"
PROFILE_FILE = "rag_profile.yaml"
UNSUPPORTED_FILE = "besoins_non_couverts.yaml"
ODIN_VERSION = "1.0.0"
SCHEMA_VERSION = "1"
CHUNKING = "overlap"
CORPUS_PATH = "corpus/"
# Pas encore de graphe de connaissances : ces deux valeurs le laissent désactivé
GRAPH_MODE = "none"
GRAPH_DEPTH = None
