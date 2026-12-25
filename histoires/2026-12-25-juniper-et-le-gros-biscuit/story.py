# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Juniper's Giant Cookie"
TITLE_LINES = [("Juniper's", 130), ("Giant Cookie", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "juniper"                            # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "juniper": 380}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite chanson du matin de Noël qui sautille
MELODY = [65, 69, 72, 69, 70, 74, 72, None, 69, 72, 77, 76, 74, 72, 69, None,
          70, 69, 67, 65, 67, 69, 72, None, 74, 72, 70, 67, 69, 67, 65, None]
BASS = [41, 45, 46, 48, 41, 38, 43, 48]
BEAT = 0.28

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) clochette, ("tap", t) petit "toc", ("quiet", t0, t1)
SFX = [("boing", 0.9), ("boing", 2.7), ("tap", 9.4), ("tap", 9.8),
       ("boing", 16.8), ("noise", 17.0, 17.8), ("oops", 17.4), ("noise", 21.8, 22.6),
       ("shimmer", 25.0), ("shimmer", 33.4), ("joy", 35.0),
       ("sad", 50.2), ("tap", 51.4), ("tap", 52.0),
       ("tap", 59.2), ("tap", 59.8), ("tap", 60.4), ("boing", 60.9), ("oops", 61.8),
       ("boing", 67.1), ("shimmer", 73.8), ("noise", 75.0, 80.4), ("oops", 80.6),
       ("boing", 89.9), ("boing", 90.6), ("joy", 91.6),
       ("noise", 97.2, 98.0), ("oops", 97.4), ("tap", 98.3), ("tap", 98.7), ("oops", 99.8), ("sad", 104.4),
       ("shimmer", 106.2), ("joy", 111.6), ("tap", 114.0), ("tap", 115.0), ("shimmer", 115.4),
       ("boing", 118.1)] + \
      [("tap", 119.6 + 0.8 * k) for k in range(12)] + \
      [("boing", 130.1), ("shimmer", 131.4), ("joy", 131.6),
       ("shimmer", 138.0), ("joy", 139.6), ("tap", 140.6), ("tap", 142.2), ("tap", 143.8), ("tap", 146.2),
       ("shimmer", 148.4), ("shimmer", 149.6), ("ding", 153.2), ("ding", 153.7), ("joy", 153.4)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is Christmas morning in Sunny Meadow!", 4.8, 8.8),
    ("Nuno closes his eyes and follows his nose.", 12.6, 16.6),
    ("Here comes Flutter, in her little blue scarf.", 25.0, 28.8),
    ("A little moose comes out, with a giant cookie!", 35.2, 39.2),
    ("The breakfast table is far away, over there.", 45.4, 49.4),
    ("Nuno pushes and pushes... and slips!", 59.2, 63.2),
    ("Silly Nuno! The cookie did not move at all.", 68.2, 72.2),
    ("Flutter flaps and flaps her little wings.", 75.6, 79.6),
    ("Lulu walks slowly, slowly with the cookie.", 93.0, 97.0),
    ("Whoosh! The cookie slid off Lulu's round back.", 100.0, 104.0),
    ("Nuno and Juniper stand the cookie up.", 113.4, 117.4),
    ("Everyone rolls the cookie, gently, gently.", 119.4, 123.4),
    ("Up it goes, onto the breakfast table!", 129.8, 133.6),
    ("Juniper shares the cookie with her friends.", 137.4, 141.4),
    ("The lights twinkle, and the snow sparkles.", 148.4, 152.4),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Merry Christmas, Lulu!", "up"),
    ("lulu", 2.2, "Merry Christmas, Nuno!", "up"),
    ("lulu", 9.2, "Sniff, sniff! Mmm! Yummy!", "up"),
    ("nuno", 11.0, "I will follow my nose!", "up"),
    ("nuno", 17.8, "Bonk! Oops!", "up"),
    ("lulu", 19.2, "Nuno! You are a snow goat!", "up"),
    ("nuno", 21.0, "Brrr! Shake, shake!", "up"),
    ("lulu", 23.0, "The smell is over there, silly!", "up"),
    ("flutter", 29.2, "Merry Christmas! Look at that house!", "up"),
    ("nuno", 31.0, "Come on, Lulu!", "up"),
    ("juniper", 39.6, "Hello! I am Juniper.", "up"),
    ("juniper", 41.2, "Merry Christmas! I made a giant cookie!", "up"),
    ("nuno", 43.6, "Wow! It is as big as me!", "up"),
    ("juniper", 49.8, "But it is too heavy for me!", "up"),
    ("juniper", 52.8, "Push, push... it will not move!", "up"),
    ("lulu", 54.6, "We will help you, Juniper!", "up"),
    ("nuno", 56.2, "Let's go! I am super strong!", "up"),
    ("lulu", 63.6, "Nuno! You are on the cookie!", "up"),
    ("nuno", 65.4, "Hee hee! I am a sprinkle!", "up"),
    ("flutter", 72.6, "My turn! I will lift it up!", "up"),
    ("flutter", 81.4, "Phew! Too heavy for me!", "up"),
    ("lulu", 83.2, "Poor Flutter! Have a rest.", "up"),
    ("flutter", 85.0, "It smells so yummy... Zzz.", "up"),
    ("lulu", 88.0, "My turn! Put it on my back!", "up"),
    ("juniper", 104.4, "Sniff... breakfast will be late.", "up"),
    ("lulu", 106.2, "Wait! Did you see? It rolled!", "up"),
    ("lulu", 108.0, "The cookie is round, like my ball!", "up"),
    ("nuno", 109.8, "Round things roll! Like a wheel!", "up"),
    ("lulu", 111.6, "We can do it together!", "up"),
    ("nuno", 117.8, "Boing boing! Over I go!", "up"),
    ("lulu", 123.8, "This way! Gently, gently!", "up"),
    ("flutter", 125.6, "I see the table from up here!", "up"),
    ("juniper", 127.4, "Whee! Here we go!", "up"),
    ("juniper", 134.0, "Thank you, my friends!", "up"),
    ("juniper", 135.8, "Now let's share it!", "up"),
    ("lulu", 141.8, "Mmm! Yummy!", "up"),
    ("nuno", 143.2, "The best Christmas breakfast!", "up"),
    ("flutter", 145.0, "A tiny crumb for me! Yum!", "up"),
    ("juniper", 146.8, "I love my new friends!", "up"),
    ("nuno", 152.8, "Ding, ding! Merry Christmas!", "up"),
]
