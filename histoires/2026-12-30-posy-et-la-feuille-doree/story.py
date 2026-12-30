# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Posy and the Golden Leaf"
TITLE_LINES = [("Posy", 130), ("and the Golden Leaf", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "posy"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "posy": 390, "grandma": 250}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite valse d'automne qui se balance comme une feuille
MELODY = [62, 66, 69, 74, 73, 69, 71, None, 67, 71, 74, 71, 69, 66, 64, None,
          62, 64, 66, 69, 71, 69, 66, None, 69, 67, 66, 64, 66, 62, 62, None]
BASS = [38, 43, 45, 38, 35, 43, 45, 38]
BEAT = 0.30

# Bruitages : ("sad", t) ("noise", t0, t1) vent ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("tap", t) petit « toc », ("swish", t) feuille qui file, ("achoo", t) éternuement
SFX = [("noise", 5.0, 8.0), ("tap", 10.2), ("tap", 10.6), ("tap", 11.0), ("joy", 12.0),
       ("achoo", 19.6), ("swish", 19.8), ("joy", 21.0),
       ("noise", 22.4, 25.4), ("shimmer", 24.6), ("sad", 47.8),
       ("boing", 55.8), ("tap", 57.4), ("oops", 57.6), ("boing", 57.9),
       ("tap", 71.2), ("tap", 72.0), ("tap", 72.8), ("shimmer", 74.4), ("swish", 75.0), ("swish", 77.0),
       ("swish", 79.0), ("oops", 82.2), ("noise", 84.4, 88.4), ("swish", 85.0),
       ("swish", 95.0), ("swish", 96.8), ("boing", 98.8), ("oops", 99.2), ("joy", 107.8), ("sad", 109.4),
       ("shimmer", 111.4), ("joy", 117.0),
       ("swish", 126.0), ("swish", 128.4), ("swish", 130.8), ("shimmer", 133.0), ("joy", 133.4),
       ("shimmer", 140.4), ("joy", 146.2), ("shimmer", 146.4),
       ("noise", 150.2, 153.4), ("joy", 151.8), ("joy", 156.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a windy autumn day in Sunny Meadow.", 4.8, 8.6),
    ("Nuno thinks the falling leaves are a snack!", 13.0, 16.8),
    ("Flutter the butterfly rides on the wind.", 22.4, 26.0),
    ("Here comes Posy, the little skunk, with her basket.", 30.8, 35.0),
    ("The last golden leaf is high up on the big tree.", 43.0, 47.2),
    ("Bonk! The tree shakes, but the leaf holds on.", 58.6, 62.4),
    ("Flutter pulls and pulls the golden leaf.", 71.0, 74.6),
    ("Pop! Flutter floats away with the leaf!", 77.6, 81.4),
    ("Now the wind makes the leaf dance and dance.", 88.6, 92.4),
    ("Bump! Nuno and Lulu are covered in leaves!", 101.0, 104.8),
    ("Everyone stands very still. Shhh!", 119.4, 122.6),
    ("The golden leaf sways down, left and right.", 124.0, 127.8),
    ("It lands softly on Posy's fluffy tail!", 134.0, 137.6),
    ("Now the golden leaf is on top of the crown.", 141.6, 145.2),
    ("Grandma loves her golden crown.", 148.0, 151.0),
    ("When we wait together, good things come.", 153.2, 157.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.0, "Hello, Nuno! Look, leaves!", "up"),
    ("nuno", 8.8, "Ooh! A red one!", "up"),
    ("nuno", 10.4, "Munch, munch! Yummy!", "up"),
    ("lulu", 11.8, "Nuno! Leaves are for playing!", "up"),
    ("nuno", 17.0, "Okay! Just one more...", "up"),
    ("nuno", 18.6, "Ah... ah...", "up"),
    ("lulu", 20.6, "Hee hee! A leaf hat!", "up"),
    ("flutter", 26.4, "Hello, friends! Wheee, windy!", "up"),
    ("posy", 28.6, "Oh dear, oh dear...", "up"),
    ("posy", 35.4, "Hello! I am Posy.", "up"),
    ("posy", 37.0, "I made a leaf crown for my Grandma.", "up"),
    ("nuno", 39.6, "Ooh, so pretty!", "up"),
    ("posy", 41.0, "But it needs a golden leaf on top.", "up"),
    ("posy", 47.6, "It is too high. I can not reach it!", "up"),
    ("lulu", 50.2, "Do not worry, Posy. We will help!", "up"),
    ("nuno", 52.4, "Let's go! I will shake the tree!", "up"),
    ("nuno", 62.8, "Oops! I see little stars!", "up"),
    ("lulu", 64.6, "Oh, Nuno!", "up"),
    ("flutter", 66.4, "My turn! I can fly up there!", "up"),
    ("flutter", 75.2, "Whoa! Wheee!", "up"),
    ("flutter", 82.4, "Hey! Who turned off the light?", "up"),
    ("posy", 85.4, "Oh no! The wind took it!", "up"),
    ("lulu", 92.8, "My turn! I will catch it!", "up"),
    ("nuno", 95.4, "Me too! Boing boing!", "up"),
    ("nuno", 105.4, "Lulu! You look like a little tree!", "up"),
    ("lulu", 107.4, "Hee hee! So do you!", "up"),
    ("posy", 109.2, "The leaf will never come down.", "up"),
    ("flutter", 111.4, "Wait! I see it from up here!", "up"),
    ("flutter", 113.2, "When the wind stops, it floats down.", "up"),
    ("posy", 115.4, "And my tail is soft, like a pillow!", "up"),
    ("lulu", 117.4, "We can do it together!", "up"),
    ("flutter", 122.8, "Look! The wind stopped!", "up"),
    ("nuno", 128.2, "Mmm... it looks so yummy...", "up"),
    ("lulu", 130.0, "Nuno! No munching!", "up"),
    ("flutter", 131.6, "Left... right... now!", "up"),
    ("posy", 138.0, "I caught it! Hooray!", "up"),
    ("posy", 139.8, "Thank you, my friends!", "up"),
    ("posy", 144.8, "Grandma! This is for you!", "up"),
    ("grandma", 147.6, "Oh my! It is so beautiful!", "up"),
    ("nuno", 151.4, "Leaf dance! Wheee!", "up"),
]
