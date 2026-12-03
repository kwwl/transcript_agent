"""Mesure le cahier des charges produit à partir de script.txt.

Un fait est trouvé si une même phrase contient tous ses motifs. Ce contrôle par
mots-clés est approximatif : il compare des versions, il ne remplace pas la lecture.
"""
import re
import sys
import time
import unicodedata

import config
from agent import Agent
from llm_client import GroqClient
from specification_agent import SpecificationAgent

FACTS_PATH = "evaluation/faits_script.json"
RUNS = 3
# Le compte Groq limite les tokens par minute : on laisse la fenêtre se vider
PAUSE_SECONDS = 65
RUN_PATH = "output/evaluation/essai_{}.json"


def normalize(text):
	text = unicodedata.normalize("NFKC", text).lower().replace("’", "'")
	return re.sub(r"\s+", " ", re.sub(r"[‐‑–—]", "-", text))


def load_expected(*extra_paths):
	"""Les faits de base, complétés par ceux propres à un script."""
	expected = Agent.parse_json(Agent.read_file(FACTS_PATH))
	for path in extra_paths:
		for group, items in Agent.parse_json(Agent.read_file(path)).items():
			expected[group].update(items)
	return expected


def matching(patterns, sentences):
	return any(all(re.search(pattern, sentence) for pattern in patterns) for sentence in sentences)


def score(specification, expected):
	"""Renvoie les faits manqués et les erreurs présentes."""
	sentences = [normalize(item) for items in specification.values() for item in items]
	missed = [name for name, patterns in expected["faits"].items() if not matching(patterns, sentences)]
	errors = [name for name, patterns in expected["erreurs"].items() if matching(patterns, sentences)]
	return missed, errors


def report(results, expected):
	total = len(expected["faits"])
	for number, (missed, errors) in enumerate(results, start=1):
		print(f"Essai {number} : {total - len(missed)}/{total} faits, {len(errors)} erreur(s) connue(s)")

	for title, index in (("Faits manqués", 0), ("Erreurs présentes", 1)):
		print(f"\n{title} (nombre d'essais sur {len(results)}) :")
		for name in expected["faits" if index == 0 else "erreurs"]:
			count = sum(name in result[index] for result in results)
			if count:
				print(f"  {count}  {name}")


if __name__ == "__main__":
	if len(sys.argv) not in (2, 3):
		sys.exit("Usage : python evaluate.py <script.txt ou cahier.json> [faits_supplementaires.json]")
	expected = load_expected(*sys.argv[2:])
	source = sys.argv[1]

	if source.endswith(".json"):
		specifications = [SpecificationAgent.parse(Agent.read_file(source))]
	else:
		agent = SpecificationAgent(GroqClient())
		text = Agent.read_file(source)
		specifications = []
		for number in range(1, RUNS + 1):
			if number > 1:
				print(f"Pause de {PAUSE_SECONDS} s avant l'essai {number}…", flush=True)
				time.sleep(PAUSE_SECONDS)
			specifications.append(agent.extract(text, RUN_PATH.format(number)))

	report([score(specification, expected) for specification in specifications], expected)

	# Les phrases signalées comptent comme trouvées : leur nombre doit rester visible
	doubtful = [
		sum(item.startswith("À vérifier") for items in specification.values() for item in items)
		for specification in specifications
	]
	print(f"\nPhrases marquées « À vérifier » par essai : {doubtful}")
