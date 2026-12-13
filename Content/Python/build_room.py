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
    "paper":     (0.55, 0.50, 0.38),   # stary papier (list)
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
    ("Letter paper", "paper"),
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
        comp.set_editor_property("intensity", float(intensity) * LIGHT_SCALE)
        # LightColor w UE to FColor (0-255), a NIE LinearColor. UWAGA: unreal.Color(a, b, c, d) przyjmuje
        # kolejnosc (B, G, R, A), wiec ZAWSZE podajemy r=, g=, b=, a= z nazwami (inaczej czerwony robi sie niebieski).
        rgb = [max(0, min(255, int(round(c * 255)))) for c in color]
        comp.set_editor_property("light_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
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
        col = unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255)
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
CLOCK_DIAMETER = 90              # srednica tarczy (cm) - rozmiar dobierany automatycznie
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


def place_on_left_wall(label, mesh, y, z, size, pitch=0, yaw=0, roll=0):
    """Wiesza model na lewej scianie (wewnetrzna powierzchnia x=-575), przodem do pokoju (+X)."""
    ext = mesh.get_bounds().box_extent
    biggest = 2.0 * max(ext.x, ext.y, ext.z)
    sc = size / biggest if biggest > 0 else 1.0
    actor = spawn_mesh(label, (-570, y, z), (sc, sc, sc), mesh=mesh,
                       rotation=rot(pitch=pitch, yaw=yaw, roll=roll))
    if actor is None:
        return None
    origin, extent = actor.get_actor_bounds(False)
    loc = actor.get_actor_location()
    new_loc = unreal.Vector(loc.x + (-574.0 - (origin.x - extent.x)),   # tyl obrazu dotyka sciany
                            loc.y + (y - origin.y),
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
DESK_LENGTH = 340                # dluzszy bok stolu (cm); wysokosc wynika z proporcji modelu
DESK_YAW = 0                     # obrot stolu wokol pionu (0, 90, 180, -90)

# Swiecznik z Fab na biurku (zastepuje walec).
CANDLE_KEYWORD = "candle"        # fragment sciezki modelu w /Game/Fab
CANDLE_HEIGHT = 45               # wysokosc swiecznika (cm)
CANDLE_OFFSET_X = 60             # przesuniecie od srodka biurka (cm)
CANDLE_OFFSET_Y = 10

# Stary klucz z Fab lezacy na lewym skraju biurka (patrzac na biurko od strony wejscia).
KEY_KEYWORD = "key"              # fragment sciezki modelu w /Game/Fab
KEY_LENGTH = 40                  # dlugosc klucza (cm)
KEY_EDGE_MARGIN = 25             # odleglosc od lewego brzegu blatu (cm); mniejsza = blizej skraju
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

# Globus z Fab - stoi na stoliku (konsoli) przy prawej scianie, na skrajnie lewym brzegu blatu
# (patrzac na stolik od strony pokoju lewa strona to strona drzwi).
GLOBE_KEYWORD = "globe"          # fragment sciezki modelu w /Game/Fab
GLOBE_HEIGHT = 50                # wysokosc globusa (cm)
GLOBE_YAW = 90                   # obrot globusa wokol pionu (0, 90, 180, -90)
GLOBE_EDGE_MARGIN = 40           # odleglosc srodka globusa od lewego brzegu blatu (cm); mniejsza = blizej skraju

# Regaly z ksiazkami z Fab ("Wooden Bookcases with Books"). Gdy model ma DOKLADNIE 2 czesci (2 regaly), jeden staje
# plecami do lewej sciany, drugi plecami do tylnej (razem tworza naroze). Inaczej cala grupa stoi przy lewej scianie.
BOOKCASES_KEYWORD = "bookcase"   # fragment sciezki modeli w /Game/Fab (wszystkie pasujace czesci laduja razem)
BOOKCASES_Y = 170                # srodek grupy wzdluz lewej sciany (cm); dawny regal mial y od 52 do 288
BOOKCASES_HEIGHT = 365           # wysokosc regalow (cm); sufit jest na 380, wiec 365 = prawie do sufitu; szerokosc wynika z proporcji modelu
BOOKCASES_YAW = -90              # obrot: -90 = tyl do lewej sciany, front do pokoju; jesli zle, sprobuj 90 lub 180
BOOKCASES_BACK_YAW = 180         # obrot regalu przy TYLNEJ scianie: 180 = front do pokoju (patrzy w strone drzwi); jesli zle, sprobuj 0, 90 lub -90
BOOKCASES_GAP = 3                # odstep od lewej sciany (cm)
# Twoj reczny uklad (odczytany z mapy): dokladne polozenie, obrot i skala regalu. None = liczenie automatyczne.
BOOKCASES_FIXED = {"loc": (-539.0, -216.5, -1.2), "yaw": -90.0, "scale": 2.028}

# Szafa z Fab ("Old Locker") w prawym tylnym rogu - zastepuje szafe z szescianow.
WARDROBE_KEYWORD = "locker"      # fragment sciezki modelu w /Game/Fab
WARDROBE_X = 465                 # polozenie srodka szafy wzdluz tylnej sciany (cm); prawa sciana jest na 575, wieksza liczba = blizej niej
WARDROBE_HEIGHT = 320            # wysokosc szafy (cm); sufit jest na 380 cm; szerokosc i glebokosc wynikaja z proporcji modelu
WARDROBE_YAW = 180               # obrot: 180 = front do pokoju; jesli zle, sprobuj 0, 90 lub -90

# Stolik na lalke: "Classic Wooden Console Table" z Fab (polokragly, dosuniety do prawej sciany).
SIDE_KEYWORD = "console"         # fragment sciezki modelu w /Game/Fab
SIDE_Y = -40                     # polozenie wzdluz prawej sciany (cm); drzwi sa na y=-500, tylna sciana na +475
SIDE_LENGTH = 160                # najwiekszy wymiar stolika (cm); reszta wynika z proporcji modelu
SIDE_YAW = 90                    # obrot: 90 = plaska strona do prawej sciany; jesli zle, sprobuj -90, 0 lub 180
SIDE_GAP = 2                     # odstep od sciany (cm)

# Zabawkowa lokomotywa z Fab na stoliku (zamiast glowy lalki).
TRAIN_KEYWORD = "train"          # fragment sciezki modelu w /Game/Fab
TRAIN_LENGTH = 35                # dlugosc lokomotywy (cm)
TRAIN_YAW = 90                   # obrot na blacie (0, 90, 180, -90)

# Drzwi wyjsciowe z Fab ("Wooden Door"). Stare drzwi z szescianow sa uzywane tylko, gdy modelu brak.
DOOR_KEYWORD = "door"            # fragment sciezki modeli w /Game/Fab (wszystkie pasujace czesci laduja w jednym miejscu)
DOOR_HEIGHT = 300                # wysokosc drzwi razem z futryna (cm); sufit jest na 380; szerokosc wynika z proporcji modelu
DOOR_Y = -490                    # polozenie w grubosci przedniej sciany (sciana: -525 ... -475)
DOOR_YAW_EXTRA = 0               # dodatkowy obrot drzwi (180 = odwroc strone, 90 / -90 = jesli stoja bokiem)
DOOR_MATERIAL_KEY = "shelf"       # jaka tekstura na drzwiach: "shelf" = ta sama co regal (zmien na "wood", zeby uzyc zwyklego koloru)

# Obrazy w ramach z Fab ("Wooden Picture Frames") oparte o przednia sciane, naprzeciwko szafy.
PICTURES_KEYWORD = "picture_frames"  # fragment sciezki modelu w /Game/Fab (UWAGA: "picture" pasowaloby tez do obrazu Tomato)
PICTURES_X = None                # polozenie wzdluz sciany (cm); None = na wprost szafy (WARDROBE_X)
PICTURES_LENGTH = 220            # najwiekszy wymiar calej grupy ramek (cm)
PICTURES_YAW = 0                 # obrot: 0 = ramki patrza w glab pokoju; jesli widac tyly, sprobuj 180 (albo 90 / -90)
PICTURES_GAP = 3                 # odstep od sciany (cm)

# Obraz "Blind Ambition" z Fab na tylnej scianie - zastepuje jeden z obrazow z szescianow.
PAINTING_KEYWORD = "painting"    # fragment sciezki modelu w /Game/Fab
PAINTING_X = 250                 # polozenie wzdluz tylnej sciany (cm)
PAINTING_Z = 255                 # wysokosc srodka obrazu (cm)
PAINTING_HEIGHT = 130            # najwiekszy wymiar obrazu (cm)
PAINTING_YAW = 270              # obrot wokol pionu: 270 (= -90) po obrocie o 90; jesli widac tyl albo bok, sprobuj 90, 180 lub 0
PAINTING_ROLL = 0                # obrot obrazu w plaszczyznie sciany (np. 90, jesli ma wisiec na boku)

# Obraz "Picture Frame (Tomato)" z Fab na lewej scianie - zastepuje pusty obraz z sześcianów.
TOMATO_KEYWORD = "tomato"        # fragment sciezki modelu w /Game/Fab
TOMATO_Y = -140                  # polozenie wzdluz lewej sciany (cm); drzwi sa na y=-500, tylna sciana na +475
TOMATO_Z = 245                   # wysokosc srodka obrazu (cm)
TOMATO_SIZE = 125                # najwiekszy wymiar obrazu (cm)
TOMATO_YAW = 270                 # obrot wokol pionu: 270 (= -90) po obrocie o 90; jesli widac tyl albo bok, sprobuj 90, 180 lub 0
TOMATO_ROLL = 0                  # obrot w plaszczyznie sciany (np. 90, jesli ma wisiec na boku)
# Twoj reczny uklad (odczytany z mapy): dokladne polozenie, obrot i skala obrazu. None = liczenie automatyczne.
TOMATO_FIXED = {"loc": (-570.2, 80.0, 241.0), "yaw": -90.0, "scale": 0.192}

# Lampa wiszaca z Fab ("Rustic Pendant Lamp") na suficie; bialy swiatlo wychodzi z jej zarowki.
LAMP_KEYWORD = "pendant"         # fragment sciezki modelu w /Game/Fab
LAMP_X = 0                       # polozenie na suficie (cm); 0,0 = srodek pokoju
LAMP_Y = 0
LAMP_LENGTH = 140                # cala dlugosc lampy razem z przewodem (cm); sufit jest na 380
LAMP_YAW = 0                     # obrot lampy wokol pionu
LAMP_LIGHT_OFFSET = 0.12         # wysokosc zarowki nad dolna krawedzia klosza (ulamek dlugosci lampy)


# Nastroj: ciemno, czerwone swiatlo, mgla.
LIGHT_SCALE = 1.8                # mnoznik jasnosci WSZYSTKICH swiatel (1.0 = ciemno, 2.5 = wyraznie jasniej)
EXPOSURE_BIAS = -0.5             # korekta ekspozycji w Post Process (mniejsza liczba = ciemniej, np. -2.0)
FOG_ENABLED = True               # czerwonawa mgla (smugi swiatla)
FOG_DENSITY = 0.02               # gestosc mgly (0.01 = lekka, 0.05 = gesta)
WHITE_LIGHT_ENABLED = True       # biale swiatlo pod sufitem na srodku pokoju (pierwsze z dwoch swiatel)
WHITE_LIGHT_INTENSITY = 100      # jasnosc bialego swiatla (mnozona tez przez LIGHT_SCALE); 0 = wylaczone
WHITE_LIGHT_RADIUS = 900         # zasieg swiatla (cm)
LAMP_LIGHT_ENABLED = True        # biale swiatlo z zarowki lampy wiszacej (drugie z dwoch swiatel)
LAMP_LIGHT_INTENSITY = 100       # jasnosc swiatla z lampy (mnozona tez przez LIGHT_SCALE)
LAMP_LIGHT_RADIUS = 700          # zasieg swiatla z lampy (cm)


def find_fab_meshes(keyword, root="/Game/Fab"):
    """Zwraca liste WSZYSTKICH Static Mesh, ktorych sciezka zawiera keyword."""
    kw = keyword.lower()
    found = []
    for path in asset_lib.list_assets(root, True, False):
        if kw in path.lower():
            asset = asset_lib.load_asset(path)
            if isinstance(asset, unreal.StaticMesh):
                log("Czesc modelu: " + path)
                found.append(asset)
    return found


def prepare_door():
    """Odczytuje wymiary drzwi z Fab. Zwraca slownik albo None, jesli modelu nie ma."""
    meshes = find_fab_meshes(DOOR_KEYWORD)
    if not meshes:
        return None
    lo = [1e12, 1e12, 1e12]
    hi = [-1e12, -1e12, -1e12]
    for m in meshes:
        b = m.get_bounds()
        o, e = b.origin, b.box_extent
        for k, (oc, ec) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[k] = min(lo[k], float(oc) - float(ec))
            hi[k] = max(hi[k], float(oc) + float(ec))
    size = [hi[k] - lo[k] for k in range(3)]
    if size[2] <= 0:
        return None
    sc = DOOR_HEIGHT / size[2]
    wide_axis = 0 if size[0] >= size[1] else 1          # szerokosc drzwi ma byc wzdluz osi X pokoju
    yaw = (90.0 if wide_axis == 1 else 0.0) + DOOR_YAW_EXTRA
    width = size[wide_axis] * sc
    log("Drzwi: wymiary modelu {} -> skala {:.3f}, szerokosc {:.0f} cm".format(
        [round(v) for v in size], sc, width))
    return {"meshes": meshes, "scale": sc, "yaw": yaw, "half": width / 2.0, "height": float(DOOR_HEIGHT)}


def spawn_door(info):
    """Stawia czesci drzwi w jednym miejscu: srodek w x=0, stoja na podlodze, w grubosci sciany."""
    sc = info["scale"]
    actors = []
    for i, m in enumerate(info["meshes"]):
        a = spawn_mesh("Fab door part {}".format(i + 1), (0, DOOR_Y, 0), (sc, sc, sc),
                       mesh=m, rotation=rot(yaw=info["yaw"]))
        if a is not None:
            actors.append(a)
            # ta sama tekstura co regal (MI_tk5magvl), na wszystkich materialach modelu
            tex = MATERIALS.get(DOOR_MATERIAL_KEY)
            if tex:
                try:
                    comp = a.get_component_by_class(unreal.StaticMeshComponent)
                    for slot in range(comp.get_num_materials()):
                        comp.set_material(slot, tex)
                except Exception as e:
                    fail("material drzwi", e)
    if not actors:
        return False
    lo = [1e12, 1e12, 1e12]
    hi = [-1e12, -1e12, -1e12]
    for a in actors:
        o, e = a.get_actor_bounds(False)
        for k, (oc, ec) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[k] = min(lo[k], float(oc) - float(ec))
            hi[k] = max(hi[k], float(oc) + float(ec))
    cx = (lo[0] + hi[0]) / 2.0
    cy = (lo[1] + hi[1]) / 2.0
    for a in actors:
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x + (0.0 - cx), loc.y + (DOOR_Y - cy), loc.z - lo[2]),
                             False, True)
    return True


