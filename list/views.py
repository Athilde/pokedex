from django.shortcuts import render
import requests

# Create your views here.

def index(request):
    # api
    r = requests.get("https://cataas.com/api/cats?limit=5")
    result = r.json()
    listImg = []
    if result:
        for cat in result:
            listImg.append("https://cataas.com/cat/" + cat['id'])

    context = { 'name': people.name, 'listImg': listImg }
    return render(request, 'index.html', context)