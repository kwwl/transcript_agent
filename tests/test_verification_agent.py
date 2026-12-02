import json
from unittest.mock import MagicMock, patch

import pytest

import config
from llm_client import GroqClient
from specification_agent import SECTIONS
from verification_agent import VerificationAgent, load_statements, proof_found

SOURCE = "Sarah : Il me faudrait les cinquante questions.\nClaire : D’ici quinze jours."
STATEMENTS = [("cahier_des_charges.planning", "Sous quinze jours."), ("consignes", "Tu es un assistant.")]
CONFIRMED = {"id": 1, "verdict": "confirmee", "preuve": "d'ici quinze jours"}
COVERED = {"element": "Délai de quinze jours.", "preuve": "D'ici quinze jours", "phrases": [1]}


def run(tmp_path, verdicts, elements=(COVERED,)):
	llm = MagicMock()
	llm.complete.side_effect = [
		json.dumps({"avis": list(verdicts)}),
		json.dumps({"elements": list(elements)}),
	]
	return VerificationAgent(llm).verify(SOURCE, STATEMENTS, tmp_path / "points.json"), llm


def test_report_counts_and_saves_what_was_checked(tmp_path):
	second = {"id": 2, "verdict": "confirmee", "preuve": "les cinquante questions"}

	report, llm = run(tmp_path, [CONFIRMED, second])

	assert report == json.loads((tmp_path / "points.json").read_text(encoding="utf-8"))
	assert report["controle"] == {"phrases": 2, "phrases_confirmees": 2, "elements_du_texte_examines": 1}
	assert report["points"] == []
	assert llm.complete.call_count == 2
	assert "2. [consignes] Tu es un assistant." in llm.complete.call_args.args[1]


def test_a_skipped_statement_is_reported(tmp_path):
	report, _ = run(tmp_path, [CONFIRMED])

	assert [point["type"] for point in report["points"]] == ["non_controle"]
	assert "Tu es un assistant." in report["points"][0]["constat"]


def test_confirmation_without_real_quote_is_reported(tmp_path):
	invented = {**CONFIRMED, "preuve": "sous trois semaines"}

	report, _ = run(tmp_path, [invented, {"id": 2, "verdict": "peut-être"}])

	assert report["controle"]["phrases_confirmees"] == 0
	assert [point["type"] for point in report["points"]] == ["non_controle", "non_controle"]


@pytest.mark.parametrize("verdict, kind", [
	("fausse", "contradiction"),
	("introuvable", "invention"),
	("ambigue", "passage_flou"),
])
def test_bad_verdicts_become_points(tmp_path, verdict, kind):
	item = {"id": 2, "verdict": verdict, "preuve": "", "constat": "Erreur.", "proposition": "Corrigé."}

	report, _ = run(tmp_path, [CONFIRMED, item])

	point = report["points"][0]
	assert (point["type"], point["emplacement"], point["proposition"]) == (kind, "consignes", "Corrigé.")
	assert point["statut"] == "a_traiter"


@pytest.mark.parametrize("phrases", [[], [99], "1", None])
def test_element_without_valid_statement_is_an_omission(tmp_path, phrases):
	element = {"element": "Cinquante questions.", "preuve": "les cinquante questions", "phrases": phrases}
	second = {"id": 2, "verdict": "confirmee", "preuve": "les cinquante questions"}

	report, _ = run(tmp_path, [CONFIRMED, second], [element])

	assert [(p["type"], p["preuve_trouvee"]) for p in report["points"]] == [("oubli", True)]


@pytest.mark.parametrize("verdicts, elements", [([], [COVERED]), ([CONFIRMED], [])])
def test_an_empty_check_is_an_error_not_a_success(tmp_path, verdicts, elements):
	with pytest.raises(ValueError, match="rien examiné"):
		run(tmp_path, verdicts, elements)

	assert not (tmp_path / "points.json").exists()


@pytest.mark.parametrize("proof, found", [
	("d'ici   QUINZE jours.", True),
	("les cent questions", False),
	("Sarah", False),
	("faudrait les cinq", False),
	("", False),
	("Il me faudrait les cinquante questions... D'ici quinze jours.", True),
	("D'ici quinze jours. Il me faudrait les cinquante questions.", True),
	("D'ici quinze jours. Il me faudrait les cent questions.", False),
	("Oui. Non.", False),
])
def test_proof_is_checked_against_the_source(proof, found):
	assert proof_found(proof, SOURCE) is found


@patch("llm_client.Groq")
def test_max_tokens_is_sent_only_when_asked(groq):
	create = groq.return_value.chat.completions.create
	client = GroqClient(api_key="test")

	client.complete("système", "texte", max_tokens=500)
	assert create.call_args.kwargs["max_completion_tokens"] == 500

	client.complete("système", "texte")
	assert "max_completion_tokens" not in create.call_args.kwargs


def test_load_statements_splits_every_document(tmp_path, monkeypatch):
	specification = {section: ["non précisé"] for section in SECTIONS}
	specification["corpus"] = ["3000 documents."]
	(tmp_path / "besoins_non_couverts.yaml").write_text("non_pris_en_charge: [OCR]")
	(tmp_path / "cahier.json").write_text(json.dumps(specification), encoding="utf-8")
	monkeypatch.setattr(config, "SPECIFICATION_PATH", tmp_path / "cahier.json")

	assert load_statements(tmp_path) == [
		("cahier_des_charges.corpus", "3000 documents."),
		("besoins_non_couverts", "OCR"),
	]
