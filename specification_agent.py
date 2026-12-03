import json
import sys

import config
from agent import Agent
from llm_client import GroqClient
from proof import as_text, normalize, proof_found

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
VOCABULARY = "domaine_vocabulaire"
PROPOSALS = "solution_envisagee"
TO_CLARIFY = "points_a_clarifier_actions"
STATUSES = ("retenu", "propose", "ecarte", "ouvert", "action")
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
		specification = self.assemble(answer, text)

		self.write_file(output_path, json.dumps(specification, ensure_ascii=False, indent=2))
		return specification

	@staticmethod
	def assemble(answer, source):
		"""Range les faits dans les rubriques. Aucun LLM ici : rien n'est reformulé."""
		facts = answer.get("faits")
		if not isinstance(facts, list) or not facts:
			raise ValueError("Aucun fait dans la réponse du LLM")

		sections = {section: [] for section in SECTIONS}
		for fact in facts:
			if not isinstance(fact, dict) or not as_text(fact.get("fait")):
				raise ValueError(f"Fait mal formé : {fact}")
			placed = SpecificationAgent.place(fact, source)
			if placed and placed[1] not in sections[placed[0]]:
				sections[placed[0]].append(placed[1])

		# Un terme de vocabulaire absent du texte est écarté
		words = f" {normalize(source)} "
		terms = answer.get("vocabulaire")
		for term in map(as_text, terms if isinstance(terms, list) else []):
			if term and f" {normalize(term)} " in words and term not in sections[VOCABULARY]:
				sections[VOCABULARY].append(term)

		return {section: items or [UNKNOWN] for section, items in sections.items()}

	@staticmethod
	def place(fact, source):
		"""Renvoie (rubrique, phrase), ou None pour une idée écartée."""
		sentence = as_text(fact.get("fait"))
		status, section = fact.get("statut"), fact.get("rubrique")

		if not proof_found(as_text(fact.get("citation")), source):
			return TO_CLARIFY, f"À vérifier (citation introuvable) : {sentence}"
		if status not in STATUSES or section not in SECTIONS:
			return TO_CLARIFY, f"À vérifier (classement incertain) : {sentence}"
		if status == "ecarte":
			return None
		if status == "action":
			owner = as_text(fact.get("responsable")) or UNKNOWN
			deadline = as_text(fact.get("echeance")) or UNKNOWN
			return TO_CLARIFY, f"{sentence} – Responsable : {owner} – Échéance : {deadline}"
		if status == "ouvert":
			return TO_CLARIFY, f"À clarifier : {sentence}"
		if status == "propose":
			return PROPOSALS, f"Proposition : {sentence}"
		return section, sentence

	@staticmethod
	def parse(response):
		"""Vérifie la forme d'un cahier des charges, éventuellement corrigé à la main."""
		data = Agent.parse_json(response)

		for section in SECTIONS:
			items = data.get(section)
			if not isinstance(items, list) or not items or not all(map(as_text, items)):
				raise ValueError(f"Rubrique absente ou mal formée : {section}")

		# Ordre fixe, sans les clés ajoutées
		return {section: data[section] for section in SECTIONS}


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("Usage : python specification_agent.py <fichier_texte>")
	agent = SpecificationAgent(GroqClient())
	agent.extract(Agent.read_file(sys.argv[1]))
	print(f"Cahier des charges enregistré dans {config.SPECIFICATION_PATH}")
