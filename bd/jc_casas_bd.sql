-- =============================================================================
-- MODELO FÍSICO: SISTEMA DE PEDIDOS
-- Motor:    PostgreSQL 11 o superior (EXECUTE FUNCTION requiere PostgreSQL 11+)
-- Versión:  1.0 (2026-12-01)
--
-- ORDEN DE EJECUCIÓN
--   0. Limpieza (solo para reejecutar en una base de prueba)
--   1. Tablas
--   2. Datos base
--   3. Funciones y triggers de reglas de negocio
--   4. Triggers que impiden borrar pedidos confirmados
--   5. Función confirmar_pedido
--
-- ADVERTENCIA: la sección 0 BORRA las tablas existentes.
-- No ejecutar en una base con datos reales sin respaldo.
--
-- REGLAS DE NEGOCIO CUBIERTAS
--   - Un usuario puede ser cliente, administrador o ambos.
--   - Un menú por día, con tres categorías (principio, acompañamiento, proteína).
--   - Cada ingrediente pertenece a una sola categoría.
--   - Un almuerzo usa solo ingredientes ofrecidos en el menú de su día.
--   - Un almuerzo tiene una elección por categoría (tres en total).
--   - Los adicionales son opcionales y solo se agregan con las tres categorías completas.
--   - El precio del almuerzo y del adicional se copian al momento del pedido.
--   - Un pedido se paga con un solo método y todos son a domicilio.
--   - Al confirmar, se descuenta el inventario y se genera la comanda.
--   - Los estados siguen el orden: pendiente -> confirmado -> enviado -> entregado.
--   - Un pedido solo se cancela si está pendiente o confirmado.
--   - Un pedido confirmado no admite cambios en almuerzos ni adicionales.
--   - Un pedido confirmado no se puede borrar.
-- =============================================================================


-- =============================================================================
-- 0. LIMPIEZA (orden inverso de dependencias)
-- =============================================================================
DROP TABLE IF EXISTS Comanda               CASCADE;
DROP TABLE IF EXISTS Pedido_Estado         CASCADE;
DROP TABLE IF EXISTS Almuerzo_Adicional    CASCADE;
DROP TABLE IF EXISTS Almuerzo_Detalle      CASCADE;
DROP TABLE IF EXISTS Almuerzo              CASCADE;
DROP TABLE IF EXISTS Adicional             CASCADE;
DROP TABLE IF EXISTS Pedido                CASCADE;
DROP TABLE IF EXISTS Estado                CASCADE;
DROP TABLE IF EXISTS Metodo_Pago           CASCADE;
DROP TABLE IF EXISTS Menu_Detalle          CASCADE;
DROP TABLE IF EXISTS Menu_Categoria        CASCADE;
DROP TABLE IF EXISTS Menu                  CASCADE;
DROP TABLE IF EXISTS Ingrediente           CASCADE;
DROP TABLE IF EXISTS Categoria             CASCADE;
DROP TABLE IF EXISTS Configuracion         CASCADE;
DROP TABLE IF EXISTS Administrador         CASCADE;
DROP TABLE IF EXISTS Cliente               CASCADE;
DROP TABLE IF EXISTS Usuario               CASCADE;


-- =============================================================================
-- 1. TABLAS
-- =============================================================================

-- -----------------------------------------------------------------------------
-- USUARIOS Y ESPECIALIZACIÓN
-- -----------------------------------------------------------------------------

-- Datos de cada persona que usa el sistema.
CREATE TABLE Usuario (
    id_usuario  VARCHAR(5)   PRIMARY KEY,
    correo      VARCHAR(250) NOT NULL UNIQUE,
    contrasena  VARCHAR(255) NOT NULL,            -- guardar hash, nunca texto plano
    nombres     VARCHAR(60),
    apellidos   VARCHAR(60),
    telefono    VARCHAR(10),
    imagen      VARCHAR(255)
);

-- Especialización solapada: un Usuario puede estar en Cliente, en Administrador o en ambas.
CREATE TABLE Cliente (
    id_usuario  VARCHAR(5) PRIMARY KEY,
    FOREIGN KEY (id_usuario) REFERENCES Usuario(id_usuario)
);

CREATE TABLE Administrador (
    id_usuario  VARCHAR(5) PRIMARY KEY,
    FOREIGN KEY (id_usuario) REFERENCES Usuario(id_usuario)
);

