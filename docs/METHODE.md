# Méthode, fixée avant de regarder les résultats

Ce document a été validé dans git avant le premier calcul de performance. Les réglages sont
dans `remanence/parametres.py`. Aucun n'est ajusté ensuite pour améliorer le test : si l'un
d'eux change un jour, l'historique git le montre.

## 1. La surprise

`surprise = chiffre publié le jour même - valeur attendue`

* **Valeur attendue.** Le consensus des économistes (Bloomberg, Reuters) est payant et ne peut
  pas être redistribué. Deux prévisions publiques et datées le remplacent aux États-Unis : la
  Fed de Cleveland pour l'inflation (depuis 2013) et GDPNow pour le PIB (depuis 2011). Partout
  ailleurs, la valeur attendue vient d'un modèle qui ne voit que les chiffres déjà publiés :
  * inflation sur un an : dernier chiffre, plus la variation habituelle de ce mois de l'année
    (moyenne sur cinq ans, corrigée de la moitié de l'écart entre la tendance d'un an et celle
    de cinq ans), moins le mois qui sort du calcul ;
  * chômage et enquêtes : dernier chiffre plus variation attendue (régression sur les trois
    dernières variations) ;
  * PIB, production, ventes, emplois : régression sur les trois dernières valeurs ;
  * décisions de taux : régression sur l'écart entre le taux à 2 ans de la veille et le taux
    directeur, et sur la dernière décision.
* **Rendre comparable.** La surprise est divisée par la taille habituelle des surprises
  *passées* du même indicateur, puis plafonnée à 3 écarts types. Un signe + veut toujours dire
  « favorable à la devise » : un chômage plus haut que prévu donne un signe -.

## 2. L'effet qui s'atténue

Chaque surprise perd la moitié de son effet après un nombre fixe de jours ouvrés.

| Annonce | Demi-vie | Raison |
|---|---|---|
| Décisions de taux | 30 jours | engage la banque centrale jusqu'à la réunion suivante |
| Inflation | 20 jours | reste la référence jusqu'au chiffre du mois suivant |
| Emploi | 15 jours | mensuel et bruité |
| Enquêtes | 10 jours | indicateur d'humeur, vite remplacé |
| Croissance | 10 jours | décrit une période déjà passée |

## 3. Le score

Le score d'une devise est la somme des effets encore présents. Chaque type d'annonce pèse
autant : aucun poids n'est estimé sur les rendements. Les annonces du même type tombées le même
jour comptent pour une seule (moyenne). Le total est divisé par sa propre amplitude passée : un
score de +1 est donc un niveau habituel, +2 un niveau rare. Le score d'une paire est la
différence entre les deux devises.

## 4. L'heure des prix

Le cours de référence est celui de la Réserve fédérale, relevé à **midi à New York**. Il est
postérieur aux chiffres américains de 8 h 30 et à toutes les publications européennes et
asiatiques du même jour, mais antérieur aux décisions de la Fed (14 h) : celles-ci comptent donc
à partir du lendemain. Le fixing de la BCE (14 h 15 à Francfort, soit 8 h 15 à New York) est
relevé *avant* les chiffres américains : il ne sert que de contrôle. La règle est générale : une
annonce n'entre dans un prix que si l'heure du relevé est strictement postérieure.

## 5. Le test sur le passé

* Chaque semaine, on achète les devises au score élevé et on vend les autres, en proportion de
  l'écart à la moyenne. Somme des positions nulle.
* Décision au prix de midi, exécution au prix de midi **du lendemain**.
* Volatilité visée : 10 % par an, estimée sur les 63 derniers jours, levier plafonné à 3.
* Rendement = change + portage (écart de taux directeurs). Frais par devise : de 1 à 2,5 points
  de base du montant échangé.
* **Développement : 2005 à 2021. Vérification finale : depuis le 1er janvier 2022.**
* Comparé à : portage, tendance à trois mois, panier de devises contre dollar, et 500 versions
  du même modèle dont le signal est décalé au hasard dans le temps.
* Sensibilité montrée, pas optimisée : demi-vies x 0,5 et x 2, frais x 0 à x 3.
