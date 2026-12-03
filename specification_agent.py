import json
import sys

import config
from agent import Agent
from llm_client import GroqClient
from proof import as_text

# Rubriques : True pour une liste, False pour un texte
SECTIONS = {
	"client": False,
	"besoin": False,
	"fonctionnalites": True,
	"contraintes": True,
	"prix": False,
	"echeances": True,
	"a_confirmer": True,
}
UNKNOWN = "non précisé"


class SpecificationAgent(Agent):
	def extract(self, text, output_path=config.SPECIFICATION_PATH):
		if not text.strip():
			raise ValueError("Le texte à analyser est vide")

		answer = self.parse_json(self.llm.complete(
			self.read_file(config.SPECIFICATION_PROMPT_PATH),
			text,
			json_mode=True,
			max_tokens=config.MAX_RESPONSE_TOKENS,
		))
		if not answer.get("fonctionnalites"):
			raise ValueError("Aucune fonctionnalité dans la réponse du LLM")

		# Une rubrique laissée vide par le LLM est affichée comme non précisée
		for section, is_list in SECTIONS.items():
			answer[section] = answer.get(section) or ([UNKNOWN] if is_list else UNKNOWN)
		specification = self.check(answer)

		self.write_file(output_path, json.dumps(specification, ensure_ascii=False, indent=2))
		return specification

	@staticmethod
	def check(data):
		for section, is_list in SECTIONS.items():
			value = data.get(section)
			if is_list:
				valid = isinstance(value, list) and value and all(map(as_text, value))
			else:
				valid = bool(as_text(value))
			if not valid:
				raise ValueError(f"Rubrique absente ou mal formée : {section}")
		# Ordre fixe, sans les clés ajoutées
		return {section: data[section] for section in SECTIONS}

	@staticmethod
	def parse(response):
		"""Relit un cahier des charges, éventuellement corrigé à la main."""
		return SpecificationAgent.check(Agent.parse_json(response))


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("Usage : python specification_agent.py <fichier_texte>")
	agent = SpecificationAgent(GroqClient())
	agent.extract(Agent.read_file(sys.argv[1]))
	print(f"Cahier des charges enregistré dans {config.SPECIFICATION_PATH}")