def union_bounds(actors):
    """Wspolne granice (lo, hi) listy aktorow w swiecie."""
    lo = [1e12, 1e12, 1e12]
    hi = [-1e12, -1e12, -1e12]
    for a in actors:
        o, e = a.get_actor_bounds(False)
        for k, (oc, ec) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[k] = min(lo[k], float(oc) - float(ec))
            hi[k] = max(hi[k], float(oc) + float(ec))
    return lo, hi


def shift_actors(actors, dx, dy, dz):
    for a in actors:
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x + dx, loc.y + dy, loc.z + dz), False, True)


def place_group_on_floor(label, meshes, x, y, length, yaw=0.0, by_height=False):
    """Stawia kilka Static Meshy jako jedna grupe (zachowuje ich wzajemne polozenie),
    na podlodze, wysrodkowana w (x, y). length = najwiekszy wymiar calej grupy (cm),
    a przy by_height=True - wysokosc calej grupy (cm)."""
    lo = [1e12, 1e12, 1e12]
    hi = [-1e12, -1e12, -1e12]
    for m in meshes:
        b = m.get_bounds()
        o, e = b.origin, b.box_extent
        for k, (oc, ec) in enumerate(((o.x, e.x), (o.y, e.y), (o.z, e.z))):
            lo[k] = min(lo[k], float(oc) - float(ec))
            hi[k] = max(hi[k], float(oc) + float(ec))
    biggest = (hi[2] - lo[2]) if by_height else max(hi[k] - lo[k] for k in range(3))
    sc = length / biggest if biggest > 0 else 1.0
    actors = []
    for i, m in enumerate(meshes):
        a = spawn_mesh("{} {}".format(label, i + 1), (x, y, 0), (sc, sc, sc), mesh=m, rotation=rot(yaw=yaw))
        if a is not None:
            actors.append(a)
    if not actors:
        return []
    wlo, whi = union_bounds(actors)
    shift_actors(actors, x - (wlo[0] + whi[0]) / 2.0, y - (wlo[1] + whi[1]) / 2.0, -wlo[2])
    return actors


