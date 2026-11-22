# -*- coding: utf-8 -*-
# The Forgotten Room - generator pokoju (Unreal Engine 5.x)
# Uruchom w edytorze: Tools (Narzedzia) > Execute Python Script > wybierz ten plik.
# Uzywa wbudowanych bryl /Engine/BasicShapes, wiec nie trzeba pobierac zadnych assetow.
# Wymagane wtyczki: Python Editor Script Plugin + Editor Scripting Utilities.

import unreal

MAP_DIR = "/Game/Maps"
MAP_NAME = "TheForgottenRoom"
MAP_PATH = MAP_DIR + "/" + MAP_NAME

errors = []


def log(msg):
    unreal.log("[ForgottenRoom] " + str(msg))


def fail(where, e):
    msg = "{}: {}".format(where, e)
    errors.append(msg)
    unreal.log_warning("[ForgottenRoom] BLAD -> " + msg)


# ----------------------------------------------------------------------------
# Pomocnicze funkcje
# ----------------------------------------------------------------------------

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
asset_lib = unreal.EditorAssetLibrary


def rot(pitch=0.0, yaw=0.0, roll=0.0):
    # WAZNE: unreal.Rotator(a, b, c) przyjmuje kolejnosc (roll, pitch, yaw),
    # dlatego zawsze podajemy argumenty z nazwami.
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def vec(t):
    return unreal.Vector(float(t[0]), float(t[1]), float(t[2]))


def enum_val(enum_cls, *names):
    for n in names:
        if enum_cls is not None and hasattr(enum_cls, n):
            return getattr(enum_cls, n)
    return None


def load_mesh(name):
    path = "/Engine/BasicShapes/{}.{}".format(name, name)
    mesh = asset_lib.load_asset(path)
    if not mesh:
        unreal.log_warning("[ForgottenRoom] Nie mozna zaladowac: " + path)
    return mesh


# ----------------------------------------------------------------------------
# Materialy (kolory). Edytuj tylko ta tabele, zeby zmienic wyglad pokoju.
# Kolor = (R, G, B) w zakresie 0.0 - 1.0.
# ----------------------------------------------------------------------------
MAT_DIR = "/Game/Materials"

COLORS = {
    "wall":      (0.12, 0.12, 0.11),   # brudny ciemny szary
    "floor":     (0.06, 0.06, 0.06),   # prawie czarny beton
    "ceiling":   (0.08, 0.08, 0.08),
    "wood":      (0.15, 0.08, 0.04),   # ciemne drewno
    "shelf":     (0.15, 0.08, 0.04),   # polka (zapasowy kolor, gdy brak tekstury)
    "door":      (0.10, 0.10, 0.12),   # zimny metal
    "metal":     (0.20, 0.20, 0.22),
    "screen":    (0.05, 0.45, 0.10),   # zielony ekran klawiatury
    "book":      (0.18, 0.05, 0.04),   # skorzana oprawa, ciemna czerwien
    "wax":       (0.75, 0.70, 0.55),
    "porcelain": (0.80, 0.76, 0.70),
    "rug":       (0.25, 0.03, 0.03),   # ciemna czerwien
    "canvas":    (0.20, 0.18, 0.12),
    "debris":    (0.10, 0.09, 0.08),
}

# Kolejnosc ma znaczenie: pierwsza pasujaca regula (po poczatku nazwy obiektu) wygrywa.
MATERIAL_RULES = [
    ("Floor debris", "debris"),
    ("Floor", "floor"),
    ("Ceiling", "ceiling"),
    ("Back wall", "wall"), ("Left wall", "wall"), ("Right wall", "wall"), ("Front wall", "wall"),
    ("Exit door", "door"), ("Door frame", "door"),
    ("Keypad screen", "screen"), ("Keypad", "metal"),
    ("Wardrobe handle", "metal"), ("Wardrobe", "wood"),
    ("Desk candle", "wax"), ("Desk", "wood"),
    ("Old book", "book"),
    ("Bookshelf", "shelf"), ("Shelf board", "shelf"), ("Side table", "wood"),
    ("Porcelain", "porcelain"),
    ("Old rug", "rug"),
    ("Picture frame", "wood"), ("Picture canvas", "canvas"),
]

MATERIALS = {}


