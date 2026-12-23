# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Snowdrop and the Snow House"
TITLE_LINES = [("Snowdrop", 130), ("and the Snow House", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "snowdrop"                           # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "snowdrop": 480}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite berceuse d'hiver qui se balance
MELODY = [65, 69, 72, 69, 70, 74, 72, None, 69, 72, 77, 76, 74, 72, 69, None,
          70, 69, 67, 65, 67, 69, 72, None, 74, 72, 70, 67, 69, 67, 65, None]
BASS = [41, 45, 46, 48, 41, 38, 43, 48]
BEAT = 0.29

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) clochette, ("tap", t) petit "toc", ("quiet", t0, t1)
TOWER = [58.8 + 0.8 * k for k in range(4)]                  # Nuno pose les blocs de la tour
TINY = [77.6, 79.2, 80.8, 82.4]                             # Flutter pose les rangées de sa toute petite maison
WALL = [98.8 + 0.3 * k for k in range(9)]                   # Lulu pose les blocs des murs
ROOF = [104.2, 104.6, 105.0]                                # puis le toit plat
ROWS = [130.2, 130.9, 131.8, 133.0]                         # la maison ronde, rangée par rangée
CAP = 138.2                                                 # le tout petit bloc du sommet (Flutter)
SFX = ([("boing", 0.9), ("boing", 2.6), ("tap", 9.3), ("shimmer", 9.5), ("ding", 15.6),
        ("boing", 20.2), ("noise", 21.2, 22.4), ("oops", 21.4), ("boing", 22.6), ("boing", 23.0),
        ("noise", 27.8, 28.8), ("shimmer", 30.6),
        ("tap", 38.6), ("tap", 39.3), ("tap", 40.0), ("tap", 40.7), ("sad", 44.6), ("sad", 51.6)]
       + [("tap", tt) for tt in TOWER] + [("ding", tt) for tt in TOWER]
       + [("boing", 62.9), ("noise", 64.4, 65.6), ("oops", 64.6), ("boing", 65.0), ("noise", 66.2, 67.0),
          ("boing", 66.3), ("shimmer", 70.1), ("boing", 70.4), ("noise", 71.6, 72.4)]
       + [("tap", tt) for tt in TINY]
       + [("shimmer", 83.7), ("oops", 92.8)]
       + [("tap", tt) for tt in WALL] + [("tap", tt) for tt in ROOF]
       + [("boing", 103.6), ("noise", 105.4, 106.4), ("oops", 105.6), ("boing", 108.6), ("noise", 110.4, 111.6),
          ("oops", 110.6), ("sad", 112.6), ("shimmer", 118.9), ("shimmer", 124.1), ("joy", 124.6),
          ("noise", 125.6, 126.2)]
       + [("tap", tt) for tt in ROWS] + [("shimmer", tt) for tt in ROWS]
       + [("noise", 134.4, 135.8), ("shimmer", 135.9), ("tap", CAP), ("shimmer", CAP), ("joy", 139.9),
          ("shimmer", 143.4), ("shimmer", 149.6), ("shimmer", 150.6), ("shimmer", 151.6), ("joy", 155.3)])

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A snowy winter afternoon on the hill.", 4.8, 9.0),
    ("Lulu kicks her red ball. It rolls in the snow.", 9.6, 14.0),
    ("The ball gets bigger and bigger!", 15.4, 19.0),
    ("Poof! Now Nuno is a snow goat.", 21.6, 25.4),
    ("Here comes Flutter, in her little blue scarf.", 30.4, 34.6),
    ("A little ermine comes hopping over the snow.", 38.0, 42.2),
    ("This is Snowdrop. Her snow house fell down.", 47.0, 51.2),
    ("Nuno stacks the blocks up high, very fast.", 58.6, 62.6),
    ("The tower wobbles... and falls!", 64.2, 67.6),
    ("Flutter makes a snow house with tiny blocks.", 79.2, 83.4),
    ("It is a perfect house... for a butterfly!", 88.4, 92.4),
    ("Lulu builds the walls and a flat roof.", 98.8, 102.8),
    ("Plop! The roof falls in.", 105.4, 108.4),
    ("Flutter's tiny house is round. And it did not fall!", 114.2, 118.6),
    ("Big blocks at the bottom. Small blocks on top.", 125.6, 129.6),
    ("Nuno makes a round door. The snow house is ready!", 134.0, 138.0),
    ("Night comes. Snowdrop lights her little lantern.", 141.4, 145.4),
    ("Look up! The winter lights dance in the sky.", 149.4, 153.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Hello, Lulu! Snow!", "up"),
    ("lulu", 2.2, "Hello, Nuno!", "up"),
    ("lulu", 14.1, "Oh! My ball!", "up"),
    ("nuno", 19.1, "Boing boing! I can bounce it!", "up"),
    ("lulu", 25.6, "Hee hee! A snow goat!", "up"),
    ("nuno", 27.6, "Brrr! Shake, shake!", "up"),
    ("flutter", 34.8, "Hello, friends!", "up"),
    ("nuno", 36.4, "Hi, Flutter!", "up"),
    ("snowdrop", 42.4, "Hop, hop! Oh no!", "up"),
    ("snowdrop", 44.4, "My snow house fell again!", "up"),
    ("snowdrop", 51.4, "Tonight, the winter lights come.", "up"),
    ("snowdrop", 53.4, "I want a snow house to watch them.", "up"),
    ("lulu", 55.6, "We will help you!", "up"),
    ("nuno", 57.2, "Let's go! Up, up!", "up"),
    ("nuno", 62.7, "One more on top!", "up"),
    ("lulu", 68.0, "Nuno! Are you okay?", "up"),
    ("nuno", 70.2, "I'm okay! Hee hee!", "up"),
    ("snowdrop", 72.4, "A tall tower is not a house.", "up"),
    ("flutter", 74.6, "My turn! I can do it!", "up"),
    ("flutter", 76.6, "Tiny blocks, tiny blocks...", "up"),
    ("flutter", 83.6, "Ta-da! A snow house!", "up"),
    ("snowdrop", 85.6, "Thank you! Let me try...", "up"),
    ("snowdrop", 92.6, "Hee hee! Only my nose fits!", "up"),
    ("flutter", 94.6, "Oops! Too small!", "up"),
    ("lulu", 96.6, "My turn! I will go slowly.", "up"),
    ("snowdrop", 103.0, "Can I go in?", "up"),
    ("snowdrop", 108.6, "Peekaboo! I'm okay!", "up"),
    ("lulu", 110.6, "Oh no! It fell in!", "up"),
    ("snowdrop", 112.4, "Sniff... snow houses are hard.", "up"),
    ("flutter", 118.8, "I see it from up here!", "up"),
    ("flutter", 120.6, "My tiny house did not fall!", "up"),
    ("nuno", 122.4, "It is round, like a snowball!", "up"),
    ("lulu", 124.0, "We can do it together!", "up"),
    ("nuno", 129.8, "Big blocks for me!", "up"),
    ("lulu", 131.2, "Middle ones for me!", "up"),
    ("snowdrop", 132.6, "Small ones for me!", "up"),
    ("flutter", 138.3, "And the last tiny one!", "up"),
    ("snowdrop", 139.8, "My snow house! Thank you!", "up"),
    ("snowdrop", 145.6, "It is so warm and cozy!", "up"),
    ("lulu", 147.4, "Look! Up in the sky!", "up"),
    ("nuno", 153.8, "Wow! So pretty!", "up"),
    ("snowdrop", 155.2, "Good night, winter lights!", "up"),
]
