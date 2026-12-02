import json
from unittest.mock import MagicMock, patch

import pytest

import config
from llm_client import GroqClient
from specification_agent import SECTIONS, SpecificationAgent


def make_response(**changes):
	data = {section: ["non précisé"] for section in SECTIONS}
	data.update(changes)
	return json.dumps(data)


def make_agent(response):
	llm = MagicMock()
	llm.complete.return_value = response
	return SpecificationAgent(llm)


def test_extract_saves_the_sections_in_order(tmp_path):
	output = tmp_path / "output" / "cahier.json"
	agent = make_agent(make_response(contraintes_budget=["Budget : 40 000 €"], intrus="x"))

	specification = agent.extract("texte de réunion", output)

	assert list(specification) == list(SECTIONS)
	assert json.loads(output.read_text(encoding="utf-8")) == specification
	assert agent.llm.complete.call_args.args[1] == "texte de réunion"
	assert agent.llm.complete.call_args.kwargs == {"json_mode": True}


def test_prompt_names_every_section():
	prompt = SpecificationAgent.read_file(config.SPECIFICATION_PROMPT_PATH)

	assert all(section in prompt for section in SECTIONS)


@pytest.mark.parametrize("response", [
	"pas du json",
	None,
	"[]",
	"{}",
	make_response(corpus=[]),
	make_response(corpus="3000 documents"),
	make_response(corpus=[3000]),
])
def test_invalid_response_is_not_saved(tmp_path, response):
	output = tmp_path / "cahier.json"

	with pytest.raises(ValueError):
		make_agent(response).extract("texte", output)

	assert not output.exists()


def test_empty_text_does_not_call_the_llm():
	agent = make_agent(make_response())

	with pytest.raises(ValueError, match="vide"):
		agent.extract("   ")

	agent.llm.complete.assert_not_called()


@patch("llm_client.Groq")
def test_json_mode_is_sent_to_groq(groq):
	GroqClient(api_key="test").complete("système", "texte", json_mode=True)

	create = groq.return_value.chat.completions.create
	assert create.call_args.kwargs["response_format"] == {"type": "json_object"}