def make_materials():
    """Tworzy Material Instance dla kazdego koloru, na bazie BasicShapeMaterial."""
    parent = asset_lib.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
    if not parent:
        unreal.log_warning("[ForgottenRoom] Brak BasicShapeMaterial - pokoj zostanie szary.")
        return
    asset_lib.make_directory(MAT_DIR)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    for key, rgb in COLORS.items():
        try:
            path = "{}/MI_{}".format(MAT_DIR, key)
            if asset_lib.does_asset_exist(path):
                mi = asset_lib.load_asset(path)
            else:
                mi = tools.create_asset("MI_" + key, MAT_DIR,
                                        unreal.MaterialInstanceConstant,
                                        unreal.MaterialInstanceConstantFactoryNew())
            mi.set_editor_property("parent", parent)
            unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
                mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
            asset_lib.save_asset(path, False)
            MATERIALS[key] = mi
        except Exception as e:
            fail("material '{}'".format(key), e)


def material_for(label):
    for prefix, key in MATERIAL_RULES:
        if label.startswith(prefix):
            return MATERIALS.get(key)
    return None


def spawn_actor(cls, loc, rotation=None):
    return actor_sub.spawn_actor_from_class(cls, vec(loc), rotation or rot())


def spawn_mesh(name, loc, scale, mesh=None, rotation=None):
    """Bryla o rozmiarze scale*100 cm. (loc = srodek bryly)"""
    try:
        actor = spawn_actor(unreal.StaticMeshActor, loc, rotation)
        comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        comp.set_static_mesh(mesh or CUBE)
        actor.set_actor_scale3d(vec(scale))
        actor.set_actor_label(name)
        m = material_for(name)
        if m:
            comp.set_material(0, m)
        return actor
    except Exception as e:
        fail("spawn_mesh '{}'".format(name), e)
        return None


def spawn_light(cls, name, loc, color, intensity, radius=700.0,
                rotation=None, cone=45.0):
    try:
        actor = spawn_actor(cls, loc, rotation)
        actor.set_actor_label(name)
        comp = actor.get_component_by_class(unreal.LightComponent)

        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        comp.set_editor_property("intensity", float(intensity))
        # LightColor w UE to FColor (0-255), a NIE LinearColor.
        rgb = [max(0, min(255, int(round(c * 255)))) for c in color]
        comp.set_editor_property("light_color", unreal.Color(rgb[0], rgb[1], rgb[2], 255))
        comp.set_editor_property("attenuation_radius", float(radius))
        if cls == unreal.SpotLight:
            comp.set_editor_property("outer_cone_angle", float(cone))
            comp.set_editor_property("inner_cone_angle", float(cone) * 0.65)
        return actor
    except Exception as e:
        fail("spawn_light '{}'".format(name), e)
        return None


def spawn_text(name, text, loc, size=24, color=(0.72, 0.68, 0.55), pitch=0.0, yaw=0.0):
    """Tekst jest czytelny od strony +X aktora, dlatego yaw obraca go w strone gracza."""
    try:
        actor = spawn_actor(unreal.TextRenderActor, loc, rot(pitch=pitch, yaw=yaw))
        actor.set_actor_label(name)
        comp = actor.get_component_by_class(unreal.TextRenderComponent)
        try:
            comp.set_editor_property("text", text)
        except Exception:
            comp.set_text(unreal.Text(text))
        comp.set_world_size(float(size))
        center = enum_val(getattr(unreal, "HorizTextAligment", None), "EHTA_CENTER", "CENTER")
        if center is not None:
            comp.set_horizontal_alignment(center)
        col = unreal.Color(int(color[0] * 255), int(color[1] * 255), int(color[2] * 255), 255)
        try:
            comp.set_text_render_color(col)
        except Exception:
            comp.set_editor_property("text_render_color", col)
        return actor
    except Exception as e:
        fail("spawn_text '{}'".format(name), e)
        return None


# ----------------------------------------------------------------------------
# Modele 3D z Fab (np. zegar). Skrypt sam szuka ich w /Game/Fab po fragmencie nazwy.
# ----------------------------------------------------------------------------
# Zegar: srodek tarczy na tylnej scianie, obok napisu "THREE HANDS. ONE TIME."
CLOCK_KEYWORD = "clock"          # fragment nazwy pliku modelu
CLOCK_POS_X = -190               # pozycja na scianie (cm)
CLOCK_POS_Z = 280                # wysokosc (cm)
CLOCK_DIAMETER = 60              # srednica tarczy (cm) - rozmiar dobierany automatycznie
CLOCK_YAW = 180                  # obrot wokol pionu: 180 = tarcza do pokoju; jesli zle, sprobuj 0 lub 90
CLOCK_PITCH = 0                  # jesli tarcza lezy plasko, sprobuj 90 lub -90
CLOCK_ROLL = 0


