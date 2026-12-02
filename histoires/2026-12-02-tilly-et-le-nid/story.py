# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Tilly and the Cozy Nest"
TITLE_LINES = [("Tilly", 130), ("and the Cozy Nest", 60)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "tilly"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "tilly": 500}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson d'oiseau qui se balance
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 71, None,
          72, 71, 69, 71, 74, 72, 71, None, 69, 71, 72, 74, 71, 69, 67, None,
          79, 78, 76, 74, 76, 78, 79, None, 74, 72, 71, 69, 71, 72, 67, None]
BASS = [43, 47, 48, 43, 40, 45, 38, 43]
BEAT = 0.28
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("noise", 0.3, 4.0), ("boing", 5.0), ("boing", 6.4), ("boing", 7.8), ("boing", 9.6),
       ("oops", 10.6), ("boing", 11.4), ("boing", 12.1), ("shimmer", 21.0), ("sad", 26.6), ("sad", 42.8),
       ("boing", 51.4), ("oops", 60.2), ("boing", 60.6), ("shimmer", 70.4), ("shimmer", 73.0),
       ("shimmer", 75.6), ("sad", 80.2), ("shimmer", 87.2), ("joy", 92.4),
       ("noise", 93.6, 97.4), ("oops", 94.0), ("boing", 96.4), ("shimmer", 101.0), ("joy", 106.8),
       ("boing", 111.8), ("shimmer", 113.4), ("shimmer", 117.6), ("shimmer", 122.4), ("joy", 123.0),
       ("joy", 127.0), ("shimmer", 132.6), ("shimmer", 134.6), ("joy", 137.6), ("shimmer", 139.0),
       ("joy", 141.2), ("shimmer", 144.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a windy autumn day in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu play ball under the big old oak.", 14.8, 18.8),
    ("But listen... Who is crying up in the tree?", 25.0, 29.2),
    ("It is a little robin. Her name is Tilly.", 32.2, 36.2),
    ("The wind blew Tilly's nest away.", 39.6, 43.4),
    ("Tilly needs a new, warm nest.", 47.0, 50.8),
    ("Nuno finds a big, big branch.", 54.4, 58.2),
    ("Oops! The branch is much too big!", 61.6, 65.0),
    ("Flutter brings soft moss, one tiny bit at a time.", 70.4, 74.6),
    ("But Flutter is so small, and she gets tired.", 77.4, 81.2),
    ("Lulu makes a soft bed of leaves.", 86.4, 90.0),
    ("Whoosh! The wind blows the leaves away!", 94.2, 97.8),
    ("Little twigs, leaves and moss... all together!", 102.6, 106.4),
    ("Nuno brings little twigs from the big branch.", 108.4, 112.2),
    ("Tilly takes the leaves from Lulu's wool.", 114.2, 118.0),
    ("And Flutter brings the last bits of moss.", 119.8, 123.4),
    ("Tilly sits in her new nest. So cozy!", 126.8, 130.6),
    ("The sun goes down, and the first snow falls.", 132.6, 136.4),
    ("Good night, Tilly! Sweet dreams!", 142.0, 145.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 1.9, "Hello, Nuno!", "up"),
    ("nuno", 3.2, "Let's play ball!", "up"),
    ("lulu", 9.0, "Your turn!", "up"),
    ("nuno", 10.2, "Boing boing!", "up"),
    ("nuno", 12.4, "Bonk! An acorn!", "up"),
    ("lulu", 13.6, "Hee hee!", "up"),
    ("nuno", 19.1, "Look! An acorn hat!", "up"),
    ("lulu", 20.6, "So silly!", "up"),
    ("flutter", 22.4, "Hello, friends!", "right"),
    ("lulu", 23.7, "Hi, Flutter!", "up"),
    ("tilly", 29.6, "Sniff... sniff...", "up"),
    ("flutter", 30.8, "Look! Up there!", "right"),
    ("tilly", 36.5, "Hello. I am Tilly.", "up"),
    ("nuno", 38.3, "Why are you sad?", "up"),
    ("tilly", 43.7, "Now I have no home.", "up"),
    ("tilly", 45.2, "And it is so cold...", "up"),
    ("nuno", 51.1, "I can help! Let's go!", "up"),
    ("nuno", 58.5, "Here is a nest!", "up"),
    ("tilly", 65.3, "Hee hee! That's a tree!", "up"),
    ("nuno", 67.0, "Too big... oops!", "up"),
    ("flutter", 68.6, "My turn! Soft moss!", "right"),
    ("flutter", 74.9, "One... two... three...", "left"),
    ("flutter", 81.5, "So... sleepy...", "right"),
    ("lulu", 82.9, "Shh! She's sleeping.", "up"),
    ("lulu", 84.6, "Let me try!", "up"),
    ("lulu", 90.3, "Come, Tilly! Sit here!", "up"),
    ("tilly", 93.0, "So soft!", "up"),
    ("tilly", 98.1, "Whoa! Oops!", "up"),
    ("lulu", 99.2, "You're on my head!", "up"),
    ("nuno", 100.8, "Wait! I have an idea!", "up"),
    ("lulu", 106.7, "We can do it together!", "up"),
    ("nuno", 112.4, "Here you go!", "up"),
    ("lulu", 118.2, "That tickles!", "up"),
    ("flutter", 123.7, "I see it from up here!", "left"),
    ("flutter", 125.2, "It's perfect!", "left"),
    ("tilly", 130.9, "Thank you, friends!", "up"),
    ("tilly", 136.7, "A song for you!", "up"),
    ("nuno", 139.4, "Snow! Hooray!", "up"),
    ("lulu", 140.6, "So pretty!", "up"),
    ("tilly", 145.9, "Good night, friends!", "up"),
]
