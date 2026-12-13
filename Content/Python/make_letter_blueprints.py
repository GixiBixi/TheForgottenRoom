# -*- coding: utf-8 -*-
# The Forgotten Room - tworzy PUSTE pliki Blueprintow: BP_Letter (Actor) i WBP_Note (Widget).
# Uruchom: Narzedzia > Wykonaj skrypt Python. Logike (wezly) dodajesz recznie wg instrukcji.
# Skrypt niczego nie nadpisuje - jesli plik juz istnieje, pomija go.

import unreal

FOLDER = "/Game/Blueprints"
asset_lib = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

if not asset_lib.does_directory_exist(FOLDER):
    asset_lib.make_directory(FOLDER)


def make(name, asset_class, factory):
    path = "{}/{}".format(FOLDER, name)
    if asset_lib.does_asset_exist(path):
        unreal.log("[ForgottenRoom] {} juz istnieje - pomijam.".format(name))
        return
    try:
        asset = tools.create_asset(name, FOLDER, asset_class, factory)
        if asset:
            asset_lib.save_asset(path, False)
            unreal.log("[ForgottenRoom] Utworzono {}".format(path))
        else:
            unreal.log_warning("[ForgottenRoom] Nie udalo sie utworzyc {} - zrob go recznie (instrukcja).".format(name))
    except Exception as e:
        unreal.log_warning("[ForgottenRoom] {}: {} - zrob go recznie (instrukcja).".format(name, e))


# BP_Letter: Blueprint Class -> Actor
f = unreal.BlueprintFactory()
f.set_editor_property("parent_class", unreal.Actor)
make("BP_Letter", unreal.Blueprint, f)

# WBP_Note: Widget Blueprint (User Widget)
try:
    wf = unreal.WidgetBlueprintFactory()
    wf.set_editor_property("parent_class", unreal.UserWidget)
    make("WBP_Note", unreal.WidgetBlueprint, wf)
except Exception as e:
    unreal.log_warning("[ForgottenRoom] WBP_Note: {} - zrob go recznie (instrukcja).".format(e))
