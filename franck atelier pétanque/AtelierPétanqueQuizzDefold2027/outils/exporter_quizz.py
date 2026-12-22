#!/usr/bin/env python3
"""Exporte le quizz du Fanny Pétanque World Tour (Python/pygame) vers ce
projet Defold : données en JSON + médias recompressés dans quizz_data/
(custom_resources du game.project, chargés à la demande par le jeu).

    python3 -I outils/exporter_quizz.py [--source CHEMIN_WORLD_TOUR] [--force]

Sans IA : ffmpeg seulement. Un fichier déjà converti n'est pas refait
(sauf --force). Écrit aussi les polices (extra_characters = tous les
caractères non ASCII des textes du quizz).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

PROJET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_DEFAUT = os.path.expanduser("~/Projets/story/Arducible_Fanny_Petanque_World_Tour")
DATA = os.path.join(PROJET, "quizz_data")

# Polices du quizz (tailles reprises de main_quizz.py pour 1080 px de haut)
POLICES = {
    "quizz_titre": ("DejaVuSans", 59),     # QUIZ_FONT_TITLE   0.055
    "quizz_question": ("DejaVuSans", 45),  # QUIZ_FONT_QUESTION 0.042
    "quizz_choix": ("DejaVuSans", 41),     # QUIZ_FONT_CHOICE  0.038
    "quizz_recap": ("DejaVuSans", 65),     # QUIZ_FONT_RECAP   0.06
    # draw_text() du World Tour (écrans titre / fin) : Alfa Slab One, H/10 et H/20
    "affiche_grand": ("AlfaSlabOne-Regular", 108),
    "affiche_petit": ("AlfaSlabOne-Regular", 54),
}


def hash_voix(texte):
    # Même règle que Scripts/quiz_audio.py du World Tour
    return hashlib.sha1(texte.encode("utf-8")).hexdigest()[:20]


def ffmpeg(args, sortie, force):
    if os.path.exists(sortie) and not force:
        return False
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    tmp = sortie + ".tmp" + os.path.splitext(sortie)[1]
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y"] + args + [tmp], check=True)
    os.replace(tmp, sortie)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=SOURCE_DEFAUT)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    a = ap.parse_args()
    src = a.source
    sys.path.insert(0, src)
    from Scripts.quiz_questions import QUIZ_QUESTIONS
    from Scripts.dialogues import WORLD_TOUR_COUNTRIES, WORLD_TOUR_MODES

    assert len(QUIZ_QUESTIONS) == len(WORLD_TOUR_COUNTRIES), "pays et questions désalignés"
    tts_dir = os.path.join(src, "assets/Sounds/QuizzTTS")
    taches = []  # (args ffmpeg, sortie)
    manques = {"voix": 0, "hymne": [], "fond": [], "portrait": []}
    voix_vues = set()

    def voix(texte):
        h = hash_voix(texte)
        mp3 = os.path.join(tts_dir, h + ".mp3")
        if not os.path.exists(mp3):
            manques["voix"] += 1
            return ""
        if h not in voix_vues:
            voix_vues.add(h)
            taches.append((["-i", mp3, "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "2"],
                           os.path.join(DATA, "voix", h + ".ogg")))
        return h

    pays = []
    for tier, (nom, slug, _texte) in enumerate(WORLD_TOUR_COUNTRIES):
        base = f"{tier + 1:03d}_{slug}"
        fond = os.path.join(src, "assets/Images/BackgroundWorldTour", base + ".jpg")
        portrait = os.path.join(src, "assets/Images/FannyWorldTour", base + ".png")
        hymne = os.path.join(src, "assets/Sounds/AnthemsWorldTour", base + ".mp3")
        p = {"nom": nom, "slug": slug, "fond": "", "portrait": "", "hymne": "", "questions": []}
        if os.path.exists(fond):
            p["fond"] = f"fonds/{base}.jpg"
            taches.append((["-i", fond, "-vf", "scale=1920:1080", "-q:v", "4"], os.path.join(DATA, p["fond"])))
        else:
            manques["fond"].append(nom)
        if os.path.exists(portrait):
            p["portrait"] = f"portraits/{base}.png"
            taches.append((["-i", portrait, "-vf", "scale=-2:320:flags=lanczos"], os.path.join(DATA, p["portrait"])))
        else:
            manques["portrait"].append(nom)
        if os.path.exists(hymne):
            p["hymne"] = f"hymnes/{base}.ogg"
            taches.append((["-i", hymne, "-ac", "1", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "3"],
                           os.path.join(DATA, p["hymne"])))
        else:
            manques["hymne"].append(nom)
        for question, choix, bonne, explication in QUIZ_QUESTIONS[tier]:
            assert len(choix) == 3 and 0 <= bonne <= 2
            p["questions"].append({
                "q": question, "choix": list(choix), "bonne": bonne + 1,  # 1..3 côté Lua
                "explication": explication,
                "voix_q": voix(question), "voix_choix": [voix(c) for c in choix],
                "voix_explication": voix(explication),
            })
        pays.append(p)

    modes = [{"nom": nom, "pays": [t + 1 for t in tiers]} for nom, tiers in WORLD_TOUR_MODES]

    # Écrans, musiques, bruitages, boules
    A = os.path.join(src, "assets")
    taches += [
        (["-i", f"{A}/Images/TitleScreenWorldTour.jpg", "-vf", "scale=1920:1080", "-q:v", "3"], f"{DATA}/ecrans/titre.jpg"),
        (["-i", f"{A}/Images/EndingScreenWorldTour.jpg", "-vf", "scale=1920:1080", "-q:v", "3"], f"{DATA}/ecrans/fin.jpg"),
        (["-i", f"{A}/Images/Boule.png"], f"{DATA}/ecrans/boule.png"),
        (["-i", f"{A}/Images/BouleGold.png"], f"{DATA}/ecrans/boule_or.png"),
    ]
    # Sons fixes : dans assets/ (composants son classiques, pas chargés à la demande)
    snd = os.path.join(PROJET, "assets/Sounds")
    taches += [
        (["-i", f"{A}/Sounds/intro.wav", "-c:a", "libvorbis", "-q:a", "4"], f"{snd}/intro.ogg"),
        (["-i", f"{A}/Sounds/Arducible vibe.mp3", "-c:a", "libvorbis", "-q:a", "4"], f"{snd}/menu.ogg"),
        # Fichiers factices (0,1 s de silence) que le jeu remplace par resource.set_sound :
        # un fichier distinct par composant, sinon ils partageraient la même ressource.
        *[(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.1", "-c:a", "libvorbis"], f"{snd}/{n}.ogg")
          for n in ("factice_voix", "factice_hymne_a", "factice_hymne_b")],
    ]

    print(f"{len(pays)} pays, {sum(len(p['questions']) for p in pays)} questions, {len(taches)} fichiers à préparer")
    faits = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for i, ok in enumerate(ex.map(lambda t: ffmpeg(t[0], t[1], a.force), taches), 1):
            faits += ok
            if i % 200 == 0:
                print(f"  {i}/{len(taches)}", flush=True)
    print(f"{faits} fichier(s) converti(s), {len(taches) - faits} déjà à jour")

    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "quiz.json"), "w", encoding="utf-8") as f:
        json.dump({"pays": pays, "modes": modes}, f, ensure_ascii=False, separators=(",", ":"))

    # Polices : tous les caractères non ASCII rencontrés
    textes = [m["nom"] for m in modes] + [p["nom"] for p in pays]
    for p in pays:
        for q in p["questions"]:
            textes += [q["q"], q["explication"], *q["choix"]]
    textes.append("«»—éèêàçôûùÉ’…")
    extra = "".join(sorted({c for t in textes for c in t if ord(c) > 126}))
    fdir = os.path.join(PROJET, "assets/fonts")
    for nom, (ttf, taille) in POLICES.items():
        with open(os.path.join(fdir, nom + ".font"), "w", encoding="utf-8") as f:
            f.write(f'font: "/assets/fonts/{ttf}.ttf"\nmaterial: "/builtins/fonts/font.material"\n'
                    f"size: {taille}\nantialias: 1\nalpha: 1.0\noutline_alpha: 0.0\noutline_width: 0.0\n"
                    f"shadow_alpha: 0.0\nshadow_blur: 0\nshadow_x: 0.0\nshadow_y: 0.0\n"
                    f"extra_characters: {json.dumps(extra, ensure_ascii=False)}\n"
                    f"output_format: TYPE_BITMAP\nall_chars: false\ncache_width: 0\ncache_height: 0\n"
                    f"render_mode: MODE_SINGLE_LAYER\n")

    print(f"voix manquantes : {manques['voix']} texte(s) (joués en silence)")
    for k in ("fond", "portrait", "hymne"):
        print(f"{k} absent : {len(manques[k])} {', '.join(manques[k])}")
    taille = sum(os.path.getsize(os.path.join(r, n)) for r, _d, fs in os.walk(DATA) for n in fs)
    print(f"quizz_data : {taille / 1e6:.0f} Mo")


if __name__ == "__main__":
    main()
