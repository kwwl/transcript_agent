from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError


def read_pdf(path):
	try:
		return "\n".join(page.extract_text() for page in PdfReader(path).pages)
	except PyPdfError:
		raise ValueError(f"PDF illisible (abîmé ou protégé) : {path}")


def read_document(path):
	"""Renvoie le texte d'un cahier des charges (.pdf) ou d'une transcription (.txt)."""
	path = Path(path)
	if not path.is_file():
		raise FileNotFoundError(f"Fichier introuvable : {path}")

	extension = path.suffix.lower()
	if extension == ".pdf":
		text = read_pdf(path)
	elif extension == ".txt":
		text = path.read_text(encoding="utf-8")
	else:
		raise ValueError(f"Format non pris en charge : {extension or path.name} (.pdf ou .txt)")

	if not text.strip():
		raise ValueError(f"Aucun texte dans {path.name} (un PDF scanné n'est pas pris en charge)")
	return text
