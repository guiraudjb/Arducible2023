-- Outils partagés par les écrans GUI du quizz : données (quizz_data/quiz.json,
-- produit par outils/exporter_quizz.py), images chargées à la demande,
-- textes sur panneaux, couleurs et high score.
local M = {}

M.L, M.H = 1920, 1080

-- Couleurs du texte du quizz (QUIZ_COLORS de main_quizz.py), lisibles sur panneau clair
local function rgb(r, g, b, a) return vmath.vector4(r / 255, g / 255, b / 255, (a or 255) / 255) end
M.COULEUR = {
	faux    = rgb(150, 15, 15),   -- 1 : mauvaise réponse choisie
	orange  = rgb(170, 80, 0),    -- 2
	neutre  = rgb(100, 70, 10),   -- 3 : choix non sélectionné pendant le feedback
	texte   = rgb(15, 25, 70),    -- 4 : texte par défaut
	bonne   = rgb(10, 110, 30),   -- 5 : bonne réponse
}
M.PANNEAU = rgb(245, 240, 222, 225)
M.PAD_X, M.PAD_Y = 14, 8

-- Palette « affiche » de draw_text() (Scripts/init.py) : couleur sombre (ombre) + claire
M.AFFICHE = {
	rouge  = { rgb(150, 40, 35),  rgb(206, 96, 72) },
	orange = { rgb(168, 110, 40), rgb(224, 164, 80) },
	jaune  = { rgb(172, 140, 50), rgb(230, 196, 120) },
	bleu   = { rgb(50, 90, 110),  rgb(108, 160, 182) },
	vert   = { rgb(70, 100, 50),  rgb(138, 168, 96) },
}

-- Partie en cours, partagée entre écrans (shared_state = 1)
M.partie = { mode = 1, score = 0, max = 0, tour_complet = true, record = false }

-- Mode test : game.project [atelier] test = 1
M.TEST = sys.get_config_int("atelier.test", 0) == 1

-- Données ------------------------------------------------------------------
local donnees
function M.donnees()
	if not donnees then
		donnees = json.decode(sys.load_resource("/quizz_data/quiz.json"))
	end
	return donnees
end

function M.total_questions()
	return #M.donnees().pays * 5
end

-- Coordonnées : les positions du jeu pygame sont données depuis le haut de
-- l'écran ; la GUI Defold compte depuis le bas.
function M.pos(x, y_depuis_haut)
	return vmath.vector3(x, M.H - y_depuis_haut, 0)
end

-- Images à la demande ------------------------------------------------------
-- Charge quizz_data/<chemin> dans une texture GUI nommée `id` (remplacée si
-- elle existe déjà). Renvoie largeur, hauteur, ou nil si le fichier manque.
function M.texture(id, chemin)
	if not chemin or chemin == "" then return nil end
	local data = sys.load_resource("/quizz_data/" .. chemin)
	if not data then return nil end
	local img = image.load(data)
	if not img then return nil end
	local ok, code = gui.new_texture(id, img.width, img.height, img.type, img.buffer, false)
	if not ok and code == gui.RESULT_TEXTURE_ALREADY_EXISTS then
		ok = gui.set_texture_data(id, img.width, img.height, img.type, img.buffer, false)
	end
	if not ok then return nil end
	return img.width, img.height
end

-- Boîte affichant une image chargée : `taille` en pixels écran, pivot donné
function M.image(id, chemin, pos, taille, pivot)
	local n = gui.new_box_node(pos, taille or vmath.vector3(M.L, M.H, 0))
	gui.set_pivot(n, pivot or gui.PIVOT_CENTER)
	local w, h = M.texture(id, chemin)
	if w then gui.set_texture(n, id) else gui.set_enabled(n, false) end
	return n, w, h
end

