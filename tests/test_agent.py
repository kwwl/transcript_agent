from unittest.mock import MagicMock, patch

import pytest

from agent import Agent
from llm_client import GroqClient


def test_read_file_reads_utf8(tmp_path):
	path = tmp_path / "prompt.txt"
	path.write_text("Résumé de la réunion", encoding="utf-8")

	assert Agent.read_file(path) == "Résumé de la réunion"


def test_groq_client_requires_api_key():
	with pytest.raises(ValueError):
		GroqClient(api_key=None)


@patch("llm_client.Groq")
def test_complete_returns_message_content(groq):
	create = groq.return_value.chat.completions.create
	create.return_value.choices = [MagicMock(message=MagicMock(content="réponse"))]

	assert GroqClient(api_key="test").complete("système", "question") == "réponse"
	assert create.call_args.kwargs["messages"][1] == {"role": "user", "content": "question"}


@patch("llm_client.Groq")
def test_groq_transcribe_sends_audio(groq, tmp_path):
	audio = tmp_path / "demo.wav"
	audio.write_bytes(b"audio")
	create = groq.return_value.audio.transcriptions.create
	create.return_value.text = "Bonjour"

	assert GroqClient(api_key="test").transcribe(audio) == "Bonjour"
	assert create.call_args.kwargs["file"] == ("demo.wav", b"audio")


@patch("llm_client.Groq")
def test_groq_transcribe_sends_the_vocabulary(groq, tmp_path):
	audio = tmp_path / "demo.wav"
	audio.write_bytes(b"audio")
	create = groq.return_value.audio.transcriptions.create

	GroqClient(api_key="test").transcribe(audio, ("Logistis", "RAG"))
	assert create.call_args.kwargs["prompt"] == "Termes employés : Logistis, RAG."

	GroqClient(api_key="test").transcribe(audio)
	assert "prompt" not in create.call_args.kwargs