-- -----------------------------------------------------------------------------
-- CONFIGURACIÓN (precios y costos vigentes)
-- -----------------------------------------------------------------------------
CREATE TABLE Configuracion (
    clave  VARCHAR(50)   PRIMARY KEY,             -- 'precio_almuerzo', 'costo_envio'
    valor  DECIMAL(10,2) NOT NULL
);

-- -----------------------------------------------------------------------------
-- CATEGORÍAS, INGREDIENTES Y MENÚ
-- -----------------------------------------------------------------------------
CREATE TABLE Categoria (
    id_categoria  VARCHAR(5)  PRIMARY KEY,
    nombre        VARCHAR(30) NOT NULL UNIQUE     -- principio, acompañamiento, proteína
);

CREATE TABLE Ingrediente (
    codigo               VARCHAR(10)   PRIMARY KEY,
    id_categoria         VARCHAR(5)    NOT NULL,
    nombre               VARCHAR(45)   NOT NULL,
    cantidad             DECIMAL(10,2),                   -- existencias actuales
    unidad_medida        VARCHAR(100),
    consumo_por_almuerzo DECIMAL(10,2) NOT NULL DEFAULT 1, -- cuánto se descuenta por almuerzo
    disponibilidad       BOOLEAN       NOT NULL DEFAULT TRUE,
    UNIQUE (id_categoria, codigo),                        -- requerido por la FK de Menu_Detalle
    FOREIGN KEY (id_categoria) REFERENCES Categoria(id_categoria)
);

CREATE TABLE Menu (
    id_menu           VARCHAR(5) PRIMARY KEY,
    fecha             DATE       NOT NULL UNIQUE,         -- un menú por día
    id_administrador  VARCHAR(5) NOT NULL,
    FOREIGN KEY (id_administrador) REFERENCES Administrador(id_usuario)
);

-- Categorías que tiene el menú de cada día.
CREATE TABLE Menu_Categoria (
    id_menu       VARCHAR(5) NOT NULL,
    id_categoria  VARCHAR(5) NOT NULL,
    PRIMARY KEY (id_menu, id_categoria),
    FOREIGN KEY (id_menu)      REFERENCES Menu(id_menu),
    FOREIGN KEY (id_categoria) REFERENCES Categoria(id_categoria)
);

-- Ingredientes ofrecidos cada día dentro de cada categoría.
CREATE TABLE Menu_Detalle (
    id_menu       VARCHAR(5)  NOT NULL,
    id_categoria  VARCHAR(5)  NOT NULL,
    codigo        VARCHAR(10) NOT NULL,
    PRIMARY KEY (id_menu, id_categoria, codigo),
    FOREIGN KEY (id_menu, id_categoria) REFERENCES Menu_Categoria(id_menu, id_categoria),
    FOREIGN KEY (id_categoria, codigo)  REFERENCES Ingrediente(id_categoria, codigo)
);

-- -----------------------------------------------------------------------------
-- PEDIDOS
-- -----------------------------------------------------------------------------
CREATE TABLE Metodo_Pago (
    id_metodo  VARCHAR(5)  PRIMARY KEY,
    nombre     VARCHAR(45) NOT NULL UNIQUE           -- efectivo, nequi, daviplata
);

CREATE TABLE Pedido (
    id_pedido     VARCHAR(5)    PRIMARY KEY,
    id_cliente    VARCHAR(5)    NOT NULL,
    id_metodo     VARCHAR(5)    NOT NULL,             -- se registra al crear el pedido
    costo_envio   DECIMAL(10,2) NOT NULL DEFAULT 0,   -- lo fija el trigger desde Configuracion
    precio_total  DECIMAL(12,2),                      -- se calcula en confirmar_pedido
    direccion     VARCHAR(255)  NOT NULL,             -- todos los pedidos son a domicilio
    notas         VARCHAR(255),
    FOREIGN KEY (id_cliente) REFERENCES Cliente(id_usuario),
    FOREIGN KEY (id_metodo)  REFERENCES Metodo_Pago(id_metodo)
);

CREATE TABLE Estado (
    id_estado  VARCHAR(5)   PRIMARY KEY,
    nombre     VARCHAR(100) NOT NULL UNIQUE,
    orden      SMALLINT     NOT NULL UNIQUE           -- secuencia válida; cancelado = 99
);

