# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Chip and the Little Seed"
TITLE_LINES = [("Chip", 130), ("and the Little Seed", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "chip"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "chip": 400}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson de printemps qui gazouille
MELODY = [62, 66, 69, 74, 73, 71, 69, None, 71, 73, 74, 69, 66, 69, 62, None,
          64, 66, 67, 71, 69, 67, 66, None, 67, 69, 71, 73, 74, 69, 74, None,
          74, 73, 71, 69, 71, 69, 66, None, 67, 66, 64, 66, 62, 64, 62, None]
BASS = [38, 45, 43, 38, 35, 43, 45, 38]
BEAT = 0.26
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 11.7), ("boing", 18.4), ("joy", 19.0),
       ("shimmer", 19.8), ("sad", 28.6), ("sad", 44.0),
       ("noise", 55.6, 56.4), ("boing", 57.0), ("boing", 57.9), ("oops", 59.6),
       ("noise", 66.0, 67.0), ("shimmer", 71.6), ("oops", 76.6), ("boing", 79.0), ("boing", 80.9),
       ("noise", 93.5, 94.5), ("sad", 100.2),
       ("shimmer", 104.6), ("joy", 108.4),
       ("noise", 115.2, 115.8), ("boing", 116.6), ("boing", 117.8), ("noise", 118.3, 120.6),
       ("shimmer", 121.2), ("joy", 123.6), ("shimmer", 128.6), ("shimmer", 133.6), ("joy", 134.4),
       ("shimmer", 136.4), ("joy", 141.0), ("shimmer", 144.0), ("joy", 146.6)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a sunny spring morning by the waterfall.", 4.8, 8.8),
    ("Nuno hides behind a little bush. Can you see him?", 14.4, 18.2),
    ("But look... Someone is coming with a watering can.", 24.4, 28.2),
    ("It is a little chipmunk. His name is Chip.", 31.6, 35.4),
    ("Chip planted a tiny seed in his little garden.", 39.4, 43.6),
    ("The seed needs water. But the water is far away.", 47.6, 51.8),
    ("Oh no! The water splashed out on the way!", 59.8, 63.4),
    ("Flutter carries one little drop of water.", 72.0, 75.8),
    ("Flutter tumbles down and lands on Chip's head!", 82.6, 86.4),
    ("Lulu fills the can and walks very, very slowly.", 91.4, 95.2),
    ("Drip, drip, drip... The can is empty again!", 98.8, 102.6),
    ("Everyone stands in a line. Flutter covers the hole.", 111.8, 115.6),
    ("Pass, pass, pour! The water reaches the seed!", 119.4, 123.2),
    ("A tiny green sprout pops up!", 125.0, 128.2),
    ("It grows and grows into a big rainbow flower!", 130.2, 134.0),
    ("Little flowers pop up all around the garden!", 136.6, 140.4),
    ("When we help each other, good things grow!", 143.0, 146.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.3, "Good morning, Nuno!", "up"),
    ("lulu", 9.2, "Let's play hide and seek!", "up"),
    ("nuno", 11.0, "Okay! I hide!", "up"),
    ("lulu", 12.6, "Where is Nuno?", "up"),
    ("nuno", 18.4, "Boo! Here I am!", "up"),
    ("lulu", 19.9, "Hee hee! I saw your horns!", "up"),
    ("flutter", 21.9, "Good morning, friends!", "right"),
    ("chip", 28.8, "Oh dear... my little seed...", "up"),
    ("chip", 35.8, "Hello. I am Chip.", "up"),
    ("nuno", 37.4, "Why are you sad, Chip?", "up"),
    ("chip", 44.0, "But the ground is so dry!", "up"),
    ("lulu", 45.8, "The seed is thirsty!", "up"),
    ("nuno", 52.1, "Don't worry! I am super fast!", "up"),
    ("nuno", 54.2, "Let's go!", "up"),
    ("nuno", 56.6, "Boing boing!", "up"),
    ("chip", 58.0, "Slow down, Nuno!", "up"),
    ("nuno", 63.8, "Oops! It's empty!", "up"),
    ("chip", 65.3, "Hee hee! You are all wet!", "up"),
    ("nuno", 67.2, "Brrr! Sorry, Chip!", "up"),
    ("flutter", 69.4, "My turn! I can help!", "right"),
    ("flutter", 76.0, "Oh! Slippery!", "right"),
    ("nuno", 77.2, "Ah... ah... CHOO!", "up"),
    ("flutter", 79.0, "Whoaaa!", "right"),
    ("chip", 86.7, "Hee hee! Hello, Flutter!", "up"),
    ("flutter", 88.3, "Oops! Hello, Chip!", "right"),
    ("lulu", 89.8, "My turn! I will go slowly.", "up"),
    ("lulu", 95.5, "Slowly... slowly...", "up"),
    ("nuno", 97.2, "You can do it, Lulu!", "up"),
    ("flutter", 102.9, "I see it from up here!", "right"),
    ("flutter", 104.6, "There is a little hole!", "right"),
    ("chip", 106.3, "I know! Let's make a line!", "up"),
    ("lulu", 108.3, "We can do it together!", "up"),
    ("flutter", 110.0, "I can cover the hole!", "right"),
    ("chip", 115.8, "Here, Lulu!", "up"),
    ("lulu", 117.0, "Here, Nuno!", "up"),
    ("nuno", 118.2, "Splash!", "up"),
    ("chip", 123.6, "Look! It's growing!", "up"),
    ("nuno", 128.4, "Wow!", "up"),
    ("chip", 134.5, "Thank you, friends!", "up"),
    ("lulu", 140.6, "So pretty!", "up"),
    ("nuno", 141.6, "Hooray!", "up"),
    ("chip", 146.8, "Bye bye!", "up"),
]
