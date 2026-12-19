from django.db import models
from django.urls import reverse


class Assuntos(models.Model):
    titulo = models.CharField(max_length=100)

    ordem_plano = models.PositiveSmallIntegerField(null=True, blank=True, unique=True)
    periodo = models.CharField(max_length=50, blank=True)
    horas = models.PositiveSmallIntegerField(null=True, blank=True)
    meta = models.TextField(blank=True)

    def get_absolute_url(self):
        grupo = "?grupo=pessoal" if self.ordem_plano is None else ""
        return f"{reverse('index')}{grupo}#assunto-{self.pk}"

    @property
    def finalizado(self):
        estados = [item.concluido for item in self.conteudos.all()]
        estados.extend(item.concluido for item in self.materiais_set.all())
        estados.extend(item.concluido for item in self.questoes_set.all() if not item.opcional)
        return bool(estados) and all(estados)

    def __str__(self):
        return self.titulo
    


class Materiais(models.Model):
    titulo = models.CharField(max_length=100)
    link = models.CharField(max_length=10000)
    assunto = models.ForeignKey(Assuntos, on_delete=models.CASCADE)
    concluido = models.BooleanField(default=False)

    def __str__(self):
        return self.titulo
    

class Questoes(models.Model):
    opcional = models.BooleanField(default=False)
    titulo = models.CharField(max_length=100)
    link = models.CharField(max_length=100)

    assunto = models.ForeignKey(Assuntos, on_delete=models.CASCADE)
    concluido = models.BooleanField(default=False)

    def __str__(self):
        return self.titulo
    

class Conteudo(models.Model):
    assunto = models.ForeignKey(Assuntos, on_delete=models.CASCADE, related_name="conteudos")
    titulo = models.CharField(max_length=150)
    pratica = models.BooleanField(default=False)
    concluido = models.BooleanField(default=False)

    def __str__(self):
        return self.titulo


class Referencia(models.Model):
    titulo = models.CharField(max_length=150)
    link = models.URLField()

    def __str__(self):
        return self.titulo


class Tempo(models.Model):

    segundos = models.IntegerField(default=0)
    assunto = models.ForeignKey(Assuntos, on_delete=models.CASCADE)

    def __str__(self):

        segundos = self.segundos % 60

        minutos = self.segundos // 60

        horas = minutos // 60
        result  = f'{horas}:{minutos}:{segundos}'
        return result
    
