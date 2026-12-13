"""Design tokens from the Figma Make Lit Review App code layer."""

# *** constants

# ** constant: fonts (index.css @theme)
FONT_SANS = "'IBM Plex Sans', sans-serif"
FONT_DISPLAY = "'Space Grotesk', sans-serif"
FONT_MONO = "'IBM Plex Mono', monospace"

# ** constant: colors (index.css @theme)
COLOR_INK = '#ecf0f3'
COLOR_MUTED = '#aeb9c4'
COLOR_LINE = '#33404c'
COLOR_CANVAS = '#11161d'
COLOR_RAIL = '#0d1218'
COLOR_SURFACE = '#1a222c'
COLOR_HOVER = '#26323f'
COLOR_CONTROL = '#617280'
COLOR_ACCENT = '#91c0bd'
COLOR_ACCENT_HOVER = '#aad0cd'
COLOR_ON_ACCENT = '#101d22'
COLOR_ACCENT_WELL = '#223a40'
COLOR_AMBER_WELL = '#3b3029'
COLOR_AMBER_INK = '#e3bc96'
COLOR_STEEL_WELL = '#29374b'
COLOR_STEEL_INK = '#afc6e4'
COLOR_SLATE_WELL = '#333448'
COLOR_SLATE_INK = '#c7c5e1'

# ** constant: tone wells (App.tsx Mark / tone[])
TONE_WELLS = (
    (COLOR_ACCENT_WELL, COLOR_ACCENT),
    (COLOR_SLATE_WELL, COLOR_SLATE_INK),
    (COLOR_STEEL_WELL, COLOR_STEEL_INK),
    (COLOR_AMBER_WELL, COLOR_AMBER_INK),
)

# ** constant: layout (App.tsx shell)
SIDEBAR_WIDTH_PX = 232
BRAND_BAR_HEIGHT_PX = 76
HEADER_MIN_HEIGHT_PX = 69
CONTENT_MAX_WIDTH_PX = 1430
CONTROL_MIN_HEIGHT_PX = 44
MARK_SIZE_PX = 44

# ** constant: radii (Tailwind rounded-md / rounded-lg / badge)
RADIUS_MD = '6px'
RADIUS_LG = '8px'
RADIUS_BADGE = '4px'

# ** constant: hero gradient stops (Dashboard Artwork section)
HERO_FROM = '#17212c'
HERO_VIA = '#1b2834'
HERO_TO = '#202f3d'
HERO_BORDER = '#435565'
