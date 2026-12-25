# J18 · Place disponible dans le firmware

> Ces résultats et propositions concernent J18. [Correction MIDI, mesures et essais de J19](jam-j19.fr.md).

[English](jam-size.en.md) · [Charge audio](jam-performance.fr.md) · [Essais fonctionnels](jam-tests.fr.md)

**Commencer par le menu Jam sur les trois profils, puis par le code d’affichage sur Play.** Avec la compression des polices, ces trois essais combinés libèrent 614 octets sur Play+ et 2 515 sur chacune des deux cartes Play. Sur Play+, tout le gain se trouve dans la zone des polices. Auto Name reste à 261 octets libres.

Les variantes sont expérimentales. Aucune n’est intégrée à J18 ni installée sur une machine. Une reconstruction isolée de `f1f97d3d` avec Apple Clang 17, `CFW_RELEASE=1` et `-fstack-usage` reproduit les trois fichiers `.map` et les deux images de référence à l’octet près. Les préfixes SHA-256 sont `7fab5b706531` pour Play+ 1.3.0 et `372a67ed393f` pour Play 1.6.0 universel.

## Marges initiales en octets

| Profil | Bloc ajouté | Zone principale libre | Auto Name | Logos | Polices, total | Plus grand espace dans les polices |
|---|---:|---:|---:|---:|---:|---:|
| Play+ | 7 756 | 3 599 | 261 | 1 331 | 151 352 | 92 232 |
| Play RT | 6 200 | 2 912 | 3 199 | 4 378 | 132 114 | 92 232 |
| Play K66 | 9 588 | — | 1 177 | 1 581 | 85 142 | 68 528 |

Le [programme de liaison](../cfw/tools/link.py) place chaque section entière dans un seul espace. Les trois fichiers `jam*.c` occupent respectivement 9 582, 10 012 et 10 018 octets de `.text` dans les polices. Sur K66, le code principal est dans le bloc ajouté.

## Gains mesurés après placement

| Essai isolé, en octets | Play+ | RT | K66 |
|---|---:|---:|---:|
| [Menu Jam](../cfw/src/jam.c) en table constante | 196 | 232 | 228 |
| `-fomit-frame-pointer` sur les seuls `DRAW_FILES` de [build.py](../cfw/tools/build.py) | 0 | 1 864 | 1 867 |
| Polices d’origine et Inter, DEFLATE brut avec `wbits=-10` | 422 | 416 | 411 |
| **Trois essais réunis, nouvelle liaison** | **614** | **2 515** | **2 515** |

| Profil | Baisse de `.text` | Dont code Thumb | Baisse de `.rodata` | Gain d’alignement | Bloc ajouté | Auto Name | Logos | Polices |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Play+ | 380 | 284 | 226 | +8 | 0 | 0 | 0 | 614 |
| RT | 2 298 | 2 206 | 226 | −9 | 608 | 0 | 1 136 | 771 |
| K66 | 2 366 | 2 282 | 226 | −77 | 896 | 244 | 224 | 1 151 |

Les marqueurs ELF `$t` et `$d` distinguent les instructions des constantes incluses dans `.text`. Les quatre dernières colonnes répartissent le gain net. La zone principale reste inchangée. Le fichier `.ppf` garde sa taille sur Play+ et perd 4 230 octets de texte HEX sur Play universel.

**Si Auto Name devient prioritaire sur Play+**, déplacer `pipes.c` libère 3 470 octets dans Auto Name et en consomme 3 471 dans les polices. Le code garde la même taille.

## Contrôles et limites

- **Menu.** Une boucle parcourt 17 lignes de 12 octets avec libellé, choix, décalage du champ calculé par `offsetof` et maximum. La table ajoute 188 octets nets en flash. Le constructeur simulé reçoit les mêmes paramètres et fonctions de rappel, avec 17 allocations de 96 octets. À son entrée, la pile utilisée passe de 96 / 104 / 104 à 64 octets. L’ouverture passe de 665 à 438 instructions sur Play+, de 726 à 457 sur RT et de 729 à 458 sur K66.
- **Affichage.** Play+ omet déjà le pointeur de cadre de pile. Sur chaque Play, 30 courbes de filtre, 256 noms de notes et 20 durées donnent les mêmes points et textes avec 5 820 instructions de moins au total. Vérifier la remontée de pile en cas de panne avant adoption.
- **Polices.** Avec zlib 1.2.12, les six flux passent de 45 856 à 45 442 octets. Le [décodeur embarqué](../cfw/src/inflate.c) restitue chaque octet sur les trois profils avec environ 3,8 % d’instructions en moins. La distance maximale observée atteint 762 octets pour une limite de 768. Revalider chaque flux avec ce décodeur à chaque construction.
- **Audio et RAM.** Sur chaque profil, 49 appels à `cfw_jam_audio` donnent les mêmes 156 messages simulés et les mêmes 4 072 octets d’état Jam à chaque étape. Le nombre d’instructions reste stable sur Play+ et baisse d’une par appel sur les Play. Les cadres de pile de `cfw_jam_audio`, `cfw_pulse_input` et `cfw_inflate` restent à 56, 144 et 2 280 octets. Ces tailles individuelles ne mesurent pas la pile maximale.

Les contrôles de construction passent sur la variante combinée, avec 7/7, 7/7 et 9/9 essais embarqués en émulation. Les sondes ciblées comptent les notifications `UC_HOOK_CODE` d’Unicorn 2.1.4 avec les sorties simulées. Les cycles, les effets du cache et les délais sur matériel restent à mesurer.
