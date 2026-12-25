# J12 · Hasard en boucle sur la durée et la vélocité

[English](jam-j12.en.md) · [Menu Jam](jam-j11.fr.md) · [Principe du Torso T‑1](https://docs.torsoelectronics.com/t1/parameter-reference/setup/random-rate/)

Sur une basse MIDI de 16 pas, règle **Menu → Jam → Random Steps** sur 5. Sélectionne la piste et choisis **Randomize → Type → Loop Gate**, juste après Scatter Steps. Augmente le pourcentage. Les cinq écarts de durée se répètent sur la grille. Un silence occupe sa place et le motif recommence au premier pas. Sur une piste de seize pas, le dernier groupe est donc incomplet.

- **Gate Pattern** et **Vel Pattern** proposent chacun seize tirages A à P. Changer de lettre renouvelle uniquement la cible correspondante. Revenir à la lettre précédente reproduit exactement le contour sur la même piste. Par défaut, la période est de 16 pas et les deux lettres valent A.
- **Loop Gate** varie la durée jusqu’à une demi-noire dans chaque sens. **Loop Velocity** varie la force jusqu’à 48 unités. Les valeurs sont bornées et les pas sans note ou de contrôle seul sont protégés.
- Ramène le dosage à 0 % pour abandonner. **Save** inscrit les valeurs entendues. **Back**, puis **Shift + Back** annule cette écriture. Pour combiner les deux, valide la durée puis ajuste la vélocité. Les réglages du menu durent une session. Seules les valeurs appliquées sont conservées dans le motif enregistré.

Valider deux fois le même contour additionne ses écarts, jusqu’aux limites du paramètre. Pour comparer deux lettres depuis la même base, annule la première application.