def place_corner_bookcases(meshes):
    """Dwa regaly w rogu: wiekszy plecami do lewej sciany, mniejszy plecami do tylnej sciany.
    Zwraca True, jesli sie udalo."""
    def volume(m):
        e = m.get_bounds().box_extent
        return float(e.x) * float(e.y) * float(e.z)
    meshes = sorted(meshes, key=volume, reverse=True)
    big, small = meshes[0], meshes[1]
    hmax = max(2.0 * float(m.get_bounds().box_extent.z) for m in (big, small))
    sc = BOOKCASES_HEIGHT / hmax                       # wspolna skala: wyzszy regal ma BOOKCASES_HEIGHT
    a = spawn_mesh("Fab bookcase (lewa sciana)", (-500, 200, 0), (sc, sc, sc), mesh=big,
                   rotation=rot(yaw=BOOKCASES_YAW))
    b = spawn_mesh("Fab bookcase (tylna sciana)", (-300, 400, 0), (sc, sc, sc), mesh=small,
                   rotation=rot(yaw=BOOKCASES_BACK_YAW))
    if a is None or b is None:
        return False
    g = BOOKCASES_GAP
    alo, ahi = union_bounds([a])
    blo, bhi = union_bounds([b])
    # regal B: plecami do tylnej sciany (y=475), tuz za regalem A (patrzac od lewej sciany)
    b_x_min = -575.0 + g + (ahi[0] - alo[0]) + g
    shift_actors([b], b_x_min - blo[0], (475.0 - g) - bhi[1], -blo[2])
    # regal A: plecami do lewej sciany (x=-575), konczy sie tuz przed regalem B
    a_y_max = 475.0 - g - (bhi[1] - blo[1]) - g
    shift_actors([a], (-575.0 + g) - alo[0], a_y_max - ahi[1], -alo[2])
    return True


