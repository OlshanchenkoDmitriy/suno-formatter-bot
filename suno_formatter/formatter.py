import re
import shlex
from dataclasses import dataclass
from typing import Dict, Tuple

from .presets import get_preset


@dataclass
class FormatOptions:
    preset: str = ""
    genre: str = "Pop"
    mood: str = "Uplifting"
    tempo: int = 120
    language: str = "en"
    style: str = "Radio"
    vocal: str = ""
    instruments: str = ""
    title: str = ""


def parse_flags(text: str) -> Tuple[FormatOptions, str]:
    """Parse flags from a command text. Returns (options, remainder_text)."""
    tokens = shlex.split(text)
    opts = FormatOptions()
    remainder: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        def next_val(default=""):
            nonlocal i
            i += 1
            if i < len(tokens):
                return tokens[i]
            return default

        if t in ("-p", "--preset"):
            opts.preset = next_val()
        elif t in ("-g", "--genre"):
            opts.genre = next_val()
        elif t in ("-m", "--mood"):
            opts.mood = next_val()
        elif t in ("-t", "--tempo"):
            val = next_val()
            try:
                opts.tempo = int(val)
            except Exception:
                pass
        elif t in ("-l", "--lang", "--language"):
            opts.language = next_val()
        elif t in ("-s", "--style"):
            opts.style = next_val()
        elif t == "--vocal":
            opts.vocal = next_val()
        elif t == "--instruments":
            opts.instruments = next_val()
        elif t == "--title":
            opts.title = next_val()
        else:
            remainder.append(t)
        i += 1

    # Apply preset overrides if provided
    if opts.preset:
        p = get_preset(opts.preset)
        if p:
            opts.genre = p.genre
            opts.mood = p.mood
            opts.tempo = p.tempo
            opts.language = p.language
            opts.style = p.style
            if p.vocal:
                opts.vocal = p.vocal
            if p.instruments:
                opts.instruments = p.instruments

    return opts, " ".join(remainder).strip()


SECTION_LABELS = {
    "verse": ["verse", "v1", "v2", "куплет", "куплет 1", "куплет 2"],
    "chorus": ["chorus", "hook", "припев"],
    "bridge": ["bridge", "бридж", "middle 8"],
}


def _normalize_label(label: str) -> str:
    s = label.strip().lower()
    for key, aliases in SECTION_LABELS.items():
        for a in aliases:
            if s.startswith(a):
                return key
    return ""


def _extract_sections(raw: str) -> Dict[str, str]:
    lines = [l.rstrip() for l in raw.splitlines()]
    buf: Dict[str, list[str]] = {}
    current = ""

    label_pat = re.compile(r"^(?P<label>[A-Za-zА-Яа-яёЁ0-9 ]{3,20})\s*[:\-]\s*(?P<body>.*)$")

    for line in lines:
        m = label_pat.match(line)
        if m:
            label = _normalize_label(m.group("label"))
            body = m.group("body").strip()
            if label:
                current = label
                buf.setdefault(current, [])
                if body:
                    buf[current].append(body)
                continue
        # non-labeled
        if current:
            buf.setdefault(current, []).append(line)
        else:
            buf.setdefault("verse", []).append(line)

    # Consolidate
    out: Dict[str, str] = {}
    for key, parts in buf.items():
        # strip leading/trailing empty lines
        text = "\n".join(parts).strip()
        if text:
            out[key] = text

    # If no labeled chorus, try paragraph split heuristic
    if "chorus" not in out:
        paras = [p.strip() for p in raw.split("\n\n") if p.strip()]
        if len(paras) >= 2:
            out.setdefault("verse", paras[0])
            out["chorus"] = paras[1]
            if len(paras) >= 3:
                out.setdefault("verse2", paras[2])

    return out


def _derive_title(opts: FormatOptions, sections: Dict[str, str], idea: str) -> str:
    if opts.title:
        return opts.title
    # title from first non-empty line or first 5 words
    for block in (sections.get("chorus", ""), sections.get("verse", ""), idea):
        for line in block.splitlines():
            words = [w for w in re.sub(r"[^A-Za-zА-Яа-я0-9'\- ]+", "", line).split() if w]
            if words:
                return " ".join(words[:5]).title()
    return "Untitled"


def format_prompt(opts: FormatOptions, idea_text: str) -> str:
    sections = _extract_sections(idea_text)
    title = _derive_title(opts, sections, idea_text)

    tag_parts = [
        f"Genre: {opts.genre}",
        f"Mood: {opts.mood}",
        f"BPM: {opts.tempo}",
        f"Language: {opts.language}",
        f"Style: {opts.style}",
    ]
    if opts.vocal:
        tag_parts.append(f"Vocal: {opts.vocal}")
    if opts.instruments:
        tag_parts.append(f"Instruments: {opts.instruments}")

    tags_line = " ".join(f"[{p}]" for p in tag_parts)

    # Build structured block
    blocks = [tags_line, "", f"Title: {title}", ""]

    if "verse" in sections:
        blocks += ["Verse 1:", sections["verse"], ""]
    if "chorus" in sections:
        blocks += ["Chorus:", sections["chorus"], ""]
    if "verse2" in sections:
        blocks += ["Verse 2:", sections["verse2"], ""]
    if "bridge" in sections:
        blocks += ["Bridge:", sections["bridge"], ""]

    # Ensure at least Verse + Chorus skeleton
    if "verse" not in sections and "chorus" not in sections:
        blocks += ["Verse 1:", idea_text.strip() or "(lyrics)", "", "Chorus:", "(hook)", ""]

    out = "\n".join(blocks).strip()
    # Telegram message safety cutoff
    if len(out) > 3900:
        out = out[:3850] + "\n... (truncated)"
    return out

