# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Dot and the Icy Pond"
TITLE_LINES = [("Dot", 130), ("and the Icy Pond", 54)]      # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "dot"                                # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "dot": 500}   # hauteur de voix (Hz)
DURATION = 153                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite valse de patinage qui glisse
MELODY = [62, 66, 69, 74, 73, 69, 66, None, 64, 67, 71, 74, 73, 71, 69, None,
          66, 69, 74, 78, 76, 74, 73, None, 71, 69, 67, 66, 64, 66, 62, None,
          69, 71, 73, 74, 76, 74, 71, None, 67, 69, 71, 69, 66, 64, 62, None]
BASS = [38, 45, 43, 38, 35, 43, 45, 38]
BEAT = 0.26
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("noise", 9.3, 10.6), ("noise", 11.1, 12.4),
       ("noise", 14.4, 16.0), ("boing", 16.0), ("shimmer", 18.0),
       ("oops", 31.8), ("boing", 33.1), ("sad", 40.6),
       ("noise", 52.4, 55.6), ("boing", 56.0), ("oops", 56.5), ("boing", 61.5),
       ("shimmer", 68.4), ("noise", 69.2, 71.4), ("boing", 71.4), ("noise", 71.6, 74.2), ("oops", 74.6),
       ("boing", 78.5), ("oops", 82.8), ("boing", 83.2), ("noise", 83.5, 85.5), ("boing", 85.6),
       ("shimmer", 97.0), ("joy", 102.4), ("noise", 106.2, 114.8), ("shimmer", 117.0),
       ("noise", 120.6, 128.3), ("joy", 128.6), ("shimmer", 134.4),
       ("boing", 136.5), ("boing", 137.4), ("boing", 138.3), ("joy", 142.4), ("shimmer", 146.8)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a frosty winter morning. The pond is frozen!", 4.8, 8.8),
    ("Oh! Flutter flew right into the frosty cloud!", 18.8, 22.6),
    ("Look! Someone is on the ice.", 27.4, 31.0),
    ("It is Dot, a little duckling, in her warm green hat.", 34.0, 38.4),
    ("Skating is hard. You have to keep trying!", 45.6, 49.6),
    ("Nuno slides and spins... right into the snow!", 57.0, 61.0),
    ("Flutter pulls Dot's hat... and round and round they go!", 70.0, 74.4),
    ("Oops! Lulu slides on her fluffy tummy!", 83.0, 86.8),
    ("Everyone falls down. But everyone is laughing!", 92.6, 96.6),
    ("Nuno, Dot and Lulu hold on to each other, nice and slow.", 105.6, 110.6),
    ("Now Dot tries all by herself. Wobble, wobble...", 116.2, 120.4),
    ("Swish, swish! Dot skates all around the pond!", 122.8, 127.0),
    ("The sun is shining. Dot is so proud!", 127.6, 131.0),
    ("Here come Dot's little brothers and sisters!", 136.0, 140.0),
    ("Everyone skates together in a long, happy line!", 142.4, 146.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu! Look!", "up"),
    ("lulu", 2.3, "The pond is all ice!", "up"),
    ("nuno", 9.2, "Hhhaaa! I made a cloud!", "up"),
    ("lulu", 11.0, "Hhhaaa! Mine is round!", "up"),
    ("nuno", 12.9, "Mine is bigger! Hhhaaa!", "up"),
    ("flutter", 23.0, "Hee hee! Hello, friends! Brrr!", "right"),
    ("lulu", 24.9, "Hello, Flutter!", "up"),
    ("dot", 31.3, "Whoa... whoa... oh no!", "up"),
    ("dot", 38.6, "I want to skate like my mommy.", "up"),
    ("dot", 40.6, "But I always fall down!", "up"),
    ("nuno", 42.3, "Don't be sad, Dot!", "up"),
    ("lulu", 44.0, "We can help you!", "up"),
    ("nuno", 50.0, "Watch me! Let's go!", "up"),
    ("nuno", 53.2, "Whoooa!", "up"),
    ("nuno", 61.8, "Ta-da! A snowy goat!", "up"),
    ("dot", 63.4, "Hee hee! Spinny Nuno!", "up"),
    ("flutter", 66.8, "My turn! I will pull you!", "right"),
    ("dot", 74.6, "I am so dizzy!", "up"),
    ("flutter", 76.2, "Me too! Wheee...", "right"),
    ("lulu", 79.4, "My turn! Slowly, like this...", "up"),
    ("nuno", 87.2, "Boing! Hello, Lulu!", "up"),
    ("lulu", 89.0, "Oops! Hee hee hee!", "up"),
    ("dot", 90.6, "The ice is so slippery!", "up"),
    ("lulu", 97.0, "I have an idea!", "up"),
    ("lulu", 98.8, "Let's hold on to each other!", "up"),
    ("dot", 100.8, "Like a little train?", "up"),
    ("lulu", 102.4, "Yes! We can do it together!", "up"),
    ("nuno", 111.0, "Slide... and slide!", "up"),
    ("dot", 112.8, "I am skating!", "up"),
    ("lulu", 114.4, "Good job, Dot!", "up"),
    ("dot", 120.8, "Look! I am skating!", "up"),
    ("lulu", 131.2, "You did it, Dot!", "up"),
    ("dot", 132.8, "Thank you, friends!", "up"),
    ("flutter", 134.4, "I see it from up here! Ducklings!", "left"),
    ("dot", 140.4, "Let's all skate together!", "up"),
    ("nuno", 146.8, "Wheee!", "up"),
    ("flutter", 148.0, "Best winter day ever!", "left"),
]
