import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

import config
from agent import Agent
from llm_client import GroqClient
from specification_agent import SpecificationAgent

# Avis du LLM sur une phrase, et type de point à signaler
VERDICTS = {
	"confirmee": None,
	"fausse": "contradiction",
	"introuvable": "invention",
	"ambigue": "passage_flou",
}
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


class VerificationAgent(Agent):
	def verify(self, source, statements, output_path=config.VERIFICATION_PATH):
		"""statements : liste de couples (emplacement, phrase) produits par les deux agents."""
		if not source.strip():
			raise ValueError("Le texte source est vide")
		if not statements:
			raise ValueError("Aucune phrase à vérifier")

		numbered = "\n".join(
			f"{number}. [{place}] {sentence}"
			for number, (place, sentence) in enumerate(statements, start=1)
		)
		content = f"# TEXTE SOURCE\n{source}\n\n# PHRASES\n{numbered}"

		verdicts = self.ask(config.VERIFICATION_PROMPT_PATH, content, "avis")
		elements = self.ask(config.OMISSIONS_PROMPT_PATH, content, "elements")

		points, confirmed = self.check_statements(verdicts, statements, source)
		points += self.check_omissions(elements, len(statements), source)
		report = {
			"controle": {
				"phrases": len(statements),
				"phrases_confirmees": confirmed,
				"elements_du_texte_examines": len(elements),
			},
			"points": [
				{"id": number, **point, "statut": "a_traiter"}
				for number, point in enumerate(points, start=1)
			],
		}
		self.write_file(output_path, json.dumps(report, ensure_ascii=False, indent=2))
		return report

	def ask(self, prompt_path, content, key):
		answer = self.parse_json(self.llm.complete(
			self.read_file(prompt_path),
			content,
			json_mode=True,
			max_tokens=config.VERIFICATION_MAX_TOKENS,
		))
		items = answer.get(key)
		if not isinstance(items, list) or not items:
			raise ValueError(f"La vérification n'a rien examiné : liste « {key} » absente ou vide")
		return [item for item in items if isinstance(item, dict)]

	@staticmethod
	def point(kind, place, finding, proof, source, proposal=""):
		return {
			"type": kind,
			"emplacement": place,
			"constat": finding,
			"preuve": proof,
			# Calculé par le code : la citation existe-t-elle dans le texte source ?
			"preuve_trouvee": proof_found(proof, source),
			"proposition": proposal,
		}

	def check_statements(self, verdicts, statements, source):
		by_id = {item.get("id"): item for item in verdicts if isinstance(item.get("id"), int)}
		points, confirmed = [], 0

		# Le code parcourt toutes les phrases : aucune ne peut être sautée sans être signalée
		for number, (place, sentence) in enumerate(statements, start=1):
			item = by_id.get(number, {})
			verdict = item.get("verdict")
			proof = as_text(item.get("preuve"))
			if verdict not in VERDICTS:
				points.append(self.point("non_controle", place, f"Phrase non contrôlée : {sentence}", "", source))
			elif verdict == "confirmee" and proof_found(proof, source):
				confirmed += 1
			elif verdict == "confirmee":
				points.append(self.point(
					"non_controle", place, f"Jugée juste, mais sans citation vérifiable : {sentence}", proof, source
				))
			else:
				finding = f"{sentence} — {as_text(item.get('constat'))}"
				points.append(self.point(
					VERDICTS[verdict], place, finding, proof, source, as_text(item.get("proposition"))
				))
		return points, confirmed

	def check_omissions(self, elements, statement_count, source):
		points = []
		for item in elements:
			element = as_text(item.get("element"))
			found_in = item.get("phrases")
			covered = isinstance(found_in, list) and any(
				type(number) is int and 1 <= number <= statement_count for number in found_in
			)
			if element and not covered:
				points.append(self.point("oubli", "absent des documents", element, as_text(item.get("preuve")), source))
		return points


def load_statements(output_dir=config.PROFILE_DIR):
	"""Découpe les sorties des deux agents en phrases à contrôler."""
	output_dir = Path(output_dir)
	specification = SpecificationAgent.parse(Agent.read_file(config.SPECIFICATION_PATH))
	statements = [
		(f"cahier_des_charges.{section}", item)
		for section, items in specification.items()
		for item in items
		if item.strip().lower() != "non précisé"
	]

	# Les consignes sont des instructions, pas des faits de la réunion : un humain les relit
	unsupported = yaml.safe_load(Agent.read_file(output_dir / config.UNSUPPORTED_FILE))
	statements += [("besoins_non_couverts", item) for item in unsupported["non_pris_en_charge"]]
	return statements


if __name__ == "__main__":
	if len(sys.argv) != 2:
		sys.exit("Usage : python verification_agent.py <fichier_texte>")
	agent = VerificationAgent(GroqClient())
	report = agent.verify(Agent.read_file(sys.argv[1]), load_statements())
	control = report["controle"]
	print(f"{control['phrases_confirmees']} phrase(s) confirmée(s) sur {control['phrases']}")
	print(f"{len(report['points'])} point(s) à vérifier, enregistrés dans {config.VERIFICATION_PATH}")
