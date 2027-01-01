# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Pebble and the Echo"
TITLE_LINES = [("Pebble", 130), ("and the Echo", 60)]       # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "pebble"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "pebble": 360, "echo": 250, "grandma": 330}
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite promenade du matin
MELODY = [65, 69, 72, 77, 76, 72, 74, None, 70, 74, 77, 74, 72, 69, 67, None,
          65, 67, 69, 72, 74, 72, 69, None, 72, 70, 69, 67, 69, 65, 65, None]
BASS = [41, 46, 48, 41, 38, 46, 48, 41]
BEAT = 0.3

SHOUT_T = 117.0                                             # tout le monde crie ensemble
GRANNY_T = 125.4                                            # Mamie Âne sort de sa maison

# Bruitages : ("sad", t) ("noise", t0, t1) ("quiet", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("tap", t) ("ding", t) ("swish", t) ("heehaw", t, volume)
SFX = [("shimmer", 10.6), ("oops", 12.4), ("shimmer", 21.4), ("joy", 22.6), ("shimmer", 24.2),
       ("sad", 30.4), ("heehaw", 31.0, 0.05), ("shimmer", 41.0), ("sad", 47.0), ("heehaw", 49.2, 0.04),
       ("boing", 55.0), ("boing", 55.8), ("shimmer", 62.6), ("boing", 64.2), ("oops", 65.2),
       ("boing", 72.2), ("swish", 75.0), ("noise", 78.6, 84.4), ("oops", 80.4), ("boing", 83.6),
       ("swish", 91.0), ("boing", 93.6), ("oops", 94.2), ("sad", 101.6), ("ding", 107.0), ("joy", 107.6),
       ("ding", 116.0), ("ding", 116.4), ("joy", SHOUT_T), ("shimmer", 118.0), ("shimmer", 121.0),
       ("joy", GRANNY_T), ("shimmer", 128.4), ("heehaw", 135.8, 0.16), ("joy", 137.0),
       ("shimmer", 137.8), ("shimmer", 139.6), ("joy", 143.0), ("joy", 153.2)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is the first morning of the new year.", 4.8, 8.6),
    ("The mountains say everything back!", 16.4, 20.0),
    ("Here comes Flutter in her little blue scarf.", 24.2, 27.8),
    ("This is Pebble, the little donkey.", 34.4, 37.8),
    ("Pebble wants to say Happy New Year to her.", 43.0, 46.8),
    ("Nuno climbs up on the big rock.", 56.8, 60.2),
    ("Oops! Nuno falls into the soft snow.", 65.8, 69.2),
    ("Flutter flies over the valley.", 76.0, 79.2),
    ("Whoosh! The wind blows Flutter back.", 84.0, 87.4),
    ("Up goes the red ball... and down again!", 94.0, 97.6),
    ("Pebble feels sad. Then he has an idea.", 103.2, 106.8),
    ("Everybody stands close together.", 111.2, 114.6),
    ("The big voice flies over the valley.", 121.4, 125.0),
    ("Grandma heard them! She waves and waves.", 131.0, 134.8),
    ("Look! A rainbow over the valley!", 139.0, 142.4),
    ("Together, little voices become big.", 149.2, 152.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right", "none" = pas de bulle)
# "echo" : la montagne qui répète (texte qui flotte près des montagnes, pas de bulle)
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Happy New Year, Nuno!", "up"),
    ("nuno", 9.0, "Hello, mountains!", "up"),
    ("echo", 10.6, "Hello... hello...", "none"),
    ("nuno", 12.6, "Who said that?", "up"),
    ("lulu", 14.4, "It is the echo, silly!", "up"),
    ("nuno", 20.2, "Banana!", "up"),
    ("echo", 21.4, "Banana... nana...", "none"),
    ("lulu", 22.8, "Hee hee hee!", "up"),
    ("flutter", 28.0, "Happy New Year, friends!", "up"),
    ("pebble", 31.0, "hee-haw...", "up"),
    ("pebble", 38.2, "Hello. I am Pebble.", "up"),
    ("pebble", 40.0, "My grandma lives on that far hill.", "up"),
    ("pebble", 47.0, "But my voice is so small!", "up"),
    ("pebble", 49.2, "hee-haw...", "up"),
    ("lulu", 51.0, "Do not worry, Pebble. We will help!", "up"),
    ("nuno", 53.2, "Let's go! I am very loud!", "up"),
    ("nuno", 60.4, "HAPPY NEW YEAR, GRANDMA!", "up"),
    ("echo", 62.6, "...year... ear...", "none"),
    ("nuno", 69.6, "Did she hear me?", "up"),
    ("pebble", 71.0, "No... the house is still quiet.", "up"),
    ("flutter", 73.6, "My turn! I will fly to her!", "up"),
    ("flutter", 80.2, "Whoa! Too windy!", "up"),
    ("flutter", 87.6, "I am back... too fast!", "up"),
    ("lulu", 89.2, "My turn! Grandma can see my red ball!", "up"),
    ("nuno", 98.0, "Boing boing! Hee hee!", "up"),
    ("lulu", 99.8, "Oops! Sorry, Nuno!", "up"),
    ("pebble", 101.6, "She will never hear me.", "up"),
    ("pebble", 107.2, "The echo! It makes voices big!", "up"),
    ("lulu", 109.2, "We can do it together!", "up"),
    ("nuno", 114.8, "One, two, three!", "up"),
    ("pebble", SHOUT_T, "HAPPY NEW YEAR, GRANDMA!", "none"),
    ("nuno", SHOUT_T, "HAPPY NEW YEAR, GRANDMA!", "none"),
    ("lulu", SHOUT_T, "HAPPY NEW YEAR, GRANDMA!", "none"),
    ("flutter", SHOUT_T, "HAPPY NEW YEAR, GRANDMA!", "none"),
    ("echo", 120.4, "New Year... Grandma...", "none"),
    ("flutter", 126.2, "I see it from up here! Grandma is out!", "up"),
    ("grandma", 128.4, "Happy New Year, Pebble!", "up"),
    ("pebble", 135.0, "She heard me! HEE-HAW!", "up"),
    ("nuno", 143.0, "New Year dance! Wheee!", "up"),
    ("pebble", 145.0, "Thank you, friends!", "up"),
    ("lulu", 146.8, "Your voice is big now, Pebble!", "up"),
    ("flutter", 153.2, "Happy New Year, everybody!", "up"),
]
