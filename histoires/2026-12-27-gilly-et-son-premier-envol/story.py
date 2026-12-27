# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Gilly's First Flight"
TITLE_LINES = [("Gilly's", 130), ("First Flight", 54)]     # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "gilly"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "gilly": 470}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite chanson qui monte comme un envol
MELODY = [65, 69, 72, 69, 70, 74, 72, None, 69, 72, 77, 76, 74, 72, 70, None,
          67, 70, 74, 70, 72, 76, 77, None, 76, 74, 72, 70, 69, 67, 65, None]
BASS = [41, 46, 48, 41, 50, 46, 48, 41]
BEAT = 0.28

# Bruitages : ("sad", t) ("noise", t0, t1) vent ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("honk", t) cri d'oie, ("swish", t) battement d'ailes, ("tap", t) petit pas
SFX = [("noise", 9.0, 13.4), ("boing", 18.0), ("joy", 20.0),
       ("noise", 23.4, 26.0), ("shimmer", 24.0),
       ("honk", 30.4), ("honk", 30.8)] + [("swish", 43.6 + 0.4 * k) for k in range(9)] + \
      [("sad", 48.0), ("boing", 55.6), ("boing", 62.2), ("oops", 63.6), ("shimmer", 67.0)] + \
      [("swish", 80.6 + 0.2 * k) for k in range(22)] + \
      [("boing", 85.0), ("oops", 85.6)] + [("tap", 99.0 + 0.3 * k) for k in range(15)] + \
      [("boing", 105.0), ("oops", 105.4), ("sad", 109.4),
       ("noise", 112.0, 116.0), ("shimmer", 116.2), ("joy", 122.4),
       ("noise", 125.2, 131.4)] + [("swish", 128.6 + 0.5 * k) for k in range(8)] + \
      [("joy", 131.0), ("honk", 133.4), ("honk", 133.8), ("shimmer", 135.6),
       ("honk", 139.2), ("honk", 139.6), ("honk", 140.0), ("shimmer", 144.6),
       ("joy", 149.0), ("joy", 151.6), ("honk", 155.0), ("honk", 155.4)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a windy winter day in Sunny Meadow.", 4.8, 8.8),
    ("Whoosh! The wind rolls the ball far away.", 12.4, 16.4),
    ("Here comes Flutter, tumbling in the wind.", 23.6, 27.6),
    ("A little goose waddles up, in a green cap.", 32.4, 36.4),
    ("Gilly flaps and flaps, but she cannot fly yet.", 43.4, 47.6),
    ("Nuno climbs up on the old stone wall.", 56.6, 60.4),
    ("Silly Nuno! Goats can jump, but they cannot fly.", 69.2, 73.4),
    ("Flutter shows Gilly. Flap, flap, very fast!", 76.2, 80.2),
    ("Oh dear! Fast little flaps are for butterflies.", 88.4, 92.4),
    ("Gilly runs and runs across the snow.", 98.8, 102.6),
    ("Then the wind blows again. Whoosh!", 112.0, 115.6),
    ("Gilly turns around, and runs into the wind.", 124.8, 128.8),
    ("Gilly flies up, up, over the meadow!", 134.6, 138.4),
    ("Look! Here comes Gilly's family. Honk, honk!", 139.0, 143.2),
    ("Gilly swoops down to say thank you.", 146.0, 149.6),
    ("With friends, even little wings can fly.", 153.0, 156.8),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.0, "Hi, Nuno! It is so windy!", "up"),
    ("lulu", 9.4, "Oh no! My ball!", "up"),
    ("nuno", 10.8, "I will get it!", "up"),
    ("nuno", 16.8, "Got you, ball!", "up"),
    ("lulu", 20.0, "Yay! Thank you, Nuno!", "up"),
    ("flutter", 28.0, "Whee! The wind is so strong today!", "up"),
    ("gilly", 30.4, "Honk! Honk!", "up"),
    ("gilly", 36.8, "Hello! I am Gilly!", "up"),
    ("gilly", 38.4, "Tonight, my family flies over the meadow.", "up"),
    ("nuno", 41.0, "Wow! Will you fly too?", "up"),
    ("gilly", 48.0, "I am too little. I cannot fly!", "up"),
    ("lulu", 50.6, "Do not be sad, Gilly. We will help!", "up"),
    ("nuno", 53.0, "Let's go! I know how!", "up"),
    ("nuno", 60.8, "Jump high and flap! Boing boing!", "up"),
    ("lulu", 64.0, "Oh, Nuno!", "up"),
    ("nuno", 66.8, "I flew! A tiny, tiny bit!", "up"),
    ("flutter", 73.8, "My turn! Flap fast, like me!", "up"),
    ("gilly", 81.0, "Flap, flap, flap!", "up"),
    ("gilly", 85.8, "Oh! Everything is spinning!", "up"),
    ("flutter", 92.8, "Oops! You are bigger than me, Gilly!", "up"),
    ("lulu", 95.2, "My turn! Maybe you need to run first.", "up"),
    ("gilly", 103.6, "Whoa! Slippy!", "up"),
    ("gilly", 105.8, "Oops! I slid like a sled!", "up"),
    ("lulu", 107.6, "Oh no! Are you okay, Gilly?", "up"),
    ("gilly", 109.4, "I am okay. But I still cannot fly.", "up"),
    ("flutter", 116.0, "I see it from up here!", "up"),
    ("flutter", 117.8, "When I fly into the wind, it lifts me up!", "up"),
    ("lulu", 120.4, "Gilly! Run into the wind, with big wings!", "up"),
    ("lulu", 122.6, "We can do it together!", "up"),
    ("gilly", 129.2, "Big wings! Big flaps!", "up"),
    ("nuno", 131.0, "Look! She is flying!", "up"),
    ("gilly", 132.8, "I am flying! Honk honk!", "up"),
    ("gilly", 143.6, "Mama! I can fly!", "up"),
    ("gilly", 150.0, "Thank you, my friends!", "up"),
    ("lulu", 151.6, "Let's dance!", "up"),
    ("nuno", 157.0, "Hooray!", "up"),
]
