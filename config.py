import os

from dotenv import load_dotenv

load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")

LLM_MODEL = "openai/gpt-oss-120b"
TRANSCRIPTION_MODEL = "whisper-large-v3"
LANGUAGE = "fr"
# Termes que Whisper déforme ; ceux propres au client se passent en ligne de commande
TRANSCRIPTION_VOCABULARY = ("RAG", "Qdrant", "BGE-M3", "Mistral", "SharePoint", "Teams", "POC", "RGPD")

AUDIO_EXTENSIONS = (".mp3", ".wav", ".m4a")
MAX_AUDIO_SIZE_MB = 25
TRANSCRIPTION_PATH = "output/transcription.txt"
SPECIFICATION_PATH = "output/cahier_des_charges.json"
SPECIFICATION_PROMPT_PATH = "prompts_system/specification_agent.txt"
PDF_PATH = "output/cahier_des_charges.pdf"
FONT_PATH = "fonts/DejaVuSans.ttf"
FONT_BOLD_PATH = "fonts/DejaVuSans-Bold.ttf"
PROFILE_PROMPT_PATH = "prompts_system/profile_agent.txt"
VERIFICATION_PATH = "output/points_a_verifier.json"
VERIFICATION_PROMPT_PATH = "prompts_system/verification_agent.txt"
OMISSIONS_PROMPT_PATH = "prompts_system/verification_omissions.txt"
# Le raisonnement compte dans la réponse : sans marge, le JSON peut rester inachevé
MAX_RESPONSE_TOKENS = 16_000

# Fiche RagProfile : format du gestionnaire de RAG
PROFILE_DIR = "output"
PROFILE_FILE = "rag_profile.yaml"
UNSUPPORTED_FILE = "besoins_non_couverts.yaml"
ODIN_VERSION = "1.0.0"
SCHEMA_VERSION = "1"
CHUNKING = "overlap"
CORPUS_PATH = "corpus/"
# Pas encore de graphe de connaissances : « none » le laisse désactivé
GRAPH_MODE = "none"
# Valeur attendue par le gestionnaire de RAG, sans effet tant que le graphe est désactivé
GRAPH_DEPTH = 2
