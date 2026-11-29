# Pokédex

Application web développée avec Django pour consulter les 251 premiers Pokémon à
partir des données importées depuis [PokeAPI](https://pokeapi.co/), créer des
équipes de cinq Pokémon et jouer des combats contre une IA ou un autre joueur.

## Fonctionnalités

- Affichage des Pokémon par pages.
- Recherche par nom ou numéro du Pokédex, sans distinction de casse ni d’accents.
- Fiche détaillée avec image, types, statistiques, taille, poids et cri.
- Création, modification, affichage et suppression d’équipes.
- Vérification que les cinq Pokémon d’une équipe sont importés et différents.
- Combat contre une IA, avec choix d’une équipe existante ou génération
  aléatoire d’une équipe à partir des Pokémon importés.
- Combat à deux joueurs, avec choix des deux équipes et alternance des tours.
- Affichage des équipes, des PV et du résultat de la dernière attaque.

Les pages lisent les données depuis la base locale. PokeAPI est appelée par la
commande d’import, pas pendant la navigation ou les combats.

## Combats

Chaque combat oppose deux équipes de cinq Pokémon, un Pokémon actif de chaque
équipe à la fois. Le joueur 1 commence. Après une attaque, le Pokémon suivant
prend automatiquement la place d’un Pokémon mis K.O. Le combat se termine
lorsqu’une équipe n’a plus de Pokémon en état de combattre.

Les dégâts dépendent des statistiques d’attaque et de défense ; les types ne les
modifient pas. Le moteur enregistre l’état du combat et les attaques en base de
données. La page affiche les PV actuels et le résultat de la dernière attaque.

### Combat contre l’IA

Le joueur choisit son équipe, puis sélectionne une équipe IA enregistrée ou en
génère une nouvelle. L’équipe générée contient cinq Pokémon choisis parmi ceux
qui sont déjà présents dans la base. Après le tour du joueur, l’IA attaque
automatiquement si le combat continue.

### Combat à deux joueurs

Les deux joueurs choisissent une équipe enregistrée. Le joueur 1 attaque en
premier, puis les joueurs effectuent chacun leur tour. L’état du combat est
conservé côté serveur dans la table `Battle`, et non dans JavaScript.

## Technologies

- Python
- Django 4.2
- SQLite
- PokeAPI

## Installation et lancement

Depuis le dossier du projet, créez un environnement virtuel et installez les
dépendances :

```bash
python -m venv .venv
```

Activation de l’environnement virtuel :

```bash
# macOS ou Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

Installation de Django et Requests :

```bash
python -m pip install Django==4.2.30 requests
```

Préparation de la base et import des Pokémon :

```bash
python manage.py migrate
python manage.py import_pokemon
```

La commande importe les 251 premiers Pokémon par défaut. Pour en importer moins :

```bash
python manage.py import_pokemon --limit 25
```

L’import nécessite une connexion Internet. Une fois les données enregistrées,
l’application les lit depuis SQLite.

Démarrage du serveur de développement :

```bash
python manage.py runserver
```

Ouvrez ensuite <http://127.0.0.1:8000/>.

## Pages principales

| URL | Description |
| --- | --- |
| `/` | Liste paginée du Pokédex |
| `/search/?q=pikachu` | Recherche par nom ou numéro |
| `/pokemon/25/` | Détail d’un Pokémon, par numéro ou nom |
| `/teams/` | Liste des équipes |
| `/teams/create/` | Création d’une équipe |
| `/teams/<id>/edit/` | Modification d’une équipe |
| `/teams/<id>/delete/` | Suppression d’une équipe |
| `/battle/` | Préparation d’un combat contre l’IA |
| `/battle/two-players/` | Préparation d’un combat à deux joueurs |
| `/battle/<id>/` | État d’un combat |
| `/battle/<id>/turn/` | Action du joueur dont c’est le tour |

## Organisation du code

Pour comprendre le rôle de chaque fonction et savoir où elle est appelée,
consultez le [guide de lecture du code](docs/guide-code.md).

- `pokedex/` contient la configuration Django et les routes du projet.
- `list/models.py` définit les Pokémon, les équipes et les données de combat.
- `list/views.py` gère les pages, les équipes et les combats.
- `list/forms.py` contient les formulaires de recherche des équipes et de
  préparation des combats.
- `list/battleEngine.py` applique les règles et met à jour l’état des combats.
- `list/templates/list/` contient les pages HTML.
- `list/static/list/` contient les styles et les fichiers statiques.
- `list/management/commands/import_pokemon.py` importe les données depuis PokeAPI.