def place_globe(x, y, base_z):
    """Stawia globus z Fab na powierzchni o wysokosci base_z. Zwraca True, jesli sie udalo."""
    try:
        globe_mesh = find_fab_mesh(GLOBE_KEYWORD)
        if not globe_mesh:
            unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu globusa w /Game/Fab - pomijam.")
            return False
        actor, _top = place_on_floor("Fab globe", globe_mesh, x, y, GLOBE_HEIGHT, yaw=GLOBE_YAW, base_z=base_z)
        return actor is not None
    except Exception as e:
        fail("globus", e)
        return False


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
# Drzwi, otwor w scianie i panel na kod: wylaczone na prosbe. Zmien na True, zeby je przywrocic.
DOOR_ENABLED = False

if not DOOR_ENABLED:
    # Pelna, zamknieta przednia sciana (bez drzwi, otworu i panelu).
    spawn_mesh("Front wall", (0, -500, 190), (12, 0.5, 4))
else:
    # Wymiary otworu na drzwi: z modelu z Fab, a gdy go nie ma - 360 x 270 cm.
    door_info = None
    try:
        door_info = prepare_door()
    except Exception as e:
        fail("drzwi z Fab (wymiary)", e)
    door_half = door_info["half"] if door_info else 180.0
    if door_half > 250.0 or door_half < 30.0:
        unreal.log_warning("[ForgottenRoom] Dziwna szerokosc drzwi ({:.0f} cm) - zmieniam na 100 cm. "
                           "Sprobuj zmienic DOOR_YAW_EXTRA na 90.".format(door_half * 2.0))
        door_half = 50.0
    door_h = door_info["height"] if door_info else 270.0

    # Sciany lekko zachodza na futryne (OVERLAP cm), zeby nie bylo szczelin miedzy sciana a drzwiami.
    OVERLAP = 4.0
    wall_half = door_half - OVERLAP
    wall_h = door_h - OVERLAP
    spawn_mesh("Front wall left section", (-(600.0 + wall_half) / 2.0, -500, 190),
               ((600.0 - wall_half) / 100.0, 0.5, 4))
    spawn_mesh("Front wall right section", ((600.0 + wall_half) / 2.0, -500, 190),
               ((600.0 - wall_half) / 100.0, 0.5, 4))
    spawn_mesh("Front wall above door", (0, -500, (wall_h + 390.0) / 2.0),
               (2.0 * wall_half / 100.0, 0.5, (390.0 - wall_h) / 100.0))

    # Drzwi wyjsciowe: model z Fab, a gdy go nie ma - ciezkie drzwi z szescianow.
    door_ok = False
    if door_info:
        try:
            door_ok = spawn_door(door_info)
        except Exception as e:
            fail("drzwi z Fab", e)
    if not door_ok:
        unreal.log_warning("[ForgottenRoom] Uzywam zapasowych drzwi z szescianow.")
        spawn_mesh("Exit door", (0, -490, 135), (3.4, 0.12, 2.7))
        spawn_mesh("Door frame left", (-178, -478, 135), (0.1, 0.25, 2.7))
        spawn_mesh("Door frame right", (178, -478, 135), (0.1, 0.25, 2.7))
        spawn_mesh("Door frame top", (0, -478, 275), (3.66, 0.25, 0.1))

    # Panel na kod obok drzwi (na scianie) i napis nad drzwiami.
    keypad_x = max(125.0, door_half + 35.0)
    spawn_mesh("Keypad body", (keypad_x, -468, 130), (0.22, 0.10, 0.32))
    spawn_mesh("Keypad screen", (keypad_x, -462, 140), (0.12, 0.02, 0.10))
    spawn_text("Exit sign", "EXIT  //  LOCKED", (0, -468, min(335.0, (door_h + 390.0) / 2.0)), 23,
               (0.8, 0.12, 0.08), yaw=90)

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
# Ksiazka na biurku: model "Leather Book" z Fab (zapasowo szescian).
BOOK_KEYWORD = "leather_book"    # fragment sciezki modelu w /Game/Fab
BOOK_LENGTH = 48                 # najwiekszy wymiar ksiazki (cm)
BOOK_OFFSET_X = -100              # polozenie wzgledem srodka biurka (cm); + = w prawo (w strone swiecy), - = w lewo (w strone klucza)
BOOK_YAW = 20                    # obrot ksiazki na blacie (stopnie)
book_ok = False
book_top_z = desk_top_z + 6.0
try:
    _bk = find_fab_meshes(BOOK_KEYWORD)
    _single = [m for m in _bk if "books" not in m.get_path_name().lower()]   # pomin stary zestaw "Leather Books"
    _bk = _single or _bk
    if _bk:
        _bres = place_on_floor("Fab desk book", _bk[0], DESK_POS_X + BOOK_OFFSET_X, DESK_POS_Y, BOOK_LENGTH,
                               yaw=BOOK_YAW, base_z=desk_top_z)
        book_ok = _bres is not None
        if book_ok:
            book_top_z = _bres[1]