-- Historial de estados del pedido (atributo multivaluado).
CREATE TABLE Pedido_Estado (
    id_pedido  VARCHAR(5) NOT NULL,
    id_estado  VARCHAR(5) NOT NULL,
    fecha      TIMESTAMP  NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id_pedido, id_estado),
    FOREIGN KEY (id_pedido) REFERENCES Pedido(id_pedido),
    FOREIGN KEY (id_estado) REFERENCES Estado(id_estado)
);

-- Recibo del pedido confirmado (relación 1:1 con Pedido).
CREATE TABLE Comanda (
    id_comanda  VARCHAR(5) PRIMARY KEY,
    id_pedido   VARCHAR(5) NOT NULL UNIQUE,           -- UNIQUE = 1:1
    FOREIGN KEY (id_pedido) REFERENCES Pedido(id_pedido)
);

-- -----------------------------------------------------------------------------
-- ALMUERZOS
-- -----------------------------------------------------------------------------
CREATE TABLE Almuerzo (
    id_almuerzo      VARCHAR(5)    PRIMARY KEY,
    id_pedido        VARCHAR(5)    NOT NULL,
    id_menu          VARCHAR(5)    NOT NULL,
    precio_aplicado  DECIMAL(10,2) NOT NULL,          -- lo fija el trigger desde Configuracion
    UNIQUE (id_almuerzo, id_menu),                    -- requerido por la FK de Almuerzo_Detalle
    FOREIGN KEY (id_pedido) REFERENCES Pedido(id_pedido),
    FOREIGN KEY (id_menu)   REFERENCES Menu(id_menu)
);

-- Una elección por categoría, validada contra el menú del día.
CREATE TABLE Almuerzo_Detalle (
    id_almuerzo   VARCHAR(5)  NOT NULL,
    id_menu       VARCHAR(5)  NOT NULL,
    id_categoria  VARCHAR(5)  NOT NULL,
    codigo        VARCHAR(10) NOT NULL,
    PRIMARY KEY (id_almuerzo, id_categoria),
    FOREIGN KEY (id_almuerzo, id_menu)
        REFERENCES Almuerzo(id_almuerzo, id_menu),
    FOREIGN KEY (id_menu, id_categoria, codigo)
        REFERENCES Menu_Detalle(id_menu, id_categoria, codigo)
);

CREATE TABLE Adicional (
    id_adicional  VARCHAR(5)    PRIMARY KEY,
    nombre        VARCHAR(100)  NOT NULL,
    descripcion   VARCHAR(255)  NOT NULL,
    precio        DECIMAL(10,2) NOT NULL
);

-- Adicionales opcionales de un almuerzo (N:M).
CREATE TABLE Almuerzo_Adicional (
    id_almuerzo      VARCHAR(5)    NOT NULL,
    id_adicional     VARCHAR(5)    NOT NULL,
    precio_aplicado  DECIMAL(10,2) NOT NULL,          -- lo fija el trigger desde Adicional
    PRIMARY KEY (id_almuerzo, id_adicional),
    FOREIGN KEY (id_almuerzo)  REFERENCES Almuerzo(id_almuerzo),
    FOREIGN KEY (id_adicional) REFERENCES Adicional(id_adicional)
);


-- =============================================================================
-- 2. DATOS BASE
-- =============================================================================
INSERT INTO Configuracion (clave, valor) VALUES
    ('precio_almuerzo', 12000),
    ('costo_envio',      1500);

INSERT INTO Categoria (id_categoria, nombre) VALUES
    ('C01', 'principio'),
    ('C02', 'acompañamiento'),
    ('C03', 'proteína');

INSERT INTO Ingrediente (codigo, id_categoria, nombre) VALUES
    ('ING01', 'C01', 'arroz'),
    ('ING02', 'C01', 'frijol'),
    ('ING03', 'C01', 'alverja'),
    ('ING04', 'C02', 'ensalada'),
    ('ING05', 'C02', 'aguacate'),
    ('ING06', 'C02', 'plátano'),
    ('ING07', 'C03', 'res'),
    ('ING08', 'C03', 'cerdo'),
    ('ING09', 'C03', 'pollo');