-- Textes ---------------------------------------------------------------------
-- Texte sur panneau clair (draw_quiz_text / draw_quiz_text_wrapped). `largeur`
-- = largeur max (retour à la ligne), nil = une seule ligne. Le texte est centré
-- horizontalement sur pos.x ; pos.y = haut du bloc (pivot nord) si `haut`,
-- sinon centre vertical.
function M.texte_panneau(texte, pos, police, couleur, largeur, haut)
	local panneau = gui.new_box_node(pos, vmath.vector3(1, 1, 0))
	gui.set_color(panneau, M.PANNEAU)
	local t = gui.new_text_node(pos, "")
	gui.set_font(t, police)
	gui.set_color(t, couleur)
	local obj = { panneau = panneau, texte = t, pos = pos, largeur = largeur, haut = haut }
	M.maj_texte(obj, texte, couleur)
	return obj
end

function M.maj_texte(obj, texte, couleur)
	local t, p = obj.texte, obj.panneau
	gui.set_text(t, texte)
	if couleur then gui.set_color(t, couleur) end
	if obj.largeur then
		gui.set_line_break(t, true)
		gui.set_size(t, vmath.vector3(obj.largeur, 0, 0))
	end
	local m = resource.get_text_metrics(gui.get_font_resource(gui.get_font(t)), texte, {
		width = obj.largeur or 0, line_break = obj.largeur ~= nil,
		leading = gui.get_leading(t), tracking = gui.get_tracking(t),
	})
	local w, h = m.width, m.height
	gui.set_size(p, vmath.vector3(w + 2 * M.PAD_X, h + 2 * M.PAD_Y, 0))
	if obj.haut then
		gui.set_pivot(t, gui.PIVOT_N)
		gui.set_pivot(p, gui.PIVOT_N)
		gui.set_position(t, obj.pos - vmath.vector3(0, M.PAD_Y, 0))
		gui.set_position(p, obj.pos)
	else
		gui.set_position(t, obj.pos)
		gui.set_position(p, obj.pos)
	end
	local vide = texte == ""
	gui.set_enabled(t, not vide)
	gui.set_enabled(p, not vide)
end

function M.montrer(obj, oui)
	gui.set_enabled(obj.texte, oui)
	gui.set_enabled(obj.panneau, oui)
end

-- Texte « affiche » de draw_text() : couleur claire avec ombre portée sombre
function M.affiche(texte, pos, police, couleur)
	local c = M.AFFICHE[couleur]
	local decal = police == "affiche_grand" and 5 or 3
	local ombre = gui.new_text_node(pos + vmath.vector3(decal, -decal, 0), texte)
	local t = gui.new_text_node(pos, texte)
	for _, n in ipairs({ ombre, t }) do gui.set_font(n, police) end
	gui.set_color(ombre, c[1])
	gui.set_color(t, c[2])
	return { ombre = ombre, texte = t }
end

function M.maj_affiche(obj, texte)
	gui.set_text(obj.ombre, texte)
	gui.set_text(obj.texte, texte)
end

function M.montrer_affiche(obj, oui)
	gui.set_enabled(obj.ombre, oui)
	gui.set_enabled(obj.texte, oui)
end

-- High score (mode Tour complet seulement) -----------------------------------
local fichier_score = sys.get_save_file("FannyWorldTourQuizz", "highscore")

function M.high_score()
	return (sys.load(fichier_score) or {}).score or 0
end

function M.enregistrer_high_score(score)
	sys.save(fichier_score, { score = score })
end

-- Boule visée (1 = gauche, 2 = centre, 3 = droite) : touches E/R/T (socle,
-- clavier) ou toucher / clic sur le tiers gauche, central ou droit de l'écran
-- (tablette, téléphone). nil pour toute autre action.
local HIT = { [hash("hit1")] = 1, [hash("hit2")] = 2, [hash("hit3")] = 3 }
function M.boule(action_id, action)
	if not action.pressed then return nil end
	if HIT[action_id] then return HIT[action_id] end
	if action_id == hash("touch") and action.x then
		return math.min(3, math.max(1, math.floor(action.x / (M.L / 3)) + 1))
	end
end

-- Changement d'écran / musique (Scripts/main.script)
function M.ecran(nom)
	msg.post("main:/loader#main", "changeScene", { newScene = nom })
end

function M.musique(piste, fondu)
	msg.post("main:/loader#main", "musique", { piste = piste, fondu = fondu })
end

return M
