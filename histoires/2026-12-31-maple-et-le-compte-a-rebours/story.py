# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Maple's New Year Countdown"
TITLE_LINES = [("Maple's", 130), ("New Year Countdown", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "maple"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "maple": 410}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite marche de fête qui sautille
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 72, 76, 79, 76, 74, 71, 69, None,
          67, 69, 71, 74, 76, 74, 71, None, 74, 72, 71, 69, 71, 67, 67, None]
BASS = [43, 48, 50, 43, 40, 48, 50, 43]
BEAT = 0.28

COUNT_T = [124.6, 126.2, 127.8, 129.4, 131.0]               # « Five! » ... « One! »
BURST_T = [132.6 + 1.5 * i for i in range(16)]              # les étincelles du Nouvel An dans le ciel

# Bruitages : ("sad", t) ("noise", t0, t1) ("quiet", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("tap", t) petit « toc », ("ding", t) clochette, ("swish", t)
SFX = ([("swish", 9.6), ("tap", 10.6), ("oops", 10.7), ("joy", 12.6), ("shimmer", 21.2), ("sad", 27.0),
        ("sad", 47.4)] +
       [("boing", 53.5 + k) for k in range(7)] +
       [("swish", 60.4), ("tap", 61.8), ("oops", 62.0),
        ("shimmer", 75.4), ("shimmer", 77.8), ("shimmer", 79.2), ("shimmer", 80.4), ("shimmer", 81.4),
        ("boing", 82.6), ("oops", 86.4), ("quiet", 91.0, 104.0), ("oops", 100.4),
        ("boing", 105.2), ("sad", 107.2), ("ding", 109.0), ("ding", 109.3)] +
       [("tap", 112.6 + 0.6 * k) for k in range(5)] +
       [("joy", 116.4), ("shimmer", 118.4)] +
       [("ding", t) for t in COUNT_T] + [("tap", t + 0.45) for t in COUNT_T] +
       [("joy", 132.4)] + [("shimmer", t + 0.5) for t in BURST_T[::2]] +
       [("joy", 138.4), ("joy", 146.8), ("joy", 154.4)])

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is New Year's Eve in snowy Sunny Meadow.", 4.8, 8.6),
    ("Splat! Nuno has a funny snow beard.", 14.4, 17.8),
    ("Here comes Flutter in her little blue scarf.", 21.0, 24.6),
    ("This is Maple, the little red panda.", 30.8, 34.4),
    ("But Maple always mixes up the numbers.", 42.4, 45.8),
    ("Nuno jumps and counts every jump.", 53.4, 56.6),
    ("Oops! Nuno counted up, not down!", 62.8, 66.2),
    ("Night comes. One by one, the stars come out.", 73.4, 77.4),
    ("Too many stars! Flutter is so dizzy.", 83.4, 86.8),
    ("Lulu sings a soft little counting song.", 91.2, 94.6),
    ("Oh no! The song is too sleepy!", 100.4, 103.6),
    ("Pop, pop, pop! Five snowballs on the log.", 112.4, 116.0),
    ("The moon is up. It is time to count!", 120.6, 124.2),
    ("Hooray! Happy New Year, Sunny Meadow!", 134.4, 138.0),
    ("The sky is full of happy sparkles.", 143.0, 146.4),
    ("Friends make every new year bright.", 150.6, 154.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 2.0, "Hi, Nuno! Tonight is the big party!", "up"),
    ("lulu", 8.8, "Catch, Nuno!", "up"),
    ("nuno", 10.8, "Brrr! Cold, cold!", "up"),
    ("lulu", 12.4, "Hee hee! A snow beard!", "up"),
    ("nuno", 18.0, "I look like a grandpa goat!", "up"),
    ("flutter", 25.0, "Hello, friends! Party time!", "up"),
    ("maple", 27.4, "Oh dear, oh dear...", "up"),
    ("maple", 34.8, "Hello! I am Maple.", "up"),
    ("maple", 36.6, "Tonight I do the big countdown!", "up"),
    ("nuno", 39.0, "Ooh! Five, four, three...?", "up"),
    ("maple", 46.2, "Five, four... seven? Oh no!", "up"),
    ("lulu", 48.6, "Do not worry, Maple. We will help!", "up"),
    ("nuno", 51.0, "Let's go! Count my jumps!", "up"),
    ("nuno", 57.0, "Boing boing! Four, five, six!", "up"),
    ("nuno", 59.2, "Seven! Wheee!", "up"),
    ("maple", 66.6, "We must count down, Nuno!", "up"),
    ("nuno", 68.6, "Oops! But up is fun!", "up"),
    ("flutter", 71.4, "My turn! Let us count the stars!", "up"),
    ("flutter", 77.8, "One... two... three...", "up"),
    ("flutter", 80.0, "Four... ten... twenty?", "up"),
    ("flutter", 87.2, "Whoa... I see stars!", "up"),
    ("lulu", 89.0, "My turn! A counting song!", "up"),
    ("lulu", 95.0, "Five little stars, so sleepy...", "up"),
    ("maple", 97.8, "Yawn... so sleepy...", "up"),
    ("flutter", 104.0, "Wake up, everybody!", "up"),
    ("nuno", 105.6, "I am awake!", "up"),
    ("maple", 107.0, "I will never get it right.", "up"),
    ("nuno", 109.0, "I know! Five snowballs!", "up"),
    ("lulu", 110.6, "We can do it together!", "up"),
    ("maple", 116.4, "One snowball for each number!", "up"),
    ("flutter", 118.4, "I see it from up here! The moon!", "up"),
    ("maple", COUNT_T[0], "Five!", "up"),
    ("maple", COUNT_T[1], "Four!", "up"),
    ("maple", COUNT_T[2], "Three!", "up"),
    ("maple", COUNT_T[3], "Two!", "up"),
    ("maple", COUNT_T[4], "One!", "up"),
    ("maple", 132.4, "Happy New Year!", "up"),
    ("nuno", 133.0, "Hooray!", "up"),
    ("maple", 138.4, "I did it! Thank you, friends!", "up"),
    ("lulu", 140.6, "You counted so well, Maple!", "up"),
    ("nuno", 146.8, "New Year dance! Wheee!", "up"),
    ("flutter", 148.6, "So many sparkles!", "up"),
    ("flutter", 154.4, "Happy New Year, everybody!", "up"),
]
