import re

def is_single_word(text: str) -> bool:
    WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
    return WORD.fullmatch(text) is not None


def utf16_index(text: str, offset: int) -> int:
    return len(text.encode("utf-16-le")[: offset * 2].decode("utf-16-le"))


def utf16_slice(text: str, start: int, end: int) -> str | None:
    """Return text[start:end] with offsets counted in UTF-16 code units, as the browser counts them.

    Returns None when the range is out of bounds or splits a surrogate pair.
    """
    units = text.encode("utf-16-le")
    if not 0 <= start < end <= len(units) // 2:
        return None
    try:
        return units[start * 2 : end * 2].decode("utf-16-le")
    except UnicodeDecodeError:
        return None
