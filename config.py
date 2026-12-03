import os

from dotenv import load_dotenv

load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Modèle utilisé par nos agents
LLM_MODEL = "qwen/qwen3.8-27b"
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
INSTRUCTIONS_TEMPLATE_PATH = "prompts_system/instructions_assistant.txt"
# Le raisonnement compte dans la réponse : sans marge, le JSON peut rester inachevé
MAX_RESPONSE_TOKENS = 16_000
# Limite de débit Groq (erreurs 413 et 429) ou connexion coupée : on attend puis on réessaie
RATE_LIMIT_CODES = (413, 429)
MAX_ATTEMPTS = 3
RETRY_WAIT_SECONDS = 60

# Fiche RagProfile : format du gestionnaire de RAG
PROFILE_DIR = "output"
PROFILE_FILE = "rag_profile.yaml"
ODIN_VERSION = "1.0.0"
SCHEMA_VERSION = "1"
# Modèle du RAG généré, inscrit dans la fiche : indépendant de celui de nos agents
PROFILE_LLM_MODEL = "openai/gpt-oss-120b"
CHUNKING = "overlap"
CORPUS_PATH = "corpus/"
# Version actuelle du RAG : graphe sur la base générale ; la base personnelle dépend du client
GENERAL_GRAPH = "full"
GRAPH_DEPTH = 2
