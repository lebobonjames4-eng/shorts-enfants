# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Nugget's First Snowman"
TITLE_LINES = [("Nugget's", 130), ("First Snowman", 60)]    # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "nugget"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "nugget": 500}
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite valse de neige qui sautille
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 72, 76, 79, 76, 74, 71, 69, None,
          67, 69, 71, 74, 76, 74, 71, None, 74, 72, 71, 69, 71, 67, 67, None]
BASS = [43, 48, 50, 43, 40, 48, 50, 43]
BEAT = 0.3

PUSH_T = 111.4                                              # tous ensemble : la grosse boule
HEAD_T = 126.6                                              # la tête se pose
SUN_T = 138.0                                               # le soleil sort des nuages
BIRD_T = 145.6                                              # le petit oiseau arrive

# Bruitages : ("sad", t) ("noise", t0, t1) ("quiet", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) ("swish", t) ("peep", t) ("tweet", t) ("puff", t)
SFX = [("boing", 10.2), ("puff", 11.2), ("oops", 11.6), ("shimmer", 20.2), ("peep", 29.0), ("peep", 35.0),
       ("sad", 43.4), ("swish", 52.0), ("swish", 55.2), ("boing", 56.0), ("swish", 57.0), ("puff", 58.6),
       ("oops", 59.0), ("boing", 66.2), ("puff", 76.8), ("oops", 77.2), ("shimmer", 82.8),
       ("swish", 86.0), ("boing", 92.8), ("puff", 92.9), ("oops", 93.4), ("sad", 100.6),
       ("ding", 106.8), ("joy", 107.4), ("swish", 112.0), ("swish", 114.6), ("joy", 118.0),
       ("peep", 122.6), ("boing", 124.2), ("boing", 125.8), ("ding", HEAD_T + 0.9), ("joy", HEAD_T + 1.0),
       ("shimmer", 130.6), ("ding", 132.2), ("shimmer", 133.6), ("shimmer", 136.6), ("joy", SUN_T),
       ("shimmer", SUN_T + 0.8), ("peep", 142.2), ("tweet", BIRD_T + 1.6), ("tweet", BIRD_T + 4.2),
       ("joy", 150.0), ("tweet", 152.0), ("shimmer", 155.2)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It snowed all night on Sunny Meadow.", 4.8, 8.6),
    ("Nuno is white all over, like a snowman!", 14.8, 18.4),
    ("Here comes Flutter in her little blue scarf.", 20.2, 23.8),
    ("This is Nugget, the little chick.", 31.0, 34.6),
    ("But Nugget's snowball is so tiny!", 39.6, 43.0),
    ("Nuno rolls a snowball. It gets bigger and bigger.", 50.6, 55.0),
    ("Splat! The snowball breaks into pieces.", 60.0, 63.6),
    ("Flutter tries to lift it up, up, up!", 71.6, 75.0),
    ("Oops! Flutter tumbles into the snow.", 78.0, 81.4),
    ("Lulu rolls a nice round snowball.", 86.8, 90.4),
    ("Bump! Lulu did not see Nuno.", 93.4, 96.6),
    ("Then Nugget has a little idea.", 103.0, 106.4),
    ("Nuno and Lulu push the big ball, slowly.", 111.8, 115.6),
    ("Nugget rolls her tiny snowball too.", 118.8, 122.2),
    ("Up goes Nugget, with the snowman's head!", 124.0, 127.6),
    ("Two stones for eyes, and a carrot nose.", 131.4, 135.0),
    ("Nugget's first snowman! He is smiling.", 138.4, 142.0),
    ("Look! A little bird sits on his arm.", 146.6, 150.0),
    ("Together, little friends make big things.", 152.2, 155.8),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right", "none" = pas de bulle)
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Look, Nuno! Snow!", "up"),
    ("nuno", 8.8, "Snow day! Wheee!", "up"),
    ("nuno", 12.0, "Brrr! So cold!", "up"),
    ("lulu", 13.9, "Hee hee!", "up"),
    ("lulu", 18.6, "You are a snow goat!", "up"),
    ("flutter", 24.2, "Good morning, friends!", "up"),
    ("nuno", 26.0, "Hello, Flutter!", "up"),
    ("nugget", 29.0, "Peep... peep...", "up"),
    ("nugget", 35.0, "Hello! I am Nugget.", "up"),
    ("nugget", 37.0, "I want to make my first snowman.", "up"),
    ("nugget", 43.6, "I push and push. But I am too small!", "up"),
    ("lulu", 46.4, "Do not worry, Nugget. We will help!", "up"),
    ("nuno", 48.8, "Let's go! I will make a big one!", "up"),
    ("nuno", 55.4, "Faster, faster!", "up"),
    ("nuno", 57.2, "Whoa! Too fast!", "up"),
    ("nuno", 64.0, "Oops!", "up"),
    ("nugget", 65.0, "Are you okay, Nuno?", "up"),
    ("nuno", 67.6, "Yes! Just a bit snowy!", "up"),
    ("flutter", 69.6, "My turn! I can carry it!", "up"),
    ("flutter", 75.2, "Huff... puff... so heavy!", "up"),
    ("flutter", 81.8, "I am a snowflake now!", "up"),
    ("lulu", 84.0, "My turn! I will go slowly.", "up"),
    ("lulu", 90.6, "Look! It is so big!", "up"),
    ("nuno", 92.2, "Lulu! Watch out!", "up"),
    ("lulu", 96.8, "Oops! Sorry, Nuno!", "up"),
    ("nuno", 98.6, "Hee hee! Snow goat again!", "up"),
    ("nugget", 100.6, "A snowman is too hard.", "up"),
    ("nugget", 106.8, "Peep! Everybody can do one part!", "up"),
    ("lulu", 109.2, "We can do it together!", "up"),
    ("nuno", 115.8, "Slowly... slowly...", "up"),
    ("flutter", 117.2, "Stop! Right there!", "up"),
    ("nugget", 122.6, "Now the head!", "up"),
    ("nuno", 124.8, "Boing boing!", "left"),
    ("nugget", 127.8, "Peep peep! He has a head!", "up"),
    ("flutter", 129.5, "I see it from up here! Now a face!", "up"),
    ("nugget", 135.2, "And my hat! Now he is warm.", "up"),
    ("nugget", 142.2, "Thank you, friends! Peep peep!", "up"),
    ("nuno", 144.0, "Snowman dance! Wheee!", "up"),
    ("lulu", 150.2, "He has a new friend, like us!", "up"),
    ("flutter", 156.0, "Bye bye, snowman!", "up"),
]
