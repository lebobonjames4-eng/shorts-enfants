# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Bo and the Little Boat"
TITLE_LINES = [("Bo", 130), ("and the Little Boat", 60)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "bo"                                 # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "bo": 360}   # hauteur de voix (Hz)
DURATION = 150                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Ré majeur, petite chanson qui sautille dans les flaques
MELODY = [74, 69, 66, 69, 74, 76, 78, None, 76, 74, 71, 74, 73, 69, 71, None,
          69, 71, 73, 74, 76, 74, 73, None, 71, 69, 66, 64, 66, 69, 62, None,
          78, 76, 74, 76, 78, 81, 78, None, 76, 74, 73, 71, 73, 76, 74, None]
BASS = [38, 45, 43, 38, 40, 45, 38, 45]
BEAT = 0.27
# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("noise", 0.3, 19.6), ("boing", 1.0), ("boing", 2.2), ("boing", 14.0), ("boing", 17.6),
       ("shimmer", 20.4), ("shimmer", 22.6), ("sad", 31.2), ("sad", 46.6),
       ("boing", 49.8), ("oops", 57.2), ("noise", 58.4, 59.8), ("oops", 59.0),
       ("noise", 66.6, 67.8), ("shimmer", 70.2), ("boing", 73.0), ("boing", 75.2), ("boing", 77.4),
       ("oops", 79.2), ("noise", 89.4, 91.6), ("sad", 95.8), ("shimmer", 99.2), ("joy", 107.0),
       ("boing", 111.4), ("joy", 116.6), ("shimmer", 119.6), ("shimmer", 128.0), ("joy", 128.2),
       ("shimmer", 132.6), ("joy", 133.2), ("boing", 137.2), ("joy", 139.2), ("shimmer", 141.0),
       ("joy", 144.8)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a rainy morning in Sunny Meadow.", 4.8, 8.8),
    ("Nuno and Lulu love to jump in the puddles.", 10.2, 14.0),
    ("The rain stops, and the sun comes out.", 20.6, 24.4),
    ("Who is coming along the pond?", 28.8, 32.4),
    ("It is a little beaver. His name is Bo.", 35.0, 39.0),
    ("Bo's little boat is stuck on a lily pad.", 42.4, 46.6),
    ("Nuno takes a long stick to reach the boat.", 51.0, 55.0),
    ("Splash! The stick was too short!", 59.4, 63.0),
    ("Flutter flies to the boat to pull it.", 70.0, 74.0),
    ("But the boat only spins round and round!", 76.4, 80.4),
    ("Lulu blows on the little leaf sail.", 85.4, 89.0),
    ("Puff! The boat only wobbles a tiny bit.", 92.4, 96.0),
    ("Lulu and Bo hold on to Nuno, very tight.", 102.8, 106.6),
    ("Nuno leans far, far over the water.", 108.4, 112.0),
    ("Pull, pull! Here comes the little boat!", 113.2, 116.6),
    ("Bo hugs his boat. He is so happy!", 118.2, 121.6),
    ("And Bo has a surprise for his friends.", 123.4, 127.2),
    ("Look! A big rainbow over the pond!", 133.0, 137.0),
    ("What a happy day! Bye bye, Bo!", 140.6, 144.6),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "It's raining!", "up"),
    ("nuno", 3.4, "Boing boing!", "up"),
    ("lulu", 9.0, "I love puddles!", "up"),
    ("nuno", 14.2, "Splash!", "up"),
    ("lulu", 15.4, "Hey! Hee hee!", "up"),
    ("lulu", 16.8, "My turn!", "up"),
    ("nuno", 18.4, "Now I'm wet too!", "up"),
    ("flutter", 24.8, "Good morning, friends!", "right"),
    ("nuno", 26.3, "Hi, Flutter!", "up"),
    ("bo", 32.6, "Sniff, sniff...", "up"),
    ("lulu", 33.6, "Are you okay?", "up"),
    ("bo", 39.3, "Hello. I am Bo.", "up"),
    ("bo", 40.7, "Look! My little boat!", "up"),
    ("bo", 46.9, "And I can't swim yet...", "up"),
    ("nuno", 48.4, "I can help! Let's go!", "up"),
    ("nuno", 55.3, "Almost... almost...", "up"),
    ("nuno", 57.0, "Whoa! Whoa!", "up"),
    ("nuno", 63.3, "I'm a wet goat!", "up"),
    ("bo", 64.6, "Hee hee!", "up"),
    ("nuno", 65.9, "Shake, shake!", "up"),
    ("lulu", 67.8, "Brr! Cold drops!", "up"),
    ("flutter", 69.0, "I can fly to it!", "right"),
    ("flutter", 74.3, "I see it from up here!", "left"),
    ("flutter", 80.6, "Whoa! So dizzy!", "left"),
    ("bo", 81.9, "Hee hee! Silly boat!", "up"),
    ("lulu", 83.4, "Let me try!", "up"),
    ("lulu", 89.3, "Fooo!", "up"),
    ("bo", 90.7, "Go, little boat!", "up"),
    ("lulu", 96.3, "I'm too little...", "up"),
    ("bo", 97.6, "My poor boat...", "up"),
    ("bo", 99.2, "Wait! I have an idea!", "up"),
    ("bo", 100.7, "We hold Nuno, so he can't fall!", "up"),
    ("lulu", 106.9, "We can do it together!", "up"),
    ("nuno", 112.2, "Got it!", "up"),
    ("bo", 116.9, "My little boat!", "up"),
    ("bo", 122.0, "Thank you, friends!", "up"),
    ("bo", 127.6, "I made boats for you!", "up"),
    ("nuno", 129.2, "A blue one!", "up"),
    ("lulu", 130.3, "A purple one!", "up"),
    ("flutter", 131.4, "An orange one!", "left"),
    ("nuno", 137.4, "Boing boing!", "up"),
    ("lulu", 138.6, "Hooray!", "up"),
    ("flutter", 139.5, "So pretty!", "left"),
    ("bo", 145.0, "Bye bye, friends!", "up"),
    ("nuno", 146.4, "See you soon!", "up"),
]
