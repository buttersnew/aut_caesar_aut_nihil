import colorsys
import os
import shutil
import sys

from pyvis.network import Network

# Import shared loader from the same directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_companion_stable_groups import load_companion_data, load_cultures

# Load data directly from module_troops.py, module_scripts.py and module_factions.py
companions, conflicts, cultures, likes = load_companion_data()

# Culture colors come from the faction colors in module_factions.py, so a new
# culture needs no change here.
CULTURE_COLORS = {
    info['name']: info['color']
    for info in load_cultures().values()
    if info['color']
}

DEFAULT_COLOR = '#3b82f6'  # Medium Blue: companion without a known culture
MIN_LIGHTNESS = 0.45       # keeps dark faction colors readable on the dark canvas


def node_color(hex_color):
    """Culture color for a node, lifting dark colors to a readable lightness."""
    if hex_color is None:
        return DEFAULT_COLOR

    red, green, blue = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    red, green, blue = colorsys.hls_to_rgb(hue, max(lightness, MIN_LIGHTNESS), saturation)

    return '#{:02x}{:02x}{:02x}'.format(round(red * 255), round(green * 255), round(blue * 255))


# Initialize Network
net = Network(height='900px', width='100%', bgcolor='#222222', font_color='white')

# --- PASS 1: Create Nodes ---
for name in companions:
    culture = cultures.get(name, 'Unknown')

    # Tooltip content
    tooltip_text = f"{name}\n------------------\nCulture: {culture}"

    net.add_node(
        name,
        label=name,
        title=tooltip_text,
        color=node_color(CULTURE_COLORS.get(culture)),
        shape='box',
        borderWidth=1,
        font={
            'size': 40,
            'color': 'white',
            'strokeWidth': 4,
            'strokeColor': 'black'
        }
    )

# --- PASS 2: Create Relationships ---
node_ids = {n['id'] for n in net.nodes}

for name, liked_name in likes.items():
    if name in node_ids and liked_name in node_ids:
        net.add_edge(name, liked_name, color='#66ff66', width=3, title="Likes")

for name, hated_list in conflicts.items():
    for hated_name in hated_list:
        if name in node_ids and hated_name in node_ids:
            net.add_edge(name, hated_name, color='#ff6666', width=1, dashes=True, title="Hates")

# Settings
net.barnes_hut(gravity=-3000, central_gravity=0.3, spring_length=200, spring_strength=0.05, damping=0.09)
# net.show_buttons(filter_=['physics'])
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'website_content', 'data', 'companion_graph.html')

# pyvis copies its own lib/ folder into the working directory. The website serves the
# vendored copy from website_code/lib, so drop the copy again if this run created it.
lib_dir = os.path.join(os.getcwd(), 'lib')
lib_created_here = not os.path.isdir(lib_dir)
net.show(output_path, notebook=False)
if lib_created_here and os.path.isdir(lib_dir):
    shutil.rmtree(lib_dir, ignore_errors=True)

# pyvis always links its helper script as "lib/..."; this page is served from data/, so point one level up.
with open(output_path, encoding='utf-8') as handle:
    html = handle.read()
with open(output_path, 'w', encoding='utf-8', newline='') as handle:
    handle.write(html.replace('src="lib/', 'src="../lib/'))
