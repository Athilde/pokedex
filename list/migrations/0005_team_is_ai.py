from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("list", "0004_battle_battlepokemon_battleturn"),
    ]

    operations = [
        migrations.AddField(
            model_name="team",
            name="is_ai",
            field=models.BooleanField(default=False),
        ),
    ]
