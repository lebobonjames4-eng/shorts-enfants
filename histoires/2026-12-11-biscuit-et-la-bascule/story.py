# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Biscuit and the Seesaw"
TITLE_LINES = [("Biscuit", 130), ("and the Seesaw", 54)]    # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "biscuit"                            # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "biscuit": 360}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson qui monte et descend comme une bascule
MELODY = [62, 66, 69, 66, 74, 69, 66, None, 64, 67, 71, 67, 73, 71, 69, None,
          66, 69, 74, 78, 76, 74, 71, None, 69, 71, 73, 76, 74, 69, 62, None,
          74, 73, 71, 69, 71, 73, 74, None, 66, 64, 62, 64, 66, 69, 62, None]
BASS = [38, 45, 43, 38, 40, 45, 43, 38]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.6), ("shimmer", 14.0), ("boing", 19.8), ("oops", 21.2),
       ("shimmer", 24.2), ("sad", 26.6), ("shimmer", 29.0),
       ("sad", 42.8), ("boing", 53.6), ("noise", 55.4, 57.2), ("oops", 57.0),
       ("boing", 68.6), ("boing", 69.6), ("joy", 70.0), ("noise", 70.8, 71.8), ("oops", 71.0),
       ("boing", 87.2), ("boing", 90.9), ("oops", 92.0), ("sad", 100.6),
       ("shimmer", 106.2), ("boing", 114.6), ("joy", 115.6), ("boing", 119.8), ("joy", 120.6),
       ("shimmer", 116.0), ("boing", 122.0), ("boing", 123.5), ("boing", 125.0), ("joy", 127.2),
       ("shimmer", 129.6), ("joy", 132.0), ("boing", 140.4), ("joy", 141.4), ("boing", 143.0),
       ("boing", 144.4), ("joy", 146.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a foggy morning in Sunny Meadow.", 4.8, 9.0),
    ("Nuno hides in the thick, white fog.", 14.6, 18.4),
    ("Who is there? The fog slowly floats away.", 28.0, 32.2),
    ("It is Biscuit, a little piglet, on his seesaw.", 37.4, 41.6),
    ("A seesaw needs a friend on the other end.", 46.0, 50.2),
    ("But Flutter is too tiny. Nothing happens!", 57.4, 61.4),
    ("Now it is Nuno's turn!", 64.8, 67.6),
    ("Boing! Biscuit flies up, and lands in the mud!", 71.4, 75.6),
    ("But that was much too fast for Biscuit.", 79.6, 83.6),
    ("Lulu walks to the other end, very slowly.", 86.6, 90.6),
    ("Oh dear! Now Biscuit is stuck up high!", 92.6, 96.6),
    ("Everyone thinks and thinks. Hmm...", 102.0, 105.8),
    ("Lulu pushes with her feet, and up she goes!", 114.0, 118.0),
    ("Up and down, up and down. Taking turns!", 121.2, 125.2),
    ("Biscuit shares his star cookies with everyone.", 133.4, 137.4),
    ("Playing together is the best fun of all!", 141.0, 145.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Good morning, Nuno!", "up"),
    ("nuno", 9.4, "Let's play hide and seek!", "up"),
    ("lulu", 11.2, "Yes! I will count!", "up"),
    ("lulu", 13.2, "One... two... three!", "up"),
    ("lulu", 18.8, "Nuno? Where are you?", "up"),
    ("nuno", 20.4, "Oh! A little cloud!", "up"),
    ("lulu", 22.0, "It's me, silly!", "up"),
    ("flutter", 24.8, "Hello, friends! Listen!", "up"),
    ("biscuit", 26.4, "Oh dear, oh dear...", "up"),
    ("lulu", 32.6, "Hello! Who are you?", "up"),
    ("biscuit", 34.2, "I'm Biscuit! I made a seesaw.", "up"),
    ("biscuit", 42.0, "But it won't go up and down!", "up"),
    ("nuno", 44.2, "Oh no! Why not?", "up"),
    ("flutter", 50.6, "I can help! I will sit there!", "up"),
    ("flutter", 54.2, "Ready? Push, push!", "up"),
    ("biscuit", 61.8, "You are as light as a leaf!", "up"),
    ("flutter", 63.5, "Hee hee! Oops!", "up"),
    ("nuno", 67.8, "Let's go! Boing boing!", "up"),
    ("biscuit", 70.0, "Wheee!", "up"),
    ("nuno", 76.0, "Oh no! Are you okay?", "up"),
    ("biscuit", 77.6, "I love mud! Hee hee!", "up"),
    ("biscuit", 83.8, "Let's try again!", "up"),
    ("lulu", 85.1, "My turn. Slowly...", "up"),
    ("lulu", 90.9, "Hop!", "up"),
    ("biscuit", 97.0, "I'm stuck up here!", "up"),
    ("lulu", 98.5, "And I can't go up!", "up"),
    ("nuno", 100.1, "What can we do?", "up"),
    ("flutter", 106.2, "I see it from up here!", "up"),
    ("nuno", 107.8, "What do you see?", "up"),
    ("flutter", 109.2, "Push the ground with your feet!", "up"),
    ("biscuit", 111.0, "And take turns!", "up"),
    ("lulu", 112.2, "We can do it together!", "up"),
    ("nuno", 118.4, "Now you, Biscuit!", "up"),
    ("biscuit", 119.6, "Push! Wheee!", "up"),
    ("biscuit", 125.6, "It works! Thank you!", "up"),
    ("nuno", 127.1, "Hooray!", "up"),
    ("biscuit", 128.2, "Wait! A surprise!", "up"),
    ("biscuit", 131.8, "Star cookies!", "up"),
    ("lulu", 137.8, "Yummy! Thank you!", "up"),
    ("flutter", 139.2, "Crunch, crunch!", "up"),
    ("nuno", 140.0, "All aboard!", "up"),
    ("nuno", 145.4, "Up! Down! Wheee!", "up"),
    ("lulu", 147.4, "Bye-bye!", "up"),
]