INSERT INTO Estado (id_estado, nombre, orden) VALUES
    ('E01', 'pendiente',  1),
    ('E02', 'confirmado', 2),
    ('E03', 'enviado',    3),
    ('E04', 'entregado',  4),
    ('E05', 'cancelado', 99);

INSERT INTO Metodo_Pago (id_metodo, nombre) VALUES
    ('MP1', 'efectivo'),
    ('MP2', 'nequi'),
    ('MP3', 'daviplata');


-- =============================================================================
-- 3. FUNCIONES Y TRIGGERS DE REGLAS DE NEGOCIO
-- =============================================================================

-- -----------------------------------------------------------------------------
-- TRIGGER: trg_pedido_costo_envio
-- Tabla:    Pedido
-- Momento:  BEFORE INSERT
-- Qué hace: copia el costo de envío vigente desde Configuracion.
-- Por qué:  el recibo de cada pedido queda con el costo de su fecha,
--           aunque el costo cambie después.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_pedido_costo_envio() RETURNS trigger AS $$
BEGIN
    SELECT valor INTO NEW.costo_envio
    FROM Configuracion WHERE clave = 'costo_envio';
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_pedido_costo_envio
BEFORE INSERT ON Pedido
FOR EACH ROW EXECUTE FUNCTION fn_pedido_costo_envio();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_before_insert
-- Tabla:    Almuerzo
-- Momento:  BEFORE INSERT
-- Qué hace:
--   1. Bloquea la fila del pedido (FOR UPDATE) para que dos procesos
--      no modifiquen el mismo pedido a la vez.
--   2. Rechaza el almuerzo si el pedido ya fue confirmado (tiene Comanda).
--   3. Copia el precio vigente del almuerzo desde Configuracion.
-- Errores: "El pedido ... ya fue confirmado"
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_before_insert() RETURNS trigger AS $$
BEGIN
    PERFORM 1 FROM Pedido WHERE id_pedido = NEW.id_pedido FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = NEW.id_pedido) THEN
        RAISE EXCEPTION 'El pedido % ya fue confirmado', NEW.id_pedido;
    END IF;

    SELECT valor INTO NEW.precio_aplicado
    FROM Configuracion WHERE clave = 'precio_almuerzo';
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_before_insert
BEFORE INSERT ON Almuerzo
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_before_insert();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_detalle_before_write
-- Tabla:    Almuerzo_Detalle
-- Momento:  BEFORE INSERT OR UPDATE
-- Qué hace:
--   1. Bloquea pedido y almuerzo, en ese orden (evita deadlocks).
--   2. Rechaza el cambio si el pedido ya fue confirmado.
--   3. Rechaza el ingrediente si su disponibilidad es FALSE.
-- Errores: "ya fue confirmado", "no está disponible"
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_detalle_before_write() RETURNS trigger AS $$
DECLARE
    v_pedido VARCHAR(5);
    v_disp   BOOLEAN;
BEGIN
    SELECT id_pedido INTO v_pedido
    FROM Almuerzo WHERE id_almuerzo = NEW.id_almuerzo;

    PERFORM 1 FROM Pedido   WHERE id_pedido   = v_pedido         FOR UPDATE;
    PERFORM 1 FROM Almuerzo WHERE id_almuerzo = NEW.id_almuerzo  FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = v_pedido) THEN
        RAISE EXCEPTION 'El pedido % ya fue confirmado', v_pedido;
    END IF;

    SELECT disponibilidad INTO v_disp
    FROM Ingrediente WHERE codigo = NEW.codigo;

    IF NOT v_disp THEN
        RAISE EXCEPTION 'El ingrediente % no está disponible', NEW.codigo;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_detalle_before_write
BEFORE INSERT OR UPDATE ON Almuerzo_Detalle
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_detalle_before_write();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_adicional_before_insert
-- Tabla:    Almuerzo_Adicional
-- Momento:  BEFORE INSERT
-- Qué hace:
--   1. Bloquea pedido y almuerzo.
--   2. Rechaza si el pedido ya fue confirmado.
--   3. Exige que el almuerzo tenga sus tres categorías elegidas.
--      El adicional es opcional, pero solo se agrega después de la estructura.
--   4. Copia el precio del adicional desde la tabla Adicional.
-- Errores: "ya fue confirmado", "debe tener las tres categorías"
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_adicional_before_insert() RETURNS trigger AS $$
DECLARE
    v_pedido   VARCHAR(5);
    v_detalles INT;
