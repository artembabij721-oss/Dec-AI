"""Decoration styles shared by the local planner and the editor."""

# Name, visual family, and guidance for the planner.
STYLE_DATA = """
Modern|clean|clean layered geometry and restrained accents
Glow|light|soft luminous accents with bright centers
Minimalistic|clean|sparse forms and generous empty space
1.0 Style|retro|simple early-era blocks and sparse ornaments
1.9 Style|retro|sharp accents and classic rhythmic patterns
2.0 Style|retro|layered geometric borders and bold contrasts
2.1 Style|retro|dense modern accents and flowing movement
2.2 Style|clean|precise layered shapes and varied motion
Nine Circles|light|repeating saw-like radial motifs and bright pulses
Hell|fire|jagged infernal forms and hot red light
Tech|machine|circuits, panels and repeated technical details
Cyberpunk|neon|contrasting electric lights and urban patterns
Neon|neon|bright colored outlines against a dark field
Black and White|mono|pure black and white contrast
Grayscale|mono|soft transitions between gray tones
Abstract|art|free geometric arrangements and unexpected rhythms
Fantasy|magic|enchanted luminous patterns and flowing forms
Nature|nature|organic curves and green layered growth
Space|space|distant stars and wide cosmic bands
Underwater|water|water ripples, bubbles and deep blue layers
Industrial|machine|heavy repeated panels and mechanical accents
Rusty|earth|weathered metal tones and irregular details
Pixel Art|pixel|stepped grid patterns and crisp color groups
Cartoon|art|bold simple shapes and playful color blocks
Realistic|natural|subtle natural color transitions and depth
Atmospheric|mist|soft distant layers and gentle gradients
Art Style|art|expressive composition and balanced accents
3D|depth|offset layers and strong depth cues
Psychedelic|neon|wavy saturated bands and repeating contrast
Japanese|heritage|balanced flowing lines and red accents
Horror|dark|uneasy asymmetry and dim contrasting details
Gothic|dark|dark vertical forms and pointed rhythmic accents
Medieval|heritage|stone-colored repeated arches and ornaments
Futuristic|machine|clean luminous panels and streamlined forms
Sci-Fi|machine|technical shapes and bright status lights
Steampunk|earth|copper gears and warm mechanical detail
Vaporwave|neon|pastel sunset bands and pink cyan accents
Synthwave|neon|retro grid rhythms and magenta lighting
Retrowave|retro|warm retro gradients and repeating stripes
Cybernetic|machine|interconnected circuitry and metallic nodes
Glitch|pixel|broken digital patterns and offset fragments
Digital|pixel|regular grids and crisp luminous pixels
Holographic|light|iridescent layered light and shifting color
Crystal|magic|faceted cool highlights and radial formations
Glass|depth|pale transparent-looking highlights and edges
Marble|natural|subtle winding veins on pale surfaces
Stone|earth|rough neutral layers and irregular masonry
Wood|earth|warm grain bands and knots
Metal|machine|cool reflective bands and panel seams
Liquid|water|smooth ripples and fluid wave patterns
Organic|nature|irregular flowing clusters and soft colors
Geometric|clean|regular polygons and structured repetition
Symmetrical|clean|mirrored balanced arrangements
Asymmetrical|art|deliberately uneven visual balance
Monochrome|mono|one hue in several lightness values
Colorful|art|varied saturated colors in balanced groups
Pastel|mist|soft low-saturation color layers
Dark|dark|low light with isolated bright accents
Bright|light|high-key luminous colors and clear contrast
Red Theme|fire|red dominant forms with warm accents
Blue Theme|water|blue dominant forms and cool highlights
Purple Theme|magic|violet dominant forms and pale highlights
Green Theme|nature|green dominant forms and yellow accents
Orange Theme|fire|orange dominant forms with warm contrast
Golden|heritage|gold highlights on warm dark layers
Frozen|ice|icy cyan layers and pale crystalline accents
Volcanic|fire|dark volcanic layers and hot luminous cracks
Desert|earth|sand-colored sweeping bands and dry accents
Jungle|nature|dense green organic clusters and warm light
Forest|nature|layered green growth and earthy shadows
Ocean|water|deep blue horizontal waves and foam accents
Tropical|nature|vivid turquoise and lush warm accents
Mountain|natural|layered angular ridges and distant peaks
Snow|ice|pale soft layers and scattered bright flecks
Rain|water|falling droplets and cool vertical rhythms
Storm|mist|dark cloud bands and sudden bright accents
Thunder|light|sharp bright zigzag rhythms on dark layers
Sunset|warm|warm orange magenta horizontal bands
Sunrise|warm|soft golden light and pale sky layers
Night|dark|deep blue layers and small distant lights
Daylight|mist|clear bright sky and soft pale highlights
Eclipse|space|dark central forms and luminous rings
Galaxy|space|spiral-like cosmic bands and star clusters
Nebula|space|diffuse violet cyan clouds and scattered stars
Cosmic|space|broad star fields and energetic arcs
Planetary|space|large circular forms and orbital accents
Solar|warm|golden radiance and warm radial patterns
Lunar|space|cool gray lunar layers and subtle craters
Celestial|magic|pale gold stars and elegant arcs
Ancient|heritage|aged stone and repeated carved ornaments
Ruins|earth|broken masonry and weathered uneven layers
Temple|heritage|balanced monumental columns and ornaments
Castle|heritage|strong stone borders and regal accents
Dungeon|dark|low-lit stone corridors and warm highlights
Cathedral|dark|tall pointed rhythmic forms and colored lights
Abandoned|earth|faded industrial details and scattered growth
Post-Apocalyptic|earth|rusted fragments and desaturated layers
Dystopian|machine|cold oppressive panels and sparse warning lights
Utopian|mist|open bright layers and harmonious colors
Laboratory|machine|clean panels and luminous instrument indicators
Factory|machine|repeated mechanisms and warm warning lights
Mechanical|machine|gear-like repetition and cool metal
Industrial Sci-Fi|machine|heavy machinery and futuristic light strips
Military|earth|muted tactical colors and disciplined patterns
Urban|machine|city-like rectangular rhythms and signs
Cityscape|neon|layered skyline rhythms and scattered lights
Architecture|clean|measured proportions and structural borders
Interior Design|natural|balanced warm surfaces and accents
Graffiti|art|bold contrasting strokes and layered marks
Comic Book|art|strong outlines and flat contrasting color
Anime|art|crisp colorful forms and luminous accents
Manga|mono|ink-like black white shading and rhythm
Low Poly|depth|large angular facets and simple shading
High Poly|depth|small repeated facets and detailed layering
Voxel|pixel|stacked grid forms and offset depth
Isometric|depth|diagonal repeated forms and offset layers
Wireframe|clean|thin repeated lines and open geometry
Outline|clean|clear borders and sparse interior accents
Silhouette|mono|strong dark shapes on a bright field
Flat Design|clean|flat simple color blocks and clear spacing
Hand-Drawn|art|irregular lines and natural stroke rhythms
Sketch|mono|light pencil-like marks and open spacing
Painting|art|layered broad color strokes
Watercolor|mist|soft translucent-looking washes and gentle edges
Oil Painting|art|rich layered color and broad textured strokes
Surrealism|art|unexpected scale and dreamlike arrangements
Impressionism|nature|small colorful light marks and soft clusters
Expressionism|art|strong contrasting shapes and energetic rhythms
Baroque|heritage|ornate curves and rich dark gold contrast
Renaissance|heritage|balanced classical proportions and warm tones
Art Nouveau|magic|flowing botanical curves and elegant borders
Art Deco|heritage|stepped geometric gold and symmetrical borders
""".strip()

