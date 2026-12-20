# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Glim and the Firefly Parade"
TITLE_LINES = [("Glim", 130), ("and the Firefly Parade", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "glim"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "glim": 620}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite berceuse du soir qui scintille
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 71, 74, 76, 74, 72, 71, 69, None,
          67, 69, 71, 74, 76, 74, 71, None, 72, 71, 69, 66, 67, 69, 67, None]
BASS = [43, 48, 50, 43, 40, 45, 50, 43]
BEAT = 0.3

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#             + ("ding", t) clochette, ("achoo", t) éternuement, ("splash", t) éclaboussure, ("quiet", t0, t1)
SFX = [("boing", 0.9), ("boing", 2.6), ("boing", 15.4), ("boing", 16.0), ("boing", 18.0), ("oops", 19.6),
       ("shimmer", 22.0), ("shimmer", 31.6), ("shimmer", 35.6), ("sad", 43.6), ("ding", 49.4),
       ("sad", 56.0), ("boing", 64.8), ("splash", 65.4), ("shimmer", 68.0), ("boing", 71.6), ("splash", 71.9),
       ("oops", 77.0), ("noise", 82.8, 86.6), ("boing", 86.8), ("oops", 92.0),
       ("quiet", 96.0, 106.0), ("oops", 106.8), ("achoo", 116.0), ("boing", 116.5), ("shimmer", 117.4),
       ("joy", 125.0), ("boing", 127.6), ("boing", 128.6), ("boing", 129.6), ("shimmer", 131.6), ("joy", 132.0),
       ("shimmer", 140.4), ("joy", 146.0), ("shimmer", 149.0), ("shimmer", 152.4), ("joy", 154.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A warm summer evening in Sunny Meadow.", 4.8, 9.0),
    ("Nuno runs and jumps very, very high!", 16.6, 20.6),
    ("Now Nuno has lavender flowers on his horns.", 26.0, 30.0),
    ("Look! Little lights dance in the sky.", 35.4, 39.4),
    ("But someone is sad on the old stump.", 44.0, 48.0),
    ("This is Glim. He is a little firefly.", 51.6, 55.6),
    ("Nuno catches the moon in a bucket of water.", 65.0, 69.2),
    ("Splash! The water jumps out, and the moon too!", 72.4, 76.6),
    ("Flutter flaps and flaps, fast, fast, fast!", 82.6, 86.6),
    ("Lulu sings a soft, soft song.", 96.0, 100.0),
    ("Oh! Glim is falling asleep!", 102.4, 106.2),
    ("The lavender tickles Nuno's nose.", 110.6, 114.6),
    ("Nuno dances. Lulu bounces her ball. Flutter tickles.", 126.6, 130.8),
    ("Glim laughs and laughs, and his light shines bright!", 133.2, 137.4),
    ("Here comes the firefly parade!", 141.0, 145.0),
    ("Glim leads the parade, the brightest of all.", 148.0, 152.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 2.2, "Good evening, Nuno!", "up"),
    ("nuno", 9.4, "Look at the big moon!", "up"),
    ("lulu", 11.2, "It is so round and bright!", "up"),
    ("nuno", 13.0, "I can jump up to the moon!", "up"),
    ("nuno", 15.0, "Boing boing!", "up"),
    ("nuno", 20.8, "Oops!", "up"),
    ("nuno", 22.4, "The moon is too far!", "up"),
    ("lulu", 24.0, "Hee hee! Look at your horns!", "up"),
    ("nuno", 30.4, "I smell like flowers!", "up"),
    ("flutter", 33.4, "Good evening, friends!", "up"),
    ("flutter", 39.8, "The fireflies are here!", "up"),
    ("lulu", 41.6, "Tonight is the firefly parade!", "up"),
    ("glim", 48.4, "Sniff, sniff...", "up"),
    ("nuno", 49.8, "Hello! Are you okay?", "up"),
    ("glim", 56.0, "My light won't turn on!", "up"),
    ("glim", 58.0, "I can't fly in the parade with no light.", "up"),
    ("lulu", 60.6, "Oh, poor Glim.", "up"),
    ("nuno", 62.0, "Don't worry! Let's go!", "up"),
    ("nuno", 69.6, "Look, Glim! I caught the moon!", "up"),
    ("nuno", 77.0, "Oops! The moon is gone!", "up"),
    ("lulu", 78.8, "Hee hee! Wet Nuno!", "up"),
    ("flutter", 80.6, "My turn! I can wake up your light!", "up"),
    ("glim", 86.8, "Whoa!", "up"),
    ("lulu", 88.6, "Hee hee! You landed in my wool!", "up"),
    ("glim", 90.4, "It is so soft!", "up"),
    ("flutter", 92.0, "Oops! Too much wind!", "up"),
    ("lulu", 94.0, "Let me sing you a song.", "up"),
    ("glim", 100.6, "Yawn...", "up"),
    ("lulu", 106.8, "Oops! A sleepy song!", "up"),
    ("nuno", 108.4, "Shh!", "up"),
    ("nuno", 114.8, "Ah... ah... achoo!", "up"),
    ("glim", 117.0, "Hee hee hee!", "up"),
    ("flutter", 119.2, "I see it from up here! A little light!", "up"),
    ("lulu", 121.4, "Glim glows when he laughs!", "up"),
    ("nuno", 123.2, "Let's make Glim laugh!", "up"),
    ("lulu", 125.0, "We can do it together!", "up"),
    ("glim", 131.0, "Hee hee hee! Ha ha ha!", "up"),
    ("glim", 137.8, "My light is back!", "up"),
    ("nuno", 139.4, "Hooray!", "up"),
    ("glim", 145.4, "Thank you, friends!", "up"),
    ("flutter", 152.4, "A heart in the sky!", "up"),
    ("lulu", 153.8, "Good night, Glim!", "up"),
    ("glim", 155.2, "Good night!", "up"),
]
