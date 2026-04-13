#!/usr/bin/env python3
"""
slug — Convert any string into clean identifiers.

Supported output formats:
  kebab       hello-world-foo          (default)
  snake       hello_world_foo
  camel       helloWorldFoo
  pascal      HelloWorldFoo
  screaming   HELLO_WORLD_FOO
  dot         hello.world.foo
  title       Hello World Foo
  path        hello/world/foo

Usage:
  echo "Hello World!" | slug
  slug "My Project Name"
  slug --format snake "Hello World"
  slug --format pascal --max-length 20 "some very long string here"
  slug --all "Hello World"
"""

import sys
import re
import argparse
import unicodedata
import json


__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Core transformations
# ---------------------------------------------------------------------------

# Letter substitutions: replace char → ASCII letters, NO surrounding spaces.
# These are inline replacements (diacritics / ligatures / look-alike chars).
LETTER_SUBS = {
    "æ": "ae", "œ": "oe", "ß": "ss", "ð": "d", "þ": "th",
    "ø": "o",  "å": "a",  "ł": "l",  "ń": "n", "ñ": "n",
    "¹": "1", "²": "2", "³": "3",
}

# Symbol substitutions: replace symbol → word, WITH surrounding spaces.
# These act as word boundaries (e.g. "cats & dogs" → "cats and dogs").
SYMBOL_SUBS = {
    "&": "and", "@": "at", "%": "percent", "+": "plus",
    "=": "equals", "#": "number", "$": "dollar",
    "©": "c", "®": "r", "™": "tm",
}

# Combined for external consumers (kept for compatibility)
TRANSLITERATIONS = {**LETTER_SUBS, **SYMBOL_SUBS}

# Characters to treat as word separators (beyond whitespace)
SEPARATOR_RE = re.compile(r"[\s\-_./\\:,;|()[\]{}<>!?'\"`~^*]+")

# Non-ASCII, non-alphanumeric characters that remain after transliteration
JUNK_RE = re.compile(r"[^a-z0-9]+")


def normalize(text: str) -> str:
    """
    Normalize a raw string into a list of clean, lowercase word tokens.
    Steps:
      1. Apply manual transliterations (& → and, etc.)
      2. Unicode NFKD decomposition → strip combining marks → ASCII
      3. Lowercase
      4. Split on separators / CamelCase boundaries
      5. Strip remaining junk chars
      6. Drop empty tokens
    """
    if not isinstance(text, str):
        raise TypeError(f"Expected str, got {type(text).__name__}")

    # 1a. Letter substitutions (inline, no spaces) — case-insensitive
    result = []
    i = 0
    text_lower = text.lower()
    while i < len(text):
        matched = False
        for ch, replacement in LETTER_SUBS.items():
            if text_lower[i:i + len(ch)] == ch.lower():
                result.append(replacement)
                i += len(ch)
                matched = True
                break
        if not matched:
            result.append(text[i])
            i += 1
    text = "".join(result)

    # 1b. Symbol substitutions (word-boundary padded) — case-insensitive
    result = []
    i = 0
    text_lower2 = text.lower()
    while i < len(text):
        matched = False
        for ch, replacement in SYMBOL_SUBS.items():
            if text_lower2[i:i + len(ch)] == ch.lower():
                result.append(f" {replacement} ")
                i += len(ch)
                matched = True
                break
        if not matched:
            result.append(text[i])
            i += 1
    text = "".join(result)

    # 2. NFKD + strip combining marks
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))

    # 3. Split on camelCase / acronym boundaries BEFORE lowercasing
    # Pass 1: transition lowercase/digit → uppercase, but only when followed by
    # a lowercase letter (classic camel: helloWorld) or it's an acronym boundary.
    # e.g. "helloWorld" → "hello World";  "v2API" → "v2 API"
    # We split on lo→HI regardless to catch v2API etc.
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    # Pass 2: acronym followed by capitalized word  → split (XMLParser → XML Parser)
    text = re.sub(r"([A-Z]{2,})([A-Z][a-z])", r"\1 \2", text)

    # 4. Lowercase
    text = text.lower()

    # 5. Split on separator chars
    tokens = SEPARATOR_RE.split(text)

    # 6. Strip remaining junk, drop empty
    words = []
    for tok in tokens:
        clean = JUNK_RE.sub("", tok)
        if clean:
            words.append(clean)

    return words


def apply_max_length(words: list[str], max_length: int, separator: str) -> list[str]:
    """
    Trim the word list so that joining with `separator` fits within max_length.
    Whole words only — never mid-word truncation.
    """
    if max_length <= 0:
        return words
    sep_len = len(separator)
    total = 0
    result = []
    for i, word in enumerate(words):
        addition = len(word) + (sep_len if i > 0 else 0)
        if total + addition > max_length:
            break
        total += addition
        result.append(word)
    return result


# ---------------------------------------------------------------------------
# Format functions
# ---------------------------------------------------------------------------

