"""Runs inside Blender (started by render_scene.py): blender -b -P view.py -- base out_prefix views.json
views: [{name, eye, at, fov or ortho, clip: [near, far], res, amb}]

Lights like the game does (calculate_point_lights_diffuse in mb_src.fx): per vertex, colour / distance squared,
no shadows. amb is the constant ambient light. The brightness is only roughly that of the engine."""
import bpy, json, sys, math, numpy as np
from mathutils import Matrix, Vector
base, out, vf = sys.argv[sys.argv.index("--") + 1:][:3]
D = json.load(open(base + ".json")); A = np.load(base + ".npz"); V = json.load(open(vf))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
mats = {}; AM = []; EM = []
LC = {"spr_light": (600, 435, 135), "spr_light_red": (340, 200, 60), "spr_light_night": (0, 0, 0)}
LP = [(np.array(l["pos"]), np.array(LC.get(l["name"], (340, 200, 60))) / 255 * l["s"]) for l in D["lights"]]
def material(k, inf):
    key = (inf["mat"],)
    if key in mats: return mats[key]
    m = bpy.data.materials.new(inf["mat"]); mats[key] = m
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    ca, cb, cr = [s for s in mul.inputs if s.type == "RGBA"][0], [s for s in mul.inputs if s.type == "RGBA"][1], [s for s in mul.outputs if s.type == "RGBA"][0]
    nt.links.new(vc.outputs[0], cb)
    alpha = None
    if inf["tex"]:
        try:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(inf["tex"], check_existing=True)
            nt.links.new(t.outputs[0], ca); alpha = t.outputs[1]
        except Exception as e: print("TEX", inf["tex"], e)
    nt.links.new(cr, d.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = .2; EM.append(em)
    lt = nt.nodes.new("ShaderNodeVertexColor"); lt.layer_name = "Lit"
    am = nt.nodes.new("ShaderNodeMix"); am.data_type = "RGBA"; am.blend_type = "ADD"; am.inputs[0].default_value = 1; am.clamp_result = False
    r = [x for x in am.inputs if x.type == "RGBA"]; nt.links.new(lt.outputs[0], r[0]); AM.append(r[1])
    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs[0].default_value = 1
    r2 = [x for x in m2.inputs if x.type == "RGBA"]; nt.links.new(cr, r2[0]); nt.links.new([x for x in am.outputs if x.type == "RGBA"][0], r2[1])
    nt.links.new([x for x in m2.outputs if x.type == "RGBA"][0], em.inputs[0]); em.inputs[1].default_value = 1
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    fl = inf["mflags"]
    blend = bool(fl & 0x100 ) or "alpha" in inf["mat"]
    fac = nt.nodes.new("ShaderNodeMath"); fac.operation = "MULTIPLY"
    geo = nt.nodes.new("ShaderNodeNewGeometry"); inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1
    nt.links.new(geo.outputs["Backfacing"], inv.inputs[1]); nt.links.new(inv.outputs[0], fac.inputs[0]); fac.inputs[1].default_value = 1
    if alpha is not None and (blend or fl & 0xF000 or inf["mflags"] & 0x700):
        a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; nt.links.new(alpha, a2.inputs[0]); nt.links.new(vc.outputs[1], a2.inputs[1])
        if inf["mat"] == "building_alpha":                    # painted shadows: the game blends in display space
            i1 = nt.nodes.new("ShaderNodeMath"); i1.operation = "SUBTRACT"; i1.inputs[0].default_value = 1; nt.links.new(a2.outputs[0], i1.inputs[1])
            pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2; nt.links.new(i1.outputs[0], pw.inputs[0])
            a2 = nt.nodes.new("ShaderNodeMath"); a2.operation = "SUBTRACT"; a2.inputs[0].default_value = 1; nt.links.new(pw.outputs[0], a2.inputs[1])
        nt.links.new(a2.outputs[0], fac.inputs[1])
    nt.links.new(fac.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0])
    return m
me = {}
for k, inf in D["meshes"].items():
    n = inf["n"]; P, T, UV, C, N = (A[f"{n}_{f}"] for f in ("pos", "tri", "uv", "col", "nor"))
    if not len(T): continue
    a = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if ((a * N[T[:, 0]]).sum(1) > 0).mean() < 0.5: T = T[:, ::-1]
    m = bpy.data.meshes.new(k); m.from_pydata(P.tolist(), [], T.tolist())
    li = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", li)
    u = m.uv_layers.new(name="uv"); u.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
    c = m.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    ca = np.stack([(C >> 16) & 255, (C >> 8) & 255, C & 255, C >> 24], 1).astype(np.float32) / 255
    c.data.foreach_set("color_srgb", ca[li].ravel())
    m.materials.append(material(k, inf)); me[k] = m
