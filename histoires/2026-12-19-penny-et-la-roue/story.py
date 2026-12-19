# ---- Texte de l'histoire (modifié chaque jour) ----
SERIES = "Nuno & Friends"                                  # nom de la série (affiché au-dessus du titre)
TITLE = "Penny and the Runaway Wheel"
TITLE_LINES = [("Penny", 130), ("and the Runaway Wheel", 54)]   # (inutilisé en 16:9)
HERO, FRIEND = "nuno", "penny"                              # noms des personnages qui parlent
VOICES = {"nuno": 280, "lulu": 430, "flutter": 560, "penny": 470}   # hauteur de voix (Hz)
DURATION = 160                                              # durée en secondes (« The End! » à DURATION - 2.7)
TITLE_OUT = 4.0                                             # le titre s'envole à ce moment

# Musique 8-bit : notes MIDI (60 = do), None = silence. BEAT = durée d'une note (s).
# Do majeur, petite chanson qui trotte comme un poney
MELODY = [67, 72, 76, 72, 74, 77, 76, None, 72, 76, 79, 77, 76, 74, 72, None,
          74, 76, 77, 79, 81, 79, 76, None, 77, 76, 74, 71, 72, 74, 72, None]
BASS = [48, 53, 55, 48, 45, 50, 55, 48]
BEAT = 0.26

# Bruitages : ("sad", t) ("noise", t0, t1) ("joy", t) ("shimmer", t) ("boing", t) ("oops", t)
#             + ("clop", t) sabots du poney, ("ding", t) clochette, ("quiet", t0, t1)
SFX = [("boing", 0.9), ("boing", 2.6), ("boing", 14.5), ("boing", 21.0), ("boing", 21.8), ("boing", 22.6),
       ("oops", 24.2), ("boing", 32.2), ("shimmer", 33.0), ("shimmer", 35.4),
       ("boing", 44.0), ("oops", 44.4), ("boing", 46.9), ("boing", 47.2), ("oops", 47.6), ("shimmer", 52.2),
       ("sad", 54.0), ("boing", 67.6), ("oops", 69.0), ("ding", 77.4), ("oops", 94.2),
       ("boing", 103.2), ("oops", 105.0), ("sad", 111.4), ("shimmer", 113.0), ("joy", 118.4),
       ("boing", 125.0), ("boing", 125.8), ("shimmer", 128.2), ("shimmer", 131.8), ("joy", 133.8),
       ("boing", 141.6), ("boing", 142.2), ("joy", 148.6), ("shimmer", 149.0), ("shimmer", 152.0),
       ("joy", 154.6)]
SFX += [("clop", round(38.4 + k * 0.5, 2)) for k in range(12)]
SFX += [("clop", round(56.0 + k * 0.5, 2)) for k in range(4)]
SFX += [("clop", round(138.6 + k * 0.5, 2)) for k in range(4)]
SFX += [("clop", round(143.0 + k * 0.5, 2)) for k in range(10)]

# (texte, début, fin) en secondes — bandeau de narration
CAPTIONS = [
    ("A sunny, frosty morning in Sunny Meadow.", 4.8, 9.0),
    ("Nuno puts two little sticks on its head.", 13.0, 17.0),
    ("Oh! The snow head lands on Nuno!", 24.6, 28.4),
    ("Nuno shakes. The snow head jumps back!", 31.6, 35.4),
    ("Clip, clop! A little pony pulls a red cart.", 38.6, 42.8),
    ("Bump! The wheel rolls away into the snow!", 48.0, 52.0),
    ("This is Penny. She is going to a picnic.", 56.2, 60.4),
    ("Nuno bumps the snow with his head. Boing!", 66.8, 70.8),
    ("But the cart is too low for the wheel.", 80.6, 84.6),
    ("Flutter pulls and pulls. Flap, flap, flap!", 89.0, 93.0),
    ("Lulu rolls the wheel to the cart.", 100.4, 104.4),
    ("Oh dear. The cart is still stuck.", 107.0, 111.0),
    ("Nuno puts the long stick on the big rock.", 119.8, 123.8),
    ("Nuno jumps on the stick. Up goes the cart!", 126.4, 130.6),
    ("Hooray! The wheel is back on the cart!", 133.6, 137.6),
    ("Clip, clop! Off to the winter picnic!", 143.0, 147.0),
    ("A happy winter picnic with good friends.", 150.2, 154.2),
]

# (qui, début, texte, côté de la bulle : "up" = au-dessus de la tête, "left", "right")
LINES = [
    ("nuno", 0.2, "Good morning, Lulu!", "up"),
    ("lulu", 2.2, "Good morning, Nuno!", "up"),
    ("nuno", 9.4, "Look! Our snow goat!", "up"),
    ("lulu", 11.2, "It needs horns!", "up"),
    ("nuno", 17.4, "Now it looks like me!", "up"),
    ("lulu", 19.2, "Hee hee! So cute!", "up"),
    ("nuno", 20.8, "Boing boing!", "up"),
    ("nuno", 28.8, "Now I have four horns!", "up"),
    ("lulu", 30.4, "Hee hee hee!", "up"),
    ("flutter", 36.0, "Good morning, friends!", "up"),
    ("penny", 44.3, "Whoa!", "up"),
    ("lulu", 46.4, "Eek!", "up"),
    ("flutter", 52.2, "I see it from up here!", "up"),
    ("penny", 54.0, "Oh no! My wheel!", "up"),
    ("penny", 60.8, "My apples are for the winter picnic.", "up"),
    ("penny", 63.0, "But my cart can't go without a wheel.", "up"),
    ("nuno", 65.0, "Don't worry! Let's go!", "up"),
    ("nuno", 71.0, "Oops! A wheel hat!", "up"),
    ("lulu", 72.8, "Hee hee! Very fancy!", "up"),
    ("nuno", 77.8, "Here it is!", "up"),
    ("penny", 85.0, "We need to lift the cart up.", "up"),
    ("flutter", 86.8, "My turn! I can lift it!", "up"),
    ("flutter", 93.2, "It's too heavy!", "up"),
    ("lulu", 95.6, "Hee hee! Comfy?", "up"),
    ("flutter", 97.0, "Yes! So comfy!", "up"),
    ("lulu", 99.0, "Let me try!", "up"),
    ("lulu", 105.4, "Oops! The cart is too low.", "up"),
    ("penny", 111.4, "What can we do?", "up"),
    ("lulu", 113.0, "Look! A long stick and a rock!", "up"),
    ("lulu", 115.2, "Just like Biscuit's seesaw!", "up"),
    ("nuno", 117.0, "Ooh! Up and down!", "up"),
    ("lulu", 118.4, "We can do it together!", "up"),
    ("nuno", 124.3, "Here I go!", "up"),
    ("flutter", 131.8, "Click!", "up"),
    ("penny", 132.4, "It works!", "up"),
    ("lulu", 137.8, "We did it!", "up"),
    ("penny", 139.2, "Thank you, friends!", "up"),
    ("penny", 140.9, "Hop in, friends!", "up"),
    ("nuno", 142.4, "Wheee!", "up"),
    ("penny", 148.4, "Apples for everyone!", "up"),
    ("flutter", 154.4, "A nose for the snow goat!", "up"),
    ("nuno", 156.2, "Yummy!", "up"),
]
