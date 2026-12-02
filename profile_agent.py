import json
import sys

import yaml

import config
from agent import Agent
from llm_client import GroqClient
from profile_validator import ProfileValidator
from specification_agent import SpecificationAgent


class ProfileAgent(Agent):
	def generate(self, specification, output_path=config.PROFILE_PATH):
		response = self.llm.complete(
			self.read_file(config.PROFILE_PROMPT_PATH),
			json.dumps(specification, ensure_ascii=False),
			json_mode=True,
		)
		profile = ProfileValidator.validate(self.build(self.parse_json(response)))

		self.write_file(output_path, yaml.safe_dump(profile, allow_unicode=True, sort_keys=False))
		return profile

	@staticmethod
	def build(answer):
		# Le LLM ne remplit que le descriptif : les réglages techniques sont les défauts d'ODIN
		return {
			"organisation": answer.get("organisation"),
			"knowledge_bases": {"general": {"graph": "none"}, "personal": {"graph": "none"}},
			"system_prompt": answer.get("system_prompt"),
			"ontology": None,
			"chunking": "overlap",
			"graph_depth": 2,
			"non_pris_en_charge": answer.get("non_pris_en_charge"),
		}


if __name__ == "__main__":
	if len(sys.argv) > 2:
		sys.exit("Usage : python profile_agent.py [cahier_des_charges.json]")
	json_path = sys.argv[1] if len(sys.argv) == 2 else config.SPECIFICATION_PATH
	specification = SpecificationAgent.parse(Agent.read_file(json_path))
	ProfileAgent(GroqClient()).generate(specification)
	print(f"Fiche enregistrée dans {config.PROFILE_PATH}")
