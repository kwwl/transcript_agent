import re
import sys
import unicodedata
from pathlib import Path

import yaml

import config
from agent import Agent
from document_reader import read_document
from llm_client import GroqClient
from profile_validator import ProfileValidator, is_text


def slugify(name):
	"""« Cefedem AURA » devient « cefedem-aura »."""
	ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
	return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")


def to_yaml(data):
	return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)


class ProfileAgent(Agent):
	def generate(self, text, output_dir=config.PROFILE_DIR):
		if not text.strip():
			raise ValueError("Le texte à analyser est vide")

		answer = self.parse_json(self.llm.complete(
			self.read_file(config.PROFILE_PROMPT_PATH),
			text,
			json_mode=True,
			max_tokens=config.MAX_RESPONSE_TOKENS,
		))
		organisation = answer.get("organisation")
		if not is_text(organisation) or not slugify(organisation):
			raise ValueError("Le nom de l'organisation est absent de la réponse")
		unsupported = answer.get("non_pris_en_charge")
		if not isinstance(unsupported, list) or not all(map(is_text, unsupported)):
			raise ValueError("La liste des besoins non couverts est mal formée")

		# Tout est vérifié avant d'écrire le premier fichier
		instructions = ProfileValidator.validate_instructions(answer.get("system_prompt"))
		profile = ProfileValidator.validate(self.build(slugify(organisation)))

		output_dir = Path(output_dir)
		self.write_file(output_dir / profile["system_prompt"], instructions)
		self.write_file(output_dir / config.PROFILE_FILE, to_yaml(profile))
		self.write_file(
			output_dir / config.UNSUPPORTED_FILE,
			to_yaml({"organisation": profile["organisation"], "non_pris_en_charge": unsupported}),
		)
		return profile

	@staticmethod
	def build(organisation):
		# Les réglages techniques viennent de la configuration, jamais du LLM
		return {
			"organisation": organisation,
			"odin_version": config.ODIN_VERSION,
			"schema_version": config.SCHEMA_VERSION,
			"system_prompt": f"prompts/{organisation}_system.txt",
			"chunking": config.CHUNKING,
			"graph_depth": config.GRAPH_DEPTH,
			"llm_model": config.LLM_MODEL,
			"knowledge_bases": {
				"general": {"corpus": config.CORPUS_PATH, "graph": config.GRAPH_MODE},
				"personal": {"graph": config.GRAPH_MODE},
			},
		}


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("Usage : python profile_agent.py <fichier.pdf ou fichier.txt>")
	try:
		ProfileAgent(GroqClient()).generate(read_document(sys.argv[1]))
	except (FileNotFoundError, ValueError) as error:
		sys.exit(f"Erreur : {error}")
	print(f"Fiche, consignes et besoins non couverts enregistrés dans {config.PROFILE_DIR}/")
