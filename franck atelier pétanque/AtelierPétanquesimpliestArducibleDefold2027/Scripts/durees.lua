-- Durées des écrans, en secondes.
-- Mode test : game.project, section [atelier], test = 1  ->  durées courtes
-- Mettre test = 0 avant de livrer le jeu.
local test = sys.get_config_int("atelier.test", 0) == 1

local NORMAL = { splash = 10, accueil = 10, partie = 60, fin = 10 }
local TEST   = { splash = 1, accueil = 2,  partie = 8,  fin = 3  }

return test and TEST or NORMAL