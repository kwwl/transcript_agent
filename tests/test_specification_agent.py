import json
from unittest.mock import MagicMock

import pytest

from specification_agent import SECTIONS, SpecificationAgent

ANSWER = {
	"client": "Logistis, PME de logistique.",
	"besoin": "Retrouver les procédures.",
	"fonctionnalites": ["Citer les sources"],
	"contraintes": ["Hébergement en France"],
	"prix": "40 000 €",
	"echeances": ["Production en avril"],
	"a_confirmer": ["Hébergement inclus ?"],
}


def make_agent(response):
	llm = MagicMock()
	llm.complete.return_value = response
	return SpecificationAgent(llm)


def test_extract_saves_the_sections_in_order(tmp_path):
	output = tmp_path / "output" / "cahier.json"
	agent = make_agent(json.dumps({**ANSWER, "intrus": "x"}))

	specification = agent.extract("appel", output)

	assert specification == ANSWER
	assert list(specification) == list(SECTIONS)
	assert SpecificationAgent.parse(output.read_text(encoding="utf-8")) == ANSWER
	assert agent.llm.complete.call_args.kwargs["json_mode"] is True


def test_empty_sections_are_marked_unknown(tmp_path):
	response = json.dumps({"fonctionnalites": ["Chercher"], "prix": "", "echeances": []})

	specification = make_agent(response).extract("appel", tmp_path / "cahier.json")

	assert specification["prix"] == "non précisé"
	assert specification["echeances"] == ["non précisé"]


@pytest.mark.parametrize("response", [
	"pas du json",
	"{}",
	json.dumps({**ANSWER, "fonctionnalites": "texte"}),
	json.dumps({**ANSWER, "prix": 40000}),
])
def test_invalid_answer_is_not_saved(tmp_path, response):
	output = tmp_path / "cahier.json"

	with pytest.raises(ValueError):
		make_agent(response).extract("appel", output)

	assert not output.exists()


def test_empty_text_does_not_call_the_llm():
	agent = make_agent("{}")

	with pytest.raises(ValueError, match="vide"):
		agent.extract("  ")

	agent.llm.complete.assert_not_called()
