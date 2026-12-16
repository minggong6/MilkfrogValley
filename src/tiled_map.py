"""Read the valley's finite orthogonal Tiled JSON maps into the game's Area model."""
import json
from pathlib import Path

from .settings import TILE


MAPS = Path(__file__).resolve().parents[1] / "data" / "maps"
ANCHORS = {"shop", "coop", "quest_board", "festival_stall",
           "restoration_board", "mist_gate", "mist_return"}


def _properties(obj):
    return {prop["name"]: prop["value"] for prop in obj.get("properties", [])}


def _tilesets(doc):
    tiles = {}
    for ref in doc["tilesets"]:
        source = ref["source"]
        if source not in ("valley.tsj", "buildings.tsj"):
            raise ValueError(f"Unknown tileset: {source}")
        sheet = json.loads((MAPS / source).read_text(encoding="utf-8"))
        for tile in sheet["tiles"]:
            tiles[ref["firstgid"] + tile["id"]] = _properties(tile)
    return tiles


def _objects(layer, area):
    for obj in layer["objects"]:
        coords = [obj[k] for k in ("x", "y", "width", "height")]
        if obj.get("rotation", 0) or any(n % TILE for n in coords):
            raise ValueError(f"{layer['name']} #{obj['id']} must align to the {TILE}px grid")
        x, y, w, h = (int(n // TILE) for n in coords)
        if "gid" in obj:
            y -= h  # Tiled tile objects use the bottom left as their origin.
        if min(x, y) < 0 or min(w, h) < 1 or x + w > area.w or y + h > area.h:
            raise ValueError(f"{layer['name']} #{obj['id']} outside {area.name}")
        yield obj, x, y, w, h


def _add_objects(area, layers, tiles):
    for obj, x, y, w, h in _objects(layers["Buildings"], area):
        info = tiles[obj["gid"] & 0x0FFFFFFF]
        wall = tuple(bytes.fromhex(info["wall"].lstrip("#")))
        roof = tuple(bytes.fromhex(info["roof"].lstrip("#")))
        area.buildings.append((x, y, w, h, wall, roof, info["label"]))
    for obj, x, y, _, _ in _objects(layers["Anchors"], area):
        if obj["name"] not in ANCHORS:
            raise ValueError(f"Unknown anchor: {obj['name']}")
        setattr(area, obj["name"], (x, y))
    for obj, x, y, _, _ in _objects(layers["Spawns"], area):
        if obj["name"] == "animal":
            area.animal_spawns.append((x, y))
        else:
            area.npc_spawns.append((obj["name"], x, y))
    for obj, x, y, _, _ in _objects(layers["Warps"], area):
        props = _properties(obj)
        if not all(type(props.get(k)) is int for k in ("spawnX", "spawnY")):
            raise ValueError(f"{area.name}: missing integer spawn coordinates at {(x, y)}")
        area.warps.append(dict(gx=x, gy=y, to=obj["name"],
                               spawn=(props["spawnX"], props["spawnY"])))
    for _, x, y, w, h in _objects(layers["NoRegrowth"], area):
        area.no_regrowth.update((i, j) for i in range(x, x + w) for j in range(y, y + h))


def load_area(name):
    from .world import Area, TILE_COLORS

    path = MAPS / f"{name}.tmj"
    doc = json.loads(path.read_text(encoding="utf-8"))
    if (doc["orientation"] != "orthogonal" or doc.get("infinite")
            or (doc["tilewidth"], doc["tileheight"]) != (TILE, TILE)):
        raise ValueError(f"{path.name} requires a finite orthogonal {TILE}px grid")
    layers = {layer["name"]: layer for layer in doc["layers"]}
    tiles = _tilesets(doc)
    w, h = doc["width"], doc["height"]
    for key in ("Ground", "Trees", "Props"):
        layer = layers[key]
        if (layer["width"], layer["height"]) != (w, h) or len(layer["data"]) != w * h:
            raise ValueError(f"{path.name}: invalid {key} layer dimensions")
    # Tile flips only change editor artwork. In-game sprites are seasonal.
    ground = [tiles[gid & 0x0FFFFFFF]["terrain"] for gid in layers["Ground"]["data"]]
    if not set(ground).issubset(TILE_COLORS):
        raise ValueError(f"{path.name}: invalid terrain code")
    area = Area(name, ["".join(ground[i:i + w]) for i in range(0, w * h, w)])
    area.lamps = []
    area.animal_spawns = []
    area.no_regrowth = set()
    _add_objects(area, layers, tiles)
    for index, gid in enumerate(layers["Props"]["data"]):
        if not gid:
            continue
        x, y = index % w, index // w
        info = tiles[gid & 0x0FFFFFFF]
        kind = info["kind"]
        area.props.append((kind, x, y))
        if kind == "lamp_post":
            area.lamps.append((x, y))
        if "anchor" in info:
            if info["anchor"] not in ANCHORS:
                raise ValueError(f"Unknown prop anchor: {info['anchor']}")
            setattr(area, info["anchor"], (x, y))
        area.solid_extra.update((x + dx, y) for dx in range(info.get("solidWidth", 0)))
    for index, gid in enumerate(layers["Trees"]["data"]):
        if gid:
            x, y = index % w, index // w
            if tiles[gid & 0x0FFFFFFF]["kind"] != "tree" or area.is_solid(x, y):
                raise ValueError(f"{path.name}: invalid tree at {(x, y)}")
            area.trees.add((x, y))
    return area
