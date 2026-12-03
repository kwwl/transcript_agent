from abc import ABC, abstractmethod
from pathlib import Path

from groq import Groq

import config


class LLMClient(ABC):
	@abstractmethod
	def complete(self, system_prompt, user_content, json_mode=False, max_tokens=None):
		"""Renvoie la réponse du LLM : du texte, ou un objet JSON si json_mode."""


class GroqClient(LLMClient):
	def __init__(self, api_key=config.GROQ_API_KEY):
		if not api_key:
			raise ValueError("GROQ_API_KEY manquante : ajoutez-la dans le fichier .env")
		self.client = Groq(api_key=api_key)

	def complete(self, system_prompt, user_content, json_mode=False, max_tokens=None):
		options = {"response_format": {"type": "json_object"}} if json_mode else {}
		if max_tokens:
			options["max_completion_tokens"] = max_tokens
		chat_completion = self.client.chat.completions.create(
			messages=[
				{"role": "system", "content": system_prompt},
				{"role": "user", "content": user_content},
			],
			model=config.LLM_MODEL,
			temperature=0,
			**options,
		)
		return chat_completion.choices[0].message.content

	def transcribe(self, audio_path, vocabulary=()):
		audio_path = Path(audio_path)
		options = {"prompt": f"Termes employés : {', '.join(vocabulary)}."} if vocabulary else {}
		transcription = self.client.audio.transcriptions.create(
			file=(audio_path.name, audio_path.read_bytes()),
			model=config.TRANSCRIPTION_MODEL,
			language=config.LANGUAGE,
			temperature=0,
			**options,
		)
		return transcription.text