def find_fab_mesh(keyword, root="/Game/Fab"):
    # Szukamy w calej sciezce (nazwa folderu tez sie liczy) - modele z Fab maja
    # czesto bezuzyteczne nazwy plikow, np. "scene".
    kw = keyword.lower()
    for path in asset_lib.list_assets(root, True, False):
        name = path.split("/")[-1].lower()
        if kw in path.lower() and not name.startswith("t_"):
            asset = asset_lib.load_asset(path)
            if isinstance(asset, unreal.StaticMesh):
                log("Znaleziono model: " + path)
                return asset
    return None


def place_on_back_wall(label, mesh, x, z, diameter, pitch=0, yaw=-90, roll=0):
    """Wiesza model na tylnej scianie (wewnetrzna powierzchnia y=475), przodem do pokoju."""
    # 1) automatyczna skala wedlug rozmiaru modelu
    ext = mesh.get_bounds().box_extent
    biggest = 2.0 * max(ext.x, ext.y, ext.z)
    sc = diameter / biggest if biggest > 0 else 1.0
    actor = spawn_mesh(label, (x, 470, z), (sc, sc, sc), mesh=mesh,
                       rotation=rot(pitch=pitch, yaw=yaw, roll=roll))
    if actor is None:
        return None
    # 2) dosuniecie do sciany i wycentrowanie wedlug rzeczywistych wymiarow
    origin, extent = actor.get_actor_bounds(False)
    loc = actor.get_actor_location()
    new_loc = unreal.Vector(loc.x + (x - origin.x),
                            loc.y + (474.0 - (origin.y + extent.y)),
                            loc.z + (z - origin.z))
    actor.set_actor_location(new_loc, False, True)
    return actor


def lay_flat(mesh):
    """Dla plaskiego modelu (dywan) zwraca (pitch, roll, yaw), tak aby lezal plasko na podlodze
    i jego dluzszy bok biegl wzdluz osi Y pokoju (od drzwi do tylnej sciany).
    Najcienszy wymiar modelu zostaje 'gora'."""
    e = mesh.get_bounds().box_extent
    ex, ey, ez = float(e.x), float(e.y), float(e.z)
    if ez <= ex and ez <= ey:          # cienki w Z: juz lezy
        pitch, roll, sx, sy = 0.0, 0.0, ex, ey
    elif ey <= ex and ey <= ez:        # cienki w Y: obracamy wokol X
        pitch, roll, sx, sy = 0.0, 90.0, ex, ez
    else:                              # cienki w X: obracamy wokol Y
        pitch, roll, sx, sy = 90.0, 0.0, ez, ey
    yaw = 90.0 if sx > sy else 0.0     # dluzszy bok wzdluz Y
    return pitch, roll, yaw


def place_on_floor(label, mesh, x, y, length, yaw=0, base_z=0.0, pitch=0.0, roll=0.0):
    """Stawia model na powierzchni o wysokosci base_z (domyslnie podloga), wysrodkowany w (x, y).
    length = dluzszy bok w cm. Zwraca (aktor, wysokosc_gornej_krawedzi_w_cm)."""
    ext = mesh.get_bounds().box_extent
    biggest = 2.0 * max(ext.x, ext.y, ext.z)
    sc = length / biggest if biggest > 0 else 1.0
    actor = spawn_mesh(label, (x, y, base_z), (sc, sc, sc), mesh=mesh,
                       rotation=rot(pitch=pitch, yaw=yaw, roll=roll))
    if actor is None:
        return None, None
    origin, extent = actor.get_actor_bounds(False)
    loc = actor.get_actor_location()
    new_loc = unreal.Vector(loc.x + (x - origin.x),
                            loc.y + (y - origin.y),
                            loc.z + (base_z - (origin.z - extent.z)))
    actor.set_actor_location(new_loc, False, True)
    top = (origin.z + extent.z) + (new_loc.z - loc.z)
    return actor, top


# Biurko z Fab (zastepuje biurko z szescianow). Jesli modelu nie ma - uzyte zostaje biurko zapasowe.
DESK_KEYWORD = "coffee_table"    # fragment sciezki modelu w /Game/Fab
DESK_POS_X = -230
DESK_POS_Y = 260
DESK_LENGTH = 400                # dluzszy bok stolu (cm); wysokosc wynika z proporcji modelu
DESK_YAW = 0                     # obrot stolu wokol pionu (0, 90, 180, -90)

# Swiecznik z Fab na biurku (zastepuje walec).
CANDLE_KEYWORD = "candle"        # fragment sciezki modelu w /Game/Fab
CANDLE_HEIGHT = 45               # wysokosc swiecznika (cm)
CANDLE_OFFSET_X = 60             # przesuniecie od srodka biurka (cm)
CANDLE_OFFSET_Y = 10

