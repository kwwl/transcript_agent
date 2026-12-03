import sys
from datetime import date
from pathlib import Path

from fpdf import FPDF

import config
from agent import Agent
from specification_agent import SpecificationAgent

TITLES = {
	"client": "Le client",
	"besoin": "Le besoin",
	"fonctionnalites": "Fonctionnalités attendues",
	"contraintes": "Contraintes",
	"prix": "Prix",
	"echeances": "Échéances",
	"a_confirmer": "Points à confirmer",
}

FONT = "DejaVu"
# Chaque bloc de texte revient à la marge gauche, à la ligne suivante
NEXT_LINE = {"new_x": "LMARGIN", "new_y": "NEXT", "align": "L"}


class SpecificationPDF(FPDF):
	def __init__(self):
		super().__init__()
		self.add_font(FONT, "", config.FONT_PATH)
		self.add_font(FONT, "B", config.FONT_BOLD_PATH)

	def footer(self):
		self.set_y(-15)
		self.set_font(FONT, size=8)
		self.cell(0, 10, f"Page {self.page_no()} / {{nb}}", align="C")


class PDFGenerator:
	def generate(self, specification, output_path=config.PDF_PATH):
		pdf = SpecificationPDF()
		pdf.add_page()

		pdf.set_font(FONT, "B", 18)
		pdf.multi_cell(0, 10, "Cahier des charges", **NEXT_LINE)
		pdf.set_font(FONT, size=9)
		pdf.multi_cell(0, 6, f"Généré le {date.today():%d/%m/%Y}", **NEXT_LINE)

		for number, (section, title) in enumerate(TITLES.items(), start=1):
			self.add_section(pdf, f"{number}. {title}", specification[section])

		output_path = Path(output_path)
		output_path.parent.mkdir(parents=True, exist_ok=True)
		pdf.output(str(output_path))
		return output_path

	@staticmethod
	def add_section(pdf, title, items):
		pdf.ln(5)
		# Évite un titre seul en bas de page
		if pdf.will_page_break(20):
			pdf.add_page()
		pdf.set_font(FONT, "B", 13)
		pdf.multi_cell(0, 8, title, **NEXT_LINE)

		pdf.set_font(FONT, size=10)
		# Une liste s'affiche à puces, un texte tel quel
		lines = [f"• {item}" for item in items] if isinstance(items, list) else [items]
		for line in lines:
			pdf.multi_cell(0, 6, line, **NEXT_LINE)


if __name__ == "__main__":
	if len(sys.argv) > 2:
		sys.exit("Usage : python pdf_generator.py [cahier_des_charges.json]")
	json_path = sys.argv[1] if len(sys.argv) == 2 else config.SPECIFICATION_PATH
	# Le JSON a pu être corrigé à la main : on revérifie sa forme
	specification = SpecificationAgent.parse(Agent.read_file(json_path))
	print(f"PDF enregistré dans {PDFGenerator().generate(specification)}")
