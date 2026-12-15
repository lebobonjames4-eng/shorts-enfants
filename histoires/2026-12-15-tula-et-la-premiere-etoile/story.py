# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Tula and the First Star"
TITLE_LINES = [("Tula", 130), ("and the First Star", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "tula"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "tula": 390}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson du soir, douce et tranquille (pas à pas)
MELODY = [62, 66, 69, 74, 73, 69, 71, None, 67, 71, 74, 71, 69, 66, 64, None,
          66, 69, 74, 78, 76, 74, 73, None, 71, 73, 74, 76, 69, 66, 62, None,
          74, 73, 71, 69, 71, 73, 74, None, 66, 64, 62, 64, 66, 69, 62, None]
BASS = [38, 45, 43, 38, 40, 45, 43, 38]
BEAT = 0.30

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 12.6), ("boing", 14.6), ("boing", 16.4),
       ("oops", 18.4), ("shimmer", 22.6), ("sad", 43.4), ("boing", 47.2), ("oops", 52.6),
       ("noise", 52.6, 54.4), ("boing", 54.3), ("shimmer", 58.8), ("noise", 66.2, 70.6),
       ("oops", 70.8), ("boing", 72.4), ("joy", 77.4), ("shimmer", 82.0), ("shimmer", 86.0),
       ("oops", 88.4), ("sad", 95.8), ("joy", 98.2),
       ("boing", 111.0), ("boing", 114.0), ("boing", 117.0), ("boing", 120.0), ("boing", 123.0),
       ("joy", 126.0), ("shimmer", 130.8), ("joy", 132.8), ("shimmer", 135.0), ("shimmer", 137.0),
       ("shimmer", 139.0), ("joy", 141.2), ("joy", 149.4), ("boing", 150.6), ("boing", 151.6),
       ("joy", 154.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a soft spring evening in Sunny Meadow.", 4.8, 9.0),
    ("This is Tula, a little tortoise. Step... by... step.", 28.2, 32.4),
    ("But the sun is going down, and Tula is very slow.", 38.8, 43.2),
    ("Nuno pushes Tula up the hill. Push, push!", 48.0, 52.0),
    ("Whoops! They slide all the way back down!", 54.8, 58.6),
    ("Flutter pulls and pulls. Flap, flap!", 66.2, 70.6),
    ("Flutter is so tired. She naps on Tula's shell.", 73.2, 77.0),
    ("Lulu sings a sweet song for the sun. La la la!", 81.6, 85.6),
    ("But the sleepy sun just yawns. Yawn!", 89.0, 93.0),
    ("Step by step, side by side, all together.", 103.0, 107.0),
    ("Nuno walks slowly, just like Tula. Step, step!", 113.0, 117.0),
    ("Up, up, up the hill they go, all together.", 119.6, 123.6),
    ("They made it to the top of the hill!", 126.4, 130.4),
    ("Then, one by one, all the stars come out.", 134.8, 138.8),
    ("A little star tortoise, just for Tula!", 143.2, 147.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 1.8, "Good evening, Nuno!", "up"),
    ("lulu", 9.2, "Look, Nuno! What is that?", "up"),
    ("nuno", 11.6, "A big long goat!", "up"),
    ("nuno", 16.4, "Boing boing!", "up"),
    ("lulu", 19.4, "Hee hee! It is your shadow!", "up"),
    ("nuno", 21.0, "My shadow is so tall!", "up"),
    ("flutter", 22.8, "Hello, friends!", "up"),
    ("flutter", 24.4, "I see it from up here!", "up"),
    ("flutter", 26.0, "Someone is coming!", "up"),
    ("lulu", 33.0, "Hello! Where are you going?", "up"),
    ("tula", 35.2, "To the top of the hill!", "up"),
    ("tula", 37.4, "I want to see the first star.", "up"),
    ("tula", 43.3, "I will be too late!", "up"),
    ("nuno", 45.2, "Don't worry! I can help! Let's go!", "up"),
    ("tula", 59.2, "Wheee! But we are at the bottom.", "up"),
    ("nuno", 61.8, "Oops! Sorry, Tula.", "up"),
    ("flutter", 63.4, "My turn! I can fly her up!", "up"),
    ("flutter", 70.8, "She is too heavy!", "up"),
    ("tula", 77.4, "Hee hee! That tickles!", "up"),
    ("lulu", 79.6, "I will ask the sun to wait!", "up"),
    ("lulu", 86.0, "Please wait, Mister Sun!", "up"),
    ("lulu", 93.4, "Oh no! The sun is going to bed!", "up"),
    ("tula", 96.0, "We will never get there...", "up"),
    ("nuno", 98.2, "Wait! I have an idea!", "up"),
    ("nuno", 99.8, "No pushing. No flying.", "up"),
    ("nuno", 101.4, "Let's walk slowly, like Tula!", "up"),
    ("lulu", 107.4, "We can do it together!", "up"),
    ("flutter", 109.0, "Slow and steady!", "up"),
    ("nuno", 110.8, "One step... two steps...", "up"),
    ("tula", 117.4, "Look! We are almost there!", "up"),
    ("flutter", 131.0, "Look! There it is!", "up"),
    ("tula", 132.8, "The first star! Hooray!", "up"),
    ("lulu", 139.4, "Look! A tortoise in the stars!", "up"),
    ("tula", 142.0, "It looks just like me!", "up"),
    ("tula", 147.6, "Thank you, my friends!", "up"),
    ("nuno", 150.0, "Hooray! Hooray!", "up"),
    ("lulu", 151.8, "Good night, Tula!", "up"),
    ("tula", 153.8, "Good night! See you soon!", "up"),
]
