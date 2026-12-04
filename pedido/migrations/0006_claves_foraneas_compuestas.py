from django.db import migrations


def agregar_claves_compuestas(apps, schema_editor):
    """Impide guardar detalles con menú o selección ajenos al almuerzo."""
    if schema_editor.connection.vendor != "postgresql":
        return

    schema_editor.execute(
        "ALTER TABLE almuerzo_detalle "
        "ADD CONSTRAINT fk_almuerzo_detalle_almuerzo_menu "
        "FOREIGN KEY (almuerzo_id, menu_id) "
        "REFERENCES almuerzo (id, menu_id)"
    )
    schema_editor.execute(
        "ALTER TABLE almuerzo_detalle "
        "ADD CONSTRAINT fk_almuerzo_detalle_menu_seleccion "
        "FOREIGN KEY (menu_id, categoria_id, ingrediente_id) "
        "REFERENCES menu_detalle (menu_id, categoria_id, ingrediente_id)"
    )


def quitar_claves_compuestas(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    schema_editor.execute(
        "ALTER TABLE almuerzo_detalle DROP CONSTRAINT IF EXISTS fk_almuerzo_detalle_menu_seleccion"
    )
    schema_editor.execute(
        "ALTER TABLE almuerzo_detalle DROP CONSTRAINT IF EXISTS fk_almuerzo_detalle_almuerzo_menu"
    )


class Migration(migrations.Migration):
    dependencies = [
        ("menu", "0006_claves_foraneas_compuestas"),
        ("pedido", "0005_almuerzo_uq_almuerzo_id_menu"),
    ]

    operations = [
        # La FK lógica se documenta en los modelos; esta migración la hace efectiva en PostgreSQL.
        migrations.RunPython(agregar_claves_compuestas, quitar_claves_compuestas),
    ]
