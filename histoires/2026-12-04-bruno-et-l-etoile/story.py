# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Bruno and the Winter Star"
TITLE_LINES = [("Bruno", 130), ("and the Winter Star", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "bruno"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "bruno": 200}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Fa majeur, petite valse d'hiver douce
MELODY = [65, 69, 72, 69, 77, 76, 74, None, 72, 74, 72, 69, 67, 69, 65, None,
          70, 72, 74, 70, 72, 69, 65, None, 67, 69, 70, 72, 74, 76, 77, None,
          77, 76, 74, 72, 74, 72, 69, None, 70, 69, 67, 69, 65, 67, 65, None]
BASS = [41, 46, 48, 41, 46, 48, 41, 48]
BEAT = 0.29
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("noise", 0.3, 4.0), ("boing", 1.0), ("boing", 2.6), ("oops", 11.8), ("noise", 19.6, 20.4),
       ("shimmer", 20.4), ("sad", 28.6), ("sad", 46.4),
       ("boing", 55.0), ("boing", 56.0), ("oops", 57.4), ("noise", 57.4, 58.8),
       ("boing", 77.2), ("shimmer", 78.4), ("boing", 80.4), ("oops", 81.0),
       ("boing", 91.0), ("boing", 92.6), ("noise", 95.6, 96.8), ("oops", 96.8), ("noise", 96.8, 98.0),
       ("sad", 101.8), ("joy", 109.4), ("boing", 112.9), ("boing", 114.8),
       ("boing", 124.2), ("shimmer", 124.8), ("boing", 126.0), ("boing", 126.6), ("joy", 127.4),
       ("shimmer", 133.6), ("shimmer", 134.6), ("joy", 139.0), ("joy", 141.4), ("shimmer", 143.4),
       ("joy", 146.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a snowy winter evening in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu play in the soft white snow.", 14.4, 18.2),
    ("But look... Someone is coming through the trees.", 24.4, 28.2),
    ("It is a little bear cub. His name is Bruno.", 31.6, 35.4),
    ("Tonight there is a party by the big pine tree.", 39.2, 43.6),
    ("Bruno is little, and the tree is very tall.", 47.8, 51.6),
    ("Poof! Nuno lands in a big pile of snow!", 59.8, 63.4),
    ("Lulu throws the star up, up, up...", 72.0, 75.8),
    ("Oh no! The star lands on Nuno's horn!", 82.6, 86.4),
    ("Bruno climbs up the big tree, paw by paw.", 90.0, 94.0),
    ("Bruno sits in the snow. He feels very sad.", 101.6, 105.2),
    ("Bruno holds Lulu, and Nuno climbs on top.", 112.6, 116.4),
    ("Now Nuno is very high. One more little jump!", 119.4, 123.4),
    ("Hooray! The star is on the big tree!", 128.0, 131.4),
    ("The star shines, and the tree twinkles with lights.", 134.8, 138.8),
    ("Big jobs are easy when friends help!", 142.6, 146.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 2.4, "Good evening, Nuno!", "up"),
    ("nuno", 9.2, "I love the snow!", "up"),
    ("lulu", 10.4, "Catch, Nuno!", "up"),
    ("nuno", 12.4, "Hey! A snow hat!", "up"),
    ("lulu", 18.6, "Hee hee! So funny!", "up"),
    ("flutter", 20.9, "Hello, friends! Brr!", "right"),
    ("flutter", 23.2, "Look! Who is that?", "right"),
    ("bruno", 28.8, "Oh no... oh no...", "up"),
    ("bruno", 35.8, "Hello. I am Bruno.", "up"),
    ("nuno", 38.1, "Why are you sad, Bruno?", "up"),
    ("bruno", 44.2, "The star goes on the top.", "up"),
    ("bruno", 46.0, "But it is too high!", "up"),
    ("nuno", 52.0, "Don't worry! I can jump!", "up"),
    ("nuno", 53.6, "Let's go!", "up"),
    ("nuno", 55.2, "Boing boing!", "up"),
    ("nuno", 56.6, "Whoa... whoa!", "up"),
    ("nuno", 63.8, "Oops! I'm a snow goat!", "up"),
    ("bruno", 66.4, "Hee hee! Are you okay?", "up"),
    ("nuno", 68.9, "Yes! It's soft!", "up"),
    ("lulu", 70.0, "My turn! I can throw it!", "up"),
    ("lulu", 76.2, "One, two... throw!", "up"),
    ("nuno", 80.6, "Boing!", "up"),
    ("bruno", 81.4, "Hee hee! A star goat!", "up"),
    ("lulu", 86.8, "Oops! Sorry, Nuno!", "up"),
    ("bruno", 88.2, "Bears can climb! I'll try!", "up"),
    ("bruno", 94.4, "Up... up...", "up"),
    ("bruno", 97.0, "Whoa! Snow!", "up"),
    ("bruno", 98.8, "Brr! It's too high for me.", "up"),
    ("nuno", 100.2, "Oh, Bruno...", "up"),
    ("lulu", 105.6, "Wait! I have an idea!", "up"),
    ("lulu", 107.6, "Bruno is strong. Nuno can jump!", "up"),
    ("lulu", 109.4, "We can do it together!", "up"),
    ("bruno", 111.0, "Yes! Let's try!", "up"),
    ("flutter", 116.8, "I see it from up here!", "right"),
    ("flutter", 118.2, "A little higher, Nuno!", "right"),
    ("nuno", 123.8, "Hop!", "up"),
    ("bruno", 125.4, "The star is on top!", "up"),
    ("bruno", 131.8, "Thank you, friends!", "up"),
    ("lulu", 133.2, "Look! It shines!", "up"),
    ("nuno", 139.0, "So pretty!", "up"),
    ("bruno", 140.2, "Party time!", "up"),
    ("flutter", 141.4, "Let's dance!", "left"),
    ("bruno", 146.4, "Bye bye!", "up"),
]
