# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Mabel and the Snowy Door"
TITLE_LINES = [("Mabel", 130), ("and the Snowy Door", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "mabel"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "mabel": 360}   # hauteur de voix (Hz)
DURATION = 156                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite valse de neige douce et sautillante
MELODY = [65, 69, 72, 77, 76, 72, 69, None, 70, 74, 77, 74, 72, 69, 65, None,
          67, 70, 74, 72, 70, 69, 67, None, 69, 72, 77, 76, 74, 72, 77, None,
          77, 76, 74, 72, 74, 72, 69, None, 70, 69, 67, 69, 65, 67, 65, None]
BASS = [41, 48, 46, 41, 38, 46, 48, 41]
BEAT = 0.28
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 11.2), ("boing", 12.9), ("oops", 14.5),
       ("boing", 15.4), ("noise", 16.0, 16.9), ("boing", 18.1), ("joy", 18.5), ("shimmer", 23.6),
       ("sad", 31.8), ("oops", 38.2), ("sad", 46.2),
       ("boing", 57.0), ("noise", 58.2, 62.6), ("oops", 62.8), ("noise", 67.4, 68.3), ("boing", 69.0),
       ("shimmer", 76.0), ("oops", 79.7),
       ("noise", 89.2, 93.4), ("noise", 94.1, 94.9), ("oops", 94.9), ("noise", 100.8, 101.7),
       ("shimmer", 103.8), ("joy", 108.8),
       ("noise", 112.6, 116.8), ("joy", 117.2), ("boing", 120.4), ("boing", 122.0),
       ("shimmer", 124.6), ("joy", 125.2), ("shimmer", 130.6), ("sad", 136.8),
       ("shimmer", 138.2), ("shimmer", 139.4), ("boing", 143.9), ("oops", 145.0),
       ("shimmer", 148.4), ("joy", 152.6)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a cold winter afternoon. Snow is everywhere!", 4.8, 8.8),
    ("The snowball bumps into the big pine tree. Flump!", 16.8, 20.6),
    ("Look! Someone is coming home.", 27.6, 31.2),
    ("It is Mabel, a little marmot. She lives right here.", 34.0, 37.8),
    ("Marmots sleep all winter, in a cozy bed underground.", 41.8, 45.8),
    ("But how can they move all this snow?", 51.6, 55.2),
    ("Nuno digs and digs. The snow flies everywhere!", 59.0, 62.6),
    ("But more snow slides down. The door is still covered!", 68.8, 72.8),
    ("Flutter carries one tiny snowflake... and it melts!", 76.6, 80.4),
    ("Lulu pushes the snow with her head.", 89.2, 92.6),
    ("Plop! Snow from the top falls on Lulu!", 95.4, 99.0),
    ("Everyone rolls a snowball, away from the door.", 112.6, 116.4),
    ("The door is free! And look... a snowman!", 122.6, 126.4),
    ("Mabel gives the snowman her warm earmuffs.", 131.0, 134.6),
    ("Mabel is home. Time for her long winter nap.", 139.4, 143.4),
    ("Sleep well, Mabel! See you in the spring!", 148.4, 152.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Hello, Lulu! Look, snow!", "up"),
    ("lulu", 2.3, "Let's make a snowball!", "up"),
    ("nuno", 9.2, "Wow! A big snowball!", "up"),
    ("nuno", 10.9, "Boing boing!", "up"),
    ("nuno", 12.6, "Whoa... whoa!", "up"),
    ("nuno", 20.9, "Ta-da! I am a snow goat!", "up"),
    ("lulu", 22.6, "Hee hee hee!", "up"),
    ("flutter", 25.6, "Hello, friends! Brrr!", "right"),
    ("mabel", 31.6, "Oh no! My little door!", "up"),
    ("nuno", 38.2, "Oops! Our snowball did that!", "up"),
    ("lulu", 40.0, "We are so sorry, Mabel!", "up"),
    ("mabel", 46.2, "My cozy bed is inside...", "up"),
    ("mabel", 48.0, "Yaaawn! I am so sleepy.", "up"),
    ("nuno", 49.8, "Don't worry! We will help!", "up"),
    ("nuno", 55.5, "I can dig! Let's go!", "up"),
    ("lulu", 63.0, "Brrr! Nuno!", "up"),
    ("nuno", 64.4, "Oops! Sorry, Lulu!", "up"),
    ("mabel", 66.0, "Hee hee! A snow lamb!", "up"),
    ("flutter", 73.2, "My turn! I can carry it!", "right"),
    ("flutter", 80.8, "Oh! Where did it go?", "right"),
    ("mabel", 82.4, "Hee hee! That is too slow!", "up"),
    ("lulu", 86.0, "My turn! I will push!", "up"),
    ("nuno", 92.9, "Push, Lulu, push!", "up"),
    ("lulu", 99.4, "Oh no! Not again!", "up"),
    ("nuno", 102.0, "Hee hee! Snowy Lulu!", "up"),
    ("flutter", 103.8, "I see it from up here!", "right"),
    ("flutter", 105.5, "Let's roll it into snowballs!", "right"),
    ("mabel", 107.3, "Like your big snowball!", "up"),
    ("lulu", 108.9, "We can do it together!", "up"),
    ("nuno", 110.4, "Push, push, push!", "up"),
    ("mabel", 117.2, "My door is free!", "up"),
    ("lulu", 118.6, "One, two, three... hop!", "up"),
    ("mabel", 120.9, "Hop!", "up"),
    ("nuno", 126.8, "Hello, Mister Snowman!", "up"),
    ("mabel", 128.3, "He looks cold. Here!", "up"),
    ("lulu", 130.2, "So cute!", "up"),
    ("mabel", 135.0, "Thank you, friends! Good night!", "up"),
    ("mabel", 136.8, "Yaaawn...", "up"),
    ("nuno", 143.8, "Hooray!", "up"),
    ("lulu", 145.0, "Shhh! Mabel is sleeping!", "up"),
    ("nuno", 146.8, "Oops... hooray!", "up"),
    ("flutter", 152.5, "Good night, Mabel!", "right"),
]
