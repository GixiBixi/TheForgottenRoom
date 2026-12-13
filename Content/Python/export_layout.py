# -*- coding: utf-8 -*-
# The Forgotten Room - eksport ulozenia obiektow z OTWARTEJ mapy (do pliku i do Output Log).
# Uruchom: Tools (Narzedzia) > Execute Python Script > wybierz ten plik.
# Skrypt NICZEGO nie zmienia w mapie - tylko odczytuje pozycje, obroty i skale.

import os
import unreal

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = actor_sub.get_all_level_actors()

lines = []
for a in actors:
    try:
        label = a.get_actor_label()
        cls = a.get_class().get_name()
        loc = a.get_actor_location()
        rot = a.get_actor_rotation()
        sc = a.get_actor_scale3d()
        mesh = ""
        if isinstance(a, unreal.StaticMeshActor):
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            m = comp.static_mesh if comp else None
            mesh = m.get_path_name() if m else ""
        lines.append("{} | {} | loc=({:.1f}, {:.1f}, {:.1f}) | rot(pitch,yaw,roll)=({:.1f}, {:.1f}, {:.1f}) | "
                     "scale=({:.3f}, {:.3f}, {:.3f}) | {}".format(
                         label, cls, loc.x, loc.y, loc.z, rot.pitch, rot.yaw, rot.roll,
                         sc.x, sc.y, sc.z, mesh))
    except Exception as e:
        lines.append("BLAD przy odczycie aktora: {}".format(e))

lines.sort()
text = "\n".join(lines)

path = os.path.join(unreal.Paths.project_saved_dir(), "ForgottenRoom_layout.txt")
with open(path, "w", encoding="utf-8") as f:
    f.write(text + "\n")

unreal.log("[ForgottenRoom] Zapisano {} obiektow do pliku: {}".format(len(lines), path))
unreal.log("[ForgottenRoom] ===== UKLAD OBIEKTOW =====\n" + text)
