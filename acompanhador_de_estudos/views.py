from django.shortcuts import render
from .models import *
from django.http import HttpRequest

def index(request: HttpRequest):
    assuntos = Assuntos.objects.all()
    materiais = []
    questoes = []
    tempos = []
    for elemento in assuntos:
        material =  Materiais.objects.filter(assunto = elemento)
        materiais.append(material)
        questao = Questoes.objects.filter(assunto = elemento)

        questoes.append(questao)

        time = Tempo.objects.filter(assunto = elemento)
        tempos.append(time)
    context = {
        'assuntos':assuntos,
        'materiais':materiais,
        'questoes': questoes,
        'tempos': tempos
    }
    if request.method == "POST":
        segundos = int(request.POST.get("segundos"))
        id = int(request.POST.get("id"))
        print(request.POST)
        assunto = Assuntos.objects.get(id = id)

        tempo = Tempo.objects.get(assunto = assunto)
        print(segundos)
        tempo.segundos += segundos
        print(tempo.segundos)
        tempo.save()

    return render(request, 'acompanhador_de_estudos/index.html', context)


