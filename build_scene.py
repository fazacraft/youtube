"""Build the Für Elise staircase: a ball bounces down one floating tread per melody note.

Mono-stringer staircase (single spine, separate rounded treads) floating in space. The
melody repeats every N.LOOP_FRAMES frames and the staircase repeats with it, so the
camera ends exactly one repetition lower than it started and the video loops seamlessly.

Run: blender --background --factory-startup --python build_scene.py
The song comes from the SONG env var (see notes.py / songs/). Writes <song>_stairs.blend
next to this file; its render settings produce transparent frames_<song>/f_####.png and
run.sh renders the space backdrop separately and composites it.
"""
import bisect
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import notes as N  # noqa: E402

TREAD = 1.0             # horizontal spacing between treads (y)
RISE = 0.62             # vertical spacing between treads (z)
PLANK_DEPTH = 0.82      # tread depth; the rest of TREAD is open air
THICK = 0.12            # tread thickness
WIDTH = 2.6
CORNER_R = 0.22
BEAM = 0.24             # spine cross-section
BEAM_DROP = 0.36        # spine top below a tread's underside, at the tread centre
BALL_R = 0.34
DIP = 0.045             # how far a tread gives under the ball
LABEL_HALF = 0.34       # half-size of the ad label projected onto the ball
AD_LABEL = os.path.join(HERE, "assets", "ad_label.png")

FOLLOW_OFFSET = Vector((1.3, -7.0, 2.3))    # camera relative to the ball
FOLLOW_LOOK = Vector((0.0, 0.3, -0.25))

PER_LOOP = len(N.MELODY)                    # treads per repetition of the melody
EXTRA_BELOW = 16                            # treads of the next pass visible near the end
VISIBLE_ABOVE = 30                          # treads that must exist above the ball at frame 1
BAKE = range(-3, N.TOTAL_FRAMES + 4)        # keyed frames, a little past both ends for motion blur


def build_tread_list():
    """[g, midi, [contact frames]] per tread; g = 0 is this pass's first melody note.

    Besides its own note, a tread gets the song's in-place bounces (BOUNCE_STEPS) that
    fall while its note is still the latest one, e.g. on held notes.
    """
    out = []
    steps = [step for step, _ in N.MELODY]
    # enough passes that the staircase never visibly ends above or below, even for short loops
    above = math.ceil(VISIBLE_ABOVE / PER_LOOP)
    below = 1 + math.ceil(EXTRA_BELOW / PER_LOOP)
    for loop in range(-above, below + 1):
        base = loop * N.LOOP_STEPS
        for k, (step, midi) in enumerate(N.MELODY):
            g = loop * PER_LOOP + k
            if g > PER_LOOP + EXTRA_BELOW:
                continue
            nxt = steps[k + 1] if k + 1 < len(steps) else steps[0] + N.LOOP_STEPS
            frames = [N.frame_of(base + step)]
            # bounces until the next tread's note, also across the loop boundary
            for s in N.BOUNCE_STEPS:
                for t in (s, s + N.LOOP_STEPS):
                    if step < t < nxt:
                        frames.append(N.frame_of(base + t))
            out.append((g, midi, frames))
    return out


TREADS = build_tread_list()
EVENTS = sorted((f, g) for g, _, frames in TREADS for f in frames)   # every ball contact
EVENT_FRAMES = [f for f, _ in EVENTS]


def linear(hex_str):
    h = hex_str.lstrip("#")
    rgb = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        rgb.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*rgb, 1.0)


def principled(name, color, roughness=0.5):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nt.nodes.clear()
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    return mat, bsdf


def math_node(nt, op, a, b):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = op
    for socket, value in ((node.inputs[0], a), (node.inputs[1], b)):
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            nt.links.new(value, socket)
    return node.outputs[0]


