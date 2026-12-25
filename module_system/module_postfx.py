from __future__ import absolute_import
from header_postfx import *

####################################################################################################################
#  PostFX Parameters - Tweaked for a vibrant, warm "Antique/Roman" look.
#
#  - "default" and "sunny" are warm and saturated, but with a soft highlight shoulder so bright
#    skies and sand (deserts above all) no longer glare; a midtone lift keeps the image lively.
#  - "sunset" has a richer, more golden bloom.
#  - "night" and "indoors" are warmer, simulating torch/firelight.
#  - "cloudy" and "overcast" are less desaturated to retain some color.
#
#  Parameter Fields:
#  1) id (string)
#  2) flags (int)
#  3) tonemap operator (0-3)
#  4) shader parameters1 [ HDRRange, HDRExposureScaler, LuminanceAverageScaler, LuminanceMaxScaler ]
#     Exposure is proportional to HDRExposureScaler / LuminanceAverageScaler: raising the second darkens.
#  5) shader parameters2 [ BrightpassTreshold, BrightpassPostPower, BlurStrenght, BlurAmount ]
#     A higher BlurStrenght gives a tighter, weaker bloom; BlurAmount is its strength.
#  6) shader parameters3 [ ShoulderKnee, MidtoneLift, WarmthLerp, Palette ]
#     ShoulderKnee: highlights above it roll off softly instead of clipping (1.0 = hard clip).
#     Around 0.45 bright skin and cloth keep their shading; at 0.85 they became flat.
#     MidtoneLift: 1.0 = off; above 1.0 brightens the midtones while black and white stay fixed.
#     WarmthLerp: strength of the warm colour shift (0.20 was the old fixed value).
#     Palette: 0 map, 1 default/sunny, 2 cloudy, 3 overcast, 4 night, 5 indoors.
#################################################################################################

postfx_params = [
# Default/Sunny: warm and saturated, highlights roll off softly instead of glaring.
# Sunny is also used by every clear desert day: a little less exposure and a tighter, weaker bloom.
("default", 0, 0, [128.0, 1.0, 1.35, 10.0], [0.90, 1.40, 1.20, 0.15], [0.45, 1.03, 0.16, 1.0]),
("sunny", 0, 0, [128.0, 0.85, 1.25, 10.0], [0.95, 1.30, 1.20, 0.13], [0.45, 1.03, 0.16, 1.0]),

# Map: Brighter and more saturated to make details clear.
("map_params", 0, 0, [128.0, 1.0, 1.25, 10.0], [0.70, 2.5, 1.20, 0.05], [0.95, 1.0, 0.20, 0.0]),

# Indoors: Warmer and darker, with a soft bloom to simulate firelight.
("indoors", 0, 0, [128.0, 1.0, 1.25, 10.0], [0.60, 2.0, 1.5, 0.10], [0.50, 1.0, 0.20, 5.0]),

# Sunset: Rich golden/orange bloom.
("sunset", 0, 0, [128.0, 0.8, 1.1, 1.0], [0.50, 1.8, 1.4, 0.25], [0.45, 1.02, 0.20, 1.0]),

# Night: Darker, but retains some warmth and color. Less blue/grey.
("night", 0, 0, [128.0, 1.0, 1.25, 10.0], [0.70, 2.0, 1.2, 0.05], [0.50, 1.0, 0.20, 4.0]),

# Cloudy/Overcast: Less desaturated than before to keep the world from looking too dull.
("cloudy", 0, 0, [128.0, 1.0, 1.1, 0.0], [0.40, 2.0, 1.8, 0.20], [0.50, 1.0, 0.20, 2.0]),
("overcast", 0, 0, [128.0, 1.0, 1.0, 0.0], [0.35, 2.5, 2.0, 0.10], [0.50, 1.0, 0.20, 3.0]),

# High Contrast: Kept for artistic effect.
("high_contrast", 0, 3, [128.0, 1.0, 1.29, 10.0], [0.43, 2.0, 1.05, 0.05], [0.90, 1.0, 0.20, 1.0]),

]
