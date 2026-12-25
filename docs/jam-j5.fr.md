# J5 · Beat Accent, Loose Timing et Scale Walk

[English](jam-j5.en.md) · [envyu · nis.c](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/nis.c)

Sur une piste de seize pas, place huit notes puis sélectionne la piste avec le pad tout à droite. Ouvre **Randomize → Type** et passe **Scatter Steps**. Les trois variantes s’ajoutent aux modes existants dans les banques sample et MIDI.

| Type | À essayer en lecture |
|---|---|
| Beat Accent | Monte de 25 à 100 %. Les pas 1, 5, 9 et 13 prennent du relief. Les autres s’atténuent, avec jusqu’à une chance sur quatre de recevoir un accent supplémentaire. |
| Loose Timing | À 50 %, environ une note sur deux avance ou retarde de 1 à 4 unités de Micromove. La valeur reste entre −11 et +11 et le volume reste intact. |
| Scale Walk | Choisis une gamme par piste. La première note sert de point de départ. La ligne tient sa position ou fait un ou deux pas dans la gamme, dans une fenêtre de sept demi-tons de part et d’autre. À la limite, un mouvement vers l’extérieur répète la note. Le pourcentage règle la probabilité de remplacer chaque note suivante. |

Les silences, les pas MIDI sans note et les pas de contrôleur seuls sont protégés. Tourne jusqu’à 0 % pour abandonner la préécoute, ou appuie sur **Save** pour appliquer. Pour annuler, appuie sur **Back** puis **Shift + Back**.

| Beat Accent | Loose Timing | Scale Walk |
|---|---|---|
| [![Beat Accent](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/beat-accent.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/beat-accent.png) | [![Loose Timing](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/loose-timing.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/loose-timing.png) | [![Scale Walk](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/scale-walk.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@44efa8bdfd0e284c986c0f28ef1df6930addaf3e/screens/jam/scale-walk.png) |

## Tests

Sur Play+ 1.3.0 et Play 1.6.0 RT et K66, lancer `cfw/tests/vdev_grooves.py` avec le PPF du profil et sa carte SD virtuelle. Les essais concernent le firmware émulé. Les gestes, la latence et le rendu musical restent à vérifier sur la machine.

[Résultats et limites des essais](jam-tests.fr.md)
