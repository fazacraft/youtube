"""Render only the space backdrop (no objects) to bg/b_####.png.

The camera never rotates, so one frame serves every song and every frame.
Run: blender --background fur_elise_stairs.blend --python render_backdrop.py --render-frame 1
"""
import os

import bpy

scene = bpy.context.scene
for obj in scene.objects:
    obj.hide_render = obj.type != "CAMERA"
scene.render.film_transparent = False
scene.render.use_motion_blur = False
scene.eevee.taa_render_samples = 16
scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = os.path.join(os.path.dirname(bpy.data.filepath), "bg", "b_####")
