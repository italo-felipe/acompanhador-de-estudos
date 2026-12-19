from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('acompanhador_de_estudos', '0002_alter_tempo_segundos'),
    ]

    operations = [
        migrations.AddField(
            model_name='materiais',
            name='concluido',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='questoes',
            name='concluido',
            field=models.BooleanField(default=False),
        ),
    ]