STYLES = [tuple(line.split("|", 2)) for line in STYLE_DATA.splitlines()]
STYLE_NAMES = ["Auto"] + [row[0] for row in STYLES]

PROFILES = {
    "clean": (["#344861", "#72B8D9", "#E2F5FF"], "glow", "edges", "none", 14),
    "light": (["#402787", "#39CFFF", "#F4E5FF"], "glow", "waves", "pulse", 32),
    "retro": (["#354775", "#F19B4B", "#F9E8B5"], "gear", "grid", "none", 18),
    "fire": (["#54141D", "#FF4B22", "#FFD466"], "spark", "ribbons", "pulse", 32),
    "machine": (["#26333E", "#4DA9BB", "#E9C66C"], "gear", "grid", "rotate", 22),
    "neon": (["#26134C", "#FF3BBE", "#42E8FF"], "spark", "ribbons", "pulse", 30),
    "mono": (["#191919", "#777777", "#F2F2F2"], "glow", "edges", "none", 16),
    "art": (["#415A9B", "#E778A8", "#FFD48A"], "spark", "scatter", "none", 22),
    "magic": (["#43306F", "#B988FF", "#D3F6FF"], "ring", "waves", "rotate", 25),
    "nature": (["#234C37", "#59AD61", "#C9E88B"], "drip", "scatter", "drift", 25),
    "space": (["#201747", "#8265E8", "#9DEBFF"], "spark", "scatter", "pulse", 30),
    "water": (["#155385", "#36C6E5", "#B8F4FF"], "water", "waves", "drift", 26),
    "earth": (["#594035", "#AD7045", "#E8BD79"], "gear", "edges", "none", 18),
    "pixel": (["#303B78", "#5BE3CC", "#FFBD70"], "spark", "grid", "none", 30),
    "natural": (["#53615A", "#A1BDA1", "#E6DCC5"], "glow", "ribbons", "none", 18),
    "mist": (["#556D8C", "#9EC9DC", "#E4F2F5"], "glow", "ribbons", "drift", 20),
    "depth": (["#354962", "#7199BB", "#DFECF2"], "ring", "grid", "rotate", 22),
    "heritage": (["#503A32", "#BD8844", "#F3D995"], "ring", "outline", "none", 20),
    "dark": (["#201D32", "#654B74", "#E3A49A"], "glow", "edges", "pulse", 18),
    "ice": (["#386F98", "#8EDCF3", "#EDF9FF"], "spark", "ribbons", "drift", 24),
    "warm": (["#9B4163", "#F48C58", "#FFE09A"], "glow", "ribbons", "none", 24),
}
