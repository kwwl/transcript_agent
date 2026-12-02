import json
import sys

import config
from agent import Agent
from llm_client import GroqClient

SECTIONS = (
	"contexte_organisation",
	"objectifs",
	"utilisateurs_cas_usage",
	"corpus",
	"bases_connaissances_droits",
	"comportement_assistant",
	"domaine_vocabulaire",
	"contraintes_budget",
	"planning_livrables",
	"solution_envisagee",
	"points_a_clarifier_actions",
)


class SpecificationAgent(Agent):
	def extract(self, text, output_path=config.SPECIFICATION_PATH):
		if not text.strip():
			raise ValueError("Le texte à analyser est vide")

		response = self.llm.complete(
			self.read_file(config.SPECIFICATION_PROMPT_PATH), text, json_mode=True
		)
		specification = self.parse(response)

		self.write_file(output_path, json.dumps(specification, ensure_ascii=False, indent=2))
		return specification

	@staticmethod
	def parse(response):
		data = Agent.parse_json(response)

		for section in SECTIONS:
			items = data.get(section)
			if not isinstance(items, list) or not items or not all(
				isinstance(item, str) and item.strip() for item in items
			):
				raise ValueError(f"Rubrique absente ou mal formée : {section}")

		# Ordre fixe, sans les clés ajoutées par le LLM
		return {section: data[section] for section in SECTIONS}


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("Usage : python specification_agent.py <fichier_texte>")
	agent = SpecificationAgent(GroqClient())
	agent.extract(Agent.read_file(sys.argv[1]))
	print(f"Cahier des charges enregistré dans {config.SPECIFICATION_PATH}")
