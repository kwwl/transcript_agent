import json
from unittest.mock import MagicMock

import pytest
import yaml

from profile_agent import ProfileAgent, slugify
from profile_validator import ProfileValidator

TEXT = "Claire : Nous sommes Logistis. Pour le personnel, les vecteurs seuls, sans graphe."
ANSWER = {
	"organisation": "Logistis",
	"graphe_personnel": "non",
	"citation": "les vecteurs seuls, sans graphe",
}


def make_agent(**changes):
	llm = MagicMock()
	llm.complete.return_value = json.dumps({**ANSWER, **changes})
	return ProfileAgent(llm)


def test_generate_writes_profile_and_instructions(tmp_path):
	profile = make_agent().generate(TEXT, tmp_path)

	assert yaml.safe_load((tmp_path / "rag_profile.yaml").read_text(encoding="utf-8")) == profile
	assert profile == {
		"organisation": "logistis",
		"odin_version": "1.0.0",
		"schema_version": "1",
		"system_prompt": "prompts/logistis_system.txt",
		"chunking": "overlap",
		"graph_depth": 2,
		"llm_model": "openai/gpt-oss-120b",
		"knowledge_bases": {
			"general": {"corpus": "corpus/", "graph": "full"},
			"personal": {"graph": "none"},
		},
	}
	instructions = (tmp_path / profile["system_prompt"]).read_text(encoding="utf-8")
	assert "assistant documentaire de Logistis." in instructions
	assert "je ne sais pas" in instructions


def test_client_can_ask_for_a_personal_graph(tmp_path):
	profile = make_agent(graphe_personnel="oui").generate(TEXT, tmp_path)

	assert profile["knowledge_bases"]["personal"] == {"graph": "full"}


@pytest.mark.parametrize("changes", [
	{"graphe_personnel": "non abordé", "citation": ""},
	{"graphe_personnel": "oui", "citation": "nous voulons un graphe partout"},
])
def test_unknown_choice_is_never_guessed(tmp_path, changes):
	with pytest.raises(ValueError, match="--graphe-personnel"):
		make_agent(**changes).generate(TEXT, tmp_path)

	assert not list(tmp_path.iterdir())


def test_provider_choice_wins(tmp_path):
	agent = make_agent(graphe_personnel="non abordé", citation="")

	profile = agent.generate(TEXT, tmp_path, personal_graph="oui")

	assert profile["knowledge_bases"]["personal"] == {"graph": "full"}


def test_missing_organisation_writes_nothing(tmp_path):
	with pytest.raises(ValueError, match="organisation"):
		make_agent(organisation="../..").generate(TEXT, tmp_path)

	assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("name, slug", [("Cefedem AURA", "cefedem-aura"), ("Été !", "ete"), ("../..", "")])
def test_slugify(name, slug):
	assert slugify(name) == slug


@pytest.mark.parametrize("field, value", [
	("organisation", "Avec Espaces"),
	("system_prompt", "../secret.txt"),
	("graph_depth", None),
	("knowledge_bases", {"general": {"corpus": "corpus/", "graph": "linked"}, "personal": {"graph": "none"}}),
	("champ_inconnu", "x"),
])
def test_validator_rejects_a_bad_field(field, value):
	profile = {**ProfileAgent.build("logistis", "none"), field: value}

	with pytest.raises(ValueError):
		ProfileValidator.validate(profile)
