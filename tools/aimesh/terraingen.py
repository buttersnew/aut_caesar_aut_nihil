"""Mount & Blade: Warband terrain generator: terrain code -> height grid, as the game builds it.

Python port of cmpxchg8b's TerrainGen (C++, released on the TaleWorlds forum in 2012), as recovered
and published by Swyter: https://github.com/Swyter/warband-terraingen. All credit for working out
the algorithm goes to them; this port only translates it (float32 like the original, MSVC rand()).

    python terraingen.py <terrain code> [--sco file.sco] [--png out.png]

API:
    t = Terrain(code)                      # generated heights, t.z[x, y] at (x * t.detail, y * t.detail)
    t.apply_sco(path)                      # painted ground elevation from a .sco, if the scene has one
    t.height(x, y)                         # height at world positions (arrays), on the game's triangles
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

F = np.float32
PI = F(3.14159265)
LOG2_E = F(1.44269504)
MIN_FACES, MAX_FACES = 40, 250
MOVES = [(0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 0)]
MOVE_DIST = [2, 1, 2, 1, 2, 1, 2, 1]
TLT_ROCK, TLT_EARTH, TLT_GREEN, TLT_RIVERBED = 0, 1, 2, 3
RLT_BASE, RLT_EXPANDED = 2, 4
NUM_LAYERS = 15

# ground specs (header_ground_types): only "has a green layer" matters for the heights
GROUND_TURF, GROUND_STEPPE, GROUND_FOREST = 2, 3, 7
# region types: snow, desert (and their forests) have no green layer; desert is more barren
RT_STEPPE, RT_PLAIN, RT_SNOW, RT_DESERT = 2, 3, 4, 5
RT_FOREST, RT_STEPPE_FOREST, RT_SNOW_FOREST, RT_DESERT_FOREST = 11, 10, 12, 13

# Perlin tables of the original (generated from Perlin.cpp)
PERM = np.array([
    198, 12, 146, 95, 44, 18, 240, 28, 151, 32, 45, 20, 30, 23, 141, 248,
    168, 254, 178, 85, 92, 216, 236, 175, 47, 88, 67, 136, 234, 1, 72, 106,
    79, 220, 24, 171, 26, 224, 128, 137, 223, 16, 105, 195, 231, 183, 29, 132,
    241, 122, 252, 135, 5, 181, 130, 213, 49, 204, 70, 176, 144, 35, 64, 104,
    19, 39, 46, 13, 246, 233, 9, 177, 31, 61, 154, 117, 129, 75, 139, 118,
    68, 42, 207, 86, 112, 27, 158, 8, 247, 250, 109, 163, 242, 52, 160, 164,
    43, 83, 62, 190, 57, 155, 169, 98, 6, 51, 38, 150, 80, 84, 114, 14,
    253, 194, 4, 138, 101, 25, 60, 97, 167, 188, 148, 209, 77, 192, 131, 227,
    36, 191, 237, 76, 214, 17, 251, 81, 71, 123, 119, 232, 0, 244, 87, 53,
    66, 126, 187, 110, 107, 2, 212, 93, 74, 211, 249, 63, 102, 113, 255, 11,
    173, 197, 166, 157, 226, 124, 90, 199, 59, 10, 100, 140, 89, 208, 221, 37,
    33, 230, 121, 174, 189, 165, 149, 34, 179, 15, 108, 40, 55, 91, 7, 200,
    147, 120, 134, 56, 184, 133, 115, 202, 245, 94, 82, 152, 116, 143, 210, 206,
    145, 203, 193, 127, 180, 125, 22, 159, 142, 156, 219, 111, 99, 217, 96, 41,
    162, 228, 3, 161, 58, 229, 153, 235, 215, 54, 205, 50, 218, 103, 69, 21,
    48, 186, 170, 73, 65, 222, 238, 225, 78, 172, 185, 196, 182, 239, 201, 243,
], np.int32)

GRAD = np.array([
    -0.382332, 0.045987, 0.412422, 0.322819, -0.523555, 0.155692, -0.599637, 0.610314,
    0.204491, -0.326772, 0.183249, 0.170122, 0.137437, 0.159912, 0.346638, 0.012269,
    -0.149943, -0.247321, 0.421695, -0.031413, 0.22226, 0.269062, 0.312575, -0.166291,
    -0.74937, -0.184944, 0.331976, 0.029522, 0.484716, 0.374884, 0.651325, 0.0,
    0.325664, 0.237639, -0.077213, 0.0, -0.599967, -0.599965, 0.0, -0.106802,
    0.12898, 0.262476, 0.539146, -0.54082, -0.294115, -0.40226, -0.235177, 0.513393,
    -0.047496, -0.238059, -0.11023, -0.04151, 0.047293, 0.08302, 0.031514, -0.065262,
    -0.051344, 0.036846, 0.514855, -0.309666, 0.312743, -0.15927, -0.225656, 0.473331,
    -0.343894, 0.361597, -0.352909, 0.079702, -0.477326, -0.180476, 0.212372, 0.185283,
    -0.080332, 0.006545, 0.049649, -0.337633, 0.364485, -0.607989, -0.179383, 0.380025,
    -0.126611, 0.229949, -0.167068, 0.789544, -0.879327, 0.0, -0.104328, 0.061701,
    0.558347, 0.643778, -0.016567, -0.00871, -0.026806, 0.036742, -0.082902, -0.210578,
    -0.686211, 0.498557, 0.205545, 0.05053, -0.184377, -0.10106, -0.396777, 0.114284,
    0.142954, -0.39971, -0.370211, 0.799427, 0.010625, -0.360047, -0.285405, -0.57573,
    0.45687, 0.222734, 0.564252, 0.774509, -0.124628, -0.175417, -0.05755, 0.049107,
    0.126588, 0.389595, -0.119535, -0.006558, -0.190696, 0.038741, 0.090039, -0.048335,
    -0.180079, -0.043774, 0.029059, -0.011331, 0.073884, -0.145004, 0.0, -0.488167,
    -0.489682, 0.266305, -0.048211, -0.254391, -0.078009, 0.301849, 0.074496, -0.133721,
    -0.378882, 0.449358, -0.252802, -0.026044, 0.080153, 0.069205, -0.05561, -0.107745,
    0.073953, 0.022285, 0.0, 0.321538, -0.000819, 0.286642, -0.076246, 0.042583,
    0.058611, 0.0, -0.454821, 0.260599, 0.665373, 0.08596, -0.01242, -0.292721,
    -0.08383, -0.35935, 0.107285, -0.163418, 0.11873, -0.878918, -0.215777, -0.389136,
    -0.211051, -0.307529, 0.0, -0.322809, -0.623562, 0.172665, -0.57749, -0.424905,
    0.082658, -0.205316, 0.083868, 0.258113, -0.753892, -0.319969, 0.0, -0.725878,
    -0.006615, 0.004806, -0.072567, 0.464495, -0.077344, 0.35127, -0.016793, -0.093071,
    -0.166656, 0.060751, 0.840006, -0.362233, -0.198387, 0.225023, 0.936188, -0.444758,
    -0.11514, -0.354659, 0.014497, -0.029373, -0.046912, 0.526206, -0.445624, -0.362435,
    -0.231729, -0.289542, 0.182363, 0.12552, -0.057606, -0.044101, 0.055588, -0.049504,
    -0.082013, -0.845759, -0.470834, -0.068169, 0.082669, 0.041471, 0.013118, 0.259258,
    0.157987, 0.511734, 0.276396, -0.134263, -0.265539, 0.500715, 0.231015, 0.445317,
    -0.311734, 0.103178, 0.137202, 0.011978, -0.152683, -0.413649, -0.013775, 0.217392,
    -0.341425, 0.287605, -0.131299, 0.022249, -0.023086, 0.0, -0.081268, 0.059899,
    0.004714, 0.0, -0.284805, -0.603364, -0.20102, 0.140391, 0.316763, -0.804606,
    0.426147, -0.103548, 0.111007, -0.276499, -0.264919, -0.271293, 0.821277, 0.124308,
    0.4558, -0.632242, -0.694367, 0.167233, 0.013052, 0.025603, 0.018478, 0.070566,
    -0.104252, -0.063714, 0.028317, 0.023133, 0.034385, 0.501435, -0.430703, -0.475005,
    -0.17456, -0.766047, 0.349119, -0.164142, 0.056665, -0.38817, -0.763245, 0.388889,
    0.0, 0.444891, -0.079174, 0.390493, 0.15998, -0.057249, 0.13463, 0.163417,
    -0.229607, -0.192898, 0.288537, -0.390402, -0.284583, -0.075388, -0.805658, 0.565244,
    -0.193679, -0.078991, 0.024717, -0.045931, 0.111235, -0.074319, -0.665672, -0.344944,
    0.411413, -0.096546, -0.583653, -0.324629, 0.40793, 0.10454, 0.660048, -0.820568,
    0.267792, 0.112261, 0.66301, -0.575374, -0.320677, -0.573242, 0.416483, -0.437923,
    0.029031, 0.562818, -0.514251, -0.688641, 0.3112, 0.134575, -0.113951, -0.185842,
    0.588785, 0.07939, -0.03214, 0.023769, 0.221999, -0.259927, 0.0, 0.816506,
    0.454549, 0.065812, 0.003058, 0.003097, 0.000617, 0.149211, 0.008463, -0.140542,
    0.353697, -0.301407, -0.286977, -0.444848, 0.388932, -0.262564, 0.10957, -0.237067,
    0.383215, -0.843997, -0.164186, -0.407824, 0.748646, -0.176676, 0.310143, 0.017268,
    0.448852, 0.085881, 0.001312, 0.013876, 0.043496, -0.031838, -0.277795, 0.019677,
    0.037472, -0.974004, 0.186361, -0.596817, 0.433611, -0.329135, -0.1038, 0.016461,
    -0.067573, 0.602512, 0.60251, 0.0, 0.055517, 0.517075, -0.111035, -0.193866,
    0.04815, 0.028228, -0.073225, -0.07015, 0.178692, 0.231196, -0.405436, 0.534878,
    -0.008113, -0.024969, -0.092419, -0.51487, -0.415516, -0.472159, 0.483225, 0.254046,
    0.781881, -0.016453, 0.123169, -0.312721, -0.182725, -0.214054, -0.760135, 0.574751,
    -0.381369, -0.209033, -0.370622, 0.39484, 0.54037, -0.221661, -0.523415, -0.207639,
    0.165177, -0.508353, -0.330354, 0.292668, 0.900738, 0.0, 0.093909, 0.023324,
    -0.013674, -0.413931, -0.048747, -0.189258, -0.045809, -0.386021, 0.313923, 0.457278,
    0.591863, 0.592619, -0.361923, 0.08765, 0.390406, 0.09321, 0.250343, -0.057607,
    0.256967, 0.037128, -0.875059, -0.258041, 0.382945, 0.640064, 0.004503, -0.005276,
    0.018734, -0.124908, -0.20383, 0.0, -0.165268, 0.240234, -0.299769, 0.72198,
    0.396683, 0.17599, 0.528949, -0.214708, 0.342476, 0.47955, -0.122894, 0.775932,
    -0.030996, 0.0, 0.134868, -0.014594, 0.044915, -0.017316, 0.58016, -0.498274,
    0.471095, 0.160296, 0.142754, -0.236497, 0.074791, -0.142261, -0.046224, 0.412773,
    -0.479527, -0.25511, -0.228631, 0.399995, 0.164699, 0.299747, -0.53561, -0.495665,
    -0.039875, -0.02897, 0.05948, -0.259657, 0.18865, 0.336903, -0.13525, -0.416248,
    0.472116, -0.127893, 0.074129, -0.343279, -0.005685, 0.009164, -0.001274, -0.691049,
    -0.350751, 0.298473, -0.031537, 0.217033, 0.063074, -0.186958, 0.404504, -0.653873,
    0.041271, -0.576689, -0.346857, -0.132702, -0.041688, 0.095206, 0.249581, 0.181331,
    0.332778, 0.046968, -0.034124, 0.515215, -0.576599, -0.07244, 0.304896, -0.494652,
    -0.673044, 0.349003, 0.763427, 0.277402, 0.164917, -0.131499, 0.064191, -0.288233,
    0.34798, 0.096356, 0.32227, -0.131006, 0.137525, 0.477995, 0.194294, 0.112615,
    0.521505, 0.173785, 0.070542, 0.11252, 0.143387, 0.129961, -0.245641, 0.545331,
    -0.273569, 0.086535, -0.067099, 0.04875, -0.120032, 0.309317, 0.224729, -0.532433,
    0.217197, 0.157801, -0.609051, 0.032277, -0.002693, -0.004582, 0.016443, -0.005291,
    0.004595, 0.06551, -0.534217, 0.255287, 0.385232, -0.61746, -0.201973, 0.049956,
    0.036295, -0.217366, -0.071771, -0.155923, -0.077943, 0.396951, -0.05768, -0.574478,
    -0.188498, 0.053955, 0.27177, 0.49011, 0.581275, 0.327016, -0.002596, -0.003844,
    0.000942, -0.276486, 0.352783, 0.026408, -0.067877, 0.614233, -0.708215, -0.014551,
    -0.095078, 0.058666, -0.552212, 0.696821, 0.296471, 0.029568, -0.091002, 0.265439,
    0.740368, -0.154013, -0.270329, -0.115748, 0.135523, 0.0, 0.423776, 0.370509,
    0.250127, -0.248043, -0.484951, -0.209789, -0.000314, -0.05746, -0.024009, 0.273355,
    -0.259453, 0.137294, -0.037477, -0.115346, -0.575826, 0.274724, 0.142359, -0.169791,
    0.037665, -0.027365, -0.031991, -0.35933, 0.636097, 0.051412, 0.101262, 0.209703,
    -0.164983, -0.200361, -0.278973, -0.143513, -0.133635, 0.166975, 0.105166, -0.272142,
    -0.19772, 0.353101, 0.520612, 0.708366, -0.367319, 0.273803, -0.126571, 0.369126,
    -0.034668, -0.165782, -0.214985, 0.167786, -0.905754, -0.335573, 0.741254, 0.239782,
    0.101324, 0.673682, 0.276876, -0.184366, -0.079911, 0.058058, 0.468966, -0.09032,
    -0.10712, -0.060264, -0.476929, -0.48766, -0.632836, 0.020207, 0.574117, -0.040414,
    -0.503039, 0.365478, -0.510581, 0.115311, 0.130793, -0.544152, 0.056282, 0.794572,
    -0.112563, 0.488661, 0.497362, -0.166646, -0.215566, 0.385861, 0.540876, 0.795336,
    -0.403683, -0.343516, -0.234981, 0.723209, -0.380219, -0.045123, 0.306946, 0.287834,
    0.031085, 0.083707, -0.00629, 0.311298, -0.22617, 0.171675, -0.137457, 0.224179,
    0.710243, -0.279656, 0.499711, 0.462443, 0.831447, 0.131686, 0.0, -0.309519,
    -0.109618, 0.619045, 0.159594, 0.046698, -0.131755, -0.17193, 0.147663, -0.139609,
    -0.261018, -0.127415, -0.572127, -0.181165, -0.557579, -0.707514, -0.709104, 0.170238,
    0.0, 0.01268, 0.039026, 0.077985, -0.316095, -0.03802, 0.340972, 0.167454,
    0.51538, 0.495246, 0.126888, 0.136979, 0.228492, 0.214834, 0.456259, -0.107739,
], np.float32).reshape(256, 3)


class MsvcRand:
    """rand() / srand() of the Microsoft C runtime, which the game uses."""

    def __init__(self, seed=1):
        self.s = seed & 0xFFFFFFFF

    def srand(self, seed):
        self.s = seed & 0xFFFFFFFF

    def rand(self):
        self.s = (214013 * self.s + 2531011) & 0xFFFFFFFF
        return (self.s >> 16) & 0x7FFF

    def randf(self, a=None, b=None):
        r = F(self.rand() % 15817) / F(15817.0)
        if a is None:
            return r
        if b is None:
            return r * F(a)
        return r * (F(b) - F(a)) + F(a)

    def rand_mod(self, mod):
        return self.rand() % mod if mod > 1 else 0


def c_round(v):
    f = math.floor(float(v))
    return int(f) + 1 if float(v) - f > 0.5 else int(f)


def perlin(factor, x, y, z):
    """Perlin(factor, in): 3 noise components for arrays of positions (float32)."""
    factor = F(factor)
    out = [np.zeros(np.shape(x), F) for _ in range(3)]
    if factor == 0:
        return out
    xd = (np.asarray(x, F) + F(1)) / factor
    yd = (np.asarray(y, F) + F(1)) / factor
    zd = (np.asarray(z, F) + F(1)) / factor
    xdi, ydi, zdi = (np.floor(v).astype(np.int64) for v in (xd, yd, zd))
    xm, ym, zm = xd - xdi.astype(F), yd - ydi.astype(F), zd - zdi.astype(F)
    xm1, ym1, zm1 = xm - F(1), ym - F(1), zm - F(1)
    xmm, ymm, zmm = xm * xm, ym * ym, zm * zm
    xm1m, ym1m, zm1m = xm1 * xm1, ym1 * ym1, zm1 * zm1
    xp = PERM[xdi & 255]
    xp1 = PERM[(xdi + 1) & 255]
    xpy = PERM[(xp + ydi) & 255]
    xpy1 = PERM[(xp + ydi + 1) & 255]
    xp1y = PERM[(xp1 + ydi) & 255]
    xp1y1 = PERM[(xp1 + ydi + 1) & 255]
    zp = zdi & 255
    zp1 = (zdi + 1) & 255

    def fade(m, mm):
        return F(1) - F(3) * mm + (mm * F(2)) * m

    def fade1(m1, m1m):
        return F(1) - F(3) * m1m - (m1m * F(2)) * m1
    xa, ya, za = fade(xm, xmm), fade(ym, ymm), fade(zm, zmm)
    xb, yb, zb = fade1(xm1, xm1m), fade1(ym1, ym1m), fade1(zm1, zm1m)
    corners = (
        (xpy, zp, xa, ya, za, xm, ym, zm), (xpy, zp1, xa, ya, zb, xm, ym, zm1),
        (xpy1, zp, xa, yb, za, xm, ym1, zm), (xpy1, zp1, xa, yb, zb, xm, ym1, zm1),
        (xp1y, zp, xb, ya, za, xm1, ym, zm), (xp1y, zp1, xb, ya, zb, xm1, ym, zm1),
        (xp1y1, zp, xb, yb, za, xm1, ym1, zm), (xp1y1, zp1, xb, yb, zb, xm1, ym1, zm1),
    )
    for h, zz, wx, wy, wz, dx, dy, dz in corners:
        g = GRAD[PERM[(h + zz) & 255]]
        w = wx * wy * wz
        out[0] = out[0] + dx * w * g[..., 0]
        out[1] = out[1] + dy * w * g[..., 1]
        out[2] = out[2] + dz * w * g[..., 2]
    return out


def perlin_octave(frequency, gain, octaves, x, y, z):
    s = [np.zeros(np.shape(x), F) for _ in range(3)]
    amp, norm, gain = F(1), F(0), F(gain)
    for _ in range(octaves + 1):
        p = perlin(amp * F(frequency), x, y, z)
        s = [a + b * amp for a, b in zip(s, p)]
        norm += amp
        amp *= gain
        gain = F(0.61)
    return [a / norm for a in s]


def parse_code(code):
    code = code.strip().lower()
    if code.startswith("0x"):
        code = code[2:]
    keys = []
    i = len(code)
    while i > 0 and len(keys) < 6:
        keys.append(int(code[max(i - 8, 0):i], 16))
        i -= 8
    return keys + [0] * (6 - len(keys))


class Terrain:
    def __init__(self, code):
        k = self.keys = parse_code(code)
        self.size_x = float(k[3] & 0x3FF)
        self.size_y = float((k[3] >> 10) & 0x3FF)
        self.place_river = (k[3] >> 31) & 1
        self.deep_water = (k[1] >> 31) & 1
        self.hill_height = F((k[4] >> 7) & 0x7F)
        self.valley = F((k[4] & 0x7F)) / F(100)
        self.ruggedness = (k[4] >> 14) & 0x7F
        self.region = (k[4] >> 28) & 0xF
        self.region_detail = k[5] & 0x3
        self.seeds = [k[0] & 0x7FFFFFFF, k[1] & 0x7FFFFFFF, k[2] & 0x7FFFFFFF]
        self.generate()

    # ---- generation ---------------------------------------------------------------------------
    def generate(self):
        r = self.r = MsvcRand()
        self.detail = F(self.region_detail + 2)
        r.srand(self.seeds[0])
        nfx = min(max(int(F(self.size_x) / self.detail), MIN_FACES), MAX_FACES)
        nfy = min(max(int(F(self.size_y) / self.detail), MIN_FACES), MAX_FACES)
        self.nf = (nfx, nfy)
        self.size = (F(nfx) * self.detail, F(nfy) * self.detail)
        self.generate_layers()
        gx, gy = np.meshgrid(np.arange(nfx + 1), np.arange(nfy + 1), indexing="ij")
        self.px = gx.astype(F) * self.detail
        self.py = gy.astype(F) * self.detail
        self.z = np.zeros((nfx + 1, nfy + 1), F)
        self.slope = np.ones_like(self.z)
        self.flags = np.zeros(self.z.shape, np.int64)
        self.curve_no = np.full(self.z.shape, -1, np.int64)
        self.river_dir = np.zeros(self.z.shape + (2,), F)
        self.river_dir[..., 1] = 1
        self.orient = np.zeros((nfx, nfy), np.int8)
        self.generate_terrain()
        r.srand(self.seeds[1])
        self.generate_river()
        self.smooth_height()
        self.compute_normals()
        self.compute_vertex_layer_intensities()
        self.select_face_orientation()
        self.roughen_rock_vertices()

    def generate_layers(self):
        r = self.r
        r.rand()  # rock layer: brown or gray stone
        r.rand()
        self.barrenness = F(0.19)
        green = GROUND_TURF
        reg = self.region
        if reg == RT_STEPPE:
            green = GROUND_STEPPE
            r.rand()
        elif reg in (RT_SNOW, RT_SNOW_FOREST, RT_DESERT, RT_DESERT_FOREST):
            green = -1
            if reg in (RT_DESERT, RT_DESERT_FOREST):
                self.barrenness = F(0.26)
        elif reg == RT_STEPPE_FOREST:
            green = GROUND_STEPPE
        self.has_green = green >= 0

    def generate_terrain(self):
        r = self.r
        sx, sy = self.size
        size_factor = (sy + sx) * F(0.5) * r.randf(1.0, 1.5)
        self.noise_freq = (sy + sx) * F(0.2) * r.randf(1.0, 1.5)
        rx, ry, rz = r.randf(10000.0), r.randf(10000.0), r.randf(10000.0)
        self.pos_rand = (rx, ry, rz)
        n = perlin_octave(self.noise_freq, 0.6, 1, self.px + rx, self.py + ry, self.z + rz)
        sf = np.clip((n[0] + n[1] + n[2]) * self.valley * F(9), F(0), F(1))
        self.slope = (np.cos(sf * PI).astype(F) + F(1)) * F(0.45) + F(0.1)
        alt_rand = r.randf(7.0, 10.0)
        nfx, nfy = self.nf
        for i in range(2):
            for j in range(13):
                af = F(math.sin(float((F(1) - F(j) / F(13)) * F(3.2)))) * alt_rand
                kk = np.arange((nfy if i == 0 else nfx) + 1)
                if i == 0:
                    sides = ((np.full_like(kk, j), kk), (np.full_like(kk, nfx - j), kk))
                else:
                    sides = ((kk, np.full_like(kk, j)), (kk, np.full_like(kk, nfy - j)))
                for xs, ys in sides:
                    nz = perlin_octave(40.0, 0.6, 4, self.px[xs, ys] + rx, self.py[xs, ys] + ry, self.z[xs, ys] + rz)[2]
                    alt = (nz + nz + F(0.4)) * af
                    self.z[xs, ys] = np.maximum(self.z[xs, ys], alt)
        rug = min(max(self.ruggedness, 0), 99)
        hill_factor = max(size_factor / (F(2.0 ** float(F(100 - rug) * F(0.045))) * F(4)), F(2))
        passes = int(F(math.log(float(hill_factor))) * LOG2_E)
        hf = F(1)
        for i in range(passes + 1):
            density = (hill_factor - F(2 ** passes)) / F(2 ** passes) if i == passes else F(1)
            self.generate_hills(size_factor / F(2 ** i), F(density), hf)
            hf -= F(0.05)
        self.z -= self.z.min()

    def generate_hills(self, width, density, hf):
        r = self.r
        sx, sy = self.size
        count = int(F(c_round(sx * density * sy / (width * width * F(0.25)))) * r.randf(0.4, 0.6) * F(30))
        for _ in range(count):
            r4 = (r.randf() + r.randf() + r.randf() + r.randf()) / F(4)
            radius = (r4 * F(0.5) + F(0.05)) * width
            py = (sy + width * F(2)) * r.randf() - width
            px = (sx + width * F(2)) * r.randf() - width
            self.generate_hill(px, py, radius, r.randf(0.2, 0.3) * radius * hf)

    def generate_hill(self, px, py, radius, height):
        lo, hi = [], []
        for p, nf in ((px, self.nf[0]), (py, self.nf[1])):
            lo.append(max(c_round(math.ceil(float((p - radius) / self.detail))), 0))
            hi.append(min(c_round(math.floor(float((p + radius) / self.detail))), nf))
        if hi[0] < lo[0] or hi[1] < lo[1]:
            return
        xs = np.arange(lo[0], hi[0] + 1)
        ys = np.arange(lo[1], hi[1] + 1)
        gx, gy = np.meshgrid(xs, ys, indexing="ij")
        dx = gx.astype(F) * self.detail - F(px)
        dy = gy.astype(F) * self.detail - F(py)
        d = np.sqrt(dx * dx + dy * dy).astype(F) / F(radius)
        m = d < F(1)
        add = ((np.cos(d * PI).astype(F) + F(1)) * F(0.5) * F(height) * self.slope[gx, gy]) * self.hill_height * F(0.01)
        sub = self.z[lo[0]:hi[0] + 1, lo[1]:hi[1] + 1]
        sub[m] += add[m]

    # ---- river ----------------------------------------------------------------------------------
    def vertex_noise(self, x, y):
        n = perlin_octave(self.noise_freq, 0.5, 1, self.px[x, y], self.py[x, y], self.z[x, y])
        return float(n[0] + n[1] + n[2])

    def generate_river(self):
        r = self.r
        nfx, nfy = self.nf
        placed = False
        start = [0, 0]
        end = [0, 0]
        if self.place_river:
            for _ in range(4):
                if placed:
                    break
                best = -10000.0
                for _ in range(20):
                    if r.randf() >= F(0.5):
                        x = r.rand_mod(nfx - 3) + 3
                        y = r.rand() % 4 + 3
                        if r.randf() < F(0.5):
                            y = nfy - y
                    else:
                        x = r.rand() % 4 + 3
                        if r.randf() < F(0.5):
                            x = nfx - x
                        y = r.rand_mod(nfy - 3) + 3
                    noise = self.vertex_noise(start[0], start[1])  # (sic) the original samples start
                    if noise >= best:
                        best = noise
                        start = [x, y]
                found, tries = False, 50
                while tries and not found:
                    if r.randf() >= F(0.5):
                        end[1] = 0
                        if r.randf() < F(0.5):
                            end[1] = nfy + 1
                        end[0] = r.rand_mod(nfx + 1)
                    else:
                        end[0] = 0
                        if r.randf() < F(0.5):
                            end[0] = nfx + 1
                        end[1] = r.rand_mod(nfy + 1)
                    if F(nfx + nfy) * F(0.7) < abs(end[0] - start[0]) + abs(end[1] - start[1]):
                        found = True
                    tries -= 1
                if found:
                    if self.place_river_path(start, end, F(1.5), F(0.9)) >= F(3.5):
                        self.flags &= ~((1 << RLT_BASE) | (1 << RLT_EXPANDED))
                    else:
                        placed = True
        passes = r.rand() % 3
        if self.detail >= F(2.1) and passes > 1:
            passes = 1
        if self.detail > F(3.1) or self.deep_water:
            passes = 0
        if placed:
            base, exp = 1 << RLT_BASE, 1 << RLT_EXPANDED
            self.expand_river(1, base, base | exp)
            for _ in range(passes):
                self.expand_river(2, base, base | exp)
            self.expand_river(2, base, exp)
            self.expand_river(2, exp, exp)
            self.z[(self.flags & base) != 0] = F(-2.3 if self.deep_water else -1.3)
            self.smooth_river_height(RLT_BASE, F(0.5))

    def place_river_path(self, start, end, gdir, gheight):
        r = self.r
        nfx, nfy = self.nf
        depth = F(10000)
        d = np.array([end[0] - start[0], end[1] - start[1]], F)
        d = _norm2(d)
        cx, cy = start
        curves = 0
        dirs = [_norm2(np.array(m, F)) for m in MOVES[:8]]
        flag = 1 << RLT_BASE
        self.flags[cx, cy] |= flag
        self.river_dir[cx, cy] = d
        at_end = False
        while True:
            cd = _norm2(np.array([end[0] - cx, end[1] - cy], F))
            like = [F(0)] * 8
            for i in range(8):
                nx_, ny_ = cx + MOVES[i][0], cy + MOVES[i][1]
                place = F(0)
                dist = max(20 - nx_, 0) + max(nx_ + 20 - nfx, 0) + max(20 - ny_, 0) + max(ny_ + 20 - nfy, 0)
                if dist > 0 and (nx_ <= 20 and dirs[i][0] <= 0 or ny_ <= 20 and dirs[i][1] <= 0 or
                                 nx_ >= nfx - 20 and dirs[i][0] >= 0 or ny_ >= nfy - 20 and dirs[i][1] >= 0):
                    place = F(min(max(dist, 0), 24)) * F(-0.04)
                if nx_ < 0 or nx_ > nfx or ny_ < 0 or ny_ > nfy:
                    like[i] = (F(np.dot(dirs[i], d)) + F(1)) / F(2)
                elif not (self.flags[nx_, ny_] & flag):
                    hf = (self.z[cx, cy] - self.z[nx_, ny_]) * gheight * F(3)
                    if hf < 0:
                        hf *= F(0.25) - self.hill_height * F(0.0022)
                    like[i] = hf + ((F(np.dot(d, dirs[i])) + F(0.7)) * F(0.5) * gdir) + \
                        ((F(np.dot(cd, dirs[i])) + F(0.7)) * F(0.5)) * F(0.65) + place
                else:
                    if self.curve_no[nx_, ny_] < curves - 30:
                        at_end = True
                    like[i] = F(-1)
            like = [v * v * v if v > 0 else v for v in like]
            thr = F(sum((v for v in like if v > 0), F(0))) * r.randf()
            tot, sel = F(0), -1
            for i in range(8):
                if like[i] > 0:
                    if tot <= thr < like[i] + tot:
                        sel = i
                    tot += like[i]
            if sel == -1:
                break
            nx_ = cx + MOVES[sel][0]
            ny_ = cy + MOVES[sel][1]
            if not (3 <= nx_ <= nfx - 3 and 3 <= ny_ <= nfy - 3 and like[sel] > 0):
                break
            cx, cy = nx_, ny_
            d = _norm2(d * F(0.9) + dirs[sel] * F(0.1))
            curves += 1
            self.flags[cx, cy] |= flag
            self.curve_no[cx, cy] = curves
            self.river_dir[cx, cy] = d
            depth = min(depth, self.z[cx, cy])
            if curves == 100000 or at_end:
                break
        return depth

    def expand_river(self, pas, src, dst):
        nfx, nfy = self.nf
        dirs = [2, 4, 5, 6] if pas == 1 else list(range(8))
        mod = np.zeros(self.z.shape, bool)
        for y in range(nfy + 1):
            for x in range(nfx + 1):
                acc = np.zeros(2, F)
                n = 0
                for i in dirs:
                    px_, py_ = x + MOVES[i][0], y + MOVES[i][1]
                    if 0 <= px_ <= nfx and 0 <= py_ <= nfy and self.flags[px_, py_] & src:
                        n += 1
                        acc += self.river_dir[px_, py_]
                if n:
                    mod[x, y] = True
                    self.river_dir[x, y] = _norm2(acc / F(n))
        if dst:
            self.flags[mod] |= dst

    def smooth_river_height(self, terrain_type, factor):
        nfx, nfy = self.nf
        flag = 1 << terrain_type
        for y in range(nfy + 1):
            for x in range(nfx + 1):
                if self.flags[x, y] & terrain_type:  # (sic) the original tests the type, not the flag
                    continue
                kind, h = 0, None
                for i in range(8):
                    nx_, ny_ = x + MOVES[i][0], y + MOVES[i][1]
                    if 0 <= nx_ <= nfx and 0 <= ny_ <= nfy and self.flags[nx_, ny_] & flag:
                        t = MOVE_DIST[i]
                        if t == 2 or (t == 1 and kind == 0):
                            kind = t
                        h = self.z[nx_, ny_]
                if kind:
                    f = factor * (F(0.7) if kind == 1 else F(1))
                    self.z[x, y] += (h - self.z[x, y]) * f

    # ---- smoothing, normals, layers --------------------------------------------------------------
    def smooth_height(self):
        r = self.r
        nfx, nfy = self.nf
        z = self.z
        for y in range(nfy + 1):
            y0, y1 = max(y - 1, 0), min(y + 1, nfy)
            for x in range(nfx + 1):
                x0, x1 = max(x - 1, 0), min(x + 1, nfx)
                block = z[x0:x1 + 1, y0:y1 + 1]
                # same summation order as the original: the vertex itself, then the 8 moves
                s = z[x, y]
                for dx, dy in MOVES[:8]:
                    if x0 <= x + dx <= x1 and y0 <= y + dy <= y1:
                        s = s + z[x + dx, y + dy]
                diff = min(max(s / F(block.size) - z[x, y], F(-10)), F(2))
                z[x, y] = z[x, y] + r.randf(0.2, 0.6) * diff

    def face_tris(self, orient):
        """Corner offsets of the two triangles of a face (getVerticesForFace)."""
        if orient:
            return (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1)))
        return (((1, 0), (0, 1), (0, 0)), ((1, 0), (1, 1), (0, 1)))

    def compute_normals(self):
        nfx, nfy = self.nf
        P = np.stack([self.px, self.py, self.z], -1)
        vn = np.zeros(P.shape, F)
        for o in (0, 1):
            sel = self.orient == o
            if not sel.any():
                continue
            fx, fy = np.nonzero(sel)
            for tri in self.face_tris(o):
                a, b, c = (P[fx + dx, fy + dy] for dx, dy in tri)
                n = np.cross(b - a, c - a).astype(F)
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), F(1e-12)).astype(F)
                for dx, dy in tri:
                    np.add.at(vn, (fx + dx, fy + dy), n)
        vn /= np.maximum(np.linalg.norm(vn, axis=-1, keepdims=True), F(1e-12)).astype(F)
        self.vnormal = vn

    def compute_vertex_layer_intensities(self):
        nfx, nfy = self.nf
        self.li = np.zeros(self.z.shape + (NUM_LAYERS,), F)
        self.li[..., TLT_ROCK] = 1
        earth = F(1) - np.clip(((F(1) - self.vnormal[..., 2]) - self.barrenness) * F(12), F(0), F(1))
        earth = np.where(self.z <= F(10000), earth, F(0))
        self.li[..., TLT_EARTH] = earth
        if self.has_green:
            gx, gy = np.meshgrid(np.arange(nfx + 1), np.arange(nfy + 1), indexing="ij")
            n = perlin_octave(15.0, 0.6, 3, gx.astype(F), gy.astype(F), np.zeros(gx.shape, F))
            inten = np.clip((n[0] + n[1] + n[2]) * F(4.5) + F(0.7), F(0), F(1))
            self.li[..., TLT_GREEN] = earth * inten
            self.li[..., TLT_EARTH] = np.where(inten > F(0.99), F(0), earth)
        if self.place_river:
            self.li[..., TLT_RIVERBED] = np.where(self.z < 0, F(1), self.li[..., TLT_RIVERBED])

    def select_face_orientation(self):
        nfx, nfy = self.nf
        lay = np.zeros(self.z.shape, np.int64)
        for j in range(1, NUM_LAYERS):
            lay = np.where(self.li[..., j] > F(0.4), j, lay)
        P = np.stack([self.px, self.py, self.z], -1)
        for y in range(nfy):
            for x in range(nfx):
                l0, l1, l2, l3 = lay[x, y], lay[x + 1, y], lay[x + 1, y + 1], lay[x, y + 1]
                inv = -1
                if l1 != l0 and l3 != l0:
                    inv = 0
                if l2 != l1 and l0 != l1:
                    inv = 1
                if l3 != l2 and l1 != l2:
                    inv = 2
                if l0 == l3 or l2 == l3:
                    if inv == -1:
                        ur = P[x + 1, y + 1] - P[x, y]
                        rt = P[x + 1, y] - P[x, y]
                        up = P[x, y + 1] - P[x, y]
                        o = 0 if float(np.dot(ur, np.cross(rt, up))) > 0 else 1
                    else:
                        o = 0 if inv in (0, 2) else 1
                else:
                    o = 1
                self.orient[x, y] = o

    def roughen_rock_vertices(self):
        r = self.r
        nfx, nfy = self.nf
        rough = (self.li[..., TLT_GREEN] + self.li[..., TLT_EARTH]) < F(0.5)
        for y in range(nfy + 1):
            for x in range(nfx + 1):
                if rough[x, y]:
                    inc = r.randf(-0.5, 0.5) * (F(1) - self.li[x, y, TLT_EARTH]) * self.detail * F(0.7)
                    self.z[x, y] += inc

    # ---- scene file -----------------------------------------------------------------------------
    def apply_sco(self, path, mode="auto"):
        """Painted ground elevation of a .sco (layer ground_elevation). Returns what was applied."""
        layers = read_ground_layers(path)
        if "ground_elevation" not in layers:
            return None
        w, h, vals = layers["ground_elevation"]
        if (w, h) != (self.nf[0] + 1, self.nf[1] + 1):
            raise ValueError(f"elevation layer {w}x{h} does not match terrain {self.nf[0] + 1}x{self.nf[1] + 1}")
        grid = np.asarray(vals, F).reshape(h, w).T  # [x, y]
        self.elevation = grid
        self.z = self.z + grid
        return "added"

    def height(self, x, y):
        """Terrain height at world positions, interpolated on the game's triangles."""
        x = np.asarray(x, np.float64)
        y = np.asarray(y, np.float64)
        d = float(self.detail)
        fx = np.clip(x / d, 0, self.nf[0] - 1e-6)
        fy = np.clip(y / d, 0, self.nf[1] - 1e-6)
        ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
        u, v = fx - ix, fy - iy
        z = self.z.astype(np.float64)
        z00, z10, z11, z01 = z[ix, iy], z[ix + 1, iy], z[ix + 1, iy + 1], z[ix, iy + 1]
        o = self.orient[np.minimum(ix, self.nf[0] - 1), np.minimum(iy, self.nf[1] - 1)]
        # orientation 1: diagonal (0,0)-(1,1); orientation 0: diagonal (1,0)-(0,1)
        h1 = np.where(u >= v, z00 + u * (z10 - z00) + v * (z11 - z10), z00 + v * (z01 - z00) + u * (z11 - z01))
        h0 = np.where(u + v <= 1, z00 + u * (z10 - z00) + v * (z01 - z00),
                      z11 + (1 - u) * (z01 - z11) + (1 - v) * (z10 - z11))
        return np.where(o == 1, h1, h0)


