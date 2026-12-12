# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Theo and the Kite"
TITLE_LINES = [("Theo", 130), ("and the Kite", 54)]         # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "theo"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "theo": 380}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson légère qui monte comme un cerf-volant dans le vent
MELODY = [67, 71, 74, 79, 78, 74, 71, None, 69, 72, 76, 74, 72, 69, 67, None,
          71, 74, 79, 83, 81, 79, 76, None, 74, 76, 78, 79, 74, 71, 67, None,
          79, 78, 76, 74, 76, 78, 79, None, 71, 69, 67, 69, 71, 74, 67, None]
BASS = [43, 50, 48, 43, 45, 50, 48, 43]
BEAT = 0.26

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("noise", 12.8, 14.8), ("oops", 14.4), ("boing", 20.0),
       ("noise", 21.8, 25.0), ("boing", 25.0), ("shimmer", 29.8), ("sad", 33.6),
       ("boing", 43.6), ("oops", 45.0), ("sad", 46.2), ("boing", 51.4),
       ("noise", 52.4, 56.0), ("boing", 56.6), ("oops", 57.0),
       ("shimmer", 69.0), ("noise", 72.8, 75.0), ("boing", 75.6), ("oops", 76.0),
       ("boing", 91.0), ("boing", 93.0), ("sad", 93.6), ("sad", 98.4),
       ("shimmer", 108.0), ("shimmer", 112.4), ("boing", 116.0), ("boing", 117.0), ("boing", 118.0),
       ("boing", 119.0), ("joy", 120.6), ("boing", 125.0), ("noise", 125.0, 128.0), ("joy", 127.2),
       ("joy", 131.4), ("boing", 134.8), ("boing", 135.5), ("shimmer", 136.0), ("joy", 141.0),
       ("boing", 142.0), ("boing", 143.4), ("joy", 146.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a windy spring morning in Sunny Meadow.", 4.8, 9.0),
    ("Whoosh! The wind pushes Nuno far away!", 15.0, 18.8),
    ("Flutter tumbles in the wind, and lands on Lulu.", 25.6, 29.4),
    ("It is Theo, a little raccoon, with his new kite.", 34.4, 38.8),
    ("Up goes the kite... and down it falls!", 45.4, 49.0),
    ("Nuno runs very fast with the kite string.", 52.4, 56.0),
    ("Oh no! The kite spins and lands on Nuno's head!", 57.0, 61.0),
    ("Flutter pulls the kite up, up, up...", 69.4, 73.0),
    ("The wind spins the kite round and round!", 76.0, 79.8),
    ("Now Lulu tries, very gently.", 85.8, 88.6),
    ("Oh dear! The kite lands in the pink bush.", 93.8, 97.6),
    ("Lulu looks at Theo's long, stripy tail. Hmm...", 104.0, 108.0),
    ("Everyone ties a ribbon to make a long kite tail.", 115.0, 119.4),
    ("Up, up, up! Theo's kite flies high in the sky!", 127.0, 131.0),
    ("The wind brings pink petals, and a rainbow too!", 136.4, 140.4),
    ("Good friends help each other fly high!", 142.4, 146.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Good morning! So windy!", "up"),
    ("nuno", 9.4, "The wind can't push me!", "up"),
    ("lulu", 11.2, "Are you sure, Nuno?", "up"),
    ("nuno", 19.2, "Hee hee! Again!", "up"),
    ("lulu", 20.8, "You are so silly!", "up"),
    ("flutter", 22.4, "Whoa! Whoa!", "up"),
    ("flutter", 24.2, "Too windy!", "up"),
    ("flutter", 29.8, "I see it from up here!", "up"),
    ("flutter", 32.1, "Someone is coming!", "up"),
    ("lulu", 39.2, "Hello! What is wrong?", "up"),
    ("theo", 40.8, "I made a kite. But it won't fly!", "up"),
    ("nuno", 49.4, "Don't worry! I can help!", "up"),
    ("nuno", 51.4, "Let's go!", "up"),
    ("lulu", 61.4, "Hee hee! A kite hat!", "up"),
    ("nuno", 63.4, "Oops! It's so wobbly!", "up"),
    ("theo", 64.8, "Thank you for trying!", "up"),
    ("flutter", 67.2, "My turn! I can fly it up!", "up"),
    ("flutter", 80.4, "I'm so dizzy!", "up"),
    ("theo", 81.8, "Are you okay, Flutter?", "up"),
    ("flutter", 83.4, "Yes! Hee hee!", "up"),
    ("lulu", 84.6, "Let me try!", "up"),
    ("lulu", 89.0, "One, two, three... up!", "up"),
    ("theo", 98.2, "My poor kite...", "up"),
    ("nuno", 99.8, "Why does it fall down?", "up"),
    ("lulu", 108.4, "Theo, you have a tail!", "up"),
    ("theo", 110.4, "Yes! It helps me balance!", "up"),
    ("lulu", 112.4, "Your kite needs a tail too!", "up"),
    ("theo", 113.9, "I have ribbons in my bag!", "up"),
    ("lulu", 120.0, "We can do it together!", "up"),
    ("nuno", 121.6, "Theo, hold the string!", "up"),
    ("nuno", 123.7, "One, two, three!", "up"),
    ("theo", 131.4, "It flies! Thank you, friends!", "up"),
    ("flutter", 133.2, "Wheee! Look at me!", "up"),
    ("nuno", 134.6, "Hooray! Boing boing!", "up"),
    ("lulu", 140.8, "A rainbow! So pretty!", "up"),
    ("theo", 146.4, "Bye-bye!", "up"),
    ("nuno", 147.6, "See you soon!", "up"),
]
