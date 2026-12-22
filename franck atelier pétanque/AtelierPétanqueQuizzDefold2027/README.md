# Fanny Pétanque World Tour — Quizz (Defold)

Portage Defold du quizz du *Fanny Pétanque World Tour* (`main_quizz.py`, Python/pygame),
sur la base du projet *Simpliest Atelier Petanque Shooting* 2027.

- 115 pays × 5 questions (pétanque et culture générale), modes **Tour complet** ou un continent.
- Réponse avec les trois boules du socle : **E** (gauche), **R** (centre), **T** (droite).
  Sur tablette ou téléphone : toucher le tiers gauche, central ou droit de l'écran.
- **Pas de chronomètre** : le joueur a tout son temps pour répondre.
- Après chaque réponse : bonne réponse en vert (boule dorée), explication lue par la voix
  (E/R/T pour passer), récap du pays, puis pays suivant (fond, portrait de Fanny, hymne).
- High score du Tour complet enregistré sur la machine.

Autres touches : Échap (ou Retour sur Android) = quitter, ← = couper/remettre la musique, → = retour à l'écran titre.

## Données et médias

`quizz_data/` (custom_resources) est généré depuis le dépôt du World Tour, sans IA :

    python3 -I outils/exporter_quizz.py --source ~/Projets/story/Arducible_Fanny_Petanque_World_Tour

Le script écrit `quizz_data/quiz.json`, convertit les fonds, portraits, hymnes et voix
(ogg, Defold ne lit pas le mp3) et régénère les polices `assets/fonts/*.font`
(caractères accentués des questions). À relancer quand les questions changent.

## Mode test

`game.project`, section `[atelier]`, `test = 1` : écrans titre/décompte/fin raccourcis et
touche **F8** pour sauter au dernier pays du mode. Remettre `test = 0` avant de livrer.