BEGIN
    SELECT id_pedido INTO v_pedido
    FROM Almuerzo WHERE id_almuerzo = NEW.id_almuerzo;

    PERFORM 1 FROM Pedido   WHERE id_pedido   = v_pedido         FOR UPDATE;
    PERFORM 1 FROM Almuerzo WHERE id_almuerzo = NEW.id_almuerzo FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = v_pedido) THEN
        RAISE EXCEPTION 'El pedido % ya fue confirmado', v_pedido;
    END IF;

    SELECT COUNT(*) INTO v_detalles
    FROM Almuerzo_Detalle WHERE id_almuerzo = NEW.id_almuerzo;

    IF v_detalles < 3 THEN
        RAISE EXCEPTION 'El almuerzo debe tener las tres categorías antes de agregar adicionales';
    END IF;

    SELECT precio INTO NEW.precio_aplicado
    FROM Adicional WHERE id_adicional = NEW.id_adicional;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_adicional_before_insert
BEFORE INSERT ON Almuerzo_Adicional
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_adicional_before_insert();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_pedido_estado_before_insert
-- Tabla:    Pedido_Estado
-- Momento:  BEFORE INSERT
-- Qué hace:
--   1. Bloquea el pedido (FOR UPDATE). Dos cambios simultáneos se
--      ejecutan uno después del otro.
--   2. Un pedido cancelado (orden 99) no admite más estados.
--   3. Cancelar (99) solo se permite desde pendiente (1) o confirmado (2).
--   4. Cualquier otro estado debe ser exactamente el siguiente en la
--      secuencia (orden actual + 1).
--   5. Para marcar "confirmado" (orden 2), el pedido debe tener método de pago.
-- Errores: "cancelado y no admite", "Solo se puede cancelar",
--          "Estado fuera de orden", "no tiene método de pago"
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_pedido_estado_before_insert() RETURNS trigger AS $$
DECLARE
    v_nuevo  SMALLINT;
    v_actual SMALLINT;
    v_metodo VARCHAR(5);
BEGIN
    PERFORM 1 FROM Pedido WHERE id_pedido = NEW.id_pedido FOR UPDATE;

    SELECT orden INTO v_nuevo FROM Estado WHERE id_estado = NEW.id_estado;

    SELECT COALESCE(MAX(e.orden), 0) INTO v_actual
    FROM Pedido_Estado pe
    JOIN Estado e ON e.id_estado = pe.id_estado
    WHERE pe.id_pedido = NEW.id_pedido;

    IF v_actual = 99 THEN
        RAISE EXCEPTION 'El pedido % está cancelado y no admite nuevos estados', NEW.id_pedido;
    END IF;

    IF v_nuevo = 99 THEN
        IF v_actual NOT IN (1, 2) THEN
            RAISE EXCEPTION 'Solo se puede cancelar un pedido pendiente o confirmado';
        END IF;
    ELSIF v_nuevo <> v_actual + 1 THEN
        RAISE EXCEPTION 'Estado fuera de orden: se esperaba el orden %', v_actual + 1;
    END IF;

    IF v_nuevo = 2 THEN
        SELECT id_metodo INTO v_metodo FROM Pedido WHERE id_pedido = NEW.id_pedido;
        IF v_metodo IS NULL THEN
            RAISE EXCEPTION 'El pedido % no tiene método de pago registrado', NEW.id_pedido;
        END IF;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_pedido_estado_before_insert
BEFORE INSERT ON Pedido_Estado
FOR EACH ROW EXECUTE FUNCTION fn_pedido_estado_before_insert();

-- Todo pedido nuevo empieza en pendiente; confirmar_pedido lo pasa a confirmado.
CREATE OR REPLACE FUNCTION fn_pedido_estado_inicial() RETURNS trigger AS $$
BEGIN
    INSERT INTO Pedido_Estado (id_pedido, id_estado) VALUES (NEW.id_pedido, 'E01');
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_pedido_estado_inicial
AFTER INSERT ON Pedido
FOR EACH ROW EXECUTE FUNCTION fn_pedido_estado_inicial();