# Stary klucz z Fab lezacy na lewym skraju biurka (patrzac na biurko od strony wejscia).
KEY_KEYWORD = "key"              # fragment sciezki modelu w /Game/Fab
KEY_LENGTH = 40                  # dlugosc klucza (cm)
KEY_EDGE_MARGIN = 45             # odleglosc od lewego brzegu blatu (cm); mniejsza = blizej skraju
KEY_OFFSET_Y = 0                 # przesuniecie wzdluz krotszego boku blatu (cm); + = w strone tylnej sciany
KEY_YAW_EXTRA = 0                # dodatkowy obrot klucza na blacie (np. 45, 90, 180)
KEY_FLIP = False                 # True = odwroc klucz gora-dol (jesli lezy "spodem do gory")

# Dywan z Fab na srodku pokoju (zastepuje czerwony prostokat).
CARPET_KEYWORD = "carpet"        # fragment sciezki modelu w /Game/Fab
CARPET_POS_X = 0
CARPET_POS_Y = 30
CARPET_LENGTH = 320              # dluzszy bok dywanu (cm)
CARPET_YAW_EXTRA = 0             # dodatkowy obrot (0 / 90 / 180 / -90), jesli dywan stoi zle
CARPET_FLIP = False              # True = odwroc gora-dol, jesli dywan jest niewidoczny/ciemny
CARPET_LIFT = 1                  # ile cm nad podloga lezy dywan (1 = poprzednia wersja; wiecej = wyzej)

# Globus z Fab na regale.
GLOBE_KEYWORD = "globe"          # fragment sciezki modelu w /Game/Fab
GLOBE_SHELF = 3                  # ktora polka: 1 = najnizsza (z ksiazkami), 2 = srodkowa, 3 = najwyzsza
GLOBE_HEIGHT = 50                # wysokosc globusa (cm)
GLOBE_Y = 170                    # pozycja wzdluz regalu (cm); regal ma y od 52 do 288
GLOBE_YAW = 90                   # obrot globusa wokol pionu (0, 90, 180, -90)
REMOVE_SHELF_BOOKS = False       # True = usun 5 ksiazek z polki

# Ksiazki z Fab ("Leather Books") na regale - zastepuja 5 prostych ksiazek.
BOOKS_KEYWORD = "leather"        # fragment sciezki modelu w /Game/Fab
BOOKS_SHELF = 1                  # ktora polka: 1 = najnizsza, 2 = srodkowa, 3 = najwyzsza
BOOKS_LENGTH = 100               # dluzszy bok calej grupy ksiazek (cm); polka ma 38 cm glebokosci
BOOKS_Y = 120                    # srodek grupy wzdluz regalu (cm); regal ma y od 52 do 288
BOOKS_YAW_EXTRA = 0              # dodatkowy obrot (180 = grzbiety w druga strone, 90 / -90 = bokiem)

# Druga grupa ksiazek (te same "Leather Books") - na srodkowej polce, po "lewej" stronie regalu
# (patrzac na regal od strony pokoju; w UE lewa strona = wieksze Y, czyli w strone tylnej sciany).
BOOKS2_ENABLED = True
BOOKS2_SHELF = 2                 # ktora polka: 1 = najnizsza, 2 = druga od dolu, 3 = najwyzsza
BOOKS2_Y = 225                   # srodek grupy wzdluz regalu (cm); mniejsza liczba = blizej drzwi

# Szafa z Fab ("Old Locker") w prawym tylnym rogu - zastepuje szafe z szescianow.
WARDROBE_KEYWORD = "locker"      # fragment sciezki modelu w /Game/Fab
WARDROBE_X = 440                 # polozenie srodka szafy wzdluz tylnej sciany (cm)
WARDROBE_HEIGHT = 320            # wysokosc szafy (cm); sufit jest na 380 cm; szerokosc i glebokosc wynikaja z proporcji modelu
WARDROBE_YAW = 180               # obrot: 180 = front do pokoju; jesli zle, sprobuj 0, 90 lub -90


# Tekstury z Fab nakladane na powierzchnie pokoju.
# klucz = nazwa koloru z tabeli COLORS, wartosc = fragment nazwy materialu w /Game/Fab
FAB_SURFACES = {
    "wall": "plaster",       # Damaged Plaster Wall
    "floor": "concrete",     # Old Concrete
    "ceiling": "concrete",
    "shelf": "tk5magvl",     # MI_tk5magvl - tekstura polki
}
FAB_TILING = 4.0             # ile razy powtorzyc tekstury (wieksza liczba = drobniejszy wzor)


