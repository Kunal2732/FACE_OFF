
from pathlib import Path
import html
import re


# --------------------------------------------------
# COLOUR PALETTES
# --------------------------------------------------

HAIR_COLOURS = {
    "blue": "#315B78",
    "indigo": "#493D72",
    "purple": "#6D4778",
    "burgundy": "#8D4567",
    "green": "#456B4A",
    "brown": "#8B593E",
}

SKIN_PALETTES = [
    "#F3C9A5",
    "#E9B58E",
    "#D99B75",
    "#C78361",
    "#A9684F",
]

BACKGROUNDS = [
    "#E5F0F7",
    "#F6E9F0",
    "#E9F1E4",
    "#F8EEDC",
    "#EAE7F5",
]

DARK = "#263238"
WHITE = "#FFFFFF"


# --------------------------------------------------
# NORMALIZATION AND CHARACTER FEATURES
# --------------------------------------------------

def _normalise(value):
    if value is None:
        return ""

    return re.sub(
        r"[^a-z0-9]+",
        "_",
        str(value).strip().lower()
    ).strip("_")


def _get_character_features(character):
    features = set()

    for trait in character.get("traits", []):
        features.add(_normalise(trait))

    for tag in character.get("hair_style_tags", []):
        features.add(_normalise(tag))

    hairstyle = _normalise(character.get("hairstyle", ""))

    if hairstyle:
        features.add(hairstyle)

        for part in hairstyle.split("_"):
            features.add(part)

    return features


def _get_hair_colour(character):
    colour = _normalise(character.get("hair_color"))

    if not colour or colour == "null":
        return HAIR_COLOURS["brown"]

    return HAIR_COLOURS.get(
        colour,
        HAIR_COLOURS["brown"]
    )


def _get_skin_colour(character):
    character_id = int(character.get("id", 1) or 1)
    return SKIN_PALETTES[(character_id - 1) % len(SKIN_PALETTES)]


def _get_background(character):
    character_id = int(character.get("id", 1) or 1)
    return BACKGROUNDS[(character_id - 1) % len(BACKGROUNDS)]


# --------------------------------------------------
# HAIRSTYLE IDENTIFICATION
# --------------------------------------------------

def _get_hair_style(character):
    features = _get_character_features(character)

    hairstyle = _normalise(character.get("hairstyle", ""))
    hair_length = _normalise(character.get("hair_length", ""))

    if hairstyle == "bald" or hair_length == "bald":
        return "bald"

    # Specific styles must be checked before general styles.
    if "two_buns" in features or "bun" in features:
        if "two_buns" in features:
            return "two_buns"

        if "messy_bun" in features:
            return "messy_bun"

    if "twin_ponytails" in features:
        return "twin_ponytails"

    if "ponytail" in features or "ponytail_or_braid" in features:
        if "high_ponytail" in features:
            return "high_ponytail"
        return "ponytail"

    if "braid" in features or "braids" in features:
        if "side_braid" in features:
            return "side_braid"
        if "long_braid" in features:
            return "long_braid"
        return "braids"

    if "mohawk" in features:
        return "mohawk"

    if "quiff" in features:
        return "quiff"

    if "slicked_back" in features:
        return "slicked_back"

    if "side_part" in features or "side_parted" in features:
        return "side_part"

    if "long_side_fringe" in features:
        return "long_side_fringe"

    if "straight_bangs" in features or "bangs" in features:
        return "bangs"

    if "curly_bob" in features:
        return "curly_bob"

    if "bob" in features:
        return "bob"

    if "afro" in features:
        return "afro"

    if "spiky_hair" in features or "spiky" in features:
        return "spiky"

    if "wavy" in features:
        return "long_wavy" if hair_length == "long" else "wavy"

    if "curly_hair" in features or "curly" in features:
        if hair_length == "long":
            return "long_curly"
        return "curly"

    if hair_length == "long" or "long_hair" in features:
        return "long"

    if "messy" in features:
        return "messy"

    return "short"


# --------------------------------------------------
# HAIR DRAWING
# --------------------------------------------------