-- =============================================================================
-- 4. TRIGGERS QUE IMPIDEN BORRAR PEDIDOS CONFIRMADOS
--
-- Un pedido está confirmado cuando tiene fila en Comanda.
-- Cada tabla de la cadena tiene su propio trigger BEFORE DELETE, que:
--   - Busca el pedido al que pertenece la fila.
--   - Bloquea ese pedido (FOR UPDATE) para que no se confirme en paralelo.
--   - Si el pedido tiene Comanda, lanza error y la operación se cancela.
--   - Si no, devuelve OLD y el borrado continúa.
--
-- Nota: Comanda, Pedido_Estado, Almuerzo_Detalle y Almuerzo_Adicional
-- ya tienen FK hacia su padre, así que PostgreSQL impide borrar un padre
-- que tenga hijos. Los triggers agregan el mensaje claro y la protección
-- explícita para pedidos confirmados.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- TRIGGER: trg_pedido_bloquear_borrado
-- Tabla:    Pedido
-- Momento:  BEFORE DELETE
-- Qué hace: rechaza el borrado si el pedido ya tiene Comanda.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_pedido_bloquear_borrado() RETURNS trigger AS $$
BEGIN
    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = OLD.id_pedido) THEN
        RAISE EXCEPTION 'No se puede borrar el pedido % porque ya fue confirmado', OLD.id_pedido;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_pedido_bloquear_borrado
BEFORE DELETE ON Pedido
FOR EACH ROW EXECUTE FUNCTION fn_pedido_bloquear_borrado();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_bloquear_borrado
-- Tabla:    Almuerzo
-- Momento:  BEFORE DELETE
-- Qué hace: bloquea el pedido, y rechaza el borrado si está confirmado.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_bloquear_borrado() RETURNS trigger AS $$
BEGIN
    PERFORM 1 FROM Pedido WHERE id_pedido = OLD.id_pedido FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = OLD.id_pedido) THEN
        RAISE EXCEPTION 'No se puede borrar el almuerzo % porque su pedido ya fue confirmado', OLD.id_almuerzo;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_bloquear_borrado
BEFORE DELETE ON Almuerzo
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_bloquear_borrado();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_detalle_bloquear_borrado
-- Tabla:    Almuerzo_Detalle
-- Momento:  BEFORE DELETE
-- Qué hace: obtiene el pedido del almuerzo, lo bloquea y rechaza el
--           borrado si está confirmado.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_detalle_bloquear_borrado() RETURNS trigger AS $$
DECLARE
    v_pedido VARCHAR(5);
BEGIN
    SELECT id_pedido INTO v_pedido
    FROM Almuerzo WHERE id_almuerzo = OLD.id_almuerzo;

    PERFORM 1 FROM Pedido WHERE id_pedido = v_pedido FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = v_pedido) THEN
        RAISE EXCEPTION 'No se puede modificar el almuerzo % porque el pedido % ya fue confirmado', OLD.id_almuerzo, v_pedido;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_detalle_bloquear_borrado
BEFORE DELETE ON Almuerzo_Detalle
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_detalle_bloquear_borrado();


-- -----------------------------------------------------------------------------
-- TRIGGER: trg_almuerzo_adicional_bloquear_borrado
-- Tabla:    Almuerzo_Adicional
-- Momento:  BEFORE DELETE
-- Qué hace: igual que el anterior, para adicionales.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_almuerzo_adicional_bloquear_borrado() RETURNS trigger AS $$
DECLARE
    v_pedido VARCHAR(5);
BEGIN
    SELECT id_pedido INTO v_pedido
    FROM Almuerzo WHERE id_almuerzo = OLD.id_almuerzo;

    PERFORM 1 FROM Pedido WHERE id_pedido = v_pedido FOR UPDATE;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = v_pedido) THEN
        RAISE EXCEPTION 'No se puede quitar el adicional del almuerzo % porque el pedido % ya fue confirmado', OLD.id_almuerzo, v_pedido;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_almuerzo_adicional_bloquear_borrado
BEFORE DELETE ON Almuerzo_Adicional
FOR EACH ROW EXECUTE FUNCTION fn_almuerzo_adicional_bloquear_borrado();


