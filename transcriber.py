import sys
from pathlib import Path

import config
from llm_client import GroqClient


class Transcriber:
	def __init__(self, client):
		self.client = client

	def transcribe(self, audio_path, output_path=config.TRANSCRIPTION_PATH, client_terms=()):
		self.check_audio(Path(audio_path))

		vocabulary = (*client_terms, *config.TRANSCRIPTION_VOCABULARY)
		text = self.client.transcribe(audio_path, vocabulary).strip()
		if not text:
			raise ValueError("La transcription est vide")

		output_path = Path(output_path)
		output_path.parent.mkdir(parents=True, exist_ok=True)
		output_path.write_text(text, encoding="utf-8")
		return text

	@staticmethod
	def check_audio(audio_path):
		if not audio_path.is_file():
			raise FileNotFoundError(f"Fichier audio introuvable : {audio_path}")
		if audio_path.suffix.lower() not in config.AUDIO_EXTENSIONS:
			raise ValueError(f"Format non pris en charge : {audio_path.suffix}")
		if audio_path.stat().st_size > config.MAX_AUDIO_SIZE_MB * 1024 * 1024:
			raise ValueError(f"Fichier de plus de {config.MAX_AUDIO_SIZE_MB} Mo")


if __name__ == "__main__":
	if len(sys.argv) < 2:
		sys.exit("Usage : python transcriber.py <fichier_audio> [noms propres du client...]")
	print(Transcriber(GroqClient()).transcribe(sys.argv[1], client_terms=sys.argv[2:]))
