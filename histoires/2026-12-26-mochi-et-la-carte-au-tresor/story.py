# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Mochi's Treasure Map"
TITLE_LINES = [("Mochi's", 130), ("Treasure Map", 54)]     # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "mochi"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "mochi": 500}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Do majeur, petite marche d'explorateurs qui sautille
MELODY = [60, 64, 67, 64, 65, 69, 67, None, 64, 67, 72, 71, 69, 67, 65, None,
          62, 65, 69, 65, 67, 71, 72, None, 71, 69, 67, 65, 64, 62, 60, None]
BASS = [36, 41, 43, 36, 45, 41, 43, 36]
BEAT = 0.27

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#   ("splash", t) ("tap", t) petit pas, ("ting", t, note) boîte à musique
JUMPS = [127.0 + 0.8 * k for k in range(10)]                # les dix grands sauts de Nuno
STEPS = [99.6 + 0.7 * k for k in range(10)]                 # les dix tout petits pas de Lulu
SFX = [("boing", 10.4), ("splash", 11.2), ("joy", 18.4),
       ("shimmer", 23.4)] + [("tap", 29.7 + 0.3 * k) for k in range(7)] + \
      [("shimmer", 41.6), ("sad", 51.0), ("sad", 53.8),
       ("noise", 59.2, 62.4), ("boing", 63.6), ("oops", 64.3),
       ("shimmer", 77.0), ("splash", 85.4), ("oops", 86.0), ("oops", 92.6), ("shimmer", 93.0)] + \
      [("tap", s + 0.6) for s in STEPS] + \
      [("noise", 108.2, 110.6), ("sad", 115.2), ("joy", 121.2)] + \
      [("boing", j) for j in JUMPS] + \
      [("shimmer", 135.0), ("noise", 137.8, 140.6), ("shimmer", 141.0), ("joy", 141.2), ("shimmer", 143.6)] + \
      [("ting", 144.2 + 0.45 * k, m) for k, m in enumerate([64, 67, 72, 67, 69, 65, 64, 60, 64, 67, 72])] + \
      [("joy", 150.0)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("It rained all night in Sunny Meadow.", 4.8, 8.8),
    ("Splash! Nuno jumps in a muddy puddle.", 12.0, 16.0),
    ("Here comes Flutter, over the flowers.", 23.4, 27.4),
    ("A little hamster runs up, with a map.", 32.2, 36.2),
    ("Start at Hat Rock, and take ten big steps.", 42.2, 46.6),
    ("But where is it? Mochi cannot find it.", 49.2, 53.2),
    ("Nuno does not look at the map. He digs!", 59.4, 63.4),
    ("Silly Nuno! We need to follow the map.", 70.4, 74.4),
    ("Flutter holds the map high in the sky.", 77.6, 81.6),
    ("Oh dear! Flutter held the map upside down!", 88.0, 92.0),
    ("Lulu counts her steps, one by one.", 99.2, 103.2),
    ("Mochi digs and digs. There is nothing here.", 110.8, 114.8),
    ("Nuno starts at Hat Rock. Everyone counts!", 122.8, 126.8),
    ("Everyone digs together, by the red flower.", 137.8, 141.8),
    ("Inside, there is a little music box!", 144.0, 148.0),
    ("The best treasure is a day with friends.", 152.2, 156.0),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.0, "Good morning, Nuno!", "up"),
    ("nuno", 9.0, "Puddles! Boing boing!", "up"),
    ("lulu", 16.4, "Oh! I have muddy spots!", "up"),
    ("nuno", 18.2, "Hee hee! Now you look like me!", "up"),
    ("lulu", 20.4, "Silly Nuno!", "up"),
    ("flutter", 27.8, "Good morning! Someone is coming!", "up"),
    ("mochi", 36.6, "Hello! I am Mochi!", "up"),
    ("mochi", 38.2, "My grandpa made me a treasure map!", "up"),
    ("nuno", 40.4, "A treasure map? Wow!", "up"),
    ("mochi", 47.0, "Then dig by the red flower!", "up"),
    ("mochi", 53.6, "I looked and looked!", "up"),
    ("lulu", 55.2, "We will help you, Mochi!", "up"),
    ("nuno", 56.8, "Let's go! I will find it!", "up"),
    ("nuno", 64.6, "Treasure! Oh... it is a potato.", "up"),
    ("lulu", 66.8, "Hee hee! A potato hat!", "up"),
    ("mochi", 68.4, "That is not the treasure, Nuno!", "up"),
    ("flutter", 74.8, "My turn! I will fly with the map!", "up"),
    ("flutter", 82.0, "This way! Follow me!", "up"),
    ("nuno", 86.2, "Splash! Oh no, not again!", "up"),
    ("flutter", 92.4, "Oops! Sorry, everyone!", "up"),
    ("lulu", 96.4, "My turn! Ten steps from Hat Rock.", "up"),
    ("lulu", 104.8, "Eight, nine, ten!", "up"),
    ("mochi", 107.2, "Here? Dig, dig, dig!", "up"),
    ("mochi", 115.2, "No treasure. No red flower.", "up"),
    ("nuno", 117.0, "Wait! Lulu, your steps are tiny!", "up"),
    ("nuno", 119.0, "Ten big steps! Like my big jumps!", "up"),
    ("lulu", 121.0, "We can do it together!", "up"),
    ("lulu", 127.2, "One! Two! Three!", "up"),
    ("mochi", 129.6, "Four! Five! Six!", "up"),
    ("flutter", 132.0, "Seven! Eight! Nine!", "up"),
    ("nuno", 134.4, "Ten!", "up"),
    ("flutter", 135.6, "I see the red flower from up here!", "up"),
    ("mochi", 141.8, "Grandpa's treasure box!", "up"),
    ("mochi", 148.4, "Thank you, my friends!", "up"),
    ("lulu", 150.0, "Let's dance!", "up"),
    ("flutter", 150.7, "I love this song!", "up"),
    ("nuno", 156.2, "Hooray!", "up"),
]
