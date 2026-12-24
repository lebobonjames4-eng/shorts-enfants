# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Poppy's Christmas Present"
TITLE_LINES = [("Poppy's", 130), ("Christmas Present", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "poppy"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "poppy": 500, "grandma": 340}   # hauteur de voix (Hz)
DURATION = 165                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson de Noël qui sautille
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 71, None,
          72, 71, 69, 67, 69, 71, 74, None, 76, 74, 72, 69, 71, 69, 67, None]
BASS = [43, 47, 48, 50, 43, 40, 45, 50]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) clochette, ("tap", t) petit "toc", ("quiet", t0, t1)
PATH_HOPS = [121.0 + 0.5 * k for k in range(16)]            # Nuno aplatit la neige en sautant
SFX = ([("boing", 0.9), ("boing", 2.7), ("tap", 9.6), ("boing", 10.55), ("joy", 12.4), ("shimmer", 12.6),
        ("shimmer", 25.8), ("tap", 30.8), ("tap", 31.2), ("tap", 33.0), ("tap", 33.3), ("shimmer", 36.8),
        ("sad", 49.4), ("tap", 50.4), ("tap", 51.0),
        ("noise", 58.4, 59.4), ("boing", 59.3), ("noise", 60.2, 61.2), ("oops", 60.3),
        ("tap", 64.4), ("tap", 64.8), ("boing", 65.6), ("boing", 68.6), ("boing", 69.2), ("boing", 69.8),
        ("noise", 70.6, 71.6), ("shimmer", 77.2), ("oops", 80.6), ("boing", 82.6), ("joy", 84.0),
        ("oops", 96.4), ("sad", 98.2), ("boing", 102.6), ("oops", 102.8), ("sad", 107.2),
        ("shimmer", 109.0), ("shimmer", 113.2), ("joy", 115.0)]
       + [("boing", tt) for tt in PATH_HOPS[::2]] + [("tap", tt) for tt in PATH_HOPS[1::2]]
       + [("quiet", 133.6, 139.0), ("shimmer", 139.0), ("tap", 140.4), ("tap", 140.8), ("shimmer", 141.6),
          ("joy", 143.8), ("shimmer", 147.6), ("shimmer", 148.6), ("joy", 150.0),
          ("shimmer", 154.4), ("shimmer", 155.0), ("ding", 160.8), ("ding", 161.3), ("joy", 160.6)])

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a snowy afternoon. Tonight is Christmas Eve!", 4.8, 9.0),
    ("Lulu kicks her red ball to Nuno.", 9.6, 13.6),
    ("The red ball lands on top of the little tree.", 17.6, 21.6),
    ("Here comes Flutter, in her little blue scarf.", 25.6, 29.4),
    ("A little penguin pops out from behind the box.", 37.2, 41.4),
    ("The snow is very deep. The big present is stuck.", 45.6, 49.8),
    ("Nuno pushes very fast... and dives into the snow!", 59.0, 63.0),
    ("Flutter pulls and pulls the yellow ribbon.", 77.6, 81.6),
    ("Lulu walks slowly into the deep snow.", 92.0, 96.0),
    ("Nuno and Poppy pull and pull. Pop!", 101.0, 105.0),
    ("They make a flat path to Grandma's house.", 116.8, 120.6),
    ("Now everyone pushes the present, very gently.", 129.2, 133.2),
    ("Knock, knock! Grandma Penguin opens the door.", 139.6, 143.6),
    ("Inside the present... a cozy red hat, just like Poppy's!", 148.2, 152.2),
    ("The lights twinkle, and the first star shines.", 154.6, 158.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Merry Christmas Eve, Lulu!", "up"),
    ("lulu", 2.4, "Merry Christmas Eve, Nuno!", "up"),
    ("nuno", 13.8, "Boing! Oops, up it goes!", "up"),
    ("lulu", 15.6, "Look! It is on the tree!", "up"),
    ("nuno", 21.8, "Now it is a Christmas tree!", "up"),
    ("flutter", 29.6, "Hello, friends! Merry Christmas Eve!", "up"),
    ("lulu", 33.4, "Look! The present is moving!", "up"),
    ("nuno", 35.2, "Who is there?", "up"),
    ("poppy", 41.6, "Hello! I am Poppy.", "up"),
    ("poppy", 43.4, "This present is for my grandma.", "up"),
    ("poppy", 50.0, "Push, push... it will not move!", "up"),
    ("poppy", 52.2, "Grandma's house is over there.", "up"),
    ("lulu", 54.2, "We will help you, Poppy!", "up"),
    ("nuno", 55.8, "Let's go! I am super fast!", "up"),
    ("lulu", 63.4, "Nuno! Where are you?", "up"),
    ("nuno", 66.4, "I'm here! Hee hee!", "up"),
    ("nuno", 71.0, "Brrr! Shake, shake!", "up"),
    ("poppy", 72.8, "Oh no! It went in deeper!", "up"),
    ("flutter", 74.6, "My turn! I will pull the ribbon!", "up"),
    ("flutter", 81.8, "Whoa! Help!", "up"),
    ("lulu", 84.0, "Look! I am a present!", "up"),
    ("nuno", 86.4, "Hee hee! A Lulu present!", "up"),
    ("flutter", 88.3, "Oops! The ribbon came off!", "up"),
    ("lulu", 90.0, "My turn! I will go slowly.", "up"),
    ("lulu", 96.6, "Oh! I am sinking!", "up"),
    ("lulu", 98.4, "I'm stuck! Only my head is out!", "up"),
    ("poppy", 100.2, "Hold on, Lulu!", "up"),
    ("lulu", 105.4, "Thank you! Brrr!", "up"),
    ("poppy", 107.2, "Sniff... Grandma is waiting.", "up"),
    ("poppy", 109.2, "Wait! Look at the snow!", "up"),
    ("poppy", 111.0, "Where you jumped, it is flat!", "up"),
    ("nuno", 113.0, "Flat snow! The box can slide!", "up"),
    ("lulu", 115.0, "We can do it together!", "up"),
    ("nuno", 121.2, "Boing boing! Flat, flat!", "up"),
    ("lulu", 123.2, "Stomp, stomp, stomp!", "up"),
    ("poppy", 125.0, "Pat, pat, pat!", "up"),
    ("flutter", 126.8, "I see it from up here! This way!", "up"),
    ("poppy", 133.4, "One, two, three... push!", "up"),
    ("nuno", 135.6, "It slides!", "up"),
    ("lulu", 137.2, "Whee! Here we go!", "up"),
    ("grandma", 143.8, "Poppy! And new friends!", "up"),
    ("poppy", 145.6, "Merry Christmas, Grandma!", "up"),
    ("grandma", 152.4, "I love it! Thank you, Poppy!", "up"),
    ("lulu", 158.8, "Look! Our red ball tree!", "up"),
    ("nuno", 160.6, "Merry Christmas, everyone!", "up"),
]