def _norm2(v):
    ln = F(math.sqrt(float(v[0] * v[0] + v[1] * v[1])))
    if ln <= 0:
        return np.array([0, 1], F)
    return (v / ln).astype(F)


def read_ground_layers(path):
    """{layer name: (width, height, values)} of the ground paint section of a .sco (after the AI mesh)."""
    if HERE not in sys.path:
        sys.path.insert(1, HERE)
    from sco_replace import read_sco   # here, so the generator itself needs no BRF readers
    with open(path, "rb") as fh:
        d = fh.read()
    tail = read_sco(d)[2]
    if len(tail) < 8:
        return {}
    size, = struct.unpack_from("<I", tail, 0)
    o = 4 + size
    if o + 20 > len(tail):
        return {}
    magic, _, nlay, w, h = struct.unpack_from("<IIIII", tail, o)
    if magic != 0xFF4AD1A6:
        return {}
    o += 20
    res = {}
    for _ in range(nlay):
        idx, ln = struct.unpack_from("<iI", tail, o)
        o += 8
        name = tail[o:o + ln].decode("latin-1")
        o += ln
        enabled, = struct.unpack_from("<I", tail, o)
        o += 4
        if not enabled:
            continue
        kind = "f" if name == "ground_elevation" else ("I" if name == "ground_leveling" else "B")
        size_ = 4 if kind in "fI" else 1
        vals, left = [], w * h
        while left > 0:
            rle, = struct.unpack_from("<I", tail, o)
            o += 4
            vals += [0] * rle
            left -= rle
            if left <= 0:
                break
            n, = struct.unpack_from("<I", tail, o)
            o += 4
            vals += list(struct.unpack_from(f"<{n}{kind}", tail, o))
            o += n * size_
            left -= n
        res[name] = (w, h, vals[:w * h])
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    t = Terrain(args[0])
    if "--sco" in args:
        print("elevation:", t.apply_sco(args[args.index("--sco") + 1]))
    print(f"terrain {t.nf[0]} x {t.nf[1]} faces of {t.detail} m, region {t.region}, "
          f"hill height {t.hill_height}, ruggedness {t.ruggedness}, river {t.place_river}")
    print(f"heights {t.z.min():.2f} .. {t.z.max():.2f}")