except Exception as e:
    fail("ksiazka z Fab", e)
if not book_ok:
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
            (1.0, 0.16, 0.04), 45, 320)

# Regaly przy lewej scianie: model z Fab (z ksiazkami w srodku) albo zapasowy pusty regal z szescianow.
bookcases_ok = False
try:
    case_meshes = find_fab_meshes(BOOKCASES_KEYWORD)
    if case_meshes and BOOKCASES_FIXED and len(case_meshes) == 1:
        f = BOOKCASES_FIXED
        s = f["scale"]
        bookcases_ok = spawn_mesh("Fab bookcase 1", f["loc"], (s, s, s), mesh=case_meshes[0],
                                  rotation=rot(yaw=f["yaw"])) is not None
    elif len(case_meshes) == 2:
        bookcases_ok = place_corner_bookcases(case_meshes)       # jeden regal na kazdej scianie
    elif case_meshes:
        if len(case_meshes) > 2:
            unreal.log_warning("[ForgottenRoom] Model regalow ma {} czesci (nie 2) - stawiam je razem "
                               "przy lewej scianie.".format(len(case_meshes)))
        case_actors = place_group_on_floor("Fab bookcase", case_meshes, -500, BOOKCASES_Y,
                                           BOOKCASES_HEIGHT, yaw=BOOKCASES_YAW, by_height=True)
        if case_actors:
            c_lo, c_hi = union_bounds(case_actors)
            shift_actors(case_actors, (-575.0 + BOOKCASES_GAP) - c_lo[0], 0.0, 0.0)   # tyl przy lewej scianie
            bookcases_ok = True
