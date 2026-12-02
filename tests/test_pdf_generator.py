from unittest.mock import patch

import pytest
from fpdf import FPDF

from pdf_generator import TITLES, PDFGenerator, SpecificationPDF
from specification_agent import SECTIONS


def make_specification(**changes):
	specification = {section: ["non précisé"] for section in SECTIONS}
	specification.update(changes)
	return specification


def test_every_section_has_a_title_in_order():
	assert tuple(TITLES) == SECTIONS


def test_generate_creates_a_pdf(tmp_path):
	output = tmp_path / "output" / "cahier.pdf"

	assert PDFGenerator().generate(make_specification(), output) == output
	assert output.read_bytes().startswith(b"%PDF")


def test_titles_and_items_are_written_as_is(tmp_path):
	specification = make_specification(contraintes_budget=["Budget : 40 000 € « révisé »"])

	with patch.object(FPDF, "multi_cell", autospec=True, side_effect=FPDF.multi_cell) as multi_cell:
		PDFGenerator().generate(specification, tmp_path / "cahier.pdf")

	written = [call.args[3] for call in multi_cell.call_args_list]
	assert "8. Contraintes et budget" in written
	assert "• Budget : 40 000 € « révisé »" in written


def test_long_content_spans_several_pages(tmp_path):
	specification = make_specification(corpus=["Un document très long. " * 20] * 40)

	with patch.object(SpecificationPDF, "footer", autospec=True) as footer:
		PDFGenerator().generate(specification, tmp_path / "cahier.pdf")

	assert footer.call_count > 1


def test_missing_section_raises(tmp_path):
	output = tmp_path / "cahier.pdf"

	with pytest.raises(KeyError):
		PDFGenerator().generate({}, output)

	assert not output.exists()
