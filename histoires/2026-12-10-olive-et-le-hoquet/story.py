# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Olive and the Hiccups"
TITLE_LINES = [("Olive", 130), ("and the Hiccups", 54)]     # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "olive"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "olive": 510}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite valse du soir qui se balance
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 71, None,
          69, 72, 76, 74, 72, 71, 69, None, 67, 69, 71, 74, 72, 69, 67, None,
          74, 76, 78, 79, 78, 76, 74, None, 72, 71, 69, 71, 74, 69, 67, None]
BASS = [43, 50, 48, 43, 45, 50, 48, 43]
BEAT = 0.29

# Hoquets d'Olive (t, gros ?) : petit saut + « hic! » à l'écran + bruitage
HICS = [(21.0, True), (28.8, False), (30.4, False), (32.6, False), (34.4, False), (37.4, False),
        (39.4, False), (43.6, False), (47.6, False), (49.8, False), (53.6, False), (57.6, False),
        (59.8, False), (62.9, True), (66.4, False), (68.6, False), (70.5, False), (82.0, True),
        (85.5, False), (89.4, False), (91.2, False), (93.4, False), (95.4, False), (98.8, True),
        (102.0, False), (104.9, False), (108.6, False)]

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t) ("hic", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 7.4), ("boing", 10.2), ("boing", 13.4), ("oops", 15.4),
       ("boing", 22.6), ("shimmer", 24.0), ("sad", 45.0),
       ("shimmer", 61.0), ("oops", 63.2), ("boing", 63.9),
       ("boing", 83.4), ("oops", 83.6),
       ("noise", 99.0, 100.4), ("oops", 99.2), ("sad", 105.2),
       ("shimmer", 114.8), ("shimmer", 121.4),
       ("joy", 127.2), ("shimmer", 129.0), ("shimmer", 136.0), ("joy", 138.2), ("shimmer", 140.0),
       ("boing", 143.0), ("boing", 144.0), ("boing", 145.0), ("joy", 146.2)] + \
      [("hic", t) for t, big in HICS]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a warm summer evening by the big red barn.", 4.8, 9.0),
    ("Oh! The ball flies into the barn window!", 15.4, 19.4),
    ("Who is up in the barn window?", 27.0, 30.8),
    ("It is Olive, a little owl. She has the hiccups!", 35.8, 40.0),
    ("The sun is going down. Olive must sing soon.", 46.4, 50.6),
    ("Nuno hides behind the big pile of hay. Shh!", 56.8, 60.8),
    ("Oops! Nuno falls right into the hay!", 64.8, 68.8),
    ("Olive takes a big breath and holds it.", 76.6, 80.6),
    ("Lulu brings a little bucket of water.", 92.0, 96.0),
    ("Hic! The water splashes all over Lulu!", 100.8, 104.6),
    ("Olive is sad. The sky is getting dark.", 106.4, 110.4),
    ("Everyone takes a big, slow breath in...", 114.8, 118.8),
    ("And out. Again, nice and slow.", 119.4, 123.4),
    ("Hooray! The hiccups are all gone!", 128.6, 132.4),
    ("Olive sings, and the stars come out, one by one.", 138.4, 142.4),
    ("Good night, little friends. Sweet dreams!", 143.2, 147.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 2.0, "Let's play ball!", "up"),
    ("nuno", 9.4, "Catch, Lulu!", "up"),
    ("lulu", 11.0, "Got it! Your turn!", "up"),
    ("nuno", 12.6, "Boing boing!", "up"),
    ("lulu", 19.6, "Oh no! My ball!", "up"),
    ("nuno", 23.0, "Ouch! Hee hee!", "up"),
    ("flutter", 24.6, "Hello, friends! What was that?", "up"),
    ("olive", 31.2, "Hello! I'm Olive. Hic!", "up"),
    ("olive", 40.4, "Tonight I sing the good night song.", "up"),
    ("olive", 42.6, "Listen... Hoo... hic!", "up"),
    ("lulu", 44.8, "Oh no! Hiccups!", "up"),
    ("flutter", 51.0, "We will help you, Olive!", "up"),
    ("nuno", 52.8, "I know! A big surprise!", "up"),
    ("nuno", 54.6, "Let's go!", "up"),
    ("nuno", 61.4, "Boo!", "up"),
    ("olive", 62.2, "Hee hee! Hic!", "up"),
    ("nuno", 69.2, "Is it gone?", "up"),
    ("olive", 70.4, "Hic! No!", "up"),
    ("flutter", 72.2, "Hold your breath, Olive!", "up"),
    ("flutter", 74.2, "I will count!", "up"),
    ("flutter", 80.8, "One... two...", "up"),
    ("nuno", 84.0, "Hello up there!", "up"),
    ("olive", 85.4, "Hic! Sorry, Nuno!", "up"),
    ("lulu", 88.0, "Water helps! Wait here!", "up"),
    ("olive", 96.4, "Thank you, Lulu!", "up"),
    ("lulu", 99.6, "Splash! Hee hee!", "up"),
    ("olive", 104.8, "Hic! It's no use...", "up"),
    ("lulu", 110.8, "When I feel wobbly, I breathe slowly.", "up"),
    ("lulu", 113.0, "We can do it together!", "up"),
    ("nuno", 126.0, "Olive?", "up"),
    ("olive", 126.9, "My hiccups are gone!", "up"),
    ("nuno", 132.8, "Hooray!", "up"),
    ("lulu", 133.8, "Sing, Olive, sing!", "up"),
    ("olive", 135.4, "Hoo-hoo! Good night, meadow!", "up"),
    ("flutter", 142.6, "Pretty stars!", "up"),
    ("lulu", 147.5, "Good night!", "up"),
]
