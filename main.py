"""Lance toute la chaîne : audio ou texte -> cahier des charges (PDF) et fiche YAML."""
import argparse
import sys
from pathlib import Path

from groq import APIError

import config
from document_reader import read_document
from llm_client import GroqClient
from pdf_generator import PDFGenerator
from profile_agent import PERSONAL_GRAPH, ProfileAgent
from specification_agent import SpecificationAgent
from transcriber import Transcriber


def step(message):
	print(f"→ {message}…", flush=True)


def run(path, client, client_terms=(), personal_graph=None):
	path = Path(path)
	if path.suffix.lower() in config.AUDIO_EXTENSIONS:
		step("Transcription de l'audio")
		text = Transcriber(client).transcribe(path, client_terms=client_terms)
	else:
		text = read_document(path)

	# Un PDF est déjà un cahier des charges : il ne reste que la fiche à créer
	if path.suffix.lower() != ".pdf":
		step("Rédaction du cahier des charges")
		specification = SpecificationAgent(client).extract(text)
		print(f"  PDF : {PDFGenerator().generate(specification)}")

	step("Création de la fiche YAML")
	profile = ProfileAgent(client).generate(text, personal_graph=personal_graph)
	graph = profile["knowledge_bases"]["personal"]["graph"]
	print(f"  Fiche : {config.PROFILE_DIR}/{config.PROFILE_FILE} (graphe personnel : {graph})")


def main(arguments=None):
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("fichier", help="audio (.mp3, .wav, .m4a), transcription .txt ou cahier des charges .pdf")
	parser.add_argument("noms", nargs="*", help="noms propres du client, pour la transcription")
	parser.add_argument("--graphe-personnel", choices=PERSONAL_GRAPH)
	args = parser.parse_args(arguments)

	try:
		run(args.fichier, GroqClient(), args.noms, args.graphe_personnel)
	except (FileNotFoundError, ValueError, APIError) as error:
		sys.exit(
			f"Erreur : {error}\n"
			f"La chaîne s'est arrêtée : les fichiers des étapes non terminées dans {config.PROFILE_DIR}/ "
			"datent d'un lancement précédent."
		)
	print("Terminé. Relisez le cahier des charges et la fiche avant de les envoyer.")


if __name__ == "__main__":
	main()
