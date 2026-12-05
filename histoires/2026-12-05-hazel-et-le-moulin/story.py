# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Hazel and the Windmill"
TITLE_LINES = [("Hazel", 130), ("and the Windmill", 54)]    # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "hazel"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "hazel": 360}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson d'été qui sautille
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 74, 72, 71, 72, 74, 71, 67, None,
          69, 71, 72, 76, 74, 72, 71, None, 72, 74, 76, 78, 79, 74, 79, None,
          79, 78, 76, 74, 76, 74, 71, None, 72, 71, 69, 71, 67, 69, 67, None]
BASS = [43, 48, 50, 43, 40, 48, 50, 43]
BEAT = 0.27
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 1.0), ("boing", 2.6), ("boing", 11.0), ("boing", 11.8), ("boing", 12.6), ("joy", 13.4),
       ("shimmer", 19.8), ("sad", 28.6), ("sad", 44.2),
       ("boing", 55.0), ("boing", 55.8), ("noise", 57.6, 59.4), ("boing", 59.5), ("oops", 59.9),
       ("shimmer", 70.4), ("boing", 79.0), ("boing", 81.0), ("oops", 88.0),
       ("shimmer", 95.4), ("noise", 97.8, 99.2), ("sad", 100.8),
       ("joy", 108.4), ("noise", 116.4, 120.6), ("shimmer", 120.4), ("joy", 122.8),
       ("shimmer", 128.2), ("noise", 129.5, 134.2), ("shimmer", 136.2), ("joy", 141.0), ("shimmer", 144.0),
       ("joy", 146.6)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a warm summer afternoon in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu play ball by the old windmill.", 14.4, 18.2),
    ("But look... Someone is coming from the windmill.", 24.4, 28.2),
    ("It is a little fox. Her name is Hazel.", 31.6, 35.4),
    ("The wind blew her sun hat onto the windmill.", 39.4, 43.6),
    ("Now the wind is gone. The windmill is still.", 47.8, 51.8),
    ("Oh no! The windmill turns the wrong way!", 59.8, 63.4),
    ("Flutter flies up and pulls the red ribbon.", 72.0, 75.8),
    ("Boing! Flutter lands in Lulu's soft wool.", 82.6, 86.4),
    ("Lulu sings a little song for the wind.", 91.2, 95.0),
    ("Only a teeny tiny breeze comes. Oh dear.", 98.8, 102.6),
    ("Everybody takes a big, big breath.", 111.8, 115.2),
    ("Whoosh! The windmill turns, round and round.", 117.0, 120.8),
    ("Hazel has her pretty sun hat back!", 124.4, 127.8),
    ("The wind wakes up, and the windmill spins!", 130.4, 134.2),
    ("Hazel gives each friend a little pinwheel.", 136.6, 140.4),
    ("Friends can do big things together!", 143.0, 146.4),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.3, "Hello, Nuno!", "up"),
    ("lulu", 9.2, "Catch, Nuno!", "up"),
    ("nuno", 10.9, "One... two... three!", "up"),
    ("nuno", 13.3, "Ta-da!", "up"),
    ("lulu", 18.5, "Bravo, Nuno!", "up"),
    ("flutter", 20.6, "Hello, friends!", "right"),
    ("flutter", 22.4, "Oh! Who is that?", "right"),
    ("hazel", 28.8, "Oh no... my hat...", "up"),
    ("hazel", 35.8, "Hello. I am Hazel.", "up"),
    ("nuno", 37.5, "Why are you sad, Hazel?", "up"),
    ("hazel", 44.0, "My hat is stuck up there!", "up"),
    ("lulu", 45.9, "Oh! It is so high!", "up"),
    ("nuno", 52.0, "Don't worry! I can jump!", "up"),
    ("nuno", 53.7, "Let's go!", "up"),
    ("nuno", 54.9, "Boing boing!", "up"),
    ("nuno", 56.4, "Mmmph!", "up"),
    ("hazel", 57.8, "Oh! It is moving!", "up"),
    ("hazel", 63.8, "My hat went higher!", "up"),
    ("nuno", 65.5, "Oops! Sorry, Hazel!", "up"),
    ("hazel", 67.3, "That's okay, Nuno.", "up"),
    ("flutter", 69.4, "My turn! I can fly!", "left"),
    ("flutter", 76.0, "Pull... pull...", "left"),
    ("flutter", 79.0, "Whoaaa!", "right"),
    ("lulu", 86.8, "Hee hee! It tickles!", "up"),
    ("flutter", 88.0, "The hat is stuck tight!", "right"),
    ("lulu", 89.8, "I can call the wind!", "up"),
    ("lulu", 95.3, "La la la! Come, wind!", "up"),
    ("nuno", 97.4, "Here it comes!", "up"),
    ("hazel", 103.0, "The wind is too sleepy...", "up"),
    ("nuno", 104.9, "Wait! I have an idea!", "up"),
    ("nuno", 106.6, "We can be the wind!", "up"),
    ("lulu", 108.3, "We can do it together!", "up"),
    ("hazel", 110.1, "Yes! Let's blow!", "up"),
    ("flutter", 115.4, "One, two, three!", "right"),
    ("hazel", 121.0, "It's coming down!", "up"),
    ("hazel", 122.8, "My hat! Hooray!", "up"),
    ("flutter", 128.1, "I see it from up here!", "right"),
    ("hazel", 134.6, "Thank you! These are for you!", "up"),
    ("lulu", 140.6, "It spins!", "up"),
    ("nuno", 141.6, "Whee!", "up"),
    ("hazel", 146.8, "Bye bye!", "up"),
]
