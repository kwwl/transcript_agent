from unittest.mock import MagicMock, patch

import pytest

import main

PROFILE = {"knowledge_bases": {"personal": {"graph": "none"}}}


@pytest.fixture
def steps():
	"""Remplace chaque étape : aucun appel à Groq, aucun fichier écrit."""
	with patch("main.Transcriber") as transcriber, patch("main.SpecificationAgent") as specification, \
			patch("main.PDFGenerator") as pdf, patch("main.ProfileAgent") as profile, \
			patch("main.read_document", return_value="texte lu") as reader:
		transcriber.return_value.transcribe.return_value = "texte transcrit"
		profile.return_value.generate.return_value = PROFILE
		yield MagicMock(transcriber=transcriber, specification=specification, pdf=pdf,
			profile=profile, reader=reader)


def test_audio_goes_through_the_whole_chain(steps):
	main.run("appel.MP3", MagicMock(), client_terms=["Logistis"])

	assert steps.transcriber.return_value.transcribe.call_args.kwargs == {"client_terms": ["Logistis"]}
	steps.specification.return_value.extract.assert_called_once_with("texte transcrit")
	steps.pdf.return_value.generate.assert_called_once()
	assert steps.profile.return_value.generate.call_args.args == ("texte transcrit",)


def test_text_is_not_transcribed(steps):
	main.run("reunion.txt", MagicMock(), personal_graph="oui")

	steps.transcriber.assert_not_called()
	steps.specification.return_value.extract.assert_called_once_with("texte lu")
	assert steps.profile.return_value.generate.call_args.kwargs == {"personal_graph": "oui"}


def test_pdf_only_creates_the_profile(steps):
	main.run("cahier.pdf", MagicMock())

	steps.specification.assert_not_called()
	steps.pdf.assert_not_called()
	steps.profile.return_value.generate.assert_called_once()


@patch("main.GroqClient")
def test_errors_are_shown_without_traceback(client, steps):
	steps.reader.side_effect = FileNotFoundError("Fichier introuvable : absent.txt")

	with pytest.raises(SystemExit, match="Erreur : Fichier introuvable"):
		main.main(["absent.txt"])