def list_fab_materials(root="/Game/Fab"):
    """Zwraca sciezki wszystkich materialow w /Game/Fab (do szukania i diagnostyki)."""
    found = []
    for path in asset_lib.list_assets(root, True, False):
        low = path.lower()
        if "/textures/" in low or "/material_functions/" in low or "/material functions/" in low:
            continue
        name = path.split("/")[-1].lower()
        if name.startswith(("t_", "tex_", "mf_", "mm_")):
            continue
        asset = asset_lib.load_asset(path)
        if isinstance(asset, unreal.MaterialInterface):
            found.append((path, asset, name.startswith("mi_")))
    return found


def find_fab_material(keyword, root="/Game/Fab"):
    # Szukamy w CALEJ sciezce (nazwa folderu tez sie liczy), bo nazwa pliku Megascans
    # nie zawsze zawiera slowo takie jak "plaster" czy "concrete".
    kw = keyword.lower()
    best = None
    for path, asset, is_mi in list_fab_materials(root):
        if kw in path.lower():
            if is_mi:
                log("Znaleziono material: " + path)
                return asset
            if best is None:
                best = asset
    return best


def apply_fab_surfaces():
    """Podmienia kolory na tekstury z Fab. Jesli czegos nie znajdzie, zostaje zwykly kolor."""
    for key, kw in FAB_SURFACES.items():
        try:
            m = find_fab_material(kw)
            if not m:
                unreal.log_warning("[ForgottenRoom] Brak materialu '{}' w /Game/Fab - '{}' zostaje kolorem.".format(kw, key))
                for pth, _a, _m in list_fab_materials()[:15]:
                    unreal.log_warning("[ForgottenRoom]   dostepny material: " + pth)
                continue
            if isinstance(m, unreal.MaterialInstanceConstant):
                # Kostki sa rozciagniete, wiec powtarzamy teksture (nazwa parametru zalezy od materialu).
                for pname in ("Tiling", "UVTiling", "UV Tiling"):
                    try:
                        unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(
                            m, pname, float(FAB_TILING))
                    except Exception:
                        pass
            MATERIALS[key] = m
        except Exception as e:
            fail("tekstura '{}'".format(key), e)


# ----------------------------------------------------------------------------
# Ladowanie wbudowanych mesh'y i tworzenie pustego poziomu
# ----------------------------------------------------------------------------

CUBE = load_mesh("Cube")
SPHERE = load_mesh("Sphere")
CYLINDER = load_mesh("Cylinder")
CONE = load_mesh("Cone")

if CUBE is None:
    raise RuntimeError("Brak /Engine/BasicShapes/Cube - nie da sie zbudowac pokoju.")

asset_lib.make_directory(MAP_DIR)
make_materials()
apply_fab_surfaces()
log("Utworzono materialy: {}".format(len(MATERIALS)))

# new_map() nie istnieje w Python API. Poprawna funkcja to new_blank_map().
# False = nie zapisuj aktualnie otwartej mapy (bez okienek z pytaniami).
unreal.EditorLoadingAndSavingUtils.new_blank_map(False)
log("Utworzono pusty poziom.")

# ----------------------------------------------------------------------------
# Pokoj 12 m x 10 m x 4 m (jednostki UE = cm).
# Wnetrze: x -575..575, y -475..475, z 0..380
# ----------------------------------------------------------------------------

# Podloga (gorna powierzchnia na z=0) i sufit.
spawn_mesh("Floor - cracked concrete base", (0, 0, -25), (12, 10, 0.5))
spawn_mesh("Ceiling", (0, 0, 405), (12, 10, 0.5))

# Sciany; w przedniej scianie jest przejscie (x -180..180, z 0..270) na drzwi wyjsciowe.
spawn_mesh("Back wall", (0, 500, 190), (12, 0.5, 4))
spawn_mesh("Left wall", (-600, 0, 190), (0.5, 10, 4))
spawn_mesh("Right wall", (600, 0, 190), (0.5, 10, 4))
spawn_mesh("Front wall left section", (-390, -500, 190), (4.2, 0.5, 4))
spawn_mesh("Front wall right section", (390, -500, 190), (4.2, 0.5, 4))
spawn_mesh("Front wall above door", (0, -500, 330), (3.6, 0.5, 1.2))

# Ciezkie drzwi wyjsciowe z futryna i panelem na kod.
spawn_mesh("Exit door", (0, -490, 135), (3.4, 0.12, 2.7))
spawn_mesh("Door frame left", (-178, -478, 135), (0.1, 0.25, 2.7))
spawn_mesh("Door frame right", (178, -478, 135), (0.1, 0.25, 2.7))
spawn_mesh("Door frame top", (0, -478, 275), (3.66, 0.25, 0.1))
spawn_mesh("Keypad body", (125, -468, 130), (0.22, 0.10, 0.32))
spawn_mesh("Keypad screen", (125, -462, 140), (0.12, 0.02, 0.10))
spawn_text("Exit sign", "EXIT  //  LOCKED", (0, -468, 335), 23, (0.8, 0.12, 0.08), yaw=90)

