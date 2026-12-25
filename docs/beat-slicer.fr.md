# Beat Slicer sur Play+

[English](beat-slicer.md) · [Construction et résultats J18](jam-qualification.fr.md)

**Réservé à la Play+.** J18 intègre Beat, la détection automatique des attaques. Les captures viennent du prototype B1 en émulation. L’installateur 1.0.2 d’origine ne contient pas cette fonction.

## Découper une boucle

1. Charge un sample court et place au moins une frappe sur une piste audio. Beat analyse le sample du premier pas actif. Lance la lecture une fois pour pouvoir écouter les tranches sur les pads.
2. Ouvre **Sample Start / End**. Maintiens **Shift**, appuie sur la touche en haut à gauche pour **ENGINE**, sélectionne **Slice** à l’encodeur, relâche **Shift** et quitte le réglage avec **Back**.
3. Sur **SLICES**, appuie de nouveau sur cette touche. Dans **BEAT PREVIEW**, règle la sensibilité de 1 à 16 avec l’encodeur ou **Sample Start**. Monte la valeur pour détecter les attaques faibles. **Shift + encodeur** zoome sur la forme d’onde. Écoute avec les pads allumés.
4. **CANCEL** et **Back** abandonnent la proposition. **APPLY remplace les coupes manuelles sans possibilité d’annulation.** La touche apparaît après au moins 500 ms et uniquement si le résultat est exploitable.
5. Après validation, **CUT** permet d’affiner une coupe. Les frappes qui utilisaient ses anciennes limites sont adaptées lors d’un déplacement manuel. Revenir à **SLICES** et tourner l’encodeur recrée des divisions égales.
6. **APPLY** seul laisse les pas intacts. Pour les écrire, ouvre **PLACE** avec **Shift + touche en bas à gauche**, choisis le placement puis clique sur l’encodeur. **Back** annule le placement.

| Lancer Beat depuis SLICES | Préécoute de huit tranches |
|---|---|
| [![SLICES with the Beat prompt](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/slices.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/slices.png) | [![Beat preview at sensitivity 8](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/attacks.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/attacks.png) |
| **Aucune coupe exploitable** | **Échantillon trop long** |
| [![Low sensitivity, no hits](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/low.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/low.png) | [![Sample too long](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/stream.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/stream.png) |

Si les pads restent éteints et que **APPLY** est absent, augmente la sensibilité ou quitte l’aperçu. Pour la préécoute, le dernier sample joué par la piste doit être celui que tu découpes.

La quatrième coupe est ici à 457 ms.

[![CUT après APPLY](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/applied.png)](https://cdn.jsdelivr.net/gh/Malakof/freeplay@357cecdccbe2bdf2c6fc37b6b02599b00ab7af9e/screens/beat/applied.png)

## Limites

- L’enveloppe et les 16 seuils viennent de [play-envyu](https://github.com/envyuu/play-envyu/blob/f82b95f/fw/slview.c#L306-L402). La première tranche commence à zéro. Beat retient au plus 31 coupes internes en privilégiant les plus fortes, puis les trie. L’éditeur manuel accepte 64 tranches.
- Le son PCM 16 bits doit tenir intégralement en mémoire et faire moins de 256 Kio. À 44,1 kHz, cela représente 65 535 trames stéréo (1,49 s) ou 131 071 trames mono (2,97 s). Pour une boucle stéréo de deux secondes, utilise le découpage manuel.
- L’analyse s’effectue côté interface, hors interruption audio, par lots de 2 284 nouvelles trames au maximum. Elle contrôle la piste, les données du sample et sa présence en mémoire. Elle n’écrit rien sur la carte.
- Les détections stéréo tiennent compte des deux canaux, y compris les attaques à droite seule et en opposition de phase. L’intervalle minimal avoisine 25 ms. La détection ne déduit ni tempo ni grille.
- Beat n’ajoute aucun point d’interception du firmware ni champ de projet. La compilation Play+ utilise `-fomit-frame-pointer` pour gagner de la place. Les résultats matériels de FreePlay d’origine ne qualifient pas cette version.

## Rejouer les tests

Prépare [l’environnement](DEVELOPING.md), active-le et place ton fichier officiel `PlayPlus_v1.3.0.ppf` à la racine du dépôt. Les tests emploient des transitoires synthétiques et une carte virtuelle.

```sh
clang -std=c11 -O1 -Wall -Wextra -Werror -fsanitize=address,undefined \
  -fno-sanitize-recover=all -Icfw/src cfw/src/beat.c cfw/tests/beat_test.c -o /tmp/freeplay-beat-test
/tmp/freeplay-beat-test

out=cfw/build/playplus-1.3.0
CFW_RELEASE=1 CC=clang python3 cfw/tools/build.py cfw/targets/playplus-1.3.0/target.json --out "$out"
export VPLAY_PROFILE=playplus-1.3.0
work=$(mktemp -d)
image="$out/PlayPlus_FreePlay.ppf"
VPLAY_DIR="$work/stereo" python3 cfw/tests/vdev_beat.py "$image"
VPLAY_DIR="$work/mono" python3 cfw/tests/vdev_beat.py "$image" --mono
for suite in slicer safestart fwpage midifx chance reverb
do
  VPLAY_DIR="$work/$suite" python3 "cfw/tests/vdev_$suite.py" "$image" || break
done
```

Les [résultats historiques B1](beat-slicer.md#historical-checks-for-b1) concernent le prototype. Avant tout essai de J18, consulte les [limites des tests](jam-qualification.fr.md) et la [procédure de retour](jam-j18-install.fr.md).