-- =============================================================================
-- 5. CONFIRMAR PEDIDO
--
-- Qué hace, en una sola transacción:
--   1. Bloquea el pedido. Si no existe o ya fue confirmado, lanza error.
--   2. Verifica que tenga almuerzos y que cada uno tenga 3 categorías.
--   3. Descuenta del inventario la cantidad consumida por cada ingrediente.
--      Si alguno no tiene existencias suficientes, todo se revierte.
--   4. Calcula el total: almuerzos + adicionales + envío.
--   5. Guarda precio_total, genera la Comanda y registra el estado "confirmado".
--
-- Uso:    SELECT confirmar_pedido('P001', 'C001');
-- Retorna: el total calculado.
-- =============================================================================
CREATE OR REPLACE FUNCTION confirmar_pedido(
    p_id_pedido  VARCHAR(5),
    p_id_comanda VARCHAR(5)
) RETURNS DECIMAL(12,2) AS $$
DECLARE
    v_n_almuerzos INT;
    v_incompletos INT;
    v_almuerzos   DECIMAL(12,2);
    v_adicionales DECIMAL(12,2);
    v_envio       DECIMAL(10,2);
    v_total       DECIMAL(12,2);
    r             RECORD;
BEGIN
    PERFORM 1 FROM Pedido WHERE id_pedido = p_id_pedido FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'El pedido % no existe', p_id_pedido;
    END IF;

    IF EXISTS (SELECT 1 FROM Comanda WHERE id_pedido = p_id_pedido) THEN
        RAISE EXCEPTION 'El pedido % ya fue confirmado', p_id_pedido;
    END IF;

    SELECT COUNT(*) INTO v_n_almuerzos
    FROM Almuerzo WHERE id_pedido = p_id_pedido;

    IF v_n_almuerzos = 0 THEN
        RAISE EXCEPTION 'El pedido no tiene almuerzos';
    END IF;

    SELECT COUNT(*) INTO v_incompletos
    FROM Almuerzo a
    WHERE a.id_pedido = p_id_pedido
      AND (SELECT COUNT(*) FROM Almuerzo_Detalle ad
           WHERE ad.id_almuerzo = a.id_almuerzo) <> 3;

    IF v_incompletos > 0 THEN
        RAISE EXCEPTION 'Hay % almuerzo(s) sin las tres categorías', v_incompletos;
    END IF;

    -- Descuento de inventario: una actualización por ingrediente.
    -- UPDATE ... WHERE cantidad >= total es atómico: si no hay existencias,
    -- no actualiza ninguna fila y se lanza el error.
    FOR r IN
        SELECT i.codigo,
               i.consumo_por_almuerzo * COUNT(*) AS total
        FROM Almuerzo_Detalle ad
        JOIN Almuerzo a    ON a.id_almuerzo = ad.id_almuerzo
        JOIN Ingrediente i ON i.codigo      = ad.codigo
        WHERE a.id_pedido = p_id_pedido
        GROUP BY i.codigo, i.consumo_por_almuerzo
    LOOP
        UPDATE Ingrediente
        SET cantidad = cantidad - r.total
        WHERE codigo = r.codigo AND cantidad >= r.total;

        IF NOT FOUND THEN
            RAISE EXCEPTION 'No hay existencias suficientes del ingrediente %', r.codigo;
        END IF;
    END LOOP;

    SELECT COALESCE(SUM(a.precio_aplicado), 0) INTO v_almuerzos
    FROM Almuerzo a WHERE a.id_pedido = p_id_pedido;

    SELECT COALESCE(SUM(aa.precio_aplicado), 0) INTO v_adicionales
    FROM Almuerzo_Adicional aa
    JOIN Almuerzo a ON a.id_almuerzo = aa.id_almuerzo
    WHERE a.id_pedido = p_id_pedido;

    SELECT costo_envio INTO v_envio
    FROM Pedido WHERE id_pedido = p_id_pedido;

    v_total := v_almuerzos + v_adicionales + v_envio;

    UPDATE Pedido SET precio_total = v_total WHERE id_pedido = p_id_pedido;

    INSERT INTO Comanda (id_comanda, id_pedido) VALUES (p_id_comanda, p_id_pedido);

    INSERT INTO Pedido_Estado (id_pedido, id_estado) VALUES (p_id_pedido, 'E02');

    RETURN v_total;
END;
$$ LANGUAGE plpgsql;


-- =============================================================================
-- FIN DEL MODELO FÍSICO
-- =============================================================================
