import re

from agent import Agent
from evaluate import FACTS_PATH, load_expected, score

EXPECTED = Agent.parse_json(Agent.read_file(FACTS_PATH))


def test_all_patterns_are_valid():
	for group in EXPECTED.values():
		for patterns in group.values():
			assert patterns and all(re.compile(pattern) for pattern in patterns)


def test_a_fact_needs_all_its_patterns_in_one_sentence():
	together = {"corpus": ["3 000 documents sur SharePoint."]}
	apart = {"corpus": ["3 000 fichiers.", "Un document."]}

	assert "3000 documents" not in score(together, EXPECTED)[0]
	assert "3000 documents" in score(apart, EXPECTED)[0]


def test_known_errors_are_detected():
	specification = {"actions": [
		"Fournir 50 questions – Responsable : Sarah",
		"Budget de 30 000 €",
	]}

	errors = score(specification, EXPECTED)[1]

	assert errors == ["50 questions attribuées à Sarah", "ancien budget de 30 000 € seul"]


def test_corrected_budget_is_not_an_error():
	specification = {"budget": ["Budget porté de 30 000 € à 40 000 €."]}

	assert score(specification, EXPECTED)[1] == []


def test_extra_facts_are_added_to_the_base_ones():
	extended = load_expected("evaluation/faits_graphe.json")

	assert set(EXPECTED["faits"]) < set(extended["faits"])
	for group in extended.values():
		assert all(re.compile(pattern) for patterns in group.values() for pattern in patterns)