except Exception as e:
    fail("regaly z Fab", e)

if not bookcases_ok:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowego regalu z szescianow (bez ksiazek).")
    spawn_mesh("Bookshelf", (-555, 170, 150), (0.28, 2.4, 2.9))
    for z in (70, 145, 220):
        spawn_mesh("Shelf board", (-530, 170, z), (0.38, 2.35, 0.08))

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

# Obrazy w ramach stoja na podlodze, oparte o przednia sciane (wewnetrzna powierzchnia y=-475),
# naprzeciwko szafy (szafa jest przy tylnej scianie).
try:
    pic_mesh = find_fab_mesh(PICTURES_KEYWORD)
    if pic_mesh:
        pic_x = WARDROBE_X if PICTURES_X is None else PICTURES_X
        p_actor, _pt = place_on_floor("Fab picture frames", pic_mesh, pic_x, -420, PICTURES_LENGTH,
                                      yaw=PICTURES_YAW)
        if p_actor is not None:
            p_origin, p_extent = p_actor.get_actor_bounds(False)
            p_loc = p_actor.get_actor_location()
            p_new_x = p_loc.x
            p_right = p_origin.x + p_extent.x            # prawa krawedz grupy; prawa sciana jest na x=575
            if p_right > 570.0:
                p_new_x = p_loc.x - (p_right - 570.0)    # przesuwamy w lewo, zeby nie wchodzilo w sciane
            p_actor.set_actor_location(
                unreal.Vector(p_new_x, p_loc.y + (-475.0 + PICTURES_GAP - (p_origin.y - p_extent.y)), p_loc.z),
                False, True)
    else:
        unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu ramek na obrazy w /Game/Fab - pomijam.")
except Exception as e:
    fail("obrazy z Fab", e)

# Stolik z lalka: model z Fab (plaska strona przy prawej scianie) albo zapasowy z szescianow.
side_ok = False
try:
    side_mesh = find_fab_mesh(SIDE_KEYWORD)
    if side_mesh:
        s_actor, s_top = place_on_floor("Fab console table", side_mesh, 520, SIDE_Y,
                                        SIDE_LENGTH, yaw=SIDE_YAW)
        if s_actor is not None:
            # dosuniecie do prawej sciany (wewnetrzna powierzchnia x=575)
            s_origin, s_extent = s_actor.get_actor_bounds(False)
            s_loc = s_actor.get_actor_location()
            s_actor.set_actor_location(
                unreal.Vector(s_loc.x + (575.0 - SIDE_GAP - (s_origin.x + s_extent.x)), s_loc.y, s_loc.z),
                False, True)
            s_origin, s_extent = s_actor.get_actor_bounds(False)
            # lokomotywa z Fab na blacie, na srodku bryly stolika (a gdy jej nie ma - glowa lalki)
            toy = None
            try:
                train_mesh = find_fab_mesh(TRAIN_KEYWORD)
                if train_mesh:
                    toy, _tt = place_on_floor("Fab toy train", train_mesh, s_origin.x, s_origin.y,
                                              TRAIN_LENGTH, yaw=TRAIN_YAW, base_z=s_top)
            except Exception as e:
                fail("lokomotywa z Fab", e)
            if toy is None:
                unreal.log_warning("[ForgottenRoom] Brak lokomotywy - na stoliku jest glowa lalki.")
                spawn_mesh("Porcelain doll head", (s_origin.x, s_origin.y, s_top + 11),
                           (0.22, 0.22, 0.22), mesh=SPHERE)
            # globus skrajnie po lewej stronie blatu (lewa = w strone drzwi, czyli mniejsze Y)
            place_globe(s_origin.x, s_origin.y - s_extent.y + GLOBE_EDGE_MARGIN, s_top)
            side_ok = True
except Exception as e:
    fail("stolik z Fab", e)

if not side_ok:
    unreal.log_warning("[ForgottenRoom] Uzywam zapasowego stolika z szescianow.")
    spawn_mesh("Side table", (390, -40, 70), (1.0, 0.8, 0.12))
    for x in (345, 435):
        for y in (-75, -5):
            spawn_mesh("Side table leg", (x, y, 32), (0.08, 0.08, 0.64))
    spawn_mesh("Porcelain doll head", (390, -40, 87), (0.22, 0.22, 0.22), mesh=SPHERE)
    place_globe(390, -75, 76.0)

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

# (szare kwadraciki "Floor debris" usuniete na prosbe)

