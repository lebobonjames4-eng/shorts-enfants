# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Ziggy and the Giant Bubble"
TITLE_LINES = [("Ziggy", 130), ("and the Giant Bubble", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "ziggy"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "ziggy": 340}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Sol majeur, petite chanson d'été sautillante (comme des bulles)
MELODY = [67, 71, 74, 79, 78, 74, 76, None, 72, 76, 79, 76, 74, 71, 69, None,
          71, 74, 79, 83, 81, 79, 78, None, 76, 78, 79, 81, 74, 71, 67, None,
          79, 78, 76, 74, 76, 78, 79, None, 71, 69, 67, 69, 71, 74, 67, None]
BASS = [43, 50, 48, 43, 45, 50, 48, 43]
BEAT = 0.26

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
SFX = [("boing", 0.9), ("boing", 2.4), ("boing", 6.4), ("boing", 10.5), ("boing", 11.8),
       ("boing", 14.8), ("oops", 15.0), ("shimmer", 21.4), ("boing", 23.8), ("shimmer", 25.2),
       ("boing", 28.2), ("shimmer", 27.6), ("shimmer", 40.3), ("sad", 46.6), ("joy", 50.5),
       ("noise", 51.0, 55.8), ("oops", 56.0), ("shimmer", 68.2), ("noise", 68.4, 74.4),
       ("sad", 78.8), ("shimmer", 86.2), ("oops", 94.0), ("sad", 101.0), ("joy", 102.8),
       ("boing", 109.0), ("shimmer", 112.4), ("noise", 117.8, 120.4), ("shimmer", 121.6),
       ("noise", 126.6, 133.4), ("joy", 133.5), ("shimmer", 138.4), ("joy", 143.6),
       ("shimmer", 144.6), ("shimmer", 146.4), ("joy", 148.6), ("boing", 150.0), ("boing", 151.0),
       ("joy", 154.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It is a warm summer day by the river.", 4.8, 9.0),
    ("Silly Nuno! The ball is a funny red hat.", 18.8, 22.6),
    ("This is Ziggy, a little otter. He loves bubbles!", 31.2, 35.4),
    ("Ziggy wants to make a giant bubble, as big as a cloud.", 41.6, 46.2),
    ("Nuno runs very fast with the bubble wand. Zoom!", 51.2, 55.4),
    ("Pop! Now Nuno has a bubble beard!", 57.0, 60.8),
    ("Flutter flaps her wings. Flap, flap, flap!", 68.0, 72.0),
    ("So many bubbles! But they are all tiny.", 74.4, 78.4),
    ("Lulu blows very, very softly. Puff...", 85.4, 89.4),
    ("Oh no! The bubble popped on Nuno's horn.", 96.6, 100.6),
    ("Nuno finds a long, bendy willow branch.", 106.4, 110.4),
    ("Nuno and Ziggy bend it into a big circle.", 112.0, 116.0),
    ("Splish, splash! Into the bubble water it goes.", 118.6, 122.6),
    ("Everyone blows very gently. Puff, puff, puff!", 126.4, 130.4),
    ("Look! A giant bubble, as big as a cloud!", 135.8, 139.8),
    ("Pop! A rain of tiny bubbles, and a rainbow!", 144.4, 148.4),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good afternoon, Lulu!", "up"),
    ("lulu", 2.9, "Good afternoon, Nuno!", "up"),
    ("lulu", 9.2, "Catch the ball, Nuno!", "up"),
    ("nuno", 10.9, "Boing boing!", "up"),
    ("nuno", 12.6, "Where did it go?", "up"),
    ("lulu", 15.4, "Hee hee! It is on your head!", "up"),
    ("nuno", 17.2, "Look! A ball hat!", "up"),
    ("flutter", 23.2, "Hello, friends!", "up"),
    ("flutter", 24.8, "I see it from up here!", "up"),
    ("flutter", 26.4, "Bubbles! Lots of bubbles!", "up"),
    ("nuno", 28.6, "Hee hee! It tickles!", "up"),
    ("lulu", 35.8, "Hello! I am Lulu!", "up"),
    ("ziggy", 37.4, "Hello! I am Ziggy!", "up"),
    ("ziggy", 39.0, "Look at my bubbles!", "up"),
    ("ziggy", 46.6, "But my bubbles are so small.", "up"),
    ("nuno", 48.6, "Don't worry! I can help!", "up"),
    ("nuno", 50.4, "Let's go!", "up"),
    ("lulu", 61.2, "Hee hee! You look so funny!", "up"),
    ("nuno", 63.0, "Oops! Too fast!", "up"),
    ("flutter", 66.0, "My turn! I can make wind!", "up"),
    ("flutter", 72.4, "Wow! So many bubbles!", "up"),
    ("ziggy", 78.6, "Oh no. They are too small.", "up"),
    ("nuno", 80.2, "Lulu is full of bubbles!", "up"),
    ("lulu", 82.4, "Let me try. Very gently.", "up"),
    ("ziggy", 90.0, "It is getting bigger!", "up"),
    ("nuno", 94.6, "Oops! My horn went pop!", "up"),
    ("ziggy", 101.0, "My wand is too small...", "up"),
    ("ziggy", 102.8, "I know! We need a giant wand!", "up"),
    ("lulu", 104.8, "We can do it together!", "up"),
    ("nuno", 110.6, "I got it!", "up"),
    ("ziggy", 116.4, "Now we dip it in my tub!", "up"),
    ("ziggy", 123.2, "All together now. Gently!", "up"),
    ("flutter", 124.8, "Soft wings, soft wings.", "up"),
    ("ziggy", 134.0, "A giant bubble! Hooray!", "up"),
    ("flutter", 140.4, "Wheee! I am on top!", "up"),
    ("nuno", 142.2, "Hooray! Hooray!", "up"),
    ("ziggy", 148.8, "Thank you, my friends!", "up"),
    ("lulu", 150.6, "The best bubble day!", "up"),
    ("nuno", 152.4, "Let's make more bubbles!", "up"),
    ("ziggy", 154.2, "Bubbles for everyone!", "up"),
    ("flutter", 155.8, "Hooray!", "up"),
]
