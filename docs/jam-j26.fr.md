# J26 · Fixed Sample

[English](jam-j26.en.md) · [Guide](../README.fr.md) · [Suivi](jam-campagne.fr.md)

**Prototype `29ef868` pour Play+ 1.3.0 et Play 1.6.0 (RT et K66).** Fixed Sample remplace le son le plus fréquent d’une piste audio en conservant les frappes qui utilisent un autre sample. Tu peux ensuite ajouter des frappes au pad avec le son dominant de la piste. La bêta J19 et le kit J24M ne proposent pas cette fonction.

[![Raccourci Fixed Sample · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/fixed-shift.png)](../screens/jam/fixed-shift.png)

[![Fixed Sample · trois remplacements, une exception · Play+](https://cdn.jsdelivr.net/gh/Malakof/freeplay@1537f813d84de1961b383277285bca91ad71920a/screens/jam/fixed-preview.png)](../screens/jam/fixed-preview.png)

## Changer une caisse claire en gardant un clap

1. Dans une copie du projet, charge trois samples. Sur une même piste, place la caisse claire du premier emplacement aux pas 1, 5 et 13 et le clap du deuxième au pas 9.
2. Touche **Sample** pour ouvrir **SAMPLE / FOLDER** sur cette piste. Maintiens **Shift**, appuie sur **FIXED** en haut à gauche, puis relâche **Shift**. La touche du bas sous **Shift** ouvre **BROWSER**.
3. Tourne l’encodeur jusqu’à la nouvelle caisse claire, à l’emplacement 3. Il parcourt les samples chargés dans les deux sens et saute les emplacements vides. **L’aperçu est graphique uniquement.** Tu vois le nom et la forme d’onde. L’encodeur ne déclenche aucune écoute du sample choisi et le motif reste intact.
4. Vérifie **SAMPLE 3**, **CHANGE 3** et **KEEP 1**. Le premier nombre désigne le sample choisi, le deuxième compte les frappes à remplacer et le dernier les frappes qui utilisaient déjà un autre son.
5. Clique sur l’encodeur pour valider. **Fixed Sample on** confirme l’activation et la page affiche **FIXED / FOLDER**. Les pas 1, 5 et 13 changent de son. Le clap, les niveaux, les hauteurs, les microdécalages et les coupes restent en place.
6. Reviens à la grille avec **Back**. Appuie sur le pad vide du pas 15 sans maintenir d’autre pad ni **Shift**. Le pas enregistré reprend la caisse claire de l’emplacement 3. Vérifie-le à la lecture. Le son entendu au moment où tu poses le doigt reste à vérifier sur machine.

## Comment le son est-il choisi ?

Le calcul couvre toute la longueur de la piste du motif affiché, y compris les pages au-delà du pas 16. En cas d’égalité, la première frappe rencontrée départage les samples. Si tu choisis le son dominant actuel, **CHANGE 0** permet d’activer le suivi sans réécrire les pas.

**Matching hits will join** indique que certaines exceptions utilisent déjà le son choisi. Elles restent intactes pendant cette édition. Lors d’un prochain remplacement, elles feront partie du même groupe. **Slice cuts stay** rappelle que les coupes sont conservées. Vérifie leur position sur le nouveau sample.

Le projet mémorise l’activation par piste. À chaque nouvelle frappe au pad, Fixed Sample recalcule le son dominant à partir des autres frappes du motif courant. Après une édition ou un changement de motif, le son peut donc changer. Sans sample de référence disponible, la nouvelle frappe garde le choix habituel de la machine.

## Distinguer le choix manuel et le suivi

Sur la page **Sample**, **FIXED** sans **Shift** indique que le suivi est actif. Le potentiomètre **Sample** conserve sa fonction habituelle. Maintiens un pas et tourne-le pour choisir une exception. Sélectionner simplement un autre son au potentiomètre ne force pas les prochains pads vides à l’utiliser. Pour revenir au choix manuel des nouvelles frappes, désactive le suivi avec **OFF**.

- Le suivi s’applique uniquement à un appui simple sur un pas vide de la grille audio. L’enregistrement en direct, les variations et les gestes à plusieurs pads restent hors de ce parcours.
- Fixed Sample ne traite pas les messages MIDI entrants. Il ne pilote ni les pistes MIDI ni les synthés de la Play+.
- Pour copier le clap, maintiens son pad et appuie sur **Copy**. Pour le coller, maintiens le pad cible et appuie sur **Shift + Copy**. Le collage conserve le sample et les paramètres copiés. Sur un pad vide, la frappe collée reste active. Sur un pad déjà rempli, la commande d’origine peut désactiver la frappe au relâchement, même si les paramètres sont conservés. Vérifie les deux pads après le geste.

## Annuler ou désactiver

- **CANCEL** en haut à gauche ou **Back** abandonne l’aperçu sans changer le suivi. Un pad ou un autre potentiomètre peut fermer l’aperçu et exécuter son geste habituel.
- **OFF** en bas à gauche dans l’aperçu désactive le suivi sans appliquer le choix ni rétablir les anciens sons. Pour accéder à **OFF**, ouvre **Sample**, puis appuie sur **Shift + FIXED**.
- Pour annuler le remplacement des pas, utilise **Shift + Back** à l’accueil avant toute autre édition. **Shift + Perform** le rétablit. Le suivi reste actif et reprend le son dominant des pas restaurés. Pour l’arrêter, utilise **OFF**.
- **Place a trig first** demande une première frappe avec un sample. Si **Sample missing** ou **Source changed** apparaît, vérifie le sample et le motif, puis rouvre **FIXED**.

## Essais

Le [test ARM](../cfw/tests/test_j26_fixed.py) couvre notamment l’abandon, le remplacement avec exception et une nouvelle frappe. La façade, le rechargement du projet et le résultat à l’écoute restent à vérifier sur machine.
