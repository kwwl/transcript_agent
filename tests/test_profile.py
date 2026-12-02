import json
from unittest.mock import MagicMock

import pytest
import yaml

import config
from profile_agent import ProfileAgent, slugify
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


def load(path):
	return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_generate_writes_the_three_files(tmp_path):
	agent = make_agent(json.dumps(ANSWER))

	profile = agent.generate("Claire : nous sommes Logistis.", tmp_path)

	assert load(tmp_path / "rag_profile.yaml") == profile
	assert profile["system_prompt"] == "prompts/logistis_system.txt"
	instructions = (tmp_path / profile["system_prompt"]).read_text(encoding="utf-8")
	assert instructions == ANSWER["system_prompt"]
	assert load(tmp_path / "besoins_non_couverts.yaml") == {
		"organisation": "logistis",
		"non_pris_en_charge": ANSWER["non_pris_en_charge"],
	}
	assert agent.llm.complete.call_args.args[1] == "Claire : nous sommes Logistis."


def test_profile_follows_the_rag_manager_format(tmp_path):
	answer = {**ANSWER, "chunking": "paragraph", "graph_depth": 9, "llm_model": "autre"}

	profile = make_agent(json.dumps(answer)).generate("texte", tmp_path)

	assert profile == {
		"organisation": "logistis",
		"odin_version": "1.0.0",
		"schema_version": "1",
		"system_prompt": "prompts/logistis_system.txt",
		"chunking": "overlap",
		"graph_depth": None,
		"llm_model": config.LLM_MODEL,
		"knowledge_bases": {
			"general": {"corpus": "corpus/", "graph": "none"},
			"personal": {"graph": "none"},
		},
	}
	assert "graph_depth: null" in (tmp_path / "rag_profile.yaml").read_text(encoding="utf-8")


@pytest.mark.parametrize("name, slug", [
	("Cefedem AURA", "cefedem-aura"),
	("  Société Générale d'Été ! ", "societe-generale-d-ete"),
	("../..", ""),
])
def test_slugify(name, slug):
	assert slugify(name) == slug


@pytest.mark.parametrize("response", [
	"pas du json",
	"{}",
	json.dumps({**ANSWER, "organisation": "../.."}),
	json.dumps({**ANSWER, "system_prompt": ""}),
	json.dumps({**ANSWER, "non_pris_en_charge": "OCR"}),
])
def test_invalid_answer_writes_nothing(tmp_path, response):
	with pytest.raises(ValueError):
		make_agent(response).generate("texte", tmp_path)

	assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("sentence", [
	"Filtre selon les droits d'accès.",
	"Respecte le Droit d’accès de chacun.",
	"Ne montre que les passages autorisés.",
	"Vérifie l'habilitation de l'utilisateur.",
	"Applique les permissions SharePoint.",
])
def test_access_control_in_instructions_writes_nothing(tmp_path, sentence):
	answer = {**ANSWER, "system_prompt": sentence}

	with pytest.raises(ValueError, match="droits d'accès"):
		make_agent(json.dumps(answer)).generate("texte", tmp_path)

	assert not list(tmp_path.iterdir())


def test_empty_text_does_not_call_the_llm(tmp_path):
	agent = make_agent(json.dumps(ANSWER))

	with pytest.raises(ValueError, match="vide"):
		agent.generate("  ", tmp_path)

	agent.llm.complete.assert_not_called()


@pytest.mark.parametrize("field, value", [
	("organisation", "Avec Espaces"),
	("odin_version", ""),
	("system_prompt", "../secret.txt"),
	("chunking", "phrase"),
	("graph_depth", 2),
	("knowledge_bases", {"general": {"corpus": "corpus/", "graph": "full"}, "personal": {"graph": "none"}}),
	("knowledge_bases", {"general": {"graph": "none"}, "personal": {"graph": "none"}}),
	("champ_inconnu", "x"),
])
def test_validator_rejects_a_bad_field(field, value):
	profile = {**ProfileAgent.build("logistis"), field: value}

	with pytest.raises(ValueError):
		ProfileValidator.validate(profile)
