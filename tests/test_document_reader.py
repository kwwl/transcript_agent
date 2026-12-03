import pytest
from fpdf import FPDF

from document_reader import read_document
from pdf_generator import PDFGenerator
from specification_agent import SECTIONS


def test_reads_back_a_generated_specification(tmp_path):
	specification = {name: ["non précisé"] if is_list else "non précisé" for name, is_list in SECTIONS.items()}
	specification["client"] = "Logistis, société de 150 salariés."
	pdf = PDFGenerator().generate(specification, tmp_path / "cahier.pdf")

	text = read_document(pdf)

	assert "Logistis, société de 150 salariés." in text
	assert "Points à confirmer" in text


def test_reads_a_text_file(tmp_path):
	path = tmp_path / "reunion.TXT"
	path.write_text("Réunion démarrée.", encoding="utf-8")

	assert read_document(path) == "Réunion démarrée."


def test_pdf_without_text_is_refused(tmp_path):
	pdf = FPDF()
	pdf.add_page()
	pdf.output(str(tmp_path / "scan.pdf"))

	with pytest.raises(ValueError, match="Aucun texte"):
		read_document(tmp_path / "scan.pdf")


@pytest.mark.parametrize("name, content, message", [
	("abime.pdf", b"pas un pdf", "illisible"),
	("cahier.docx", b"texte", "Format"),
	("vide.txt", b"  ", "Aucun texte"),
])
def test_unusable_files_are_refused(tmp_path, name, content, message):
	path = tmp_path / name
	path.write_bytes(content)

	with pytest.raises(ValueError, match=message):
		read_document(path)


def test_missing_file(tmp_path):
	with pytest.raises(FileNotFoundError):
		read_document(tmp_path / "absent.pdf")
