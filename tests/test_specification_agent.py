import json
from unittest.mock import MagicMock, patch

import pytest

import config
from llm_client import GroqClient
from specification_agent import SECTIONS, SpecificationAgent

SOURCE = (
	"Sarah : Le budget est de quarante mille euros. Il me faudrait les cinquante questions.\n"
	"Claire : Pourquoi pas vingt passages ? Je propose la base Qdrant."
)


def fact(sentence="Budget de 40 000 €.", section="contraintes_budget", status="retenu",
		quote="Le budget est de quarante mille euros", **extra):
	return {"fait": sentence, "rubrique": section, "statut": status, "citation": quote, **extra}


def assemble(*facts, vocabulary=()):
	return SpecificationAgent.assemble({"faits": list(facts), "vocabulaire": list(vocabulary)}, SOURCE)


def make_agent(response):
	llm = MagicMock()
	llm.complete.return_value = response
	return SpecificationAgent(llm)


def test_extract_saves_every_section_in_order(tmp_path):
	output = tmp_path / "output" / "cahier.json"
	agent = make_agent(json.dumps({"faits": [fact()]}))

	specification = agent.extract(SOURCE, output)

	assert list(specification) == list(SECTIONS)
	assert specification["contraintes_budget"] == ["Budget de 40 000 €."]
	assert specification["corpus"] == ["non précisé"]
	assert json.loads(output.read_text(encoding="utf-8")) == specification
	assert agent.llm.complete.call_args.kwargs == {
		"json_mode": True,
		"max_tokens": config.MAX_RESPONSE_TOKENS,
	}
	assert SpecificationAgent.parse(output.read_text(encoding="utf-8")) == specification


def test_status_decides_where_a_fact_goes():
	specification = assemble(
		fact("Vingt passages.", "solution_envisagee", "ecarte", "Pourquoi pas vingt passages"),
		fact("Base Qdrant.", "corpus", "propose", "Je propose la base Qdrant"),
		fact("Fournir les questions.", "planning_livrables", "action",
			"Il me faudrait les cinquante questions", responsable="Claire"),
		fact("Budget ?", "contraintes_budget", "ouvert"),
	)

	assert "Vingt" not in json.dumps(specification)
	assert specification["solution_envisagee"] == ["Proposition : Base Qdrant."]
	assert specification["points_a_clarifier_actions"] == [
		"Fournir les questions. – Responsable : Claire – Échéance : non précisé",
		"À clarifier : Budget ?",
	]


@pytest.mark.parametrize("changes, reason", [
	({"quote": "Les autres documents sont libres"}, "citation introuvable"),
	({"quote": ""}, "citation introuvable"),
	({"status": "peut-être"}, "classement incertain"),
	({"section": "divers"}, "classement incertain"),
])
def test_doubtful_facts_are_flagged_not_published(changes, reason):
	specification = assemble(fact(**changes))

	assert specification["contraintes_budget"] == ["non précisé"]
	assert specification["points_a_clarifier_actions"] == [
		f"À vérifier ({reason}) : Budget de 40 000 €."
	]


def test_duplicates_and_unknown_terms_are_removed():
	specification = assemble(fact(), fact(), vocabulary=["budget", "budget", "palette", 3])

	assert specification["contraintes_budget"] == ["Budget de 40 000 €."]
	assert specification["domaine_vocabulaire"] == ["budget"]


def test_prompt_names_every_section():
	prompt = SpecificationAgent.read_file(config.SPECIFICATION_PROMPT_PATH)

	assert all(section in prompt for section in SECTIONS)


@pytest.mark.parametrize("response", [
	"pas du json",
	None,
	"[]",
	"{}",
	'{"faits": []}',
	'{"faits": ["texte"]}',
	'{"faits": [{"fait": ""}]}',
])
def test_invalid_response_is_not_saved(tmp_path, response):
	output = tmp_path / "cahier.json"

	with pytest.raises(ValueError):
		make_agent(response).extract(SOURCE, output)

	assert not output.exists()


@pytest.mark.parametrize("changes", [{"corpus": []}, {"corpus": "texte"}, {"corpus": [3]}])
def test_a_badly_edited_specification_is_refused(changes):
	data = {section: ["non précisé"] for section in SECTIONS}

	with pytest.raises(ValueError, match="corpus"):
		SpecificationAgent.parse(json.dumps({**data, **changes}))


def test_empty_text_does_not_call_the_llm():
	agent = make_agent("{}")

	with pytest.raises(ValueError, match="vide"):
		agent.extract("   ")

	agent.llm.complete.assert_not_called()


@patch("llm_client.Groq")
def test_json_mode_is_sent_to_groq(groq):
	GroqClient(api_key="test").complete("système", "texte", json_mode=True)

	create = groq.return_value.chat.completions.create
	assert create.call_args.kwargs["response_format"] == {"type": "json_object"}
