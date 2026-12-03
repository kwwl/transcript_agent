import re
import sys

import yaml

import config
from agent import Agent
from proof import as_text

CHUNKING_MODES = ("overlap", "paragraph")
GRAPH_MODES = ("none", "full")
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


def check(condition, field):
	if not condition:
		raise ValueError(f"Fiche invalide, champ : {field}")


class ProfileValidator:
	@staticmethod
	def validate(profile):
		check(isinstance(profile, dict) and set(profile) == set(FIELDS), "liste des champs")
		check(re.fullmatch(SLUG, str(profile["organisation"])), "organisation")
		for field in ("odin_version", "schema_version", "llm_model"):
			check(as_text(profile[field]), field)
		check(
			re.fullmatch(r"prompts/[a-z0-9_-]+\.txt", str(profile["system_prompt"])),
			"system_prompt",
		)
		check(profile["chunking"] in CHUNKING_MODES, "chunking")
		check(profile["graph_depth"] == config.GRAPH_DEPTH, "graph_depth")

		bases = profile["knowledge_bases"]
		check(isinstance(bases, dict) and set(bases) == {"general", "personal"}, "knowledge_bases")
		for name, settings in bases.items():
			check(
				isinstance(settings, dict) and settings.get("graph") in GRAPH_MODES,
				f"knowledge_bases.{name}.graph",
			)
		check(as_text(bases["general"].get("corpus")), "knowledge_bases.general.corpus")
		return profile


if __name__ == "__main__":
	if len(sys.argv) > 2:
		sys.exit("Usage : python profile_validator.py [rag_profile.yaml]")
	path = sys.argv[1] if len(sys.argv) == 2 else f"{config.PROFILE_DIR}/{config.PROFILE_FILE}"
	ProfileValidator.validate(yaml.safe_load(Agent.read_file(path)))
	print(f"Fiche valide : {path}")
