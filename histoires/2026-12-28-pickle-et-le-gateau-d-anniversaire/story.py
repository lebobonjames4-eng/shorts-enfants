# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Pickle's Birthday Cupcake"
TITLE_LINES = [("Pickle's", 130), ("Birthday Cupcake", 54)]  # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "pickle"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "pickle": 500, "grandpa": 210}   # hauteur de voix (Hz)
DURATION = 162                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson qui saute de nénuphar en nénuphar
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 72, None,
          69, 72, 76, 72, 74, 78, 79, None, 78, 76, 74, 72, 71, 69, 67, None]
BASS = [43, 48, 50, 43, 52, 48, 50, 43]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) vent/eau ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("splash", t) éclaboussure, ("ribbit", t) coassement, ("tap", t) petit pas
SFX = [("boing", 6.2), ("boing", 8.6), ("tap", 10.6), ("ribbit", 16.4), ("boing", 17.0), ("boing", 18.2),
       ("joy", 20.0), ("ribbit", 27.0), ("shimmer", 33.0),
       ("boing", 46.6), ("sad", 48.8),
       ("boing", 59.0), ("splash", 60.4), ("oops", 61.0), ("ribbit", 68.4),
       ("shimmer", 79.4), ("oops", 86.4), ("boing", 89.0), ("joy", 90.0),
       ("noise", 106.0, 110.4), ("boing", 110.4), ("oops", 111.0), ("sad", 113.4),
       ("shimmer", 119.4), ("joy", 125.4), ("boing", 127.6),
       ("noise", 133.0, 141.0), ("joy", 141.2), ("ribbit", 143.0), ("shimmer", 146.0),
       ("ribbit", 149.6), ("ribbit", 150.2), ("ribbit", 150.8), ("joy", 151.4), ("shimmer", 153.0),
       ("ribbit", 155.0), ("joy", 157.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a sunny summer day by the big pond.", 4.6, 8.4),
    ("Boing! The ball bounces into the pond.", 11.6, 15.4),
    ("Look! A little frog, in pink rain boots.", 21.6, 25.4),
    ("Pickle has a cupcake for Grandpa Frog.", 32.8, 36.6),
    ("The lily pads are too far apart to hop.", 41.4, 45.2),
    ("Nuno runs and jumps onto a lily pad.", 57.4, 61.0),
    ("Silly Nuno! He is too big for a lily pad.", 69.6, 73.4),
    ("Flutter picks up the cupcake, very carefully.", 76.8, 80.8),
    ("The cupcake lands on Lulu's soft wool. Phew!", 91.0, 95.0),
    ("Lulu pushes a lily pad with a long stick.", 103.2, 107.0),
    ("Then Flutter flies up high, to look around.", 115.0, 118.8),
    ("Pickle sits on the big lily pad, with her cupcake.", 127.0, 131.0),
    ("Everyone blows, and Flutter flaps. Whoosh!", 133.0, 136.8),
    ("Grandpa Frog is so happy. Ribbit, ribbit!", 144.6, 148.4),
    ("Together, little friends can cross a big pond.", 153.0, 157.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.5, "Hi, Nuno! Let's play ball!", "up"),
    ("nuno", 8.6, "Boing boing! Header!", "up"),
    ("lulu", 10.6, "Oh no! Too far!", "up"),
    ("flutter", 15.6, "Look! Who is that?", "up"),
    ("pickle", 18.8, "Here you go!", "up"),
    ("lulu", 20.4, "Thank you, little frog!", "up"),
    ("pickle", 27.0, "Hello! I am Pickle!", "up"),
    ("nuno", 29.2, "I like your boots!", "up"),
    ("pickle", 30.9, "Thank you! I do not like to get wet.", "up"),
    ("pickle", 37.0, "It is Grandpa's birthday!", "up"),
    ("pickle", 39.1, "He is on the little island.", "up"),
    ("pickle", 46.0, "Hop... hop...", "up"),
    ("pickle", 48.6, "Oh no! It is too far!", "up"),
    ("pickle", 50.9, "And the cupcake must not get wet.", "up"),
    ("lulu", 53.4, "Do not be sad. We will help!", "up"),
    ("nuno", 55.6, "Let's go! I can jump far!", "up"),
    ("nuno", 62.0, "Splash! I am all wet!", "up"),
    ("lulu", 66.2, "Oh, Nuno! Silly goat!", "up"),
    ("pickle", 67.8, "Ha ha! Now you are a frog!", "up"),
    ("flutter", 74.0, "My turn! I will fly it over!", "up"),
    ("flutter", 81.6, "Up, up... Oh, it is so heavy!", "up"),
    ("flutter", 85.4, "Oops! Look out!", "up"),
    ("lulu", 89.4, "Oh! A cupcake hat!", "up"),
    ("pickle", 95.4, "Phew! It is not wet!", "up"),
    ("flutter", 97.6, "Sorry! It is too big for me.", "up"),
    ("lulu", 100.4, "My turn! I will push the lily pads.", "up"),
    ("lulu", 107.4, "Push, push...", "up"),
    ("lulu", 111.4, "Oops! They float away!", "up"),
    ("pickle", 113.6, "Oh dear. We cannot get there.", "up"),
    ("flutter", 119.4, "I see it from up here!", "up"),
    ("flutter", 121.5, "A giant lily pad! Like a boat!", "up"),
    ("lulu", 123.4, "And we can blow it to the island!", "up"),
    ("lulu", 126.0, "We can do it together!", "up"),
    ("nuno", 131.2, "One, two, three... Blow!", "up"),
    ("pickle", 137.6, "Wheee! I am sailing!", "up"),
    ("pickle", 141.4, "Happy birthday, Grandpa!", "up"),
    ("grandpa", 143.8, "A cupcake! Thank you, Pickle!", "up"),
    ("grandpa", 149.0, "Let's sing for your friends!", "up"),
    ("pickle", 151.6, "Thank you, my friends!", "up"),
    ("nuno", 157.4, "Hooray!", "up"),
]