# Obrazy na scianach (wewnetrzne sciany: x=-575, y=+475).
tomato_ok = False
try:
    tomato_mesh = find_fab_mesh(TOMATO_KEYWORD)
    if tomato_mesh and TOMATO_FIXED:
        f = TOMATO_FIXED
        s = f["scale"]
        tomato_ok = spawn_mesh("Fab picture (tomato)", f["loc"], (s, s, s), mesh=tomato_mesh,
                               rotation=rot(yaw=f["yaw"])) is not None
    elif tomato_mesh:
        tomato_ok = place_on_left_wall("Fab picture (tomato)", tomato_mesh, TOMATO_Y, TOMATO_Z,
                                       TOMATO_SIZE, yaw=TOMATO_YAW, roll=TOMATO_ROLL) is not None
except Exception as e:
    fail("obraz Tomato z Fab", e)
if not tomato_ok:
    spawn_mesh("Picture frame 1", (-570, -140, 245), (0.08, 1.05, 1.25))
    spawn_mesh("Picture canvas 1", (-565, -140, 245), (0.025, 0.88, 1.08))
painting_ok = False
try:
    painting_mesh = find_fab_mesh(PAINTING_KEYWORD)
    if painting_mesh:
        painting_ok = place_on_back_wall("Fab painting", painting_mesh, PAINTING_X, PAINTING_Z,
                                         PAINTING_HEIGHT, yaw=PAINTING_YAW, roll=PAINTING_ROLL) is not None
except Exception as e:
    fail("obraz z Fab", e)
if not painting_ok:
    spawn_mesh("Picture frame 2", (250, 470, 255), (1.15, 0.08, 1.25))
    spawn_mesh("Picture canvas 2", (250, 465, 255), (0.92, 0.025, 1.02))

# Teksty-wskazowki po angielsku (kazdy obrocony tak, by gracz mogl go przeczytac).
# ---- Napisy zagadek (kod do drzwi: 4231) ----
# Zagadka 1: list na biurku. Jesli istnieje Blueprint BP_Letter (patrz make_letter_blueprints.py),
# stawiamy go jako kartke, ktora gracz czyta klawiszem E. Jesli nie - zwykly napis na blacie.
LETTER_BP_PATH = "/Game/Blueprints/BP_Letter"
LETTER_TEXT = ("Welcome! To unlock the door, you must discover four hidden digits. "
               "Your journey begins with time, continues with knowledge, and ends with a message on the wall.")
LETTER_POS_X = DESK_POS_X - 15       # polozenie listu na biurku (cm)
LETTER_POS_Y = DESK_POS_Y - 25
LETTER_SIZE = (30.0, 21.0, 0.5)      # wymiary kartki: dlugosc, szerokosc, grubosc (cm)
LETTER_YAW = 10                      # obrot kartki na blacie (stopnie)
letter_ok = False
try:
    if asset_lib.does_asset_exist(LETTER_BP_PATH):
        letter_cls = asset_lib.load_blueprint_class(LETTER_BP_PATH)
        if letter_cls:
            letter = spawn_actor(letter_cls, (LETTER_POS_X, LETTER_POS_Y, desk_top_z + LETTER_SIZE[2] / 2.0 + 0.2),
                                 rot(yaw=LETTER_YAW))
            letter.set_actor_label("Letter paper (BP_Letter)")
            letter.set_editor_property("NoteText", unreal.Text(LETTER_TEXT))
            letter.set_actor_scale3d(vec([v / 100.0 for v in LETTER_SIZE]))
            lcomp = letter.get_component_by_class(unreal.StaticMeshComponent)
            if lcomp:
                if not lcomp.static_mesh:
                    lcomp.set_static_mesh(CUBE)
                lm = material_for("Letter paper")
                if lm:
                    lcomp.set_material(0, lm)
            letter_ok = True
        else:
            unreal.log_warning("[ForgottenRoom] Nie moge zaladowac klasy BP_Letter - daje zwykly napis.")
except Exception as e:
    fail("BP_Letter", e)
if not letter_ok:
    spawn_text("Puzzle 1 - letter on desk",
               "Welcome! To unlock the door,\nyou must discover four hidden\ndigits. Your journey begins\n"
               "with time, continues with\nknowledge, and ends with a\nmessage on the wall.",
               (LETTER_POS_X, LETTER_POS_Y, desk_top_z + 1), 5, pitch=90, yaw=-90)
# Zagadka 2: karteczka przy zegarze (zegar ma pokazywac 4:00).
spawn_text("Puzzle 2 - note near clock", "Only the hour matters.", (-190, 462, 175), 8,
           (0.85, 0.8, 0.65), yaw=-90)
# Zagadka 3: tytul na okladce ksiazki i kartka "w srodku" obok niej.
spawn_text("Puzzle 3 - book title", "The Second\nSecret",
           (DESK_POS_X + BOOK_OFFSET_X, DESK_POS_Y, book_top_z + 0.6), 5, (0.9, 0.75, 0.4),
           pitch=90, yaw=-90 + BOOK_YAW)
