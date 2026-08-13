"""Explicit privacy-first frame composition boundary."""
from mask import cover_secondary_faces, render_face_mask

def sanitize_and_render(raw, primary, faces, asset, effects, config, decorative=True):
    """Copy raw input, apply mandatory privacy, then optional AR effects."""
    safe=raw.copy()
    cover_secondary_faces(safe,faces,primary)
    render_face_mask(safe,primary,asset,config.mask_scale,config.mask_x_offset,config.mask_y_offset,decorative)
    if effects: effects.render(safe)
    return safe
