import json
from pathlib import Path


class Agent:
	"""Classe de base de tout module qui appelle un LLM."""

	def __init__(self, llm):
		self.llm = llm

	@staticmethod
	def read_file(file_path):
		return Path(file_path).read_text(encoding="utf-8")

	@staticmethod
	def write_file(file_path, content):
		file_path = Path(file_path)
		file_path.parent.mkdir(parents=True, exist_ok=True)
		file_path.write_text(content, encoding="utf-8")

	@staticmethod
	def parse_json(text):
		try:
			data = json.loads(text)
		except (TypeError, json.JSONDecodeError):
			raise ValueError("Le contenu n'est pas un JSON valide")
		if not isinstance(data, dict):
			raise ValueError("Le contenu n'est pas un objet JSON")
		return data
