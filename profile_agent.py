import argparse
import re
import sys
import unicodedata
from pathlib import Path

import yaml

import config
from agent import Agent
from document_reader import read_document
from llm_client import GroqClient
from profile_validator import ProfileValidator
from proof import as_text, proof_found

# Réponse du LLM sur le graphe personnel ; « non abordé » n'est jamais deviné
PERSONAL_GRAPH = {"oui": "full", "non": "none"}


def slugify(name):
	"""« Cefedem AURA » devient « cefedem-aura »."""
	ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
	return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


class ProfileAgent(Agent):
	def generate(self, text, output_dir=config.PROFILE_DIR, personal_graph=None):
		"""personal_graph : « oui » ou « non » pour imposer le choix du prestataire."""
		if not text.strip():
			raise ValueError("Le texte à analyser est vide")

		answer = self.parse_json(self.llm.complete(
			self.read_file(config.PROFILE_PROMPT_PATH),
			text,
			json_mode=True,
			max_tokens=config.MAX_RESPONSE_TOKENS,
		))
		name = as_text(answer.get("organisation"))
		if not slugify(name):
			raise ValueError("Le nom de l'organisation est absent de la réponse")

		if personal_graph is None:
			personal_graph = answer.get("graphe_personnel")
			# Sans citation retrouvée dans le texte, le choix n'est pas retenu
			if not proof_found(as_text(answer.get("citation")), text):
				personal_graph = None
		if personal_graph not in PERSONAL_GRAPH:
			raise ValueError(
				"Choix du graphe sur la base personnelle introuvable dans le texte. "
				"Précisez-le : --graphe-personnel oui ou --graphe-personnel non"
			)

		profile = ProfileValidator.validate(self.build(slugify(name), PERSONAL_GRAPH[personal_graph]))

		output_dir = Path(output_dir)
		# Les consignes viennent d'un modèle fixe : le LLM ne les rédige pas
		instructions = self.read_file(config.INSTRUCTIONS_TEMPLATE_PATH).replace("{{ORGANISATION}}", name)
		self.write_file(output_dir / profile["system_prompt"], instructions)
		self.write_file(
			output_dir / config.PROFILE_FILE,
			yaml.safe_dump(profile, allow_unicode=True, sort_keys=False),
		)
		return profile

	@staticmethod
	def build(organisation, personal_graph):
		# Seuls le nom et le graphe personnel viennent de l'appel
		return {
			"organisation": organisation,
			"odin_version": config.ODIN_VERSION,
			"schema_version": config.SCHEMA_VERSION,
			"system_prompt": f"prompts/{organisation}_system.txt",
			"chunking": config.CHUNKING,
			"graph_depth": config.GRAPH_DEPTH,
			"llm_model": config.PROFILE_LLM_MODEL,
			"knowledge_bases": {
				"general": {"corpus": config.CORPUS_PATH, "graph": config.GENERAL_GRAPH},
				"personal": {"graph": personal_graph},
			},
		}


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description="Crée la fiche RagProfile.")
	parser.add_argument("fichier", help="transcription .txt ou cahier des charges .pdf")
	parser.add_argument("--graphe-personnel", choices=PERSONAL_GRAPH)
	args = parser.parse_args()
	try:
		profile = ProfileAgent(GroqClient()).generate(
			read_document(args.fichier), personal_graph=args.graphe_personnel
		)
	except (FileNotFoundError, ValueError) as error:
		sys.exit(f"Erreur : {error}")
	graph = profile["knowledge_bases"]["personal"]["graph"]
	print(f"Fiche enregistrée dans {config.PROFILE_DIR}/ (graphe personnel : {graph})")
