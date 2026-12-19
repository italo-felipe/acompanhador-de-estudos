from django.db import models

class Assuntos(models.Model):
    titulo = models.CharField(max_length=100)

    @property
    def finalizado(self):
        materiais = self.materiais_set.values_list("concluido", flat=True)
        questoes = self.questoes_set.values_list("concluido", flat=True)
        estados = materiais.union(questoes)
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
    titulo = models.CharField(max_length=100)
    link = models.CharField(max_length=100)

    assunto = models.ForeignKey(Assuntos, on_delete=models.CASCADE)
    concluido = models.BooleanField(default=False)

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
    
