
from pathlib import Path
from xml.sax.saxutils import escape


PALETTES = [
    ("#FCE7D6", "#6D4778", "#E9A6A6"),
    ("#DDF1F4", "#315B78", "#E8B18D"),
    ("#F9E8B8", "#8B593E", "#D98E75"),
    ("#E8E0FA", "#493D72", "#D99B86"),
    ("#DDF0D8", "#456B4A", "#C98270"),
    ("#FBE0EC", "#8D4567", "#E5AD91"),
    ("#DCEBFA", "#344E78", "#C98773"),
]


def generate_portrait(character):
    character_id = character["id"]
    traits = set(character.get("traits", []))

    background, hair, skin = PALETTES[(character_id - 1) % len(PALETTES)]

    eye_colour = "#30283B"
    accessory_colour = "#F4C542"

    # Different face shapes make the portraits less repetitive.
    face_rx = 75 if character_id % 3 else 67
    face_ry = 91 if character_id % 4 else 83

    # Hair style.
    if "spiky_hair" in traits:
        hairstyle = f"""
        <path d="M88 125 L75 63 L111 91 L128 38 L151 89
                 L180 43 L184 98 L225 65 L211 137
                 Q160 85 88 125 Z" fill="{hair}"/>
        """
    elif "curly_hair" in traits:
        hairstyle = f"""
        <path d="M82 143
                 C48 100 77 54 111 73
                 C119 35 166 42 174 73
                 C218 47 242 99 215 133
                 L210 168 L91 168 Z"
              fill="{hair}"/>
        """
    elif "long_hair" in traits:
        hairstyle = f"""
        <path d="M79 112 Q72 47 158 48 Q240 49 229 133
                 L237 285 L195 285 L190 142
                 L110 142 L105 285 L72 285 Z"
              fill="{hair}"/>
        <path d="M88 126 Q103 69 158 73 Q210 68 221 126"
              fill="none" stroke="{hair}" stroke-width="13"/>
        """
    else:
        hairstyle = f"""
        <path d="M82 139 Q65 54 157 48
                 Q246 48 229 143
                 Q202 103 170 104
                 Q122 111 82 139 Z"
              fill="{hair}"/>
        """

    # Face and body.
    body = f"""
    <path d="M75 345 Q77 269 160 264 Q243 269 245 345 Z"
          fill="#527FA8"/>
    <path d="M137 245 L137 285 L183 285 L183 245"
          fill="{skin}"/>
    <ellipse cx="160" cy="164" rx="{face_rx}" ry="{face_ry}"
             fill="{skin}" stroke="#805C55" stroke-width="2"/>
    """

    # Hair is drawn after the face so it appears on top.
    eyes = """
    <ellipse cx="130" cy="158" rx="6" ry="8" fill="#30283B"/>
    <ellipse cx="190" cy="158" rx="6" ry="8" fill="#30283B"/>
    <path d="M116 143 Q130 135 144 143" fill="none"
          stroke="#49332F" stroke-width="4" stroke-linecap="round"/>
    <path d="M176 143 Q190 135 204 143" fill="none"
          stroke="#49332F" stroke-width="4" stroke-linecap="round"/>
    <path d="M145 207 Q160 218 175 207" fill="none"
          stroke="#9B5555" stroke-width="4" stroke-linecap="round"/>
    """

    # Facial hair.
    facial_hair = ""
    if "facial_hair" in traits:
        facial_hair = f"""
        <path d="M119 211 Q160 251 201 211
                 Q194 260 160 263 Q126 260 119 211 Z"
              fill="{hair}"/>
        <path d="M145 229 Q160 237 175 229"
              fill="none" stroke="#E6B68D" stroke-width="3"/>
        """

    # Glasses or monocle.
    glasses = ""
    if "glasses" in traits:
        if character_id in (13, 26, 31):
            glasses = """
            <circle cx="130" cy="158" r="23" fill="none"
                    stroke="#3D3D46" stroke-width="5"/>
            <path d="M151 158 L158 158" stroke="#3D3D46"
                  stroke-width="4"/>
            """
        else:
            glasses = """
            <rect x="101" y="137" width="53" height="42" rx="12"
                  fill="none" stroke="#3D3D46" stroke-width="5"/>
            <rect x="166" y="137" width="53" height="42" rx="12"
                  fill="none" stroke="#3D3D46" stroke-width="5"/>
            <path d="M154 155 L166 155" stroke="#3D3D46"
                  stroke-width="5"/>
            """

    # Sunglasses.
    if "sunglasses" in traits:
        glasses = """
        <rect x="101" y="137" width="53" height="42" rx="10"
              fill="#29394C" stroke="#151D2B" stroke-width="5"/>
        <rect x="166" y="137" width="53" height="42" rx="10"
              fill="#29394C" stroke="#151D2B" stroke-width="5"/>
        <path d="M154 155 L166 155" stroke="#151D2B"
              stroke-width="5"/>
        """

    # Hat or cap.
    hat = ""
    if "hat" in traits:
        hat = f"""
        <path d="M82 92 Q91 28 160 28 Q225 28 237 92 Z"
              fill="{accessory_colour}" stroke="#76552A" stroke-width="3"/>
        <path d="M72 94 Q160 78 248 94 Q160 117 72 94 Z"
              fill="#D89B38" stroke="#76552A" stroke-width="3"/>
        """

    # Earrings.
    earrings = ""
    if "earrings" in traits:
        earrings = """
        <circle cx="78" cy="191" r="8" fill="#F4C542"
                stroke="#9C7222" stroke-width="2"/>
        <circle cx="242" cy="191" r="8" fill="#F4C542"
                stroke="#9C7222" stroke-width="2"/>
        """

    # Hair accessories.
    hair_accessory = ""
    if "hair_accessory" in traits:
        hair_accessory = """
        <path d="M195 83 L205 72 L215 83 L205 94 Z"
              fill="#F4C542" stroke="#9C7222" stroke-width="2"/>
        <circle cx="205" cy="83" r="4" fill="#FFFFFF"/>
        """

    # Ponytail or braid.
    braid = ""
    if "ponytail_or_braid" in traits:
        braid = f"""
        <path d="M215 100 Q267 115 245 190"
              fill="none" stroke="{hair}" stroke-width="19"
              stroke-linecap="round"/>
        <path d="M245 178 L235 191 L250 204 L238 217"
              fill="none" stroke="#D49A54" stroke-width="4"/>
        """

    # Headphones.
    headphones = ""
    if "headphones" in traits:
        headphones = """
        <path d="M85 154 Q85 55 160 55 Q235 55 235 154"
              fill="none" stroke="#424A5A" stroke-width="12"/>
        <rect x="75" y="140" width="24" height="54" rx="9"
              fill="#596B8A"/>
        <rect x="221" y="140" width="24" height="54" rx="9"
              fill="#596B8A"/>
        """

    # Eye patch.
    eye_patch = ""
    if "eye_patch" in traits:
        eye_patch = """
        <rect x="101" y="137" width="59" height="43" rx="8"
              fill="#29252B" stroke="#17151A" stroke-width="3"/>
        <path d="M102 140 L82 118 M158 140 L181 118"
              stroke="#29252B" stroke-width="5"/>
        """

    # Bow tie.
    bow_tie = ""
    if "bow_tie" in traits:
        bow_tie = """
        <path d="M139 294 L160 306 L139 319 Z"
              fill="#E85D75"/>
        <path d="M181 294 L160 306 L181 319 Z"
              fill="#E85D75"/>
        <circle cx="160" cy="306" r="6" fill="#F4C542"/>
        """

    # Freckles.
    freckles = ""
    if "freckles" in traits:
        freckles = """
        <g fill="#9C5F49">
          <circle cx="112" cy="190" r="3"/>
          <circle cx="122" cy="197" r="3"/>
          <circle cx="133" cy="190" r="3"/>
          <circle cx="188" cy="190" r="3"/>
          <circle cx="199" cy="197" r="3"/>
          <circle cx="210" cy="190" r="3"/>
        </g>
        """

    # Dimples.
    dimples = ""
    if "dimples" in traits:
        dimples = """
        <circle cx="120" cy="211" r="3" fill="#A96661"/>
        <circle cx="200" cy="211" r="3" fill="#A96661"/>
        """

    # Character name is used only in accessible SVG metadata.
    name = escape(character["name"])

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="320" height="360" viewBox="0 0 320 360"
        role="img" aria-label="{name}">
      <defs>
        <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{background}"/>
          <stop offset="100%" stop-color="#FFFFFF"/>
        </linearGradient>
      </defs>
      <rect width="320" height="360" rx="28" fill="url(#bg)"/>
      <circle cx="160" cy="160" r="133" fill="#FFFFFF" opacity="0.28"/>
      {body}
      {braid}
      {hairstyle}
      {hat}
      {headphones}
      {eyes}
      {glasses}
      {eye_patch}
      {facial_hair}
      {freckles}
      {dimples}
      {earrings}
      {hair_accessory}
      {bow_tie}
    </svg>"""


def generate_all_portraits(characters, output_dir):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for character in characters:
        filename = character["image"]
        svg = generate_portrait(character)
        (output_dir / filename).write_text(svg, encoding="utf-8")

    return len(characters)
