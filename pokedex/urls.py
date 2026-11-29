"""
URL configuration for pokedex project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from list import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.pokemonList, name='pokemon_list'),
    path('teams/', views.teamList, name='team_list'),
    path('teams/create/', views.teamCreate, name='team_create'),
    path('teams/<int:team_id>/edit/', views.teamEdit, name='team_edit'),
    path('teams/<int:team_id>/delete/', views.teamDelete, name='team_delete'),
    path('battle/', views.battleCreate, name='battle_create'),
    path('battle/two-players/', views.twoPlayerBattleCreate, name='two_player_battle_create'),
    path('battle/<int:battle_id>/', views.battleDetail, name='battle_detail'),
    path('battle/<int:battle_id>/turn/', views.battleTurn, name='battle_turn'),
    path('search/', views.searchPokemon, name='pokemon_search'),
    path('pokemon/<str:identifier>/', views.pokemonDetail, name='pokemon_detail'),
]
