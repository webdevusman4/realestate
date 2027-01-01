"""
Plants of the rooftop for the browser:  python plants.py LIT.blend OUT.npz
A plant of garden.py is made once and placed many times. Here every leaf becomes a kite of four corners (foot, left, right, tip); trunks, branches and the dark inside of a hedge stay triangles.
Also in the file: colours of the leaves, light of the sky on a leaf, direction and colour of the sun, and where every copy stands.
"""
import sys, os, json, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import numpy as np, bpy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SAME = lambda n: n.replace("hedge2", "hedge1").replace("hedge3", "hedge1").replace("turf2", "turf1").replace("turf3", "turf1").replace("turf10", "turf9")      # these differ only in the order of their leaves: one of each is enough

def get(col, what, dtype, n=1): a = np.empty(len(col) * n, dtype); col.foreach_get(what, a); return a.reshape(-1, n) if n > 1 else a

def colours(m):
    """two colours, colour of the light that shines through, share that shines through, shine, bark or not"""
    n = m.node_tree.nodes; r = next(x for x in n if x.type == "VALTORGB").color_ramp.elements; d = dict(name=m.name, dark=tuple(r[0].color[:3]), light=tuple(r[1].color[:3]), warm=(1, 1, 1), through=0.0, shine=0.0, bark=int("bark" in m.name)); amb = tuple(n["skylight"].inputs[7].default_value[:3]); t = next(x for x in n if x.type == "BSDF_TRANSLUCENT"); w = t.inputs["Color"].links[0].from_node; d["warm"] = tuple(w.inputs[7].default_value[:3])
    q = next(x for x in n if x.type == "MIX_SHADER" and any(l.from_node.type == "BSDF_TRANSLUCENT" for s in x.inputs for l in s.links)); d["through"] = q.inputs[0].default_value; f = [x for x in n if x.type == "FRESNEL"]
    if f: k = f[0].inputs["IOR"].default_value; d["shine"] = ((k - 1) / (k + 1)) ** 2
    return d, amb

def take_apart(me):
    nV, nP = len(me.vertices), len(me.polygons); co = get(me.vertices, "co", np.float32, 3); vi = get(me.loops, "vertex_index", np.int32); tot = get(me.polygons, "loop_total", np.int32); first = get(me.polygons, "loop_start", np.int32); mi = get(me.polygons, "material_index", np.int32); tone, sky = (get(me.attributes[k].data, "value", np.float32) for k in ("tone", "sky")); assert (tot == 4).all()
    q = vi.reshape(-1, 4); own = connected_components(coo_matrix((np.ones(3 * nP), (np.repeat(q[:, 0], 3), q[:, 1:].ravel())), shape=(nV, nV)), directed=False)[1]; v0 = np.full(own.max() + 1, nV); np.minimum.at(v0, own, np.arange(nV)); nv = np.bincount(own); face = own[q[:, 0]]; nf = np.bincount(face, minlength=len(nv)); f0 = np.full(len(nv), nP); np.minimum.at(f0, face, np.arange(nP)); K = []; leaf = np.zeros(len(nv), bool)
    for a, b, rule in ((9, 4, lambda v: (v[:, 1], (v[:, 3] - v[:, 4]) * 1.27 + v[:, 4], (v[:, 5] - v[:, 4]) * 1.27 + v[:, 4], v[:, 7])), (12, 6, lambda v: (v[:, 1], *((v[:, 3 + j] + v[:, 6 + j] - v[:, 4] - v[:, 7]) * 0.66 + (v[:, 4] + v[:, 7]) / 2 for j in (0, 2)), v[:, 10])), (6, 2, lambda v: ((v[:, 0] + v[:, 1]) / 2, (v[:, 3] - v[:, 2]) * 0.8 + (v[:, 2] + v[:, 3]) / 2, (v[:, 2] - v[:, 3]) * 0.8 + (v[:, 2] + v[:, 3]) / 2, (v[:, 4] + v[:, 5]) / 2))):
        c = np.nonzero((nv == a) & (nf == b))[0]
        if not len(c): continue
        v = co[v0[c][:, None] + np.arange(a)]; leaf[c] = True; K.append((np.stack(rule(v), 1), tone[f0[c]], np.stack([sky[f0[c] + j] for j in range(b)], 1).mean(1), mi[f0[c]]))
    k4, t, s, m = (np.concatenate(x) for x in zip(*K)); w = ~leaf[face]; f = q[w]; n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", n); n = n.reshape(-1, 4, 3)[w]; tri = lambda a: a[:, [0, 1, 2, 0, 2, 3]].reshape(-1, *a.shape[2:])
    return dict(K=k4, T=t, Y=s, I=m), dict(P=tri(co[f]), N=tri(n), T=np.repeat(tone[w], 6), Y=np.repeat(sky[w], 6), I=np.repeat(mi[w], 6)), float(((np.linalg.norm(np.cross(co[q[:, 1]] - co[q[:, 0]], co[q[:, 2]] - co[q[:, 0]]), axis=1) + np.linalg.norm(np.cross(co[q[:, 2]] - co[q[:, 0]], co[q[:, 3]] - co[q[:, 0]]), axis=1)) / 2)[~w].sum())

def main(lit, out):
    bpy.ops.wm.open_mainfile(filepath=lit); scn = bpy.context.scene; objs = [o for o in scn.objects if o.type == "MESH" and o.get("keep")]; names = sorted({SAME(o.data.name) for o in objs}); res, mats, plants = {}, [], []; amb = None
    for i, k in enumerate(names):
        me = bpy.data.meshes[k]; lf, wd, area = take_apart(me); ids = []
        for m in me.materials:
            d, amb = colours(m); j = next((a for a, x in enumerate(mats) if x["name"] == m.name), None); ids.append(len(mats) if j is None else j); j is None and mats.append(d)
        ids = np.array(ids); lf["I"], wd["I"] = ids[lf["I"]], ids[wd["I"]] if len(wd["I"]) else wd["I"].astype(int); q = lf["K"]; kite = (np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0]), axis=1) + np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 0]), axis=1)).sum() / 2
        c = (q[:, 1] + q[:, 2]) / 2; q[:, 1], q[:, 2] = c + (q[:, 1] - c) * area / kite, c + (q[:, 2] - c) * area / kite      # the same leaf area as in the film
        at = []
        for o in objs:
            if SAME(o.data.name) == k: l, r, s = o.matrix_world.decompose(); e = r.to_euler(); assert abs(e.x) + abs(e.y) < 1e-4; at.append((*l, math.degrees(e.z), *s))
        for q in "KTYI": res[f"{i}_leaf_{q}"] = lf[q]
        for q in "PNTYI": res[f"{i}_wood_{q}"] = wd[q]
        res[f"{i}_at"] = np.array(at, np.float32); plants.append(k); print(f"{k:20s} {len(lf['T']):6d} leaves, area {area:.2f} m2, {len(wd['T']) // 3:5d} triangles of wood, {len(at)} copies")
    s = next(o for o in scn.objects if o.type == "LIGHT" and o.data.type == "SUN"); d = s.matrix_world.to_3x3().col[2].normalized(); sun = dict(dir=[round(v, 6) for v in d], col=[round(s.data.energy * c, 5) for c in s.data.color]); print("sun", sun, "sky on leaves", amb); np.savez_compressed(out, meta=json.dumps(dict(plants=plants, mats=mats, amb=amb, sun=sun)), **res)

if __name__ == "__main__": main(*sys.argv[1:3])