# Biurko: model z Fab, a gdy go nie ma - zapasowe biurko z szescianow (blat do 102 cm).
desk_top_z = None
try:
    desk_mesh = find_fab_mesh(DESK_KEYWORD)
    if desk_mesh:
        _actor, desk_top_z = place_on_floor("Fab table", desk_mesh, DESK_POS_X, DESK_POS_Y,
                                            DESK_LENGTH, yaw=DESK_YAW)
        if _actor is None:
            desk_top_z = None
except Exception as e:
    fail("biurko z Fab", e)

if desk_top_z is None:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowego biurka z szescianow.")
    spawn_mesh("Desk top", (-230, 260, 96), (2.5, 1.15, 0.12))
    for x in (-340, -120):
        for y in (212, 308):
            spawn_mesh("Desk leg", (x, y, 45), (0.12, 0.12, 0.9))
    spawn_mesh("Desk drawer", (-230, 212, 78), (1.15, 0.22, 0.20))
    desk_top_z = 102.0

# Przedmioty na blacie (wysokosc liczona od gornej powierzchni biurka).
spawn_mesh("Old book", (DESK_POS_X - 50, DESK_POS_Y, desk_top_z + 3), (0.55, 0.42, 0.06))
candle_x = DESK_POS_X + CANDLE_OFFSET_X
candle_y = DESK_POS_Y + CANDLE_OFFSET_Y
candle_top_z = None
try:
    candle_mesh = find_fab_mesh(CANDLE_KEYWORD)
    if candle_mesh:
        _c, candle_top_z = place_on_floor("Fab candle", candle_mesh, candle_x, candle_y,
                                          CANDLE_HEIGHT, base_z=desk_top_z)
        if _c is None:
            candle_top_z = None
except Exception as e:
    fail("swiecznik z Fab", e)

if candle_top_z is None:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowej swiecy (walec).")
    spawn_mesh("Desk candle", (candle_x, candle_y, desk_top_z + 14), (0.07, 0.07, 0.28), mesh=CYLINDER)
    candle_top_z = desk_top_z + 28.0

# Klucz na biurku (lezy plasko).
try:
    key_mesh = find_fab_mesh(KEY_KEYWORD)
    if key_mesh:
        k_pitch, k_roll, k_yaw = lay_flat(key_mesh)
        if KEY_FLIP:
            if k_pitch:
                k_pitch = -k_pitch
            elif k_roll:
                k_roll = -k_roll
            else:
                k_roll = 180.0
        place_on_floor("Fab key", key_mesh, DESK_POS_X - DESK_LENGTH / 2.0 + KEY_EDGE_MARGIN,
                       DESK_POS_Y + KEY_OFFSET_Y,
                       KEY_LENGTH, yaw=k_yaw + KEY_YAW_EXTRA, base_z=desk_top_z,
                       pitch=k_pitch, roll=k_roll)
    else:
        unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu klucza w /Game/Fab - pomijam.")
except Exception as e:
    fail("klucz", e)

# Swiatlo plomienia tuz nad swieca.
spawn_light(unreal.PointLight, "Candle glow", (candle_x, candle_y, candle_top_z + 6),
            (1.0, 0.48, 0.18), 35, 240)

# Wysoka polka na ksiazki przy lewej scianie.
spawn_mesh("Bookshelf", (-555, 170, 150), (0.28, 2.4, 2.9))
for z in (70, 145, 220):
    spawn_mesh("Shelf board", (-530, 170, z), (0.38, 2.35, 0.08))
SHELF_TOPS = {1: 74.0, 2: 149.0, 3: 224.0}   # gorna powierzchnia desek polek (cm)


def place_books(shelf, y):
    """Stawia grupe ksiazek z Fab na polce. Zwraca True, jesli sie udalo."""
    try:
        books_mesh = find_fab_mesh(BOOKS_KEYWORD)
        if not books_mesh:
            return False
        be = books_mesh.get_bounds().box_extent
        # dluzszy bok grupy ksiazek ma biec wzdluz regalu (os Y); grzbiety do pokoju (+X)
        b_yaw = 90.0 if float(be.x) >= float(be.y) else 0.0
        actor, _top = place_on_floor("Fab books", books_mesh, -530, y, BOOKS_LENGTH,
                                     yaw=b_yaw + BOOKS_YAW_EXTRA,
                                     base_z=SHELF_TOPS.get(shelf, 74.0))
        return actor is not None
    except Exception as e:
        fail("ksiazki z Fab", e)
        return False


