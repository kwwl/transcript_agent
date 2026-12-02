import re
import sys
from pathlib import Path

import yaml

import config
from agent import Agent

CHUNKING_MODES = ("overlap", "paragraph")
FIELDS = (
	"organisation",
	"odin_version",
	"schema_version",
	"system_prompt",
	"chunking",
	"graph_depth",
	"llm_model",
	"knowledge_bases",
)
SLUG = r"[a-z0-9]+(-[a-z0-9]+)*"
# Des consignes ne protègent pas des documents : ces mots donneraient une fausse sécurité
ACCESS_CONTROL = re.compile(
	r"droits?\s+d\W?\s*accès|autoris|habilit|permissions?", re.IGNORECASE
)


def is_text(value):
	return isinstance(value, str) and bool(value.strip())


def check(condition, field):
	if not condition:
		raise ValueError(f"Fiche invalide, champ : {field}")


class ProfileValidator:
	@staticmethod
	def validate(profile):
		check(isinstance(profile, dict) and set(profile) == set(FIELDS), "liste des champs")
		check(re.fullmatch(SLUG, str(profile["organisation"])), "organisation")
		for field in ("odin_version", "schema_version", "llm_model"):
			check(is_text(profile[field]), field)
		check(
			re.fullmatch(r"prompts/[a-z0-9_-]+\.txt", str(profile["system_prompt"])),
			"system_prompt",
		)
		check(profile["chunking"] in CHUNKING_MODES, "chunking")
		check(profile["graph_depth"] == config.GRAPH_DEPTH, "graph_depth (graphe désactivé)")

		bases = profile["knowledge_bases"]
		check(isinstance(bases, dict) and set(bases) == {"general", "personal"}, "knowledge_bases")
		for name, settings in bases.items():
			check(
				isinstance(settings, dict) and settings.get("graph") == config.GRAPH_MODE,
				f"knowledge_bases.{name}.graph (graphe désactivé)",
			)
		check(is_text(bases["general"].get("corpus")), "knowledge_bases.general.corpus")
		return profile

	@staticmethod
	def validate_instructions(instructions):
		check(is_text(instructions), "consignes")
		check(
			not ACCESS_CONTROL.search(instructions),
			"consignes (les droits d'accès ne peuvent pas être appliqués par des consignes)",
		)
		return instructions


if __name__ == "__main__":
	if len(sys.argv) > 2:
		sys.exit("Usage : python profile_validator.py [rag_profile.yaml]")
	default_path = Path(config.PROFILE_DIR) / config.PROFILE_FILE
	path = Path(sys.argv[1]) if len(sys.argv) == 2 else default_path
	profile = ProfileValidator.validate(yaml.safe_load(Agent.read_file(path)))
	# Le chemin des consignes est relatif au dossier de la fiche
	ProfileValidator.validate_instructions(Agent.read_file(path.parent / profile["system_prompt"]))
	print(f"Fiche valide : {path}")
