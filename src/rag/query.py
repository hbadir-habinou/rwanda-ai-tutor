"""Normalisation de la question vers l'anglais, avant la recherche.

Le corpus REB est en anglais et l'encodeur dense aussi
(BAAI/bge-small-en-v1.5, voir data/processed/meta.json). Une question ecrite
en kinyarwanda ou en francais ne retrouve donc rien : ni BM25, qui ne partage
aucun mot avec le manuel, ni le dense, qui n'a jamais vu ces langues. Mesure
sur les trois questions d'exemple de l'interface : couverture lexicale 0.00,
soit un refus, alors que la meme question en anglais passe a 1.00.

C'est l'etape "Normalise to EN" du schema du README, qui n'existait pas dans
le code, et l'exigence de la phase 2 du brief : accepter des questions posees
en kinyarwanda.

On ne traduit QU'APRES un echec de la recherche directe. Trois consequences :
le chemin anglais est inchange, donc les chiffres deja publies sur le lot
anglais restent valides ; une question non anglaise qui retrouve malgre tout
son passage, par exemple parce qu'elle contient un terme anglais comme
"momentum", ne paie aucun appel ; et le surcout ne touche que le cas qui
echouait de toute facon.
"""
from __future__ import annotations
import re

from src.rag.llm import generate

SYSTEME = (
    "You translate one secondary-school physics question into English. "
    "Reply with the translated question only: no answer, no explanation, no "
    "quotation marks, no preamble. Keep physics terms precise. If the text is "
    "already in English, repeat it unchanged. Translate EVERY word: the output "
    "must contain no word from the original language."
)

# Une question d'eleve est courte. Au-dela, le modele a repondu au lieu de
# traduire, et il ne faut pas envoyer sa reponse a la recherche.
MAX_CARS = 300


# Mots-outils frequents en francais et en kinyarwanda, dont aucun n'est un mot
# anglais courant. Ils servent uniquement a reconnaitre qu'un texte n'est pas
# anglais, jamais a le traduire. Il en faut DEUX pour declencher, afin qu'une
# question anglaise ne soit jamais prise pour autre chose : le chemin anglais
# doit rester exactement celui qui a ete mesure.
INDICES = {
    # francais
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "ou", "est",
    "sont", "quel", "quelle", "pourquoi", "comment", "dans", "avec", "pour",
    "que", "qui", "ce", "cette", "ne", "pas", "sur", "au", "aux", "en", "il",
    "elle", "nous", "vous", "leur", "plus", "moins", "entre", "donne",
    # kinyarwanda
    "ni", "iki", "kuki", "mu", "ku", "na", "nte", "gute", "ese", "uko",
    "icyo", "aho", "byo", "cya", "cyo", "ya", "yo", "rya", "ryo", "bwa",
    "bwo", "wa", "kandi", "ariko", "cyangwa", "ibyo", "igihe",
}


def semble_non_anglais(texte: str) -> bool:
    """Reconnait un texte non anglais sans appel reseau.

    Le selecteur de langue de l'interface dit dans quelle langue REPONDRE, pas
    dans quelle langue la question est ecrite. Un eleve ouvre l'application en
    anglais, parce que c'est la langue par defaut du navigateur, et tape sa
    question en kinyarwanda : sans ce test, la traduction ne se declenchait pas
    et la question etait refusee. Mesure sur une question reelle :
    "Quelle est la difference entre la chaleur et la temperature ?" avec le
    selecteur sur EN, refusee avec "quelle, est, la, diff, rence" comme termes
    inconnus.
    """
    if any(ord(c) > 127 and c.isalpha() for c in texte):
        return True
    mots = set(re.findall(r"[a-z]+", texte.lower()))
    return len(mots & INDICES) >= 2


def vers_anglais(question: str, provider: str = "gemini",
                 model: str | None = None) -> tuple[str, bool]:
    """Renvoie (question_en, traduite).

    Les pannes de fournisseur remontent telles quelles : si le quota est
    epuise, l'eleve doit le savoir, pas recevoir un faux "hors programme".
    Une reponse vide ou aberrante rend la question d'origine avec False.
    """
    r = generate(SYSTEME, question, provider=provider, model=model)
    texte = " ".join((r.text or "").split())
    if not texte or len(texte) > MAX_CARS:
        return question, False
    return texte, True
