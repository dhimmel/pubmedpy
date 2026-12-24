import string

import pandas


def simplify_fore_name(name: str | float | None, lower: bool = False) -> str | None:
    """
    # Convert period to space
    # Split on whitespace
    # Strip punctuation (on termini)
    # Discard <=1 letter strings
    # Discard <=3 letter strings that are ALL CAPS
    # If one string remains, return
    """
    if pandas.isna(name):
        return None
    assert isinstance(name, str)
    for part in name.replace(".", " ").split():
        word = part.strip(string.punctuation)
        if len(word) <= 1:
            continue
        if word.upper() == word and len(word) <= 3:
            continue
        return word.lower() if lower else word
    return None


def simplify_last_name(name: str | float | None, lower: bool = False) -> str | None:
    """
    Strip punctuation and whitespace (on termini)
    """
    if pandas.isna(name):
        return None
    assert isinstance(name, str)
    name = name.strip(string.whitespace + string.punctuation)
    if not name:
        return None
    if lower:
        name = name.lower()
    return name
