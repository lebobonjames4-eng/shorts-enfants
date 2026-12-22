# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Clover and the Jump Rope"
TITLE_LINES = [("Clover", 130), ("and the Jump Rope", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "clover"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "clover": 360}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite comptine qui sautille
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 71, None,
          72, 71, 69, 67, 69, 71, 74, None, 76, 74, 72, 69, 71, 69, 67, None]
BASS = [43, 47, 48, 50, 43, 40, 45, 50]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) clochette, ("clop", t) sabots, ("tap", t), ("swish", t) corde qui tourne, ("quiet", t0, t1)
SWING = [128.4 + 1.2 * k for k in range(1, 9)]              # passages de la corde en bas (bonne idée)
SFX = ([("boing", 0.9), ("boing", 2.6), ("shimmer", 9.6), ("shimmer", 11.0),
        ("noise", 14.6, 15.8), ("shimmer", 14.8), ("shimmer", 19.6),
        ("noise", 23.2, 24.6), ("boing", 23.6), ("shimmer", 29.8),
        ("shimmer", 30.6),
        ("clop", 38.6), ("clop", 39.3), ("clop", 40.0), ("clop", 40.7),
        ("swish", 43.2), ("oops", 43.7), ("boing", 50.6), ("sad", 53.0),
        ("clop", 60.8), ("clop", 61.4), ("tap", 62.0), ("tap", 62.3), ("tap", 62.6), ("shimmer", 62.8)]
       + [("swish", 66.2 + 0.48 * k) for k in range(7)]
       + [("boing", 67.4), ("boing", 68.4), ("oops", 69.4),
          ("shimmer", 80.4), ("boing", 86.5), ("oops", 87.2), ("shimmer", 87.4),
          ("swish", 100.6), ("swish", 103.6), ("boing", 103.4), ("boing", 104.6), ("oops", 104.8), ("sad", 108.0),
          ("sad", 113.8), ("ding", 115.8), ("ding", 116.4), ("ding", 117.0), ("shimmer", 119.8), ("shimmer", 127.4)]
       + [("ding", tt) for tt in SWING] + [("swish", tt - 0.6) for tt in SWING]
       + [("joy", 138.4), ("shimmer", 146.0), ("shimmer", 146.8), ("shimmer", 147.6),
          ("noise", 151.0, 155.0), ("joy", 151.2), ("joy", 156.0)])

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A sunny summer morning in Sunny Meadow.", 4.8, 9.0),
    ("Lulu blows a little dandelion. Whoosh!", 13.0, 17.0),
    ("Nuno blows the biggest dandelion of all.", 21.0, 25.0),
    ("Here comes Flutter, with the fluffy seeds.", 30.4, 34.4),
    ("A little calf comes skipping by with a jump rope.", 38.0, 42.2),
    ("This is Clover. She has a new jump rope.", 46.4, 50.4),
    ("Nuno ties one end to the fence post.", 60.6, 64.6),
    ("Too fast! Now Nuno is very dizzy.", 70.2, 74.2),
    ("Flutter tries to lift the rope. Flap, flap!", 80.8, 84.8),
    ("Flutter is too little for the big rope.", 90.0, 94.0),
    ("Lulu turns the rope very, very slowly.", 98.6, 102.6),
    ("Too fast is no good. Too slow is no good.", 109.0, 113.0),
    ("Ding, ding, ding! Like a little song.", 121.0, 125.0),
    ("Nuno and Lulu turn the rope with the bell.", 127.4, 131.4),
    ("Clover jumps and jumps. Hooray!", 134.0, 138.0),
    ("Clover makes daisy crowns for her new friends.", 141.0, 145.2),
    ("The wind blows. Everyone dances with the fluffy seeds.", 151.0, 155.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.2, "Good morning, Nuno!", "up"),
    ("lulu", 9.4, "Look! Dandelions!", "up"),
    ("nuno", 11.2, "Let's make a wish!", "up"),
    ("lulu", 17.4, "I wish for a fun day!", "up"),
    ("nuno", 19.2, "My turn! The big one!", "up"),
    ("nuno", 25.4, "Puff! I have a white beard!", "up"),
    ("lulu", 27.4, "Hee hee! Grandpa Nuno!", "up"),
    ("flutter", 34.8, "Hello, friends!", "up"),
    ("lulu", 36.4, "Hello, Flutter!", "up"),
    ("clover", 42.4, "Hop, hop! Jump!", "up"),
    ("clover", 44.4, "Moo! Oops!", "up"),
    ("clover", 50.8, "I want to jump rope!", "up"),
    ("clover", 52.6, "But I can't do it alone.", "up"),
    ("nuno", 54.8, "Don't worry, Clover!", "up"),
    ("lulu", 56.6, "We will help you!", "up"),
    ("nuno", 58.4, "Let's go! I can turn it!", "up"),
    ("nuno", 65.0, "Ready? Jump, Clover!", "up"),
    ("clover", 67.0, "Whoa! Whoa!", "up"),
    ("clover", 74.6, "Moo! It is too fast!", "up"),
    ("nuno", 76.4, "Oops! Everything is spinning!", "up"),
    ("flutter", 78.4, "My turn! I can do it!", "up"),
    ("flutter", 85.0, "Up, up, up!", "up"),
    ("flutter", 88.0, "Oh! The rope is too heavy!", "up"),
    ("lulu", 94.4, "My turn! I will go slowly.", "up"),
    ("clover", 102.8, "Now? Now?", "up"),
    ("clover", 105.2, "Hee hee! A rope hat!", "up"),
    ("lulu", 107.0, "Oh no! Too slow!", "up"),
    ("clover", 113.4, "Sniff... jumping is so hard.", "up"),
    ("nuno", 117.4, "Listen! Ding, ding, ding!", "up"),
    ("nuno", 119.2, "My bell can help!", "up"),
    ("lulu", 125.4, "We can do it together!", "up"),
    ("flutter", 131.8, "One! Two! Three!", "up"),
    ("clover", 138.6, "I did it! Thank you!", "up"),
    ("flutter", 146.2, "A tiny crown for me!", "up"),
    ("lulu", 148.0, "Oh! So pretty!", "up"),
    ("nuno", 149.6, "Thank you, Clover!", "up"),
    ("clover", 155.4, "Let's jump again tomorrow!", "up"),
]