def lit(k, mw, neg):
    n = D["meshes"][k]["n"]; P, N = A[f"{n}_pos"], A[f"{n}_nor"]
    W = np.array(mw); wp = P @ W[:3, :3].T + W[:3, 3]; nn = N @ np.linalg.inv(W[:3, :3]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    c = np.zeros((len(P), 4), np.float32); c[:, 3] = 1
    for p, col in LP:
        d = p - wp; q = (d * d).sum(1); c[:, :3] += np.clip((nn * d).sum(1) / np.sqrt(q + 1e-9), 0, 1)[:, None] * col / (q[:, None] + 1e-6)
    m = me[k].copy(); li = np.empty(len(m.loops), np.int32); m.loops.foreach_get("vertex_index", li)
    a = m.color_attributes.new(name="Lit", type="FLOAT_COLOR", domain="CORNER"); a.data.foreach_set("color", np.minimum(c, 1.5)[li].ravel())
    return m
for s in D["insts"]:
    r, p, q = s["rot"], s["pos"], s["scale"]
    mw = Matrix(((r[0]*q[0], r[3]*q[1], r[6]*q[2], p[0]), (r[1]*q[0], r[4]*q[1], r[7]*q[2], p[1]), (r[2]*q[0], r[5]*q[1], r[8]*q[2], p[2]), (0, 0, 0, 1)))
    neg = q[0]*q[1]*q[2] < 0
    for k in s["subs"]:
        if k not in me: continue
        o = bpy.data.objects.new(f"{s['i']}_{s['name']}", lit(k, mw, neg)); sc.collection.objects.link(o); o.matrix_world = mw
def flat(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); nt.links.new(e.outputs[0], o.inputs[0]); return m
marks = []
mm = flat("entry", (0.1, .8, 1)); m0 = flat("entry0", (.1, 1, .1)); mp = flat("pass", (1, .1, .8))
def mark(pos, rot, mt, label, zz=.5):
    y = Vector(rot[3:6]); x = Vector(rot[0:3]); p = Vector(pos) + Vector((0, 0, zz))
    m = bpy.data.meshes.new("mk"); m.from_pydata([p - x*.18, p + x*.18, p + y*.55], [], [(0, 1, 2)]); m.materials.append(mt)
    o = bpy.data.objects.new("mk", m); sc.collection.objects.link(o); marks.append(o)
    c = bpy.data.curves.new("t", "FONT"); c.body = str(label); c.size = .4; c.materials.append(mt)
    o = bpy.data.objects.new("mt", c); o.location = p + Vector((.15, .15, .3)); sc.collection.objects.link(o); marks.append(o)
for e in D["entries"]: mark(e["pos"], e["rot"], m0 if e["e"] in (0, 7) else mm, e["e"])
for e in D["passages"]: mark(e["pos"], e["rot"], mp, f"P e{e['e']} m{e['m']}")
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = False; sc.cycles.transparent_max_bounces = 32; sc.cycles.max_bounces = 3
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU", e)
sc.view_settings.view_transform = "Standard"
for v in V:
    cam = bpy.data.cameras.new(v["name"]); o = bpy.data.objects.new(v["name"], cam); sc.collection.objects.link(o)
    eye, at = Vector(v["eye"]), Vector(v["at"]); o.location = eye
    dr = at - eye
    o.rotation_euler = dr.to_track_quat("-Z", "Y").to_euler() if abs(dr.normalized().z) < .999 else (0, 0, 0)
    if "ortho" in v: cam.type = "ORTHO"; cam.ortho_scale = v["ortho"]
    else: cam.angle = math.radians(v.get("fov", 75))
    cam.clip_start, cam.clip_end = v.get("clip", [.05, 200])
    for m in marks: m.hide_render = not v.get("marks", "ortho" in v)
    bg.inputs[0].default_value = (0, 0, 0, 1)
    for e in AM: e.default_value = (*([v.get("amb", .15)] * 3), 1)
    sc.render.resolution_x, sc.render.resolution_y = v.get("res", [1100, 750]); sc.camera = o
    sc.render.filepath = f"{out}_{v['name']}.png"; bpy.ops.render.render(write_still=True)
if "--save" in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=base + ".blend")
