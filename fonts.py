"""Pick a label font: the macOS rounded fonts when present, else the bundled open one."""
from pathlib import Path

# M PLUS Rounded 1c Bold (SIL OFL, see assets/fonts/OFL.txt); has the sharp and flat signs
BUNDLED = str(Path(__file__).resolve().parent / "assets" / "fonts" / "MPLUSRounded1c-Bold.ttf")


def pick(system_font):
    return system_font if Path(system_font).exists() else BUNDLED
