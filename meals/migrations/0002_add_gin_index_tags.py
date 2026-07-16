from django.contrib.postgres.indexes import GinIndex
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('meals', '0001_initial'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='meal',
            index=GinIndex(fields=['tags'], name='idx_meal_tags_gin'),
        ),
    ]