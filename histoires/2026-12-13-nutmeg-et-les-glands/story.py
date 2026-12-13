# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Nutmeg and the Acorns"
TITLE_LINES = [("Nutmeg", 130), ("and the Acorns", 54)]     # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "nutmeg"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "nutmeg": 500}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson d'automne qui sautille comme un écureuil
MELODY = [62, 66, 69, 74, 73, 69, 71, None, 67, 71, 74, 71, 69, 66, 64, None,
          66, 69, 74, 78, 76, 74, 73, None, 71, 73, 74, 76, 69, 66, 62, None,
          74, 73, 71, 69, 71, 73, 74, None, 66, 64, 62, 64, 66, 69, 62, None]
BASS = [38, 45, 43, 38, 40, 45, 43, 38]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t) ("hic", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 13.3), ("boing", 16.6), ("oops", 17.3), ("boing", 20.7),
       ("shimmer", 29.0), ("sad", 33.4), ("sad", 46.4), ("boing", 51.7),
       ("boing", 53.4), ("hic", 54.6), ("boing", 54.4), ("hic", 55.6), ("boing", 55.4), ("hic", 56.6),
       ("oops", 56.9), ("shimmer", 67.6), ("oops", 72.0), ("boing", 75.0), ("joy", 79.9),
       ("hic", 86.0), ("hic", 86.8), ("hic", 87.6), ("shimmer", 91.5), ("sad", 96.4),
       ("shimmer", 101.4), ("noise", 114.6, 117.4), ("shimmer", 117.2),
       ("boing", 121.2), ("boing", 122.8), ("boing", 124.4), ("joy", 126.0), ("shimmer", 128.6),
       ("shimmer", 132.4), ("boing", 136.8), ("boing", 137.8), ("joy", 139.0),
       ("joy", 144.5), ("boing", 145.2), ("boing", 146.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a cool autumn afternoon in Sunny Meadow.", 4.8, 9.0),
    ("Nuno swings on the vine. Whee!", 13.6, 16.9),
    ("Whoops! Nuno lands in the big leaf pile!", 18.0, 21.8),
    ("This is Nutmeg, a little squirrel, with lots of acorns.", 32.4, 37.0),
    ("Her cozy house is high up in the tree.", 43.6, 47.6),
    ("Nuno bumps the acorns up with his head.", 52.8, 56.4),
    ("Bonk, bonk, bonk! The acorns fall back down!", 57.4, 61.2),
    ("Flutter lifts one little acorn. Up, up...", 68.0, 71.8),
    ("It is too heavy! It lands on Lulu's head!", 75.4, 79.4),
    ("Nutmeg puts acorns in her cheeks. Mmmf!", 85.4, 89.2),
    ("Only three acorns! That will take all day.", 95.4, 99.4),
    ("Nuno has an idea: a basket on the vine!", 104.4, 108.4),
    ("Everyone fills the basket. Flutter ties the vine.", 114.4, 118.4),
    ("Nuno and Lulu pull. One, two, three!", 120.6, 124.4),
    ("Up goes the basket! The acorns are safe!", 126.4, 130.2),
    ("Look! The first snowflakes are falling!", 132.6, 136.4),
    ("Nutmeg shares her yummy nut cookies with everyone.", 139.0, 143.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Hello, Lulu!", "up"),
    ("lulu", 1.8, "Hi, Nuno! So many leaves!", "up"),
    ("nuno", 9.4, "Look! A long vine!", "up"),
    ("lulu", 11.0, "Be careful, Nuno!", "up"),
    ("nuno", 22.4, "Hee hee! Again!", "up"),
    ("lulu", 24.0, "You look like a leaf monster!", "up"),
    ("flutter", 27.4, "Hello, friends!", "up"),
    ("flutter", 28.9, "I see it from up here!", "up"),
    ("flutter", 30.6, "Someone needs help!", "up"),
    ("lulu", 37.4, "Hello! What is wrong?", "up"),
    ("nutmeg", 39.0, "Snow is coming soon!", "up"),
    ("nutmeg", 40.8, "My acorns must go up to my house.", "up"),
    ("nutmeg", 48.0, "It is so far up!", "up"),
    ("nuno", 49.6, "Don't worry! I can help!", "up"),
    ("nuno", 51.4, "Let's go!", "up"),
    ("lulu", 61.6, "Are you okay, Nuno?", "up"),
    ("nuno", 63.2, "Yes! Acorn rain! Hee hee!", "up"),
    ("flutter", 65.4, "My turn! I can carry one!", "up"),
    ("lulu", 79.8, "Look! An acorn hat!", "up"),
    ("flutter", 81.4, "Sorry, Lulu! Hee hee!", "up"),
    ("nutmeg", 83.2, "I can carry them in my cheeks!", "up"),
    ("nutmeg", 89.4, "Mmmf! Mmmf!", "up"),
    ("nutmeg", 99.8, "Oh no. There are so many!", "up"),
    ("nuno", 101.6, "Wait! The vine!", "up"),
    ("nuno", 103.0, "Like my swing!", "up"),
    ("nuno", 108.8, "Acorns go in the basket...", "up"),
    ("nutmeg", 110.6, "And we pull it up!", "up"),
    ("lulu", 112.4, "We can do it together!", "up"),
    ("nuno", 124.8, "Pull! Pull!", "up"),
    ("nutmeg", 130.8, "Thank you, friends!", "up"),
    ("nutmeg", 136.8, "Wheee!", "up"),
    ("lulu", 143.4, "Yummy! Thank you!", "up"),
    ("nuno", 144.8, "Hooray! Boing boing!", "up"),
    ("nutmeg", 146.3, "Bye-bye! See you soon!", "up"),
]