def mesh_from_bmesh(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def box_mesh(name, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    return mesh_from_bmesh(name, bm)


def tread_mesh(name):
    """Rounded-rectangle plank centred on the origin."""
    w, d, r, seg = WIDTH / 2, PLANK_DEPTH / 2, CORNER_R, 8
    outline = []
    for cx, cy, a0 in ((w - r, d - r, 0), (-w + r, d - r, 90), (-w + r, -d + r, 180), (w - r, -d + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            outline.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    bm = bmesh.new()
    bottom = [bm.verts.new((x, y, -THICK / 2)) for x, y in outline]
    top = [bm.verts.new((x, y, THICK / 2)) for x, y in outline]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bottom[i], bottom[j], top[j], top[i])).smooth = True
    for edge in bm.edges:
        # keep the top/bottom rims crisp while the rounded sides shade smoothly
        if edge.verts[0].co.z == edge.verts[1].co.z:
            edge.smooth = False
    return mesh_from_bmesh(name, bm)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def step_top(g):
    """Centre of tread g's top surface; larger g is further down the staircase."""
    return Vector((0.0, -g * TREAD, -g * RISE))


def ball_rest(g):
    top = step_top(g)
    k = g % PER_LOOP
    return Vector((0.16 * math.sin(k * 1.9), top.y, top.z + BALL_R))


def hop_height(frames):
    # longer gaps between notes give higher, slower hops
    return 0.40 * (frames / N.HOP_REF) ** 1.4


def segment(frame):
    """(from contact, to contact, s): the hop the ball is on, s in [0, 1)."""
    i = bisect.bisect_right(EVENT_FRAMES, frame) - 1
    i = min(max(i, 0), len(EVENTS) - 2)
    (fa, ga), (fb, gb) = EVENTS[i], EVENTS[i + 1]
    return (fa, ga), (fb, gb), (frame - fa) / (fb - fa)


def progress(frame):
    """Continuous tread index along the staircase (for the camera)."""
    (_, ga), (_, gb), s = segment(frame)
    return ga + (gb - ga) * s


def ball_path(frame):
    """Ball centre (ignoring squash) at a frame."""
    (fa, ga), (fb, gb), s = segment(frame)
    pos = ball_rest(ga).lerp(ball_rest(gb), s)
    pos.z += 4 * hop_height(fb - fa) * s * (1 - s)
    return pos


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"


def build_world(scene):
    """Deep space for the camera (stars + faint nebula); a soft cool fill for lighting."""
    world = bpy.data.worlds.new("Space")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    direction = nodes.new("ShaderNodeTexCoord").outputs["Generated"]

    def star_layer(scale, radius, keep, gain):
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.voronoi_dimensions = "3D"
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = scale
        links.new(direction, vor.inputs["Vector"])
        falloff = nodes.new("ShaderNodeMapRange")
        falloff.inputs["From Min"].default_value = 0.0
        falloff.inputs["From Max"].default_value = radius
        falloff.inputs["To Min"].default_value = 1.0
        falloff.inputs["To Max"].default_value = 0.0
        links.new(vor.outputs["Distance"], falloff.inputs["Value"])
        rand = nodes.new("ShaderNodeSeparateColor")
        links.new(vor.outputs["Color"], rand.inputs["Color"])
        present = math_node(nt, "GREATER_THAN", rand.outputs["Red"], keep)
        star = math_node(nt, "MULTIPLY", falloff.outputs["Result"], present)
        star = math_node(nt, "MULTIPLY", star, rand.outputs["Green"])
        return math_node(nt, "MULTIPLY", star, gain)

    stars = math_node(nt, "ADD", star_layer(160, 0.11, 0.95, 8.0), star_layer(420, 0.14, 0.985, 3.0))

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.3
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    links.new(direction, noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.45, (0, 0, 0, 1)
    els[1].position, els[1].color = 0.80, linear("#123A5E")
    mid = els.new(0.64)
    mid.color = linear("#241446")
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    base = nodes.new("ShaderNodeRGB")
    base.outputs[0].default_value = linear("#03040A")
    nebula = nodes.new("ShaderNodeVectorMath")
    nebula.operation = "SCALE"
    nebula.inputs["Scale"].default_value = 0.9
    links.new(ramp.outputs["Color"], nebula.inputs[0])
    sky = nodes.new("ShaderNodeVectorMath")
    sky.operation = "ADD"
    links.new(nebula.outputs["Vector"], sky.inputs[0])
    links.new(base.outputs[0], sky.inputs[1])
    sky2 = nodes.new("ShaderNodeVectorMath")
    sky2.operation = "ADD"
    links.new(sky.outputs["Vector"], sky2.inputs[0])
    links.new(stars, sky2.inputs[1])
    backdrop = nodes.new("ShaderNodeBackground")
    links.new(sky2.outputs["Vector"], backdrop.inputs["Color"])

    fill = nodes.new("ShaderNodeBackground")
    fill.inputs["Color"].default_value = (0.28, 0.30, 0.46, 1.0)
    fill.inputs["Strength"].default_value = 0.8

    light_path = nodes.new("ShaderNodeLightPath")
    mix = nodes.new("ShaderNodeMixShader")
    out = nodes.new("ShaderNodeOutputWorld")
    links.new(light_path.outputs["Is Camera Ray"], mix.inputs["Fac"])
    links.new(fill.outputs["Background"], mix.inputs[1])
    links.new(backdrop.outputs["Background"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_stairs():
    font = bpy.data.fonts.load(N.FONT) if os.path.exists(N.FONT) else None
    steel, steel_bsdf = principled("Spine", linear("#4A505E"), 0.3)
    steel_bsdf.inputs["Metallic"].default_value = 0.8

    for g, midi, contacts in TREADS:
        top = step_top(g)
        color = linear(N.PALETTE[midi % 12])
        name = f"Tread{g + PER_LOOP:03d}"

        tread = link(bpy.data.objects.new(name, tread_mesh(name)))
        rest_z = top.z - THICK / 2
        tread.location = (top.x, top.y, rest_z)
        bevel = tread.modifiers.new("Bevel", "BEVEL")
        bevel.width = 0.015
        bevel.segments = 2
        bevel.limit_method = "ANGLE"

        mat, bsdf = principled(name, color, 0.42)
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.12
        bsdf.inputs["Emission Color"].default_value = color
        tread.data.materials.append(mat)

        # flash on every contact, then keep a faint glow so played notes read as "lit";
        # the tread also gives a little under the ball and springs back
        strength = bsdf.inputs["Emission Strength"]
        glow = [(contacts[0] - 1, 0.0)]
        dips = []
        for i, land in enumerate(contacts):
            nxt = contacts[i + 1] if i + 1 < len(contacts) else None
            peak = 1.0 if i == 0 else 0.8
            glow += [(land, peak), (land + 3, 0.6 * peak)]
            glow.append((nxt - 1, 0.35) if nxt else (land + 12, 0.22))
            dips += [(land - 1, 0.0), (land, -DIP), (land + 2, -0.45 * DIP), (land + 4, 0.25 * DIP), (land + 8, 0.0)]
        for frame, value in glow:
            strength.default_value = value
            strength.keyframe_insert("default_value", frame=frame)
        for frame, dz in dips:
            tread.location.z = rest_z + dz
            tread.keyframe_insert("location", index=2, frame=frame)
        tread.location.z = rest_z

        support = link(bpy.data.objects.new(f"Support{g + PER_LOOP:03d}", box_mesh("Support", 0.26, 0.26, BEAM_DROP + 0.1)))
        support.parent = tread
        support.location = (0.0, 0.0, -THICK / 2 - (BEAM_DROP + 0.1) / 2 + 0.02)
        support.data.materials.append(steel)

        # note name hangs in the open gap under the tread's front edge
        curve = bpy.data.curves.new(f"Label{g + PER_LOOP:03d}", type="FONT")
        curve.body = N.NAMES[midi % 12]
        if font:
            curve.font = font
        curve.offset = N.FONT_OFFSET
        curve.size = 0.40
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.extrude = 0.012
        label_mat, label_bsdf = principled(f"Label{g + PER_LOOP:03d}", color, 0.4)
        label_bsdf.inputs["Emission Color"].default_value = color
        label_bsdf.inputs["Emission Strength"].default_value = 1.6
        curve.materials.append(label_mat)
        label = link(bpy.data.objects.new(f"Label{g + PER_LOOP:03d}", curve))
        label.parent = tread
        label.location = (0.0, -PLANK_DEPTH / 2 + 0.02, THICK / 2 - (THICK + RISE) / 2)
        label.rotation_euler = (math.radians(90), 0.0, 0.0)

    # one straight spine under the tread centres, along the stair slope
    slope = math.atan2(RISE, TREAD)
    y_top = -TREADS[0][0] * TREAD + 0.5
    y_bottom = -TREADS[-1][0] * TREAD - 0.7
    drop = THICK + BEAM_DROP + (BEAM / 2) / math.cos(slope)
    centre_y = (y_top + y_bottom) / 2
    length = (y_top - y_bottom) / math.cos(slope)
    spine = link(bpy.data.objects.new("Spine", box_mesh("Spine", BEAM, length, BEAM)))
    spine.location = (0.0, centre_y, centre_y * RISE / TREAD - drop)
    spine.rotation_euler = (slope, 0.0, 0.0)
    spine.data.materials.append(steel)


def ball_material(projector):
    """Glowing pearl ball with the ad label projected onto the side facing the camera."""
    mat, bsdf = principled("BallAd", linear("#FFF6E8"), 0.2)
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.5
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links

    coords = nodes.new("ShaderNodeTexCoord")
    coords.object = projector
    mapping = nodes.new("ShaderNodeMapping")
    mapping.vector_type = "POINT"
    mapping.inputs["Location"].default_value = (0.5, 0.5, 0.0)
    mapping.inputs["Scale"].default_value = (1 / (2 * LABEL_HALF), 1 / (2 * LABEL_HALF), 1.0)
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(AD_LABEL)
    tex.extension = "CLIP"
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    local = nodes.new("ShaderNodeSeparateXYZ")
    links.new(coords.outputs["Object"], local.inputs["Vector"])
    front = math_node(nt, "GREATER_THAN", local.outputs["Z"], 0.0)
    ink = math_node(nt, "MULTIPLY", tex.outputs["Alpha"], front)

    mix = nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    col_in = [s for s in mix.inputs if s.type == "RGBA"]
    col_in[0].default_value = linear("#FFF6E8")
    col_in[1].default_value = linear("#1B1F4B")
    links.new(ink, mix.inputs["Factor"])
    links.new(next(s for s in mix.outputs if s.type == "RGBA"), bsdf.inputs["Base Color"])

    bsdf.inputs["Emission Color"].default_value = linear("#FFF1D6")
    paper = math_node(nt, "SUBTRACT", 1.0, ink)
    links.new(math_node(nt, "MULTIPLY", paper, 0.5), bsdf.inputs["Emission Strength"])
    return mat


def build_ball():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=BALL_R)
    for face in bm.faces:
        face.smooth = True
    me = mesh_from_bmesh("Ball", bm)
    ball = link(bpy.data.objects.new("Ball", me))

    # the label faces the camera; the ball does not spin, so it stays readable
    projector = link(bpy.data.objects.new("AdProjector", None))
    projector.parent = ball
    projector.rotation_mode = "QUATERNION"
    projector.rotation_quaternion = (FOLLOW_OFFSET + Vector((0, 0, 0.2))).normalized().to_track_quat("Z", "Y")
    me.materials.append(ball_material(projector))

    landings = set(EVENT_FRAMES)
    for f in BAKE:
        pos = ball_path(f)
        if f in landings:
            sz = 0.72
            pos.z -= BALL_R * (1 - sz) + DIP
        else:
            # stretch along the fall when moving fast
            speed = abs(ball_path(f + 1).z - ball_path(f - 1).z) / 2
            sz = 1.0 + min(0.12, speed * 0.35)
        sxy = 1 / math.sqrt(sz)
        ball.location = pos
        ball.scale = (sxy, sxy, sz)
        ball.keyframe_insert("location", frame=f)
        ball.keyframe_insert("scale", frame=f)


def build_camera(scene):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 35
    cam_data.sensor_fit = "AUTO"
    cam = link(bpy.data.objects.new("Camera", cam_data))
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (FOLLOW_LOOK - FOLLOW_OFFSET).to_track_quat("-Z", "Y")
    scene.camera = cam

    sigma, radius = 7.0, 21
    weights = [math.exp(-(i * i) / (2 * sigma * sigma)) for i in range(-radius, radius + 1)]
    total = sum(weights)
    for f in BAKE:
        # progress along the staircase, smoothed so the camera glides between hops
        p = sum(w * progress(f + i) for w, i in zip(weights, range(-radius, radius + 1))) / total
        target = Vector((0.0, -p * TREAD, -p * RISE + BALL_R + 0.2))
        cam.location = target + FOLLOW_OFFSET
        cam.keyframe_insert("location", frame=f)


def build_lights():
    key_data = bpy.data.lights.new("Key", "SUN")
    key_data.energy = 3.0
    key_data.angle = math.radians(9)
    key = link(bpy.data.objects.new("Key", key_data))
    key.rotation_euler = (math.radians(48), 0.0, math.radians(-28))

    # cool rim from behind the staircase, like light from a distant star
    rim_data = bpy.data.lights.new("Rim", "SUN")
    rim_data.energy = 2.2
    rim_data.color = (0.55, 0.62, 1.0)
    rim_data.angle = math.radians(4)
    rim = link(bpy.data.objects.new("Rim", rim_data))
    rim.rotation_euler = (math.radians(-58), 0.0, math.radians(20))


def setup_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = N.FPS
    scene.frame_start = 1
    scene.frame_end = N.TOTAL_FRAMES
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.2
    scene.render.film_transparent = True
    scene.eevee.taa_render_samples = 48
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = os.path.join(HERE, f"frames_{N.SLUG}", "f_####")
    vs = scene.view_settings
    try:
        vs.view_transform = "AgX"
        for look in ("AgX - Punchy", "Punchy"):
            try:
                vs.look = look
                break
            except TypeError:
                continue
    except TypeError:
        pass
    print("COLOR", vs.view_transform, vs.look)


def main():
    scene = bpy.context.scene
    clear_scene()
    build_world(scene)
    build_stairs()
    build_ball()
    build_camera(scene)
    build_lights()
    setup_render(scene)
    scene.frame_set(1)
    path = os.path.join(HERE, f"{N.SLUG}_stairs.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    loop_contacts = [f for f, g in EVENTS if 0 <= g < PER_LOOP]
    gaps = [b - a for a, b in zip(EVENT_FRAMES, EVENT_FRAMES[1:])]
    print("SAVED", path, "treads", len(TREADS), "loop frames", N.LOOP_FRAMES,
          "contacts", loop_contacts, "max gap", max(gaps), "max hop", round(hop_height(max(gaps)), 2))


main()
