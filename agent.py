from pathlib import Path


class Agent:
	"""Classe de base de tout module qui appelle un LLM."""

	def __init__(self, llm):
		self.llm = llm

	@staticmethod
	def read_file(file_path):
		return Path(file_path).read_text(encoding="utf-8")
