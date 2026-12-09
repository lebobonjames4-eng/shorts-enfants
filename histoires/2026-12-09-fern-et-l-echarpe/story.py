# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Fern and the Red Scarf"
TITLE_LINES = [("Fern", 130), ("and the Red Scarf", 54)]    # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "fern"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "fern": 470, "chick": 680}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite marche douce dans la neige
MELODY = [65, 69, 72, 69, 70, 74, 72, None, 69, 72, 77, 76, 74, 72, 69, None,
          67, 70, 74, 72, 70, 69, 67, None, 65, 67, 69, 72, 70, 67, 65, None,
          72, 74, 76, 77, 76, 74, 72, None, 70, 69, 67, 69, 72, 67, 65, None]
BASS = [41, 48, 46, 41, 43, 48, 46, 41]
BEAT = 0.27
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.6), ("shimmer", 11.0), ("boing", 13.4), ("shimmer", 15.2),
       ("noise", 19.2, 23.4), ("boing", 23.0),
       ("sad", 33.6), ("joy", 43.0),
       ("noise", 52.4, 53.8), ("boing", 54.0), ("noise", 54.4, 58.6), ("boing", 59.0), ("oops", 63.9),
       ("shimmer", 66.4), ("boing", 68.4), ("oops", 74.9),
       ("shimmer", 79.0), ("boing", 85.8), ("oops", 86.1), ("sad", 90.0),
       ("noise", 92.2, 96.6), ("shimmer", 96.8), ("joy", 101.0),
       ("noise", 103.6, 107.6), ("shimmer", 114.4), ("boing", 119.6), ("boing", 120.0),
       ("shimmer", 128.0), ("joy", 135.2), ("shimmer", 137.0), ("joy", 141.2),
       ("boing", 143.0), ("boing", 144.0), ("boing", 145.0), ("joy", 146.6)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a snowy, windy morning in the birch woods.", 4.8, 9.0),
    ("Whoosh! The wind blows something red up in the sky.", 19.4, 23.6),
    ("Who is coming through the snow?", 27.6, 31.2),
    ("It is Fern, a little fawn. She looks sad.", 31.8, 35.8),
    ("Where is the red scarf? Let's look everywhere!", 46.2, 50.2),
    ("Nuno digs and digs in the big pile of snow.", 54.6, 58.6),
    ("Everyone hurries to find the red thing.", 70.8, 74.6),
    ("Lulu follows the footprints, around and around...", 80.8, 84.8),
    ("Then the wind blows hard. Whoosh! The snow flies away.", 92.4, 96.4),
    ("They all follow the wind, one by one.", 103.6, 107.6),
    ("Here is an old hollow log, deep in the snowy woods.", 110.2, 114.2),
    ("But wait... who is inside the old log?", 116.0, 119.8),
    ("Fern shares her scarf. That is so kind!", 127.8, 131.8),
    ("The snow stops, and the sun comes out.", 136.6, 140.6),
    ("The little birds sing, and everyone dances!", 142.6, 146.4),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu! It's snowing!", "up"),
    ("lulu", 2.3, "Hooray! Snowflakes!", "up"),
    ("nuno", 9.2, "Let's catch snowflakes!", "up"),
    ("lulu", 10.8, "Ahhh... yum!", "up"),
    ("nuno", 12.0, "That big one is mine!", "up"),
    ("lulu", 15.6, "Hee hee! It tickles!", "up"),
    ("nuno", 17.2, "Hey! That was my snowflake!", "up"),
    ("flutter", 24.0, "Whee! So windy! Hello, friends!", "right"),
    ("lulu", 26.2, "Hello, Flutter!", "up"),
    ("fern", 36.4, "My red scarf! The wind took it!", "up"),
    ("fern", 38.6, "My grandma made it for me.", "up"),
    ("lulu", 40.6, "Oh no! Poor Fern!", "up"),
    ("nuno", 42.2, "Don't worry! We will find it!", "up"),
    ("flutter", 44.2, "We will all help you!", "right"),
    ("nuno", 50.6, "Maybe in the snow! Let's go!", "up"),
    ("nuno", 60.0, "I found it! Is this it?", "up"),
    ("fern", 62.0, "Hee hee! That is a pinecone!", "up"),
    ("nuno", 64.2, "Oops!", "up"),
    ("flutter", 65.4, "I will look from up high!", "right"),
    ("flutter", 68.6, "I see it from up here! Something red!", "right"),
    ("flutter", 75.0, "Oh! It is just red berries!", "right"),
    ("lulu", 77.0, "Yummy! But not a scarf.", "up"),
    ("lulu", 79.0, "Look! Little footprints!", "up"),
    ("nuno", 86.4, "Hey! Those are my footprints!", "up"),
    ("lulu", 88.4, "Oops! Hee hee!", "up"),
    ("fern", 90.2, "We will never find it...", "up"),
    ("nuno", 96.8, "Look! The wind blows this way!", "up"),
    ("nuno", 98.8, "It took the scarf this way too!", "up"),
    ("lulu", 100.8, "Let's follow the wind! We can do it together!", "up"),
    ("fern", 114.4, "Look! My scarf!", "up"),
    ("chick", 120.2, "Cheep! Cheep! Hello!", "up"),
    ("chick", 121.9, "Your scarf is so warm!", "up"),
    ("fern", 123.8, "Oh! You were cold, little birds.", "up"),
    ("fern", 125.8, "You can keep my scarf!", "up"),
    ("fern", 132.0, "Brrr!", "up"),
    ("lulu", 133.0, "Come here! My wool is warm!", "up"),
    ("nuno", 135.0, "Group hug!", "up"),
    ("chick", 141.0, "Thank you, Fern! Let's sing!", "up"),
    ("flutter", 146.6, "Hooray for Fern!", "left"),
]
