# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Bramble's Rainbow Fence"
TITLE_LINES = [("Bramble's", 130), ("Rainbow Fence", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "bramble"                            # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "bramble": 360, "grandma": 240}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson d'été qui se balance comme un pinceau
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 72, 76, 79, 76, 74, 71, 69, None,
          71, 74, 79, 83, 81, 79, 78, None, 76, 78, 79, 81, 74, 71, 67, None,
          79, 78, 76, 74, 76, 78, 79, None, 71, 69, 67, 69, 71, 74, 67, None]
BASS = [43, 50, 48, 43, 45, 50, 48, 43]
BEAT = 0.26

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 12.6), ("oops", 13.8), ("joy", 18.0),
       ("oops", 26.4), ("shimmer", 29.2), ("sad", 33.4), ("sad", 46.4), ("boing", 51.7),
       ("boing", 53.0), ("noise", 53.0, 55.6), ("oops", 55.6), ("shimmer", 67.6), ("oops", 77.0),
       ("joy", 81.8), ("boing", 85.6), ("oops", 90.0), ("joy", 93.0), ("sad", 98.8),
       ("shimmer", 101.6), ("joy", 112.6),
       ("shimmer", 118.4), ("boing", 120.7), ("boing", 121.6), ("boing", 122.5), ("shimmer", 123.0),
       ("shimmer", 128.2), ("shimmer", 133.4), ("joy", 134.8), ("shimmer", 135.6),
       ("joy", 144.6), ("shimmer", 149.0), ("joy", 149.8), ("boing", 152.0), ("boing", 153.0),
       ("joy", 154.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a sunny summer morning in Sunny Meadow.", 4.8, 9.0),
    ("Whoosh! Oops! Nuno lands in the daisy bush!", 14.2, 18.0),
    ("This is Bramble, a little badger with a big brush.", 32.4, 37.0),
    ("But the old gray fence is very, very long.", 43.6, 47.6),
    ("Nuno runs very fast with the yellow paint.", 52.8, 56.4),
    ("Splish, splash! The paint goes everywhere!", 57.4, 61.2),
    ("Flutter paints with her little feet. Dab, dab!", 68.0, 71.8),
    ("Tiny red dots! That will take all week!", 75.4, 79.4),
    ("Lulu carries the green paint on her back.", 85.4, 89.2),
    ("Splash! Now Lulu has green socks!", 94.6, 98.4),
    ("Four friends and four colors: one board each!", 104.4, 108.4),
    ("Flutter paints the top board red. Swish!", 114.4, 118.2),
    ("Nuno paints yellow. Boing, boing!", 119.0, 122.8),
    ("Lulu paints green, nice and slow.", 123.8, 127.8),
    ("Bramble paints the bottom board blue.", 128.8, 132.8),
    ("Look! A beautiful rainbow fence!", 135.2, 139.0),
    ("Here comes Grandma Badger!", 141.0, 144.2),
    ("Look! A real rainbow, just like the fence!", 149.6, 153.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 1.8, "Good morning, Nuno!", "up"),
    ("lulu", 9.4, "Let's play leapfrog!", "up"),
    ("nuno", 11.0, "Boing boing!", "up"),
    ("lulu", 18.4, "Hee hee! A flower hat!", "up"),
    ("nuno", 20.0, "I look so pretty!", "up"),
    ("nuno", 24.8, "Ah... ah...", "up"),
    ("nuno", 26.3, "Achoo!", "up"),
    ("flutter", 27.8, "Hello, friends!", "up"),
    ("flutter", 29.2, "I see it from up here!", "up"),
    ("flutter", 30.8, "Someone looks sad!", "up"),
    ("lulu", 37.4, "Hello! Why are you sad?", "up"),
    ("bramble", 39.0, "Today is Grandma's birthday.", "up"),
    ("bramble", 40.8, "I want to paint the fence for her.", "up"),
    ("bramble", 48.0, "It is too long for me!", "up"),
    ("nuno", 49.6, "Don't worry! I can help!", "up"),
    ("nuno", 51.4, "Let's go!", "up"),
    ("lulu", 61.6, "Nuno! You are all spotty!", "up"),
    ("nuno", 63.2, "Yellow spots! Hee hee!", "up"),
    ("flutter", 65.4, "My turn! I can paint!", "up"),
    ("flutter", 79.8, "Oh no! So tiny!", "up"),
    ("bramble", 81.4, "Hee hee! They are cute!", "up"),
    ("lulu", 83.2, "I can carry the paint!", "up"),
    ("lulu", 89.4, "Wobble, wobble...", "up"),
    ("lulu", 91.0, "Oops!", "up"),
    ("nuno", 92.6, "Lulu has green socks!", "up"),
    ("bramble", 99.8, "The fence is still gray...", "up"),
    ("bramble", 101.6, "Wait! I have an idea!", "up"),
    ("bramble", 103.0, "Four friends, four colors!", "up"),
    ("nuno", 108.8, "I paint yellow!", "up"),
    ("bramble", 110.6, "And I paint blue!", "up"),
    ("lulu", 112.4, "We can do it together!", "up"),
    ("bramble", 133.6, "We did it!", "up"),
    ("lulu", 139.4, "So pretty!", "up"),
    ("grandma", 144.6, "Oh my! A rainbow fence!", "up"),
    ("bramble", 146.2, "Happy birthday, Grandma!", "up"),
    ("grandma", 148.7, "Thank you, my dears!", "up"),
    ("nuno", 154.0, "Hooray! Hooray!", "up"),
    ("lulu", 155.6, "Bye-bye! See you soon!", "up"),
]
