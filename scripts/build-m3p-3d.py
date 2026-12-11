from pathlib import Path
from collections import deque
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / "assets" / "m3p"
ASSET.mkdir(parents=True, exist_ok=True)

def font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
    ]
    for item in candidates:
        if Path(item).exists():
            return ImageFont.truetype(item, size)
    return ImageFont.load_default()

def gig_logo(draw, x, y, scale=1):
    # Original GIGANET mark: cyan/electric-blue geometric spark + exact wordmark.
    s = scale
    draw.polygon([(x, y+11*s), (x+8*s, y), (x+7*s, y+8*s),
                  (x+16*s, y+8*s), (x+6*s, y+21*s),
                  (x+8*s, y+12*s)], fill=(39, 207, 235))
    draw.text((x+21*s, y+1*s), "GIGANET", font=font(int(14*s)), fill=(7, 25, 42))

def replace_front_badge():
    path = ASSET / "m3p-front.jpg"
    im = Image.open(path).convert("RGB")
    draw = ImageDraw.Draw(im)
    # The supplied Paystar.market label sits on a plain white studio background.
    draw.rounded_rectangle((199, 10, 321, 46), radius=7, fill=(250, 251, 252),
                           outline=(220, 229, 235), width=1)
    gig_logo(draw, 210, 17, 1)
    im.save(path, quality=94, optimize=True)

def replace_side_badge(filename):
    path = ASSET / filename
    im = Image.open(path).convert("RGB")
    draw = ImageDraw.Draw(im)
    # Remove the PayStar logo in the lower-left white margin, without touching the device.
    draw.rectangle((8, 455, 205, 516), fill=(255, 255, 255))
    gig_logo(draw, 20, 472, 1.35)
    im.save(path, quality=94, optimize=True)

replace_front_badge()
replace_side_badge("m3p-side-left.jpg")
replace_side_badge("m3p-side-right.jpg")
replace_side_badge("m3p-battery-compartment.jpg")
replace_side_badge("m3p-battery-installed.jpg")
replace_side_badge("m3p-battery-removed.jpg")

def remove_connected_white_background(image):
    rgba = image.convert("RGBA")
    arr = np.array(rgba)
    rgb = arr[:, :, :3]
    h, w = rgb.shape[:2]
    # Flood-fill only near-white pixels connected to the image border.
    candidate = np.min(rgb, axis=2) > 238
    seen = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if candidate[0, x]: q.append((0, x)); seen[0, x] = True
        if candidate[h-1, x] and not seen[h-1, x]: q.append((h-1, x)); seen[h-1, x] = True
    for y in range(h):
        if candidate[y, 0] and not seen[y, 0]: q.append((y, 0)); seen[y, 0] = True
        if candidate[y, w-1] and not seen[y, w-1]: q.append((y, w-1)); seen[y, w-1] = True
    while q:
        y, x = q.popleft()
        for yy, xx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0 <= yy < h and 0 <= xx < w and candidate[yy,xx] and not seen[yy,xx]:
                seen[yy,xx] = True
                q.append((yy,xx))
    arr[seen, 3] = 0
    # Slightly soften the alpha edge for cleaner texture cutouts.
    alpha = Image.fromarray(arr[:, :, 3]).filter(ImageFilter.GaussianBlur(0.6))
    arr[:, :, 3] = np.array(alpha)
    cut = Image.fromarray(arr)
    bbox = cut.getbbox()
    return cut.crop(bbox) if bbox else cut

def textured_plane(name, image_path, width, height, axis="front", offset=0.0, flip=False):
    im = remove_connected_white_background(Image.open(image_path))
    # Preserve the complete photographed silhouette and fit it to the plane.
    material = trimesh.visual.material.PBRMaterial(
        name=name, baseColorTexture=im, metallicFactor=0.12,
        roughnessFactor=0.58, alphaMode="BLEND", doubleSided=True
    )
    if axis == "front":
        verts = [[-width/2,-height/2,offset],[width/2,-height/2,offset],
                 [width/2,height/2,offset],[-width/2,height/2,offset]]
    elif axis == "left":
        verts = [[offset,-height/2,-width/2],[offset,-height/2,width/2],
                 [offset,height/2,width/2],[offset,height/2,-width/2]]
    elif axis == "right":
        verts = [[offset,-height/2,width/2],[offset,-height/2,-width/2],
                 [offset,height/2,-width/2],[offset,height/2,width/2]]
    uv = [[0,0],[1,0],[1,1],[0,1]]
    mesh = trimesh.Trimesh(vertices=verts, faces=[[0,1,2],[0,2,3]], process=False)
    mesh.visual = trimesh.visual.texture.TextureVisuals(uv=np.array(uv), material=material)
    return mesh

# Photo-based composite housing. The front and both side photographs are mapped
# to separate faces; a neutral structural core gives the asset real 3D volume.
body = trimesh.creation.box(extents=[0.70, 1.42, 0.27])
body.visual = trimesh.visual.ColorVisuals(
    mesh=body, face_colors=[(92, 104, 113, 255)] * len(body.faces)
)
scene = trimesh.Scene()
scene.add_geometry(body, node_name="M3P_structural_core")
scene.add_geometry(textured_plane("M3P_front_photo", ASSET/"m3p-front.jpg", 0.70, 1.42, "front", 0.139), node_name="M3P_front")
scene.add_geometry(textured_plane("M3P_left_side_photo", ASSET/"m3p-side-left.jpg", 0.27, 1.42, "left", -0.356), node_name="M3P_left_side")
scene.add_geometry(textured_plane("M3P_right_side_photo", ASSET/"m3p-side-right.jpg", 0.27, 1.42, "right", 0.356), node_name="M3P_right_side")

# A restrained rear panel makes the model inspectable from every angle.
rear = trimesh.creation.box(extents=[0.50, 0.92, 0.008])
rear.apply_translation([0, 0, -0.142])
rear.visual.face_colors = [32, 48, 61, 255]
scene.add_geometry(rear, node_name="M3P_rear_panel")

out = ASSET / "m3p-photo-based-3d.glb"
scene.export(out, file_type="glb")
print("Generated", out, "bytes:", out.stat().st_size)
print("Updated GIGANET branding in front and side photographs.")

# Rebuild after adding scipy to the runner dependencies.

# Branding cleanup rebuild trigger.
