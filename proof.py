"""Vérifie qu'une citation donnée par le LLM existe dans le texte source."""
import re
import unicodedata

# En dessous, une citation est trop courte pour prouver quoi que ce soit
MIN_PROOF_LENGTH = 8


def normalize(text):
	"""Ne garde que les mots : ni casse, ni ponctuation, ni forme des apostrophes et tirets."""
	return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).lower()))


def proof_found(proof, source):
	"""Chaque phrase de la citation doit exister telle quelle ; elles peuvent être éloignées."""
	parts = [part for part in map(normalize, re.split(r"[.!?;…]+", proof)) if part]
	source = f" {normalize(source)} "
	return (
		any(len(part) >= MIN_PROOF_LENGTH for part in parts)
		and all(f" {part} " in source for part in parts)
	)


def as_text(value):
	return value.strip() if isinstance(value, str) else ""
