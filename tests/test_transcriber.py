from unittest.mock import MagicMock

import pytest

import config
from transcriber import Transcriber


def make_audio(tmp_path, name="demo.mp3", content=b"audio"):
	path = tmp_path / name
	path.write_bytes(content)
	return path


def make_transcriber(text):
	client = MagicMock()
	client.transcribe.return_value = text
	return Transcriber(client)


def test_transcribe_returns_and_saves_text(tmp_path):
	output = tmp_path / "output" / "transcription.txt"

	text = make_transcriber("  Réunion démarrée.  ").transcribe(make_audio(tmp_path), output)

	assert text == "Réunion démarrée."
	assert output.read_text(encoding="utf-8") == text


def test_missing_file(tmp_path):
	with pytest.raises(FileNotFoundError):
		make_transcriber("texte").transcribe(tmp_path / "absent.mp3")


def test_unsupported_format(tmp_path):
	with pytest.raises(ValueError, match="Format"):
		make_transcriber("texte").transcribe(make_audio(tmp_path, "notes.txt"))


def test_file_too_large(tmp_path, monkeypatch):
	monkeypatch.setattr(config, "MAX_AUDIO_SIZE_MB", 0)

	with pytest.raises(ValueError, match="plus de"):
		make_transcriber("texte").transcribe(make_audio(tmp_path))


def test_empty_transcription_is_not_saved(tmp_path):
	output = tmp_path / "transcription.txt"

	with pytest.raises(ValueError, match="vide"):
		make_transcriber("   ").transcribe(make_audio(tmp_path), output)

	assert not output.exists()