def fmt_kebab(words: list[str]) -> str:
    return "-".join(words)


def fmt_snake(words: list[str]) -> str:
    return "_".join(words)


def fmt_camel(words: list[str]) -> str:
    if not words:
        return ""
    return words[0] + "".join(w.capitalize() for w in words[1:])


def fmt_pascal(words: list[str]) -> str:
    return "".join(w.capitalize() for w in words)


def fmt_screaming(words: list[str]) -> str:
    return "_".join(w.upper() for w in words)


def fmt_dot(words: list[str]) -> str:
    return ".".join(words)


def fmt_title(words: list[str]) -> str:
    return " ".join(w.capitalize() for w in words)


def fmt_path(words: list[str]) -> str:
    return "/".join(words)


FORMATS = {
    "kebab":     (fmt_kebab,     "-",  "hello-world"),
    "snake":     (fmt_snake,     "_",  "hello_world"),
    "camel":     (fmt_camel,     "",   "helloWorld"),
    "pascal":    (fmt_pascal,    "",   "HelloWorld"),
    "screaming": (fmt_screaming, "_",  "HELLO_WORLD"),
    "dot":       (fmt_dot,       ".",  "hello.world"),
    "title":     (fmt_title,     " ",  "Hello World"),
    "path":      (fmt_path,      "/",  "hello/world"),
}


def slugify(text: str, fmt: str = "kebab", max_length: int = 0) -> str:
    """
    Main public API. Returns the slug string.

    Args:
        text:       Input string.
        fmt:        One of the keys in FORMATS.
        max_length: If > 0, trim output to this many characters (whole words).

    Returns:
        Slug string.

    Raises:
        ValueError: If fmt is unknown or result is empty.
        TypeError:  If text is not a str.
    """
    if fmt not in FORMATS:
        raise ValueError(f"Unknown format '{fmt}'. Choose from: {', '.join(FORMATS)}")

    words = normalize(text)

    if not words:
        raise ValueError(f"Input '{text!r}' produced no usable words after normalization.")

    fmt_fn, sep, _ = FORMATS[fmt]

    if max_length > 0:
        words = apply_max_length(words, max_length, sep)
        if not words:
            raise ValueError(
                f"max-length {max_length} is too short to fit even one word."
            )

    return fmt_fn(words)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="slug",
        description="Convert any string into clean identifier formats.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Formats:
  kebab      hello-world-foo          (default)
  snake      hello_world_foo
  camel      helloWorldFoo
  pascal     HelloWorldFoo
  screaming  HELLO_WORLD_FOO
  dot        hello.world.foo
  title      Hello World Foo
  path       hello/world/foo

Examples:
  slug "Hello World!"
  slug --format snake "My Database Table"
  echo "  some   messy   input!  " | slug
  slug --all "API Response Object"
  slug --format camel --max-length 20 "a very very long string"
  slug --json "Build Results"
""",
    )
    p.add_argument("input", nargs="?", help="String to convert (or pipe via stdin)")
    p.add_argument(
        "-f", "--format",
        choices=list(FORMATS),
        default="kebab",
        metavar="FORMAT",
        help="Output format (default: kebab). Choices: " + ", ".join(FORMATS),
    )
    p.add_argument(
        "-a", "--all",
        action="store_true",
        help="Output all formats (overrides --format)",
    )
    p.add_argument(
        "-m", "--max-length",
        type=int,
        default=0,
        metavar="N",
        help="Maximum output length in characters (whole words only, 0 = unlimited)",
    )
    p.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON (single key or all keys when --all)",
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    p.add_argument(
        "--list-formats",
        action="store_true",
        help="List available formats with examples and exit",
    )
    return p


def list_formats() -> None:
    width = max(len(k) for k in FORMATS)
    print("Available formats:")
    print()
    for name, (_, _, example) in FORMATS.items():
        print(f"  {name:<{width}}  {example}")
    print()
    print('Example: slug --format pascal "hello world"')


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_formats:
        list_formats()
        return 0

    # Read input
    if args.input:
        raw = args.input
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    else:
        parser.print_help()
        return 1

    raw = raw.strip()
    if not raw:
        print("slug: error: empty input", file=sys.stderr)
        return 1

    try:
        if args.all:
            results = {}
            for fmt_name in FORMATS:
                try:
                    results[fmt_name] = slugify(raw, fmt=fmt_name, max_length=args.max_length)
                except ValueError as e:
                    results[fmt_name] = f"<error: {e}>"

            if args.json:
                print(json.dumps(results, indent=2))
            else:
                width = max(len(k) for k in results)
                for fmt_name, slug in results.items():
                    print(f"  {fmt_name:<{width}}  {slug}")
        else:
            slug = slugify(raw, fmt=args.format, max_length=args.max_length)
            if args.json:
                print(json.dumps({args.format: slug}, indent=2))
            else:
                print(slug)

    except (ValueError, TypeError) as e:
        print(f"slug: error: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(run())
