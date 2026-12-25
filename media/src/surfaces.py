"""Surfaces with small stains, grain and wear, shared by the Blender pictures."""
import bpy


def mat(name, color, metal=0.0, rough=0.5, rvar=0.0, rscale=3.0, cvar=0.0, cscale=1.0, bump=0.0, bscale=60.0,
        stretch=(1, 1, 1), island=0.0, bevel=0.0, milky=0.0):
    """One surface. rvar/cvar: patches of roughness and tone. bump: fine grain. island: tone change from part to part.
    milky: how much light goes a little way in, as in plastic."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if milky:
        b.inputs["Subsurface Weight"].default_value = milky
        b.inputs["Subsurface Radius"].default_value = (0.012, 0.012, 0.012)
        b.inputs["Subsurface Scale"].default_value = 1.0
    new, link = nt.nodes.new, nt.links.new
    tc, mp, info = new("ShaderNodeTexCoord"), new("ShaderNodeMapping"), new("ShaderNodeObjectInfo")
    mp.inputs["Scale"].default_value = stretch
    link(tc.outputs["Object"], mp.inputs[0])

    def noise(scale, detail=6):
        n = new("ShaderNodeTexNoise")
        n.noise_dimensions = "4D"
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        link(mp.outputs[0], n.inputs["Vector"])
        w = new("ShaderNodeMath")
        w.operation = "MULTIPLY"
        w.inputs[1].default_value = 90.0
        link(info.outputs["Random"], w.inputs[0])
        link(w.outputs[0], n.inputs["W"])
        return n.outputs[0]

    def span(v, lo, hi, a=0.32, c=0.68):
        r = new("ShaderNodeMapRange")
        for i, x in enumerate((a, c, lo, hi)):
            r.inputs[i + 1].default_value = x
        link(v, r.inputs[0])
        return r.outputs[0]

    if rvar:
        link(span(noise(rscale), max(0.03, rough - rvar), min(1, rough + rvar)), b.inputs["Roughness"])
    if cvar or island:
        hsv = new("ShaderNodeHueSaturation")
        hsv.inputs["Color"].default_value = (*color, 1)
        v = span(noise(cscale), 1 - cvar, 1 + cvar)
        if island:
            geo, mul = new("ShaderNodeNewGeometry"), new("ShaderNodeMath")
            mul.operation = "MULTIPLY"
            link(span(geo.outputs["Random Per Island"], 1 - island, 1 + island, 0, 1), mul.inputs[0])
            link(v, mul.inputs[1])
            v = mul.outputs[0]
        link(v, hsv.inputs["Value"])
        link(hsv.outputs[0], b.inputs["Base Color"])
    last = None
    if bevel:
        bv = new("ShaderNodeBevel")
        bv.samples = 4
        bv.inputs["Radius"].default_value = bevel
        last = bv.outputs[0]
        link(last, b.inputs["Normal"])
    if bump:
        bp = new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.004
        link(noise(bscale, 8), bp.inputs["Height"])
        if last:
            link(last, bp.inputs["Normal"])
        link(bp.outputs[0], b.inputs["Normal"])
    return m


def panels(m, size, gap, depth, axis="xz", holes=0.0):
    """Joint lines between cast panels, and the holes the formwork ties leave."""
    nt = m.node_tree
    new, link = nt.nodes.new, nt.links.new
    b = nt.nodes["Principled BSDF"]
    tc, sp = new("ShaderNodeTexCoord"), new("ShaderNodeSeparateXYZ")
    link(tc.outputs["Object"], sp.inputs[0])

    def op(kind, a, c=0.0):
        n = new("ShaderNodeMath")
        n.operation = kind
        for i, v in enumerate((a, c)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    def edge(coord, pitch):                     # metres to the nearest joint
        return op("MULTIPLY", op("SUBTRACT", 0.5, op("ABSOLUTE", op("SUBTRACT", op("FRACT", op("DIVIDE", coord, pitch)), 0.5))), pitch)

    u, v = (sp.outputs["XYZ".index(a.upper())] for a in axis)
    eu, ev = edge(u, size[0]), edge(v, size[1])
    line = op("LESS_THAN", op("MINIMUM", eu, ev), gap)
    if holes:
        hu, hv = op("SUBTRACT", eu, size[0] * 0.22), op("SUBTRACT", ev, size[1] * 0.25)
        d = op("SQRT", op("ADD", op("MULTIPLY", hu, hu), op("MULTIPLY", hv, hv)))
        line = op("MAXIMUM", line, op("LESS_THAN", d, holes))
    old = b.inputs["Base Color"].links
    mix = new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    link(op("MULTIPLY", line, depth), mix.inputs[0])
    if old:
        link(old[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = b.inputs["Base Color"].default_value
    mix.inputs[7].default_value = (0.12, 0.12, 0.12, 1)
    link(mix.outputs[2], b.inputs["Base Color"])
    return m


class Graph:
    """Short names for wiring up a material."""

    def __init__(self, name, rough=0.5):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.bsdf = self.nt.nodes["Principled BSDF"].inputs
        self.bsdf["Roughness"].default_value = rough
        self.here = self.node("TexCoord", out="Object")

    def put(self, v, socket):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, socket)
        else:
            socket.default_value = v

    def node(self, kind, inputs=(), out=0, **settings):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for k, v in settings.items():
            setattr(n, k, v)
        for k, v in inputs.items() if isinstance(inputs, dict) else enumerate(inputs):
            self.put(v, n.inputs[k])
        return n.outputs[out]

    def mix(self, *parts):
        """Sum of (value, share) pairs."""
        total = 0.0
        for v, share in parts:
            total = self.node("Math", (v, share, total), operation="MULTIPLY_ADD")
        return total

    def noise(self, where, scale, detail=6, rough=0.55, twist=0.0):
        return self.node("TexNoise", {"Vector": where, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": twist})

    def ramp(self, v, low, dark, high, light):
        c = self.node("ValToRGB", (v,))
        for e, p, rgb in zip(c.node.color_ramp.elements, (low, high), (dark, light)):
            e.position, e.color = p, (*rgb, 1)
        return c

    def bump(self, height, strength, depth):
        self.put(self.node("Bump", {"Strength": strength, "Distance": depth, "Height": height}), self.bsdf["Normal"])


def concrete(name, dark, light, rough=0.5):
    """A trowelled floor: broad clouds, small stains and a fine grain."""
    g = Graph(name, rough)
    big, mid, fine = g.noise(g.here, 1.1, 7, 0.62, 0.4), g.noise(g.here, 9, 8, 0.7), g.noise(g.here, 160, 4, 0.6)
    g.put(g.ramp(g.mix((big, 0.55), (mid, 0.33), (fine, 0.12)), 0.36, dark, 0.66, light), g.bsdf["Base Color"])
    g.put(g.node("MapRange", (big, 0.35, 0.65, rough - 0.2, rough + 0.15)), g.bsdf["Roughness"])
    g.bump(g.mix((mid, 0.6), (fine, 1.0)), 0.25, 0.0012)
    return g.m


def blockwall(name, color, along):
    """Painted concrete block, 40 x 20 cm, on a wall that runs along x (0) or y (1)."""
    g = Graph(name, 0.6)
    xyz = g.node("SeparateXYZ", (g.here,)).node.outputs
    tone = lambda k: (*(c * k for c in color), 1)
    brick = g.node("TexBrick", {
        "Vector": g.node("CombineXYZ", (xyz[along], xyz[2])), "Scale": 1.0, "Mortar Size": 0.0052, "Mortar Smooth": 0.65,
        "Brick Width": 0.4, "Row Height": 0.2, "Color1": tone(1), "Color2": tone(0.93), "Mortar": tone(0.8)}).node.outputs
    g.put(brick["Color"], g.bsdf["Base Color"])
    g.bump(g.mix((brick["Fac"], -1.0), (g.noise(g.here, 130, 5, 0.7), 0.22), (g.noise(g.here, 24, 4, 0.6), 0.1)), 0.75, 0.006)
    return g.m


def wood(name, dark, light, rough=0.45, along=0, close=False):
    """Planed boards with the grain along one axis. close: finer grain, for a board near the camera."""
    g = Graph(name, rough)
    pull = lambda across, length: g.node("Mapping", {"Vector": g.here, "Scale": [length if a == along else across for a in range(3)]})
    if close:
        grain, fine, part, low, high = g.noise(pull(38, 1.1), 2.2, 6, 0.6, 0.7), g.noise(pull(420, 7), 1.6, 4), 0.7, 0.30, 0.64
    else:
        grain, fine, part, low, high = g.noise(pull(14, 0.9), 2.2, 8, 0.62, 1.6), g.noise(pull(160, 5), 1.6, 4), 0.78, 0.34, 0.62
    g.put(g.ramp(g.mix((grain, part), (fine, 1 - part)), low, dark, high, light), g.bsdf["Base Color"])
    g.put(g.node("MapRange", (grain, 0.0, 1.0, rough + 0.12, rough - 0.1)), g.bsdf["Roughness"])
    g.bump(fine, 0.18, 0.0006)
    return g.m
