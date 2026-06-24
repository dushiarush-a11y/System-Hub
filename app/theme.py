THEMES = {
    "blue": {"accent": "#3B82F6", "accent_hover": "#2563EB"},
    "green": {"accent": "#22C55E", "accent_hover": "#16A34A"},
    "purple": {"accent": "#A855F7", "accent_hover": "#9333EA"},
    "orange": {"accent": "#F97316", "accent_hover": "#EA580C"},
    "red": {"accent": "#EF4444", "accent_hover": "#DC2626"},
    "cyan": {"accent": "#06B6D4", "accent_hover": "#0891B2"},
}

SURFACE = "#1A1A1E"
CARD = "#242428"
TEXT_MUTED = "#9CA3AF"
SUCCESS = "#22C55E"
WARNING = "#F59E0B"
DANGER = "#EF4444"


def get_theme(name: str) -> dict:
    return THEMES.get(name, THEMES["blue"])
