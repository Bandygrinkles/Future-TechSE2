# Half-size copies of the game's Parts02 decal atlas's AO and alpha masks (assets/paint), for the decals' copy that doesn't
# take paint (tools/tesla/paint.py): the game's are 4096 px, and a mask texture is as big as its pictures.
#
#   blender --background --factory-startup --python tools/tesla/make_paint_maps.py -- [--sdk <Mod SDK folder>]
import bpy, os, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SDK = argv[argv.index("--sdk") + 1] if "--sdk" in argv else r"D:\SteamLibrary\steamapps\common\Space Engineers 2 - Mod SDK"
ATLAS = os.path.join(SDK, "GameData", "Vanilla", "Assets", "BlockMaterials", "Decals", "Atlases", "Stickers", "AtlasDecal_Parts02")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "paint")
SIZE = 2048
os.makedirs(OUT, exist_ok=True)
for kind in ("ao", "alphamask"):
    im = bpy.data.images.load(os.path.join(ATLAS, f"AtlasDecal_Parts02_{kind}.png"))
    im.scale(SIZE, SIZE)
    path = os.path.join(OUT, f"TeslaUnpaintedDecals_{kind}.png")
    im.filepath_raw = path
    im.file_format = "PNG"
    bpy.context.scene.render.image_settings.color_mode = "BW"
    im.save()
    print("PAINT_MAP", path, im.size[:])
