# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Mimi and the Snowy Hill"
TITLE_LINES = [("Mimi", 130), ("and the Snowy Hill", 60)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "mimi"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "mimi": 500}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite chanson d'hiver qui tinte comme des grelots
MELODY = [65, 69, 72, 77, 76, 72, 74, None, 70, 74, 77, 76, 74, 72, 69, None,
          72, 72, 74, 72, 70, 69, 67, None, 65, 67, 69, 70, 72, 74, 72, None,
          77, 76, 74, 72, 74, 76, 77, None, 72, 70, 69, 67, 69, 67, 65, None]
BASS = [41, 48, 46, 41, 45, 48, 43, 48, 41, 46, 48, 41]
BEAT = 0.28
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 1.0), ("boing", 2.2), ("boing", 3.4), ("boing", 14.6), ("oops", 15.4), ("noise", 17.6, 18.6),
       ("shimmer", 20.0), ("joy", 29.0), ("sad", 44.2),
       ("boing", 48.8), ("noise", 53.2, 55.0), ("oops", 53.3), ("boing", 55.0), ("boing", 57.5),
       ("noise", 63.4, 64.4), ("shimmer", 67.0), ("oops", 74.6), ("boing", 79.4), ("noise", 79.4, 80.6),
       ("joy", 85.0), ("noise", 92.2, 93.4), ("oops", 92.4), ("boing", 93.4), ("boing", 97.6),
       ("sad", 101.0), ("shimmer", 104.4), ("joy", 106.4), ("shimmer", 117.4), ("joy", 121.0),
       ("boing", 126.2), ("noise", 127.6, 133.4), ("boing", 133.4), ("joy", 134.6), ("shimmer", 137.0),
       ("joy", 140.0), ("shimmer", 143.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is the first snowy morning in Sunny Meadow.", 4.4, 8.8),
    ("Nuno and Lulu play in the soft, white snow.", 9.4, 13.6),
    ("Here comes Flutter, in her warm little scarf.", 20.4, 24.2),
    ("Then they see a little bunny with a red sled.", 26.2, 30.4),
    ("Her name is Mimi. She wants to go up the hill.", 32.0, 36.4),
    ("But the hill is very, very slippery!", 39.6, 43.4),
    ("Nuno runs up the hill as fast as he can.", 49.0, 53.0),
    ("Oh no! He slides all the way back down!", 55.4, 59.4),
    ("Now Flutter tries to pull the sled.", 64.6, 68.2),
    ("She pulls and pulls, but the sled is too heavy.", 69.8, 74.2),
    ("Achoo! Mimi sneezes, and Flutter flies away!", 80.0, 84.0),
    ("Mimi sits on the sled, and Lulu pushes.", 85.8, 89.8),
    ("Whoops! They slide back down again!", 92.4, 96.0),
    ("Mimi is sad. The hill is too slippery.", 99.2, 103.2),
    ("Nuno pulls the rope, and Lulu pushes the sled.", 107.6, 111.8),
    ("Step by step, they climb up the snowy hill.", 112.8, 116.8),
    ("Hooray! They are at the top of the hill!", 121.4, 125.2),
    ("Now everyone rides down on the sled!", 127.6, 131.2),
    ("Whoosh! What a fun ride for four friends!", 135.0, 139.0),
    ("Then the sun comes out, and the snow sparkles.", 141.2, 145.4),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 1.6, "Look, Nuno! Snow!", "up"),
    ("nuno", 8.9, "So soft!", "up"),
    ("lulu", 13.8, "Snowball!", "up"),
    ("nuno", 15.8, "Hee hee! So cold!", "up"),
    ("lulu", 18.8, "Hey! Hee hee!", "up"),
    ("flutter", 24.4, "Brr! Hello, friends!", "right"),
    ("nuno", 25.4, "Hi, Flutter!", "up"),
    ("lulu", 30.6, "Hello there!", "up"),
    ("mimi", 36.6, "I want to slide down.", "up"),
    ("mimi", 38.0, "But I can't go up!", "up"),
    ("mimi", 44.6, "Oh no! Again!", "up"),
    ("nuno", 46.4, "I can help!", "up"),
    ("nuno", 47.7, "Let's go!", "up"),
    ("nuno", 53.1, "Whoa! Whoa!", "up"),
    ("nuno", 59.6, "Brr! A snow hat!", "up"),
    ("mimi", 61.0, "Hee hee!", "up"),
    ("lulu", 62.2, "Are you okay?", "up"),
    ("nuno", 63.2, "Shake, shake!", "up"),
    ("flutter", 68.4, "I will pull it!", "right"),
    ("flutter", 74.5, "Whoa! Whoa!", "right"),
    ("mimi", 76.7, "Ah... ah...", "up"),
    ("mimi", 78.6, "Achoo!", "up"),
    ("nuno", 84.2, "Bless you!", "up"),
    ("lulu", 85.0, "My turn!", "up"),
    ("lulu", 90.2, "Push, push!", "up"),
    ("mimi", 91.4, "Up we go!", "up"),
    ("nuno", 96.3, "Lulu? Where are you?", "up"),
    ("lulu", 98.6, "Here I am!", "up"),
    ("mimi", 103.4, "Oh no...", "up"),
    ("nuno", 104.4, "Wait! Goats are good climbers!", "up"),
    ("lulu", 106.0, "We can do it together!", "up"),
    ("flutter", 117.2, "I see it from up here!", "left"),
    ("flutter", 118.8, "Almost there!", "left"),
    ("mimi", 125.4, "Let's ride together!", "up"),
    ("nuno", 131.4, "Wheee!", "up"),
    ("mimi", 139.2, "Thank you, friends!", "up"),
    ("lulu", 140.4, "Again! Again!", "up"),
    ("flutter", 145.6, "Bye bye!", "right"),
    ("nuno", 146.3, "Best day ever!", "up"),
]
