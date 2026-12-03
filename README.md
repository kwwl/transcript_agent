# transcript_agent

Agent qui transforme une conversation enregistrée en cahier des charges (PDF), puis en fiche `RagProfile` (YAML) pour ODIN.

Disponible pour l'instant : la transcription d'un audio, l'extraction du cahier des charges en JSON, sa mise en page en PDF et la création de la fiche YAML.

## Installation

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner GROQ_API_KEY
```

## Usage

```bash
python transcriber.py reunion.m4a Logistis
```

Les mots après le fichier sont les noms propres du client. Ils sont transmis à Whisper avec les termes techniques de `config.py`, pour limiter les déformations, sans le garantir. Vérifiez qu'un terme fourni n'apparaît pas là où il n'a pas été dit.

La transcription est affichée et enregistrée dans `output/transcription.txt` (écrasé à chaque lancement).

Formats acceptés : `.mp3`, `.wav`, `.m4a`, 25 Mo maximum (réglable dans `config.py`).

### Cahier des charges

```bash
python specification_agent.py output/transcription.txt
```

L'agent accepte tout fichier texte en UTF-8 (transcription ou cahier des charges rédigé) et écrit `output/cahier_des_charges.json` (écrasé à chaque lancement).

Le JSON contient les 11 rubriques du cahier des charges, chacune sous forme de liste de phrases. Une rubrique sans information vaut `["non précisé"]`.

Le LLM ne rédige pas le document : il liste des faits (rubrique, statut, responsable, citation) que le code range. Une idée écartée n'est pas reprise. Un fait dont la citation n'existe pas dans le texte est placé dans les points à clarifier, marqué « À vérifier ». Une citation exacte ne prouve pas que le fait est bien interprété : relisez le résultat.

Pour comparer deux versions de l'agent sur `script.txt` (3 appels au LLM, contrôle approximatif par mots-clés) :

```bash
python evaluate.py script.txt
python evaluate.py script_final.txt evaluation/faits_graphe.json
```

### PDF

```bash
python pdf_generator.py
```

Lit `output/cahier_des_charges.json` (ou le fichier passé en argument) et écrit `output/cahier_des_charges.pdf`. Le texte est repris tel quel, sans LLM : corrigez le JSON avant de générer le PDF.

La police DejaVu Sans et sa licence sont dans `fonts/`.

### Fiche YAML

```bash
python profile_agent.py output/transcription.txt
```

L'agent lit le même texte que le cahier des charges, indépendamment de lui.

Il accepte aussi un cahier des charges existant en PDF (glissez le fichier dans le terminal pour écrire son chemin) :

```bash
python profile_agent.py cahier_des_charges.pdf
```

Le PDF doit contenir du texte : les PDF scannés ne sont pas pris en charge. La vérification ci-dessous ne s'applique pas à ce parcours, car elle attend un cahier des charges produit par l'agent.

Il écrit dans `output/` (fichiers écrasés à chaque lancement) :

| Fichier | Destinataire |
|---|---|
| `rag_profile.yaml` | gestionnaire de RAG |
| `prompts/<organisation>_system.txt` | gestionnaire de RAG |
| `besoins_non_couverts.yaml` | prestataire |

Le LLM fournit le nom de l'organisation, les consignes et les besoins non couverts. Les réglages techniques viennent de `config.py`. Le graphe de connaissances n'est pas encore disponible : `graph: none` sur les deux bases. `graph_depth: 2` est attendu par le gestionnaire de RAG et reste sans effet pour l'instant.

**Droits d'accès :** la fiche ne les applique pas. Des consignes parlant de droits d'accès, d'autorisation, d'habilitation ou de permission sont refusées. Ce contrôle par mots-clés ne détecte pas toutes les formulations : relisez les consignes.

Après une modification à la main, vérifiez la fiche et ses consignes :

```bash
python profile_validator.py
```

### Vérification

Après le cahier des charges et la fiche, à partir du **même texte** :

```bash
python verification_agent.py output/transcription.txt
```

L'agent compare le texte aux sorties des deux agents et écrit `output/points_a_verifier.json`. Il ne modifie aucun document. Il fait deux appels au LLM :

1. un avis sur chaque phrase du cahier des charges et des besoins non couverts (contradiction, invention, passage flou) ;
2. la recherche des éléments du texte absents de ces phrases (oubli).

Le code signale en `non_controle` toute phrase sans avis, ou jugée juste sans citation vérifiable. `controle` indique combien de phrases ont été confirmées.

Les consignes de l'assistant ne sont pas contrôlées par cet agent : relisez-les. Un élément présent dans le cahier des charges compte comme repris, même s'il manque dans les besoins non couverts.

`preuve_trouvee` est calculé par le code : la citation existe-t-elle dans le texte ? `false` signifie « à vérifier à la main ». `true` ne garantit pas que l'agent l'interprète bien. L'agent peut aussi manquer des erreurs ou en signaler à tort.

## Tests

```bash
python -m pytest
```

Les tests simulent Groq : ni clé API ni réseau.

## Confidentialité

L'audio et le texte à analyser sont envoyés à l'API Groq. N'utilisez qu'un enregistrement fictif ou autorisé par les participants.
