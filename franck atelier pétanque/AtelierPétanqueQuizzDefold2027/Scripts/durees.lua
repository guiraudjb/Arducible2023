-- Durées en secondes (config.ini du World Tour : splash 7, intro 10, ending 10 ;
-- délais du quizz de main_quizz.py). Aucune limite de temps pour répondre.
-- Mode test : game.project, section [atelier], test = 1  ->  écrans courts.
-- Mettre test = 0 avant de livrer le jeu.
local test = sys.get_config_int("atelier.test", 0) == 1

local NORMAL = { splash = 7, accueil = 10, fin = 10, feedback = 1.5, explication = 4.5, recap = 2.5 }
local TEST   = { splash = 1, accueil = 2,  fin = 3,  feedback = 1.5, explication = 4.5, recap = 2.5 }

return test and TEST or NORMAL