spawn_text("Puzzle 3 - note inside book", "Inside the book:\nThe answer is in the title.",
           (DESK_POS_X + BOOK_OFFSET_X, DESK_POS_Y - 35, desk_top_z + 1), 3.5, pitch=90, yaw=-90)
# Zagadka 4: napis na tylnej scianie.
spawn_text("Puzzle 4 - wall message", "Three keys, one exit.", (0, 462, 280), 18,
           (0.65, 0.12, 0.10), yaw=-90)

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

# Lampa wiszaca przy suficie; z jej zarowki wychodzi drugie biale swiatlo.
white_light_pos = (0, 0, 350)
lamp_light_ok = False          # True tylko, gdy lampa z Fab zostala postawiona
try:
    lamp_mesh = find_fab_mesh(LAMP_KEYWORD)
    if lamp_mesh:
        lamp_actor, _lt = place_on_floor("Fab pendant lamp", lamp_mesh, LAMP_X, LAMP_Y, LAMP_LENGTH,
                                         yaw=LAMP_YAW, base_z=100.0)
        if lamp_actor is not None:
            lo_, le_ = lamp_actor.get_actor_bounds(False)
            ll_ = lamp_actor.get_actor_location()
            dz_ = 379.0 - (lo_.z + le_.z)                 # gorna krawedz lampy dotyka sufitu (y=380)
            lamp_actor.set_actor_location(unreal.Vector(ll_.x, ll_.y, ll_.z + dz_), False, True)
            lamp_bottom = lo_.z - le_.z + dz_
            white_light_pos = (LAMP_X, LAMP_Y, lamp_bottom + LAMP_LIGHT_OFFSET * 2.0 * le_.z)
            lamp_light_ok = True
    else:
        unreal.log_warning("[ForgottenRoom] Nie znaleziono modelu lampy w /Game/Fab - drugie swiatlo (z lampy) pomijam.")
except Exception as e:
    fail("lampa z Fab", e)

# Oswietlenie: tylko czerwone, slabe i punktowe - reszta pokoju tonie w ciemnosci.
spawn_light(unreal.PointLight, "Dim red ceiling glow", (0, 0, 340), (0.55, 0.03, 0.02), 55, 900)
spawn_light(unreal.PointLight, "Red corner light", (-470, -350, 220), (0.70, 0.03, 0.02), 70, 500)
spawn_light(unreal.PointLight, "Red wardrobe light", (WARDROBE_X, 340, 260), (0.75, 0.05, 0.03), 60, 380)
spawn_light(unreal.SpotLight, "Doorway red spotlight", (0, -250, 360), (0.85, 0.08, 0.04), 260, 850,
            rotation=rot(pitch=-55, yaw=90), cone=55)

# Dwa biale swiatla: jedno pod sufitem na srodku, drugie z zarowki lampy wiszacej.
if WHITE_LIGHT_ENABLED:
    spawn_light(unreal.PointLight, "White ceiling light", (0, 0, 350), (1.0, 1.0, 1.0),
                WHITE_LIGHT_INTENSITY, WHITE_LIGHT_RADIUS)
if LAMP_LIGHT_ENABLED and lamp_light_ok:
    spawn_light(unreal.PointLight, "White lamp light", white_light_pos, (1.0, 1.0, 1.0),
                LAMP_LIGHT_INTENSITY, LAMP_LIGHT_RADIUS)

# Mgla (czerwonawa, objetosciowa) - smugi swiatla jak w horrorach.
if FOG_ENABLED:
    try:
        fog = spawn_actor(unreal.ExponentialHeightFog, (0, 0, 100))
        fog.set_actor_label("Horror fog")
        fog_comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fog_comp.set_editor_property("fog_density", float(FOG_DENSITY))
        fog_comp.set_editor_property("fog_inscattering_color", unreal.LinearColor(0.20, 0.01, 0.01, 1.0))
        fog_comp.set_editor_property("volumetric_fog", True)
    except Exception as e:
        fail("mgla", e)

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
    settings.set_editor_property("vignette_intensity", 0.85)
    settings.set_editor_property("override_film_grain_intensity", True)
    settings.set_editor_property("film_grain_intensity", 0.5)
    try:
        # Ciemniej: silnik nie rozjasnia pokoju (auto-ekspozycja) i ma stala korekte.
        settings.set_editor_property("override_auto_exposure_bias", True)
        settings.set_editor_property("auto_exposure_bias", float(EXPOSURE_BIAS))
    except Exception as e:
        fail("ekspozycja", e)
    try:
        # Wyblakle kolory = bardziej ponury klimat.
        settings.set_editor_property("override_color_saturation", True)
        settings.set_editor_property("color_saturation", unreal.Vector4(x=0.85, y=0.85, z=0.85, w=1.0))
    except Exception as e:
        fail("saturation", e)
    try:
        # Lekkie rozmycie kolorow na brzegach obrazu.
        settings.set_editor_property("override_scene_fringe_intensity", True)
        settings.set_editor_property("scene_fringe_intensity", 1.5)
    except Exception as e:
        fail("fringe", e)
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