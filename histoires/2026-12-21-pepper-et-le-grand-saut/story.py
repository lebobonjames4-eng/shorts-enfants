# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Pepper and the Big Jump"
TITLE_LINES = [("Pepper", 130), ("and the Big Jump", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "pepper"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "pepper": 500}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson d'hiver qui trottine
MELODY = [62, 66, 69, 74, 73, 69, 71, None, 66, 69, 71, 69, 67, 66, 64, None,
          62, 64, 66, 69, 71, 69, 66, None, 67, 66, 64, 61, 62, 64, 62, None]
BASS = [38, 43, 45, 38, 35, 43, 45, 38]
BEAT = 0.29

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#             + ("ding", t) clochette, ("achoo", t), ("splash", t), ("quiet", t0, t1), ("tap", t)
SFX = [("boing", 0.9), ("boing", 2.6), ("shimmer", 9.0), ("boing", 21.4), ("boing", 22.6), ("oops", 23.4),
       ("shimmer", 25.4), ("shimmer", 34.6), ("ding", 40.0),
       ("tap", 43.0), ("tap", 43.4), ("tap", 43.8), ("tap", 44.2), ("tap", 44.6), ("tap", 45.0),
       ("boing", 45.6), ("boing", 46.1), ("boing", 46.6), ("boing", 47.1), ("shimmer", 47.6),
       ("oops", 50.0), ("sad", 56.0),
       ("boing", 64.9), ("boing", 65.5), ("boing", 66.1), ("boing", 66.7), ("boing", 72.0), ("oops", 73.0),
       ("noise", 73.0, 74.4), ("shimmer", 83.6),
       ("boing", 90.8), ("boing", 91.6), ("boing", 92.4), ("boing", 93.2), ("oops", 94.6),
       ("quiet", 101.6, 107.0), ("noise", 102.0, 106.8), ("oops", 109.8), ("noise", 109.8, 110.6), ("sad", 117.0),
       ("ding", 119.2), ("shimmer", 119.6), ("tap", 121.2), ("tap", 121.6), ("tap", 122.0), ("tap", 122.4),
       ("shimmer", 123.2), ("tap", 124.0), ("tap", 124.4), ("tap", 124.8), ("tap", 125.2),
       ("shimmer", 127.0), ("boing", 134.6), ("boing", 135.4), ("boing", 136.6), ("joy", 137.6),
       ("boing", 141.0), ("boing", 142.8), ("shimmer", 146.0), ("shimmer", 150.6), ("joy", 151.0),
       ("shimmer", 154.0), ("joy", 156.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A cold winter afternoon in Sunny Meadow.", 4.8, 9.0),
    ("They catch snowflakes on their tongues.", 13.0, 17.0),
    ("Nuno jumps for the biggest snowflake.", 21.0, 25.0),
    ("Today is the shortest day of the year.", 30.4, 34.4),
    ("The sun will go to bed very early.", 38.4, 42.4),
    ("Here comes a little puppy, chasing a snowflake!", 43.4, 47.8),
    ("This is Pepper. Now he is up on the woodpile.", 51.4, 55.6),
    ("Goats love to climb. Up, up, up!", 66.0, 70.0),
    ("Whoops! Nuno lands in the snow pile!", 73.4, 77.4),
    ("Flutter shows Pepper how to fly.", 84.6, 88.6),
    ("Pepper flaps his big floppy ears.", 91.0, 95.0),
    ("Lulu pushes the snow into a big step.", 101.8, 105.8),
    ("Poof! The soft snow falls down.", 110.6, 114.6),
    ("Nuno runs to get Pepper's soft blanket.", 120.8, 124.8),
    ("Nuno and Lulu hold the blanket nice and tight.", 127.4, 131.6),
    ("Boing! Pepper bounces on the soft blanket!", 136.0, 140.0),
    ("The sun yawns and goes to bed early.", 145.4, 149.4),
    ("Everyone snuggles in Pepper's blanket.", 151.0, 155.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.2, "Good afternoon, Nuno!", "up"),
    ("nuno", 9.4, "Look! It is snowing!", "up"),
    ("lulu", 11.2, "Let's catch snowflakes!", "up"),
    ("nuno", 17.4, "Mmm! So cold!", "up"),
    ("nuno", 19.0, "I want the big one!", "up"),
    ("lulu", 25.8, "Hee hee! It landed on me!", "up"),
    ("nuno", 27.6, "Oops! I missed!", "up"),
    ("flutter", 35.0, "Hello, friends!", "up"),
    ("lulu", 36.8, "Hello, Flutter!", "up"),
    ("pepper", 42.4, "Yip! Yip!", "up"),
    ("pepper", 48.2, "Yip! I got it!", "up"),
    ("pepper", 50.0, "Oh! It is so high!", "up"),
    ("pepper", 56.0, "I can't get down!", "up"),
    ("nuno", 57.8, "Don't worry, Pepper!", "up"),
    ("lulu", 59.6, "We will help you!", "up"),
    ("nuno", 61.4, "Let's go! I can climb!", "up"),
    ("nuno", 64.4, "Boing boing!", "up"),
    ("nuno", 70.2, "See? Just jump like me!", "up"),
    ("pepper", 77.8, "That's too high for me!", "up"),
    ("nuno", 79.6, "Oops! Sorry, Pepper.", "up"),
    ("flutter", 82.4, "My turn! Fly like me, Pepper!", "up"),
    ("pepper", 89.0, "I have big ears! Flap, flap!", "up"),
    ("pepper", 95.4, "Oops! Puppies can't fly!", "up"),
    ("lulu", 97.2, "Hee hee! Funny ears!", "up"),
    ("lulu", 99.0, "I can make a snow step!", "up"),
    ("pepper", 107.4, "Okay... one little step.", "up"),
    ("pepper", 109.6, "Yip!", "up"),
    ("lulu", 115.0, "Oh no! Too soft!", "up"),
    ("pepper", 117.0, "Sniff... I miss my soft blanket.", "up"),
    ("nuno", 119.2, "A soft blanket? I have an idea!", "up"),
    ("lulu", 125.6, "We can do it together!", "up"),
    ("flutter", 132.0, "One, two, three... jump!", "up"),
    ("pepper", 134.0, "Yip!", "up"),
    ("pepper", 140.4, "I did it! Thank you!", "up"),
    ("nuno", 142.4, "Hooray!", "up"),
    ("nuno", 143.8, "Hee hee! That tickles!", "up"),
    ("flutter", 149.6, "Good night, sun!", "up"),
    ("pepper", 155.2, "Good night, friends!", "up"),
]
