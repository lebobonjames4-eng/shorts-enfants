# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Mo and the Little Bell"
TITLE_LINES = [("Mo", 130), ("and the Little Bell", 60)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "mo"                                 # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "mo": 340, "echo": 400}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite berceuse joyeuse sous les étoiles
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 72, 76, 79, 76, 74, 71, 69, None,
          71, 71, 72, 74, 76, 74, 71, None, 67, 69, 71, 72, 74, 72, 71, None,
          79, 78, 76, 74, 76, 78, 79, None, 74, 72, 71, 69, 71, 69, 67, None]
BASS = [43, 50, 48, 43, 47, 50, 45, 50, 43, 48, 50, 43]
BEAT = 0.30
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 1.0), ("boing", 2.2), ("boing", 3.4), ("shimmer", 8.0), ("boing", 18.4), ("oops", 18.8),
       ("shimmer", 21.0), ("boing", 31.0), ("oops", 31.3), ("sad", 41.6),
       ("boing", 51.6), ("oops", 55.6), ("boing", 56.8), ("noise", 56.8, 58.0),
       ("noise", 67.0, 68.2), ("sad", 74.6), ("boing", 78.8), ("joy", 84.2),
       ("boing", 95.0), ("oops", 95.3), ("sad", 99.4), ("shimmer", 103.6), ("shimmer", 110.2), ("joy", 110.6),
       ("shimmer", 114.4), ("shimmer", 118.4), ("shimmer", 124.0), ("joy", 131.8), ("shimmer", 134.2),
       ("joy", 139.0), ("shimmer", 141.4), ("joy", 144.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a warm summer night in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu count the stars in the sky.", 10.4, 14.4),
    ("Here comes Flutter, flying in the moonlight.", 21.2, 25.2),
    ("Who is coming, step by step?", 28.0, 30.8),
    ("It is a little mole. His name is Mo.", 35.0, 39.0),
    ("Mo is lost, and moles can't see very well.", 42.4, 46.6),
    ("Nuno jumps on the big rock to look far away.", 49.6, 53.6),
    ("Oops! He slips and falls into a bush!", 57.4, 61.2),
    ("Now Flutter flies up high to look around.", 68.4, 72.4),
    ("But a big cloud hides the moon. It is so dark!", 74.4, 78.6),
    ("Then Lulu calls out, very loudly.", 84.6, 88.4),
    ("Oh! It was only an echo from the hills.", 96.8, 100.8),
    ("Ding, ding! Nuno's little bell rings.", 104.0, 108.0),
    ("Flutter shows the way, and Nuno rings his bell.", 114.0, 118.2),
    ("Mo follows the ding, ding, ding, all the way.", 123.0, 127.2),
    ("Look! There is Mo's little house!", 127.6, 131.4),
    ("Then lots of fireflies come out to say hello.", 134.4, 138.6),
    ("What a happy night! Good night, Mo!", 141.4, 145.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good evening, Lulu!", "up"),
    ("lulu", 2.2, "Look at all the stars!", "up"),
    ("nuno", 4.0, "Boing boing!", "up"),
    ("lulu", 8.9, "Let's count them!", "up"),
    ("nuno", 14.8, "One, two, three...", "up"),
    ("lulu", 16.4, "Four, five, six...", "up"),
    ("nuno", 18.8, "Whoa! So dizzy!", "up"),
    ("lulu", 20.0, "Hee hee!", "up"),
    ("flutter", 25.6, "Good evening, friends!", "right"),
    ("nuno", 26.9, "Hi, Flutter!", "up"),
    ("mo", 31.6, "Oops! Sorry, Mister Tree!", "up"),
    ("nuno", 33.2, "I'm not a tree! I'm Nuno!", "up"),
    ("mo", 39.4, "Hello! I am Mo.", "up"),
    ("mo", 40.8, "I can't find my house.", "up"),
    ("lulu", 46.9, "Don't worry, Mo!", "up"),
    ("nuno", 48.1, "I can help! Let's go!", "up"),
    ("nuno", 53.8, "I see... the moon!", "up"),
    ("nuno", 55.4, "Whoa! Whoa!", "up"),
    ("nuno", 61.6, "Now I am a bush!", "up"),
    ("mo", 63.0, "Hee hee!", "up"),
    ("lulu", 64.0, "Are you okay?", "up"),
    ("nuno", 66.4, "Shake, shake!", "up"),
    ("flutter", 72.7, "Where is it?", "right"),
    ("flutter", 79.0, "Oh! A soft flower!", "right"),
    ("nuno", 80.4, "No! That's my nose!", "up"),
    ("nuno", 81.9, "Hee hee! It tickles!", "up"),
    ("lulu", 88.8, "Mo's house! Where are you?", "up"),
    ("echo", 90.7, "...are you? ...are you?", "up"),
    ("mo", 92.3, "Over there?", "up"),
    ("mo", 95.4, "Oops! A rock!", "up"),
    ("mo", 101.0, "I can't see very well...", "up"),
    ("mo", 102.5, "But I can hear very well!", "up"),
    ("lulu", 108.3, "Nuno's bell! Mo can follow it!", "up"),
    ("lulu", 110.2, "We can do it together!", "up"),
    ("flutter", 111.6, "I see it from up here!", "left"),
    ("flutter", 113.0, "This way!", "left"),
    ("nuno", 118.6, "Ding, ding, ding!", "up"),
    ("mo", 119.9, "I hear it!", "up"),
    ("mo", 131.7, "My house! I'm home!", "up"),
    ("nuno", 133.2, "Hooray!", "up"),
    ("mo", 138.9, "Thank you, friends!", "up"),
    ("flutter", 140.2, "So pretty!", "left"),
    ("lulu", 145.3, "Good night, Mo!", "up"),
    ("mo", 146.6, "Night night!", "up"),
]
