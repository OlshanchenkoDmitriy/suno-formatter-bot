from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Preset:
    name: str
    genre: str
    mood: str
    tempo: int
    language: str
    style: str
    vocal: str = ""
    instruments: str = ""


_PRESETS: Dict[str, Preset] = {
    # Energetic EDM radio-style
    "edm_upbeat": Preset(
        name="edm_upbeat",
        genre="EDM",
        mood="Upbeat",
        tempo=128,
        language="en",
        style="Radio-ready dance pop",
        vocal="Female",
        instruments="synths, sidechain bass, punchy drums",
    ),
    # Relaxed study beats
    "lofi_chill": Preset(
        name="lofi_chill",
        genre="Lofi",
        mood="Chill",
        tempo=75,
        language="en",
        style="Warm, cozy, tape hiss",
        vocal="",
        instruments="soft keys, vinyl crackle, gentle drums",
    ),
    # Emotional pop ballad
    "pop_ballad": Preset(
        name="pop_ballad",
        genre="Pop",
        mood="Emotional",
        tempo=90,
        language="en",
        style="Ballad, cinematic",
        vocal="Male",
        instruments="piano, strings, light drums",
    ),
    # Russian pop preset
    "ru_pop": Preset(
        name="ru_pop",
        genre="Pop",
        mood="Лирично",
        tempo=100,
        language="ru",
        style="Современная поп-эстрада",
        vocal="Female",
        instruments="синты, бас, лёгкие барабаны",
    ),
}


def get_preset(name: str) -> Optional[Preset]:
    return _PRESETS.get(name.lower())


def list_presets():
    return list(_PRESETS.values())

