# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Kiki and the Wobbly Bridge"
TITLE_LINES = [("Kiki", 130), ("and the Wobbly Bridge", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "kiki"                               # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "kiki": 640}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite marche sautillante d'été
MELODY = [62, 66, 69, 66, 74, 73, 71, None, 69, 71, 69, 66, 64, 66, 62, None,
          67, 69, 71, 67, 69, 66, 62, None, 64, 66, 67, 69, 71, 73, 74, None,
          74, 73, 71, 69, 71, 69, 66, None, 67, 66, 64, 66, 62, 64, 62, None]
BASS = [38, 43, 45, 38, 43, 45, 38, 45]
BEAT = 0.27
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("noise", 0.3, 4.0), ("boing", 1.0), ("boing", 2.6), ("oops", 11.6), ("shimmer", 20.4),
       ("sad", 28.6), ("oops", 44.4), ("sad", 46.4),
       ("boing", 54.0), ("boing", 55.0), ("boing", 56.0), ("oops", 57.4), ("noise", 58.8, 60.4),
       ("boing", 69.8), ("shimmer", 70.4), ("boing", 80.4), ("oops", 81.0),
       ("shimmer", 90.2), ("shimmer", 92.6), ("oops", 96.8), ("sad", 101.8),
       ("joy", 109.4), ("noise", 112.2, 113.8), ("boing", 114.8), ("shimmer", 116.8),
       ("boing", 123.8), ("boing", 124.8), ("boing", 125.8), ("joy", 127.4), ("shimmer", 133.6),
       ("shimmer", 134.6), ("joy", 139.0), ("joy", 141.4), ("shimmer", 143.4), ("joy", 146.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a warm, sunny morning in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu play by the little stream.", 14.4, 18.2),
    ("But look... Who is by the log bridge?", 24.4, 28.2),
    ("It is a little mouse. Her name is Kiki.", 31.6, 35.4),
    ("Kiki's home is on the other side of the stream.", 39.2, 43.6),
    ("Kiki is very small, and the log is very big.", 47.8, 51.6),
    ("Splash! Nuno falls into the stream!", 59.8, 63.4),
    ("Flutter tries to lift Kiki up into the air.", 72.0, 75.8),
    ("Oh no. Kiki is too big for little Flutter.", 82.6, 86.4),
    ("Lulu sings a happy song to help Kiki be brave.", 90.0, 94.0),
    ("Kiki sits down. She feels very small.", 101.6, 105.2),
    ("Nuno splashes across and holds the log still.", 112.6, 116.4),
    ("Kiki rides on Lulu's soft back. Step by step...", 119.4, 123.4),
    ("Hooray! Kiki is home again!", 128.0, 131.4),
    ("Kiki shares her sweet strawberries with everyone.", 134.8, 138.8),
    ("Being brave is easy with good friends!", 142.6, 146.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.4, "Good morning, Nuno!", "up"),
    ("nuno", 9.2, "Mmm! A pretty flower!", "up"),
    ("nuno", 10.6, "Ah... ah...", "up"),
    ("nuno", 11.5, "ACHOO!", "up"),
    ("lulu", 12.6, "Hee hee! Bless you!", "up"),
    ("lulu", 18.6, "I'm a flower lamb!", "up"),
    ("flutter", 20.9, "Hello, friends!", "right"),
    ("flutter", 23.2, "Listen! Who is that?", "right"),
    ("kiki", 28.8, "Oh dear... oh dear...", "up"),
    ("kiki", 35.8, "Hello. I am Kiki.", "up"),
    ("nuno", 38.1, "Why are you sad, Kiki?", "up"),
    ("kiki", 44.2, "But the bridge wobbles!", "up"),
    ("kiki", 46.0, "I'm too scared.", "up"),
    ("nuno", 52.0, "Don't worry! Watch me!", "up"),
    ("nuno", 53.6, "Let's go!", "up"),
    ("nuno", 55.2, "Boing boing!", "up"),
    ("nuno", 57.2, "Whoa... whoa!", "up"),
    ("nuno", 63.8, "Oops! I'm all wet!", "up"),
    ("kiki", 65.2, "Hee hee! Are you okay?", "up"),
    ("nuno", 66.8, "Yes! It's not deep!", "up"),
    ("kiki", 68.4, "But it still wobbles...", "up"),
    ("flutter", 70.0, "My turn! I can carry you!", "right"),
    ("flutter", 76.2, "Heave... ho...", "right"),
    ("kiki", 81.4, "Hee hee! I'm too big!", "up"),
    ("flutter", 86.8, "Sorry, Kiki!", "right"),
    ("lulu", 88.2, "I can sing a brave song!", "up"),
    ("kiki", 94.4, "Step... step...", "up"),
    ("kiki", 98.8, "Eek! It wobbles!", "up"),
    ("lulu", 100.2, "Oh, Kiki...", "up"),
    ("kiki", 105.6, "Lulu, your wool is so soft.", "up"),
    ("kiki", 107.6, "Can I ride on your back?", "up"),
    ("lulu", 109.4, "Yes! We can do it together!", "up"),
    ("nuno", 111.0, "I'll hold the log!", "up"),
    ("flutter", 116.8, "I see it from up here!", "right"),
    ("flutter", 118.2, "This way, Lulu!", "right"),
    ("lulu", 123.8, "One... two... three...", "up"),
    ("kiki", 125.6, "I'm doing it!", "up"),
    ("kiki", 131.8, "Thank you, friends!", "up"),
    ("kiki", 133.2, "Picnic time!", "up"),
    ("nuno", 139.0, "Yum, yum!", "up"),
    ("lulu", 140.2, "So sweet!", "up"),
    ("flutter", 141.4, "Look! My friends!", "left"),
    ("kiki", 146.4, "Bye bye!", "up"),
]
