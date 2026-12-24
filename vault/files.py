"""File name and bounded stream validation independent of framework."""
import unicodedata

def safe_name(name: str) -> str:
    leaf = name.replace("\\", "/").rsplit("/", 1)[-1]
    leaf = unicodedata.normalize("NFC", leaf)
    leaf = "".join(c for c in leaf if not unicodedata.category(c).startswith("C")).strip()
    if leaf in {"", ".", ".."} or len(leaf) > 240:
        raise ValueError("Please choose a file with a valid name (up to 240 characters).")
    return leaf

def read_bounded(chunks, maximum):
    buffer = bytearray()
    for chunk in chunks:
        if len(buffer) + len(chunk) > maximum:
            raise ValueError("File must be 5 MiB or smaller.")
        buffer.extend(chunk)
    if not buffer:
        raise ValueError("Empty files are not accepted.")
    return bytes(buffer)