if not REMOVE_SHELF_BOOKS:
    if not place_books(BOOKS_SHELF, BOOKS_Y):
        unreal.log_warning("[ForgottenRoom] Uzywam zapasowych ksiazek z szescianow.")
        for i, x in enumerate((-525, -520, -515, -510, -505)):
            spawn_mesh("Old book {}".format(i + 1), (x, 80 + i * 45, 102), (0.12, 0.28, 0.55))
    if BOOKS2_ENABLED:
        place_books(BOOKS2_SHELF, BOOKS2_Y)

# Globus na wybranej polce (gorna powierzchnia desek: 74, 149, 224 cm).
try:
    globe_mesh = find_fab_mesh(GLOBE_KEYWORD)
    if globe_mesh:
        shelf_tops = {1: 74.0, 2: 149.0, 3: 224.0}
        place_on_floor("Fab globe", globe_mesh, -530, GLOBE_Y, GLOBE_HEIGHT, yaw=GLOBE_YAW,
                       base_z=shelf_tops.get(GLOBE_SHELF, 224.0))
    else:
        unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu globusa w /Game/Fab - pomijam.")
except Exception as e:
    fail("globus", e)

# Szafa w prawym tylnym rogu: model z Fab (dosunieta do tylnej sciany) albo zapasowa z szescianow.
wardrobe_text = (480, 268, 300)      # polozenie napisu "LOOK CLOSER" (x, y, z)
wardrobe_text_yaw = -90
wardrobe_ok = False
try:
    wardrobe_mesh = find_fab_mesh(WARDROBE_KEYWORD)
    if wardrobe_mesh:
        w_actor, w_top = place_on_floor("Fab wardrobe", wardrobe_mesh, WARDROBE_X, 420,
                                        WARDROBE_HEIGHT, yaw=WARDROBE_YAW)
        if w_actor is not None:
            # dosuniecie tylem do tylnej sciany (wewnetrzna powierzchnia y=475)
            w_origin, w_extent = w_actor.get_actor_bounds(False)
            w_loc = w_actor.get_actor_location()
            w_actor.set_actor_location(
                unreal.Vector(w_loc.x, w_loc.y + (474.0 - (w_origin.y + w_extent.y)), w_loc.z), False, True)
            # napis na scianie nad szafa
            wardrobe_text = (WARDROBE_X, 468, min(w_top + 35.0, 350.0))
            wardrobe_ok = True
except Exception as e:
    fail("szafa z Fab", e)

if not wardrobe_ok:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowej szafy z szescianow.")
    spawn_mesh("Wardrobe", (480, 350, 155), (0.85, 1.35, 3.0))
    spawn_mesh("Wardrobe left door", (455, 277, 155), (0.06, 0.08, 2.8))
    spawn_mesh("Wardrobe right door", (505, 277, 155), (0.06, 0.08, 2.8))
    spawn_mesh("Wardrobe handle", (480, 272, 155), (0.04, 0.04, 0.28), mesh=CYLINDER)

# Maly stolik i niepokojaca figurka.
spawn_mesh("Side table", (390, -40, 70), (1.0, 0.8, 0.12))
for x in (345, 435):
    for y in (-75, -5):
        spawn_mesh("Side table leg", (x, y, 32), (0.08, 0.08, 0.64))
spawn_mesh("Porcelain doll head", (390, -40, 87), (0.22, 0.22, 0.22), mesh=SPHERE)

# Dywan: model z Fab, a gdy go nie ma - czerwony prostokat z szescianu.
carpet_ok = False
try:
    carpet_mesh = find_fab_mesh(CARPET_KEYWORD)
    if carpet_mesh:
        c_pitch, c_roll, c_yaw = lay_flat(carpet_mesh)
        if CARPET_FLIP:
            if c_pitch:
                c_pitch = -c_pitch
            elif c_roll:
                c_roll = -c_roll
            else:
                c_roll = 180.0
        _r, _t = place_on_floor("Fab carpet", carpet_mesh, CARPET_POS_X, CARPET_POS_Y,
                                CARPET_LENGTH, yaw=c_yaw + CARPET_YAW_EXTRA, base_z=float(CARPET_LIFT),
                                pitch=c_pitch, roll=c_roll)
        carpet_ok = _r is not None
except Exception as e:
    fail("dywan z Fab", e)

if not carpet_ok:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowego dywanu z szescianu.")
    spawn_mesh("Old rug", (0, 30, 2), (3.8, 2.8, 0.025))

