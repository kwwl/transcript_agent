from unittest.mock import patch

import pytest
from fpdf import FPDF

from pdf_generator import TITLES, PDFGenerator, SpecificationPDF
from specification_agent import SECTIONS


def make_specification(**changes):
	specification = {name: ["non précisé"] if is_list else "non précisé" for name, is_list in SECTIONS.items()}
	return {**specification, **changes}


def test_every_section_has_a_title_in_order():
	assert list(TITLES) == list(SECTIONS)


def test_texts_and_lists_are_written_as_is(tmp_path):
	specification = make_specification(prix="40 000 € « révisé »", echeances=["Avril"])
	output = tmp_path / "output" / "cahier.pdf"

	with patch.object(FPDF, "multi_cell", autospec=True, side_effect=FPDF.multi_cell) as multi_cell:
		assert PDFGenerator().generate(specification, output) == output

	written = [call.args[3] for call in multi_cell.call_args_list]
	assert "5. Prix" in written
	assert "40 000 € « révisé »" in written
	assert "• Avril" in written
	assert output.read_bytes().startswith(b"%PDF")


def test_long_content_spans_several_pages(tmp_path):
	specification = make_specification(fonctionnalites=["Une fonctionnalité longue. " * 20] * 40)

	with patch.object(SpecificationPDF, "footer", autospec=True) as footer:
		PDFGenerator().generate(specification, tmp_path / "cahier.pdf")

	assert footer.call_count > 1


def test_missing_section_raises(tmp_path):
	with pytest.raises(KeyError):
		PDFGenerator().generate({}, tmp_path / "cahier.pdf")
