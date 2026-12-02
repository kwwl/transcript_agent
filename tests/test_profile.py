import json
from unittest.mock import MagicMock

import pytest
import yaml

from profile_agent import ProfileAgent
from profile_validator import ProfileValidator

ANSWER = {
	"organisation": "Logistis",
	"system_prompt": "Tu es l'assistant documentaire de Logistis.",
	"non_pris_en_charge": ["Droits d'accès par service"],
}


def make_agent(response):
	llm = MagicMock()
	llm.complete.return_value = response
	return ProfileAgent(llm)


def test_generate_saves_a_yaml_profile(tmp_path):
	output = tmp_path / "output" / "rag_profile.yaml"
	agent = make_agent(json.dumps(ANSWER))

	profile = agent.generate({"corpus": ["3 000 documents"]}, output)

	assert yaml.safe_load(output.read_text(encoding="utf-8")) == profile
	assert profile["organisation"] == "Logistis"
	assert "3 000 documents" in agent.llm.complete.call_args.args[1]


def test_llm_cannot_change_technical_settings(tmp_path):
	answer = {**ANSWER, "chunking": "paragraph", "graph_depth": 9}

	profile = make_agent(json.dumps(answer)).generate({}, tmp_path / "fiche.yaml")

	assert profile["chunking"] == "overlap"
	assert profile["graph_depth"] == 2
	assert profile["knowledge_bases"]["general"] == {"graph": "none"}


@pytest.mark.parametrize("response", ["pas du json", "[]", "{}"])
def test_invalid_answer_is_not_saved(tmp_path, response):
	output = tmp_path / "fiche.yaml"

	with pytest.raises(ValueError):
		make_agent(response).generate({}, output)

	assert not output.exists()


@pytest.mark.parametrize("field, value", [
	("organisation", ""),
	("system_prompt", None),
	("knowledge_bases", {"general": {"graph": "none"}}),
	("knowledge_bases", {"general": {"graph": "linked"}, "personal": {"graph": "none"}}),
	("ontology", 3),
	("chunking", "phrase"),
	("graph_depth", 0),
	("graph_depth", True),
	("non_pris_en_charge", "OCR"),
	("champ_inconnu", "x"),
])
def test_validator_rejects_a_bad_field(field, value):
	profile = {**ProfileAgent.build(ANSWER), field: value}

	with pytest.raises(ValueError):
		ProfileValidator.validate(profile)


@pytest.mark.parametrize("sentence", [
	"Filtre selon les droits d'accès.",
	"Respecte le Droit d’accès de chacun.",
	"Ne montre que les passages autorisés.",
	"Vérifie l'habilitation de l'utilisateur.",
	"Applique les permissions SharePoint.",
])
def test_access_control_in_system_prompt_is_not_saved(tmp_path, sentence):
	output = tmp_path / "fiche.yaml"
	answer = {**ANSWER, "system_prompt": sentence}

	with pytest.raises(ValueError, match="droits d'accès"):
		make_agent(json.dumps(answer)).generate({}, output)

	assert not output.exists()


def test_validator_accepts_manual_changes():
	profile = ProfileAgent.build(ANSWER)
	profile["knowledge_bases"]["general"]["graph"] = "full"
	profile["ontology"] = "logistique"
	profile["non_pris_en_charge"] = []

	assert ProfileValidator.validate(profile) == profile
