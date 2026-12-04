from django.db import migrations


def agregar_claves_compuestas(apps, schema_editor):
    """Añade al esquema PostgreSQL las FKs compuestas definidas por bd/."""
    if schema_editor.connection.vendor != "postgresql":
        return

    schema_editor.execute(
        "ALTER TABLE menu_detalle "
        "ADD CONSTRAINT fk_menu_detalle_menu_categoria "
        "FOREIGN KEY (menu_id, categoria_id) "
        "REFERENCES menu_categoria (menu_id, categoria_id)"
    )
    schema_editor.execute(
        "ALTER TABLE menu_detalle "
        "ADD CONSTRAINT fk_menu_detalle_categoria_ingrediente "
        "FOREIGN KEY (categoria_id, ingrediente_id) "
        "REFERENCES ingrediente (categoria_id, id)"
    )


def quitar_claves_compuestas(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    schema_editor.execute(
        "ALTER TABLE menu_detalle DROP CONSTRAINT IF EXISTS fk_menu_detalle_categoria_ingrediente"
    )
    schema_editor.execute(
        "ALTER TABLE menu_detalle DROP CONSTRAINT IF EXISTS fk_menu_detalle_menu_categoria"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0005_ingrediente_uq_ingrediente_categoria_id"),
    ]

    operations = [
        # Django 5.2 no crea FKs ORM que apunten a más de una columna.
        migrations.RunPython(agregar_claves_compuestas, quitar_claves_compuestas),
    ]
