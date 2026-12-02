import re
import sys

import yaml

import config
from agent import Agent

GRAPH_MODES = ("none", "full")
CHUNKING_MODES = ("overlap", "paragraph")
FIELDS = (
	"organisation",
	"knowledge_bases",
	"system_prompt",
	"ontology",
	"chunking",
	"graph_depth",
	"non_pris_en_charge",
)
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
		check(is_text(profile["organisation"]), "organisation")
		check(is_text(profile["system_prompt"]), "system_prompt")
		check(
			not ACCESS_CONTROL.search(profile["system_prompt"]),
			"system_prompt (les droits d'accès ne peuvent pas être appliqués par des consignes)",
		)

		bases = profile["knowledge_bases"]
		check(isinstance(bases, dict) and set(bases) == {"general", "personal"}, "knowledge_bases")
		for name, settings in bases.items():
			check(
				isinstance(settings, dict) and settings.get("graph") in GRAPH_MODES,
				f"knowledge_bases.{name}.graph",
			)

		check(profile["ontology"] is None or is_text(profile["ontology"]), "ontology")
		check(profile["chunking"] in CHUNKING_MODES, "chunking")
		depth = profile["graph_depth"]
		check(type(depth) is int and depth >= 1, "graph_depth")

		items = profile["non_pris_en_charge"]
		check(isinstance(items, list) and all(map(is_text, items)), "non_pris_en_charge")
		return profile


if __name__ == "__main__":
	if len(sys.argv) > 2:
		sys.exit("Usage : python profile_validator.py [rag_profile.yaml]")
	path = sys.argv[1] if len(sys.argv) == 2 else config.PROFILE_PATH
	ProfileValidator.validate(yaml.safe_load(Agent.read_file(path)))
	print(f"Fiche valide : {path}")