def _draw_hair_back(style, colour):
    """
    Hair drawn behind the face.
    """

    fill = colour
    stroke = "#263238"

    if style == "bald":
        return ""

    if style in (
        "long",
        "long_wavy",
        "long_curly",
        "braids",
        "long_braid",
        "side_braid",
    ):
        return f"""
        <path d="
            M65 111
            Q53 42 128 35
            Q203 42 191 111
            L187 207
            Q175 229 161 205
            L157 119
            Q128 139 99 119
            L95 205
            Q79 229 68 205
            Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("ponytail", "high_ponytail"):
        return f"""
        <path d="
            M160 63
            Q213 38 215 85
            Q215 116 184 135
            Q180 102 160 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "twin_ponytails":
        return f"""
        <path d="
            M76 73 Q37 50 42 112
            Q46 137 77 128 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        <path d="
            M180 73 Q219 50 214 112
            Q210 137 179 128 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("two_buns", "messy_bun"):
        return f"""
        <circle cx="78" cy="51" r="24"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        <circle cx="178" cy="51" r="24"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "afro":
        return f"""
        <circle cx="128" cy="83" r="67"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "mohawk":
        return ""

    if style in ("bob", "curly_bob"):
        return f"""
        <path d="
            M61 100
            Q48 30 128 35
            Q208 30 195 100
            L190 163
            Q175 184 158 163
            L158 110
            Q128 130 98 110
            L98 163
            Q80 184 66 163 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "long_side_fringe":
        return f"""
        <path d="
            M65 104
            Q48 34 128 35
            Q208 34 191 104
            L183 205
            Q170 224 157 205
            L156 105 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    return f"""
    <path d="
        M65 103
        Q55 37 128 36
        Q201 37 191 103
        L181 132
        L75 132 Z"
        fill="{fill}" stroke="{stroke}" stroke-width="3"/>
    """


def _draw_hair_front(style, colour):
    """
    Front/top hair details.
    Avoids covering the eyes and central face.
    """

    fill = colour
    stroke = "#263238"

    if style == "bald":
        return ""

    if style == "mohawk":
        return f"""
        <path d="
            M105 76
            Q96 48 111 15
            Q128 3 145 15
            Q160 48 151 76
            Q128 65 105 76 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "afro":
        return f"""
        <path d="
            M66 91
            Q61 43 128 31
            Q195 43 190 91
            Q166 61 148 69
            Q128 52 108 69
            Q87 60 66 91 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "spiky":
        return f"""
        <path d="
            M65 91 L70 52 L91 72
            L102 31 L119 67
            L137 25 L150 68
            L176 43 L181 91
            Q128 68 65 91 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "quiff":
        return f"""
        <path d="
            M66 92
            Q70 42 108 42
            Q125 4 161 34
            Q180 48 181 92
            Q126 68 66 92 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "slicked_back":
        return f"""
        <path d="
            M65 94
            Q69 37 128 35
            Q185 37 191 94
            Q160 60 128 63
            Q94 61 65 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "side_part":
        return f"""
        <path d="
            M65 96
            Q62 40 128 35
            Q184 35 191 91
            Q165 68 146 61
            Q120 51 96 91
            Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        <path d="M143 43 Q150 58 146 72"
            fill="none" stroke="{stroke}" stroke-width="2"/>
        """

    if style == "long_side_fringe":
        return f"""
        <path d="
            M65 94
            Q64 37 128 35
            Q189 35 191 94
            Q158 65 133 73
            Q116 112 88 145
            Q95 99 65 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "bangs":
        return f"""
        <path d="
            M65 95
            Q64 36 128 35
            Q190 36 191 95
            L177 113
            L158 91
            L141 113
            L125 91
            L106 113
            L88 91
            Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "bob":
        return f"""
        <path d="
            M65 94
            Q65 36 128 35
            Q190 36 191 94
            Q159 72 128 78
            Q95 72 65 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "curly_bob":
        return f"""
        <path d="
            M65 94
            Q55 37 128 35
            Q201 37 191 94
            Q173 67 158 82
            Q142 62 128 81
            Q110 62 96 82
            Q79 68 65 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("curly", "long_curly"):
        return f"""
        <path d="
            M65 95
            Q55 36 128 35
            Q201 36 191 95
            Q176 72 161 83
            Q145 60 128 82
            Q109 61 95 83
            Q79 69 65 95 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("wavy", "long_wavy"):
        return f"""
        <path d="
            M65 95
            Q57 36 128 35
            Q200 36 191 95
            Q174 70 157 83
            Q139 65 128 81
            Q108 63 94 84
            Q77 68 65 95 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style == "messy":
        return f"""
        <path d="
            M65 94 L73 57 L91 72
            L102 35 L120 68
            L143 31 L151 69
            L179 48 L191 95
            Q126 69 65 94 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("two_buns", "messy_bun"):
        return f"""
        <path d="
            M65 95
            Q62 36 128 35
            Q193 36 191 95
            Q158 73 128 79
            Q95 73 65 95 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("braids", "long_braid", "side_braid"):
        return f"""
        <path d="
            M65 95
            Q62 36 128 35
            Q193 36 191 95
            Q158 71 128 79
            Q95 71 65 95 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    if style in ("ponytail", "high_ponytail", "twin_ponytails"):
        return f"""
        <path d="
            M65 95
            Q62 36 128 35
            Q193 36 191 95
            Q158 72 128 79
            Q95 72 65 95 Z"
            fill="{fill}" stroke="{stroke}" stroke-width="3"/>
        """

    # Default short hairstyle.
    return f"""
    <path d="
        M65 95
        Q62 36 128 35
        Q193 36 191 95
        Q158 72 128 79
        Q95 72 65 95 Z"
        fill="{fill}" stroke="{stroke}" stroke-width="3"/>
    """


# --------------------------------------------------
# ACCESSORIES
# --------------------------------------------------

def _draw_accessories(character, features):
    parts = []

    if "earrings" in features:
        parts.append("""
        <circle cx="62" cy="139" r="7"
            fill="#F5C84C" stroke="#9B7622" stroke-width="2"/>
        <circle cx="194" cy="139" r="7"
            fill="#F5C84C" stroke="#9B7622" stroke-width="2"/>
        """)

    if "glasses" in features:
        # Gus, Arlo and Quinn use monocles.
        if int(character.get("id", 0) or 0) in (13, 26, 31):
            parts.append("""
            <circle cx="150" cy="119" r="19"
                fill="none" stroke="#354A5E" stroke-width="4"/>
            <path d="M169 119 L176 145"
                fill="none" stroke="#354A5E" stroke-width="3"/>
            """)
        else:
            parts.append("""
            <rect x="76" y="104" width="43" height="30" rx="10"
                fill="none" stroke="#354A5E" stroke-width="4"/>
            <rect x="137" y="104" width="43" height="30" rx="10"
                fill="none" stroke="#354A5E" stroke-width="4"/>
            <path d="M119 116 Q128 109 137 116"
                fill="none" stroke="#354A5E" stroke-width="4"/>
            <path d="M76 115 L63 110 M180 115 L193 110"
                fill="none" stroke="#354A5E" stroke-width="3"/>
            """)

    if "sunglasses" in features:
        parts.append("""
        <path d="
            M76 108 L119 108 L115 130
            Q96 141 83 128 Z"
            fill="#263238" stroke="#111820" stroke-width="3"/>
        <path d="
            M137 108 L180 108 L173 128
            Q159 141 141 130 Z"
            fill="#263238" stroke="#111820" stroke-width="3"/>
        <path d="M119 115 Q128 109 137 115"
            fill="none" stroke="#111820" stroke-width="4"/>
        """)

    if "eye_patch" in features:
        parts.append("""
        <path d="M132 101 Q155 91 178 106
            L171 137 Q150 146 133 132 Z"
            fill="#263238" stroke="#111820" stroke-width="3"/>
        <path d="M132 111 L73 91"
            stroke="#263238" stroke-width="4" fill="none"/>
        """)

    if "freckles" in features:
        parts.append("""
        <g fill="#9C604A">
            <circle cx="91" cy="145" r="2.5"/>
            <circle cx="101" cy="151" r="2"/>
            <circle cx="110" cy="143" r="2"/>
            <circle cx="146" cy="143" r="2"/>
            <circle cx="156" cy="151" r="2"/>
            <circle cx="165" cy="145" r="2.5"/>
        </g>
        """)

    if "dimples" in features:
        parts.append("""
        <path d="M88 158 Q94 163 99 158"
            stroke="#A9684F" stroke-width="2.5" fill="none"/>
        <path d="M157 158 Q162 163 168 158"
            stroke="#A9684F" stroke-width="2.5" fill="none"/>
        """)

    if "headphones" in features:
        parts.append("""
        <path d="M66 116
            A62 62 0 0 1 190 116"
            fill="none" stroke="#394D59" stroke-width="9"/>
        <rect x="54" y="111" width="17" height="39" rx="7"
            fill="#536D7A"/>
        <rect x="185" y="111" width="17" height="39" rx="7"
            fill="#536D7A"/>
        """)

    if "hat" in features:
        # Small cap or hat. It is deliberately kept above the hair.
        parts.append("""
        <path d="
            M75 65
            Q79 24 128 22
            Q177 24 181 65
            Z"
            fill="#566B83" stroke="#263238" stroke-width="3"/>
        <path d="M67 66 Q128 54 189 66"
            stroke="#263238" stroke-width="6"
            fill="none" stroke-linecap="round"/>
        """)

    if "bow_tie" in features:
        parts.append("""
        <path d="
            M109 203 L128 213 L109 226 Z
            M147 203 L128 213 L147 226 Z"
            fill="#D75B65" stroke="#8F3742" stroke-width="2"/>
        <circle cx="128" cy="214" r="5" fill="#F3C75B"/>
        """)

    if "facial_hair" in features:
        parts.append("""
        <path d="
            M91 164
            Q128 184 165 164
            Q159 195 128 197
            Q97 195 91 164 Z"
            fill="#49382F" stroke="#302923" stroke-width="2"/>
        """)

    if "hair_accessory" in features:
        parts.append("""
        <path d="M166 75 Q181 58 192 75
            Q181 90 166 75 Z"
            fill="#F0C34E" stroke="#A77B20" stroke-width="2"/>
        <circle cx="179" cy="75" r="4" fill="#FFF3C2"/>
        """)

    return "\n".join(parts)


# --------------------------------------------------
# MAIN PORTRAIT GENERATOR
# --------------------------------------------------

def generate_portrait(character):
    """
    Generate one character portrait as an SVG string.

    The character's description and hairstyle fields should
    agree. Hair colour and accessories are read from the
    character's structured data.
    """

    character_id = int(character.get("id", 1) or 1)
    name = html.escape(str(character.get("name", "Character")))

    features = _get_character_features(character)

    hair_colour = _get_hair_colour(character)
    skin_colour = _get_skin_colour(character)
    background = _get_background(character)

    style = _get_hair_style(character)

    hair_back = _draw_hair_back(style, hair_colour)
    hair_front = _draw_hair_front(style, hair_colour)

    accessories = _draw_accessories(character, features)

    # Neck and shoulders.
    body = """
    <path d="
        M65 256
        Q69 207 104 199
        L152 199
        Q187 207 191 256 Z"
        fill="#527A91"/>
    <path d="
        M109 190 L147 190
        L147 220 Q128 235 109 220 Z"
        fill="{skin}"/>
    """.format(skin=skin_colour)

    # Ears and face.
    face = f"""
    <ellipse cx="62" cy="133" rx="13" ry="21"
        fill="{skin_colour}"/>
    <ellipse cx="194" cy="133" rx="13" ry="21"
        fill="{skin_colour}"/>

    <ellipse cx="128" cy="127" rx="65" ry="83"
        fill="{skin_colour}" stroke="#754D3D" stroke-width="2"/>

    <path d="M99 126 Q109 118 119 126"
        fill="none" stroke="#49382F" stroke-width="4"
        stroke-linecap="round"/>
    <path d="M137 126 Q147 118 157 126"
        fill="none" stroke="#49382F" stroke-width="4"
        stroke-linecap="round"/>

    <circle cx="109" cy="137" r="4" fill="{DARK}"/>
    <circle cx="147" cy="137" r="4" fill="{DARK}"/>

    <path d="M128 139 L122 157 Q128 161 134 157"
        fill="none" stroke="#A9684F" stroke-width="2.5"
        stroke-linecap="round"/>

    <path d="M111 173 Q128 184 145 173"
        fill="none" stroke="#8E4D4D" stroke-width="3"
        stroke-linecap="round"/>
    """

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="256" height="256" viewBox="0 0 256 256">

        <title>{name}</title>

        <rect width="256" height="256" rx="24"
            fill="{background}"/>

        {body}

        {hair_back}

        {face}

        {hair_front}

        {accessories}

    </svg>"""

    return svg


# --------------------------------------------------
# FILE GENERATION
# --------------------------------------------------

def generate_all_portraits(characters, output_dir):
    """
    Generate SVG files for all characters.

    Returns the number of portraits generated.
    """

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    generated = 0

    for character in characters:
        filename = Path(
            str(character.get("image", ""))
        ).name

        if not filename or not filename.lower().endswith(".svg"):
            filename = f"character_{character['id']}.svg"

        svg = generate_portrait(character)

        destination = output_path / filename
        destination.write_text(svg, encoding="utf-8")

        generated += 1

    return generated
