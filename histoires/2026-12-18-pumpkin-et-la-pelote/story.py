# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Pumpkin and the Yarn Ball"
TITLE_LINES = [("Pumpkin", 130), ("and the Yarn Ball", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "pumpkin"                            # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "pumpkin": 510}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite berceuse douillette d'hiver
MELODY = [65, 69, 72, 69, 70, 74, 72, None, 69, 72, 77, 76, 74, 72, 70, None,
          72, 74, 76, 77, 79, 77, 74, None, 72, 70, 69, 67, 65, 67, 69, None]
BASS = [53, 46, 48, 53, 50, 46, 48, 53]
BEAT = 0.28

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#             + ("ding", t) clochette, ("tap", t) petit « clic » (aiguilles à tricoter), ("quiet", t0, t1)
SFX = [("boing", 0.9), ("boing", 2.6), ("boing", 11.0), ("boing", 13.9), ("boing", 14.5), ("boing", 19.4),
       ("oops", 20.2), ("shimmer", 24.2), ("shimmer", 27.4), ("ding", 38.0), ("sad", 49.2),
       ("boing", 57.6), ("oops", 58.4), ("boing", 65.4), ("boing", 66.2), ("shimmer", 72.6), ("oops", 77.6),
       ("boing", 81.4), ("shimmer", 88.2), ("boing", 96.4), ("boing", 97.4), ("oops", 103.6),
       ("shimmer", 106.0), ("joy", 114.2), ("boing", 118.4), ("shimmer", 122.3), ("shimmer", 123.6),
       ("shimmer", 124.9), ("boing", 128.6), ("joy", 129.0), ("noise", 132.6, 137.8), ("joy", 138.2),
       ("joy", 144.8), ("shimmer", 146.2), ("joy", 152.0), ("quiet", 140.4, 144.6)]
SFX += [("tap", round(140.6 + k * 0.26, 2)) for k in range(16)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A snowy winter afternoon in Sunny Meadow.", 4.8, 9.0),
    ("Nuno jumps with a snowball on his horns.", 15.2, 19.2),
    ("Lulu shakes, and the snow flies everywhere!", 23.8, 27.8),
    ("A long pink yarn goes all over the snow.", 33.0, 37.0),
    ("This is Pumpkin, a little kitten who loves to knit.", 42.6, 46.8),
    ("Now the yarn is tangled all over the meadow!", 49.0, 53.2),
    ("Nuno grabs the yarn and pulls. Boing!", 56.4, 60.4),
    ("Nuno spins and spins to get free.", 65.0, 69.0),
    ("Flutter flies round and round the little tree.", 73.0, 77.0),
    ("Flutter lands on Lulu's head, with a pink bow!", 82.0, 86.0),
    ("Pumpkin walks to the bush. The ball wiggles!", 92.4, 96.4),
    ("Pounce! Little kittens love to play.", 98.0, 102.0),
    ("It goes around the post, the tree and the bush.", 108.0, 112.2),
    ("Lulu gently nudges the ball out of the bush.", 115.6, 119.4),
    ("Flutter flies around the little tree the other way.", 121.0, 125.0),
    ("Nuno lifts the yarn off the post with his horns.", 126.6, 130.6),
    ("Now Pumpkin winds the yarn. Wind, wind, wind!", 132.4, 136.4),
    ("Click, clack! Pumpkin knits very fast.", 140.4, 144.4),
    ("One long, cozy scarf for four good friends.", 148.0, 152.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Hello, Lulu! It's snowing!", "up"),
    ("lulu", 2.4, "Hooray! Snow!", "up"),
    ("nuno", 9.3, "Look, Lulu! A snow hat!", "up"),
    ("lulu", 11.8, "Ooh! So fancy!", "up"),
    ("nuno", 13.2, "Boing boing!", "up"),
    ("nuno", 20.4, "Oops!", "up"),
    ("lulu", 21.6, "Hee hee! My snow hat!", "up"),
    ("flutter", 28.2, "Hello, friends! Brrr!", "up"),
    ("nuno", 29.8, "Hi, Flutter!", "up"),
    ("lulu", 31.2, "Look! What is this?", "up"),
    ("flutter", 37.3, "It goes all around!", "up"),
    ("pumpkin", 40.8, "Oh no! My yarn!", "up"),
    ("pumpkin", 47.0, "My yarn ball rolled away.", "up"),
    ("pumpkin", 53.4, "I was knitting a scarf!", "up"),
    ("nuno", 55.0, "Don't worry! Let's go!", "up"),
    ("nuno", 60.6, "Oops! I'm all wrapped up!", "up"),
    ("lulu", 62.6, "Hee hee! You look like a present!", "up"),
    ("nuno", 69.2, "So dizzy...", "up"),
    ("flutter", 70.8, "My turn! I can fly it free!", "up"),
    ("flutter", 78.4, "Oh! I'm tangled, too!", "up"),
    ("lulu", 86.2, "Hee hee! Pretty bow, Flutter!", "up"),
    ("flutter", 88.8, "Thank you, Lulu!", "up"),
    ("pumpkin", 90.4, "I will get it myself!", "up"),
    ("pumpkin", 96.4, "Ooh! Wiggly!", "up"),
    ("pumpkin", 102.2, "Hee hee! Oops!", "up"),
    ("pumpkin", 103.6, "But my yarn is still stuck.", "up"),
    ("flutter", 106.0, "I see it from up here!", "up"),
    ("flutter", 112.6, "Let's undo one loop at a time!", "up"),
    ("lulu", 114.3, "We can do it together!", "up"),
    ("lulu", 119.5, "Out you come!", "up"),
    ("flutter", 125.2, "Loop, loop, loop!", "up"),
    ("nuno", 131.0, "Boing! All free!", "up"),
    ("pumpkin", 138.4, "My yarn ball! Thank you!", "up"),
    ("pumpkin", 146.2, "A scarf for all my friends!", "up"),
    ("nuno", 152.2, "So warm and cozy!", "up"),
    ("lulu", 153.8, "Thank you, Pumpkin!", "up"),
    ("flutter", 155.4, "Best friends!", "up"),
]
