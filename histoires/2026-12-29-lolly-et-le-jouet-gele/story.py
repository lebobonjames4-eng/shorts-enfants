# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Lolly's Frozen Toy"
TITLE_LINES = [("Lolly's", 130), ("Frozen Toy", 54)]       # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "lolly"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "lolly": 360}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite berceuse d'hiver qui se réchauffe
MELODY = [67, 71, 74, 71, 72, 76, 74, None, 71, 74, 79, 78, 76, 74, 72, None,
          69, 72, 76, 72, 74, 78, 79, None, 78, 76, 74, 72, 71, 69, 67, None]
BASS = [43, 48, 50, 43, 47, 48, 50, 43]
BEAT = 0.29

# Bruitages : ("sad", t) ("noise", t0, t1) souffle ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("ding", t) clochette, ("tap", t) petit « toc », ("swish", t) glissade, ("splash", t) eau
SFX = [("tap", 9.3), ("tap", 9.7), ("tap", 10.1), ("sad", 10.8),
       ("noise", 17.8, 20.0), ("ding", 20.3), ("ding", 20.7), ("shimmer", 20.4), ("boing", 20.8),
       ("joy", 25.0), ("sad", 29.4), ("sad", 47.8),
       ("boing", 55.0)] + [("tap", 56.0 + 0.8 * k) for k in range(6)] + \
      [("oops", 60.8), ("swish", 61.4), ("swish", 62.2), ("boing", 63.3), ("joy", 70.2),
       ("noise", 75.8, 79.8), ("shimmer", 80.3), ("swish", 84.2), ("oops", 84.4), ("boing", 86.0),
       ("sad", 91.8)] + [("tap", 95.0 + 0.4 * k) for k in range(6)] + \
      [("boing", 97.6), ("oops", 102.6), ("boing", 104.0), ("shimmer", 105.4), ("sad", 111.4),
       ("shimmer", 113.6), ("joy", 121.4),
       ("noise", 127.6, 134.0), ("shimmer", 131.0), ("splash", 134.0), ("joy", 134.6), ("joy", 138.4),
       ("shimmer", 148.6), ("ding", 151.8), ("ding", 152.2), ("joy", 152.4), ("ding", 154.0), ("ding", 155.0),
       ("joy", 157.2)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a frosty winter morning in Sunny Meadow.", 4.8, 8.8),
    ("Brr! Even Nuno's little bell is frozen.", 12.8, 16.6),
    ("Lulu's warm breath melts the ice. Ding, ding!", 23.2, 27.2),
    ("Out of the little hut comes Lolly the llama.", 32.6, 36.6),
    ("Mr. Hop stayed out all night. Now he is stuck!", 42.8, 47.2),
    ("Nuno jumps on the ice. Stomp, stomp, stomp!", 56.8, 60.6),
    ("Whee! Nuno slides all the way into the snow.", 64.0, 68.0),
    ("Flutter blows a tiny, warm puff. Haaa!", 75.4, 79.4),
    ("One little drop is not enough. Mr. Hop is still stuck.", 86.8, 91.2),
    ("Lulu sits on the ice to warm it with her wool.", 98.2, 102.2),
    ("The ice melts a little, but not enough.", 107.4, 110.8),
    ("Everyone stands close around the ice. Ready?", 122.8, 126.6),
    ("One, two, three... Haaa! Warm, warm, warm!", 127.2, 131.2),
    ("Drip, drop! The ice melts. Mr. Hop is free!", 134.0, 138.4),
    ("Lulu keeps Mr. Hop warm in her cozy wool.", 144.4, 148.2),
    ("Warm friends can melt even the coldest ice.", 153.4, 157.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Good morning, Nuno! Brr!", "up"),
    ("nuno", 9.2, "Ding? Clonk!", "up"),
    ("nuno", 10.6, "Oh no! My bell is frozen!", "up"),
    ("lulu", 17.0, "I can help! Haaa!", "up"),
    ("nuno", 20.4, "Ding, ding! It works!", "up"),
    ("nuno", 21.8, "Thank you, Lulu!", "up"),
    ("flutter", 27.6, "Good morning, friends!", "up"),
    ("lolly", 29.4, "Oh no! Mr. Hop!", "up"),
    ("lolly", 37.0, "Hello! I am Lolly.", "up"),
    ("lolly", 38.6, "Look! My toy bunny is in the ice!", "up"),
    ("nuno", 41.0, "Oh! Poor little bunny!", "up"),
    ("lolly", 47.6, "He is so cold. I want to hug him!", "up"),
    ("lulu", 50.2, "Do not be sad, Lolly. We will help!", "up"),
    ("nuno", 52.8, "Let's go! I am super strong!", "up"),
    ("nuno", 55.0, "Boing boing!", "up"),
    ("nuno", 60.8, "Whoa! Slippy!", "up"),
    ("lulu", 62.6, "Oh, Nuno!", "up"),
    ("nuno", 68.4, "The ice is too strong!", "up"),
    ("nuno", 70.4, "I am okay! I am a snow goat!", "up"),
    ("flutter", 72.8, "My turn! A warm puff, like Lulu!", "up"),
    ("flutter", 80.4, "Look! One drop melted!", "up"),
    ("flutter", 82.2, "Phew! I am all out of puff.", "up"),
    ("flutter", 84.0, "Whoa! Wheee!", "up"),
    ("lolly", 91.6, "Oh, Mr. Hop. You are still stuck.", "up"),
    ("lulu", 93.9, "My turn! My wool is very warm.", "up"),
    ("lulu", 102.6, "Brrr! My bottom is so cold!", "up"),
    ("lolly", 105.6, "Look! His ears are free!", "up"),
    ("lulu", 111.2, "It is too cold for just me.", "up"),
    ("nuno", 113.6, "Wait! I have an idea!", "up"),
    ("nuno", 115.4, "Lulu's warm breath fixed my bell!", "up"),
    ("flutter", 117.6, "And my tiny puff melted a drop!", "up"),
    ("nuno", 119.6, "So if we all puff together...", "up"),
    ("lulu", 121.2, "We can do it together!", "up"),
    ("lolly", 131.6, "It is melting!", "up"),
    ("lolly", 138.8, "Mr. Hop! I missed you!", "up"),
    ("lolly", 140.4, "Oh, he is wet and cold.", "up"),
    ("lulu", 142.0, "Here! My wool is warm and soft.", "left"),
    ("lolly", 148.6, "He is warm and fluffy again!", "up"),
    ("lolly", 150.2, "Thank you, my friends!", "up"),
    ("nuno", 151.8, "Ding, ding! Let's dance!", "up"),
]
