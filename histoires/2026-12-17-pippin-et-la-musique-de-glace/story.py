# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Pippin and the Ice Music"
TITLE_LINES = [("Pippin", 130), ("and the Ice Music", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "pippin"                             # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "pippin": 500}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Do majeur, petite chanson d'hiver qui tinte comme des clochettes
MELODY = [72, 76, 79, 76, 74, 77, 76, None, 72, 74, 76, 79, 77, 76, 74, None,
          76, 79, 84, 83, 81, 79, 77, None, 76, 74, 72, 74, 76, 74, 72, None]
BASS = [48, 53, 55, 48, 45, 53, 55, 48]
BEAT = 0.27

# ---- La musique de la fanfare : (qui, t, instrument)  i >= 0 : glaçon n° i ; -1 : clochette de Nuno ;
#      -2 : Pippin tape sur son arbre (visible) ; -3 : on entend Pippin taper, caché dans son trou
ICNOTE = [79, 81, 84, 86, 88]                               # notes des 5 glaçons (du plus long au plus court)
BAND = [("nuno", 20.6, -1), ("nuno", 21.1, -1)]
BAND += [("pippin", t, -3) for t in (31.6, 31.85, 32.1, 101.0, 101.3, 101.6)]
BAND += [("nuno", 113.6 + k * 0.55, -1) for k in range(6)]
BAND += [("lulu", t, i) for t, i in ((118.4, 0), (119.0, 1), (119.6, 2), (120.2, 1), (120.8, 0))]
BAND += [("flutter", t, 4) for t in (122.6, 123.0, 123.4)]
BAND += [("pippin", t, -2) for t in (124.6, 124.9, 125.2, 126.0, 126.3, 126.6, 127.4, 127.7, 128.0)]
_k = 0
while 134.0 + _k * 1.2 < 156.0:
    BAND.append(("lulu", round(134.0 + _k * 1.2, 2), [0, 1, 2, 1][_k % 4]))
    _k += 1
_k = 0
while 134.3 + _k * 0.6 < 156.0:
    BAND.append(("pippin", round(134.3 + _k * 0.6, 2), [4, 3][_k % 2]))
    _k += 1
_k = 0
while 134.6 + _k * 2.4 < 156.0:
    BAND.append(("nuno", round(134.6 + _k * 2.4, 2), -1))
    _k += 1
BAND.sort(key=lambda e: e[1])

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#             + ("ding", t) clochette, ("ting", t, note) glaçon, ("tap", t) bec sur le bois, ("quiet", t0, t1)
SFX = [("boing", 0.9), ("boing", 2.6), ("boing", 11.8), ("boing", 12.6), ("boing", 13.9), ("boing", 14.6),
       ("joy", 23.6), ("shimmer", 27.4), ("shimmer", 37.0), ("boing", 42.7), ("sad", 49.2),
       ("boing", 54.7), ("boing", 55.7), ("boing", 56.7), ("noise", 56.9, 57.8), ("oops", 57.5),
       ("oops", 65.4), ("shimmer", 70.6), ("oops", 75.9), ("boing", 77.6), ("boing", 79.4),
       ("boing", 88.9), ("boing", 90.6), ("boing", 92.2), ("oops", 92.4), ("sad", 99.4),
       ("shimmer", 104.2), ("joy", 109.8), ("shimmer", 124.0), ("joy", 129.0), ("joy", 139.2),
       ("shimmer", 141.0), ("shimmer", 143.0), ("joy", 146.4), ("joy", 153.6), ("quiet", 113.0, 157.3)]
for _who, _t, _i in BAND:
    SFX.append(("ding", _t) if _i == -1 else ("tap", _t) if _i < -1 else ("ting", _t, ICNOTE[_i]))

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A snowy winter morning at the frozen waterfall.", 4.8, 9.0),
    ("Nuno and Lulu play follow the leader.", 15.2, 19.2),
    ("Lulu has no bell, so she sings. Ding, ding!", 24.6, 28.8),
    ("Look! A little woodpecker in the old tree.", 36.8, 40.8),
    ("This is Pippin. He is new here, and very shy.", 44.2, 48.8),
    ("Nuno jumps and shouts. Boing! Hello! Play with me!", 54.2, 58.6),
    ("Oh no! It was too loud. Pippin hides again.", 61.0, 65.0),
    ("Flutter flies up close to say hello.", 72.0, 75.6),
    ("Surprise! Flutter tumbles down onto Lulu's head.", 79.8, 83.8),
    ("Lulu rolls her red ball to Pippin's tree.", 88.4, 92.4),
    ("Boing! The ball bounces right back to Lulu.", 93.0, 97.0),
    ("Lulu is shy sometimes, too. She has an idea.", 104.0, 108.0),
    ("Nuno rings his bell. Ding, ding, ding!", 113.4, 117.4),
    ("Lulu taps the icicles. Ting, ting, ting!", 118.0, 122.0),
    ("Tap, tap, tap! Pippin plays along on his tree!", 124.6, 128.6),
    ("Pippin flies down to join the band!", 133.2, 137.2),
    ("The icicles shine like a rainbow in the sun!", 142.0, 146.0),
    ("Now shy Pippin has three new friends.", 149.2, 153.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.2, "Good morning, Nuno!", "up"),
    ("nuno", 9.3, "Follow the leader!", "up"),
    ("nuno", 11.2, "Boing boing!", "up"),
    ("lulu", 13.4, "Boing boing!", "up"),
    ("nuno", 19.4, "Now ring your bell!", "up"),
    ("lulu", 21.8, "But I have no bell!", "up"),
    ("lulu", 23.7, "Ding, ding!", "up"),
    ("nuno", 29.0, "Hee hee! Good one, Lulu!", "up"),
    ("flutter", 30.4, "Hello, friends!", "up"),
    ("nuno", 32.6, "What is that sound?", "up"),
    ("flutter", 34.0, "I see it from up here!", "up"),
    ("pippin", 41.0, "H-hello...", "up"),
    ("nuno", 42.4, "Hello! I am Nuno!", "up"),
    ("lulu", 48.9, "He is all alone.", "up"),
    ("nuno", 50.6, "Let's make a friend! Let's go!", "up"),
    ("lulu", 58.8, "Oh, Nuno! You are a snow goat!", "up"),
    ("nuno", 65.2, "Oops! Too loud.", "up"),
    ("flutter", 68.6, "My turn! I will fly up softly.", "up"),
    ("flutter", 75.8, "Eek!", "up"),
    ("pippin", 76.3, "Eek!", "up"),
    ("lulu", 84.0, "Hee hee! Hello, Flutter!", "right"),
    ("lulu", 86.3, "Let me try. I can share my ball!", "up"),
    ("pippin", 97.4, "Hee hee.", "up"),
    ("nuno", 99.0, "He is still too shy...", "up"),
    ("lulu", 102.0, "Listen! Pippin is tapping!", "up"),
    ("lulu", 108.2, "Shy friends love music!", "up"),
    ("lulu", 110.1, "We can do it together!", "up"),
    ("flutter", 111.4, "Let's make a band!", "up"),
    ("flutter", 122.2, "Tink, tink!", "up"),
    ("pippin", 128.8, "I love music!", "up"),
    ("pippin", 137.4, "Can I be your friend?", "up"),
    ("nuno", 139.0, "Yes! Yes! Yes!", "up"),
    ("lulu", 140.4, "Of course, Pippin!", "up"),
    ("flutter", 146.2, "Best band ever!", "up"),
    ("nuno", 147.6, "Let's play again!", "up"),
    ("pippin", 153.4, "Thank you, friends!", "up"),
    ("lulu", 154.8, "Ding, ding!", "up"),
    ("pippin", 156.3, "Tap, tap!", "up"),
]
