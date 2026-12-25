"""Languages' names, in any language: ICU knows them all, and it's always there because Qt needs it."""
import ctypes
import functools
import glob
import re

# Chinese by its letters, as people choose it. (KDE's codes are countries.)
ICU = {"zh_CN": "zh_Hans", "zh_TW": "zh_Hant", "zh_HK": "zh_Hant_HK", "sr@latin": "sr_Latn"}
# ICU has the official names of places here, which are too long for a list.
OWN = {"ht": "Kreyòl ayisyen", "crh": "Qırımtatarca", "dv": "ދިވެހި"}        # it doesn't know what these call themselves
SHORT = [("中國香港特別行政區", "香港"), ("中国香港特别行政区", "香港"), ("Hong Kong SAR China", "Hong Kong"),
         ("Sonderverwaltungsregion Hongkong", "Hongkong"), ("R.A.S. chinoise de Hong Kong", "Hong Kong"), ("RAE de Hong Kong (China)", "Hong Kong")]


@functools.cache
def library():
    for file in sorted(glob.glob("/usr/lib/*/libicuuc.so.*")):
        number = re.search(r"\.so\.(\d+)", file)[1]
        try:
            return getattr(ctypes.CDLL(file), "uloc_getDisplayName_" + number)
        except (OSError, AttributeError):
            continue
    return None


@functools.cache
def name(code, language):
    """The name of a language, as said in another: name("de", "fr") is "Allemand"."""
    ask, text = library(), OWN.get(code, "") if code == language else ""
    if ask and not text:
        room, problem = (ctypes.c_uint16 * 200)(), ctypes.c_int(0)
        tags = [ICU.get(x, x).split(".")[0].encode() for x in (code, language or "en")]
        length = ask(tags[0], tags[1], room, 200, ctypes.byref(problem))
        if problem.value <= 0:
            text = bytes(room)[:length * 2].decode("utf-16-le")
    for long, short in SHORT:
        text = text.replace(long, short)
    text = text or code
    return text[0].upper() + text[1:]
