"""Patrocínio de visto, lido só do texto da vaga (título + descrição).

"sim"   = a vaga diz que patrocina visto / ajuda com visto, Blue Card ou permissão de trabalho.
"reloc" = só fala de ajuda com mudança (relocation), sem falar de visto: não é promessa de visto.
"nao"  = a vaga diz que NÃO patrocina, ou exige já ter direito de trabalhar no país.
""     = a vaga não fala do assunto (não sabemos).
A negativa é conferida primeiro: "unable to offer visa sponsorship" contém "visa sponsorship".
"""
import re
from functools import lru_cache

_I = re.I

_NEG = re.compile(
    r"\b(?:no|not|unable to|cannot|can't|will not|won't|do not|don't|does not|doesn't)\b[^.\n]{0,40}"
    r"\b(?:sponsor|visa (?:support|assistance))"
    # negativa DEPOIS da frase: "Visa sponsorship is not available", "Visa sponsorship: No"
    r"|\b(?:visa sponsorship|visa support|visa assistance|sponsorship)\b[^.\n]{0,40}\b(?:not|no|unavailable|unable)\b"
    r"|must (?:already )?(?:have|hold) (?:the |a |full )?(?:right|authori[sz]ation|permission|legal right) to work"
    r"|without (?:the need for )?(?:visa )?sponsorship"
    r"|n[aã]o (?:oferecemos|oferece|patrocinamos|patrocina|h[aá])[^.\n]{0,30}(?:patroc[ií]nio|visto)", _I)

_POS = re.compile(
    r"visa sponsorship|sponsor (?:your |a |the )?(?:visa|work permit)|visa (?:support|assistance)"
    r"|blue card|work permit support"
    r"|patroc[ií]nio de visto|(?:apoio|ajuda|suporte) (?:com|para|no|ao) (?:o )?visto", _I)


_RELOC = re.compile(r"relocation (?:support|package|assistance|bonus)|(?:help|support) (?:you )?(?:to )?relocate", _I)
_RELOC_NEG = re.compile(r"relocation[^.\n]{0,30}\b(?:not|no|won't|unavailable)\b|no relocation", _I)


@lru_cache(maxsize=20000)  # a lista relê as mesmas descrições a cada abertura: guarda o resultado
def visa_status(text: str) -> str:
    text = text or ""
    if _NEG.search(text):
        return "nao"
    if _POS.search(text):
        return "sim"
    if _RELOC.search(text) and not _RELOC_NEG.search(text):
        return "reloc"
    return ""