# Porozrzucane smieci.
for i, pos in enumerate([(-360, -80, 3), (250, 190, 3), (-120, 390, 3), (300, -260, 3)]):
    spawn_mesh("Floor debris {}".format(i + 1), pos, (0.22, 0.18, 0.05))

# Obrazy na scianach (wewnetrzne sciany: x=-575, y=+475).
spawn_mesh("Picture frame 1", (-570, -140, 245), (0.08, 1.05, 1.25))
spawn_mesh("Picture canvas 1", (-565, -140, 245), (0.025, 0.88, 1.08))
spawn_mesh("Picture frame 2", (250, 470, 255), (1.15, 0.08, 1.25))
spawn_mesh("Picture canvas 2", (250, 465, 255), (0.92, 0.025, 1.02))

# Teksty-wskazowki po angielsku (kazdy obrocony tak, by gracz mogl go przeczytac).
spawn_text("Clue note on desk", "THE CLOCK NEVER LIES", (DESK_POS_X, DESK_POS_Y - 25, desk_top_z + 1), 10,
           pitch=90, yaw=-90)
spawn_text("Wall inscription", "THREE HANDS. ONE TIME.", (0, 462, 280), 18,
           (0.65, 0.12, 0.10), yaw=-90)
spawn_text("Wardrobe inscription", "LOOK CLOSER", wardrobe_text, 15, yaw=wardrobe_text_yaw)

# Zegar z Fab (jesli zostal dodany do projektu).
try:
    clock_mesh = find_fab_mesh(CLOCK_KEYWORD)
    if clock_mesh:
        place_on_back_wall("Wall clock", clock_mesh, CLOCK_POS_X, CLOCK_POS_Z, CLOCK_DIAMETER,
                           pitch=CLOCK_PITCH, yaw=CLOCK_YAW, roll=CLOCK_ROLL)
    else:
        unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu zegara w /Game/Fab - pomijam.")
except Exception as e:
    fail("zegar", e)

# Oswietlenie: zimne tlo + czerwone i zielone akcenty + swieca.
spawn_light(unreal.PointLight, "Cold ceiling light", (0, 0, 350), (0.30, 0.42, 0.65), 260, 900)
spawn_light(unreal.PointLight, "Weak red corner light", (-470, -350, 220), (0.65, 0.035, 0.025), 85, 500)
spawn_light(unreal.PointLight, "Sickly green wardrobe light", (430, 350, 260), (0.24, 0.48, 0.22), 55, 350)
spawn_light(unreal.SpotLight, "Doorway spotlight", (0, -250, 360), (0.8, 0.68, 0.48), 500, 850,
            rotation=rot(pitch=-55, yaw=90), cone=55)

# Player Start - gracz patrzy w glab pokoju (+Y).
try:
    start = spawn_actor(unreal.PlayerStart, (0, -350, 100), rot(yaw=90))
    start.set_actor_label("Player Start - entrance")
except Exception as e:
    fail("PlayerStart", e)

# Post process (winieta + ziarno) - opcjonalne.
try:
    pp = spawn_actor(unreal.PostProcessVolume, (0, 0, 190))
    pp.set_actor_label("Horror mood - post process")
    pp.set_editor_property("unbound", True)
    settings = pp.get_editor_property("settings")
    # Bez override_* ustawienia sa ignorowane przez silnik.
    settings.set_editor_property("override_vignette_intensity", True)
    settings.set_editor_property("vignette_intensity", 0.55)
    settings.set_editor_property("override_film_grain_intensity", True)
    settings.set_editor_property("film_grain_intensity", 0.35)
    try:
        # Wyblakle kolory = bardziej ponury klimat.
        settings.set_editor_property("override_color_saturation", True)
        settings.set_editor_property("color_saturation", unreal.Vector4(x=0.75, y=0.75, z=0.75, w=1.0))
    except Exception as e:
        fail("saturation", e)
    pp.set_editor_property("settings", settings)
except Exception as e:
    fail("PostProcessVolume", e)

# ----------------------------------------------------------------------------
# Zapis mapy pod konkretna sciezka (nowa mapa nie ma jeszcze nazwy,
# wiec save_current_level() by sie nie udalo).
# ----------------------------------------------------------------------------
saved = False
try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    saved = unreal.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH)
except Exception as e:
    fail("save_map", e)

if saved:
    log("GOTOWE. Mapa zapisana jako {} (Content Browser -> Maps).".format(MAP_PATH))
else:
    unreal.log_error("[ForgottenRoom] Nie udalo sie zapisac mapy. Zapisz recznie: File -> Save Current Level As...")

if errors:
    unreal.log_warning("[ForgottenRoom] Liczba bledow: {}. Pierwszy: {}".format(len(errors), errors[0]))