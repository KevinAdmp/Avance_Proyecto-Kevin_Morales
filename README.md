# Sistema de Gestión de Inventario — TechNova Solutions

**Equipo:** Kevin Morales  
**Dominio:** Dominio 3 — Sistema de Gestión de Inventario  
**Fecha:** Abril 2026

---

## ¿Qué problema resuelve?

TechNova Solutions necesitaba una forma confiable de saber qué productos tiene en existencia, cuáles se están agotando y cuáles necesitan reponerse. Este sistema permite registrar productos, controlar cada entrada y salida de inventario, y generar alertas automáticas cuando el stock de un producto cae por debajo del nivel mínimo definido. De esta forma, el equipo de operaciones puede reaccionar a tiempo antes de quedarse sin mercancía.

---

## Estructura de la Base de Datos

| Tabla | Descripción | Relación |
|-------|-------------|----------|
| `productos` | Almacena el catálogo de productos con nombre, categoría, cantidad actual, precio y stock mínimo | Tabla principal |
| `movimientos` | Registra cada entrada o salida de inventario con su tipo, cantidad y fecha | FK → `productos` |
| `alertas_reposicion` | Guarda las alertas generadas automáticamente cuando el stock queda por debajo del mínimo | FK → `productos` |

---

## Rutas de la API

| Método |      Ruta      | Qué hace                                                |
|--------|----------------|---------------------------------------------------------|
| GET    | `/`            | Interfaz HTML principal del sistema                     |
| POST   | `/productos`   | Registra un nuevo producto en el inventario             |
| GET    | `/productos`   | Consulta el stock actual de todos los productos         |
| POST   | `/movimientos` | Registra una entrada o salida de inventario             |
| GET    | `/movimientos` | Consulta el historial completo de movimientos           |
| GET    | `/alertas`     | Muestra los productos con alertas de reposición activas |

---

## ¿Cuál es la tarea pesada y por qué bloquea el sistema?

La tarea pesada se encuentra en la ruta `POST /movimientos`. Cada vez que se registra una **salida** de inventario y el stock resultante queda por debajo del `stock_minimo` del producto, el sistema ejecuta un `time.sleep(7)` que simula un proceso costoso como el envío de notificaciones a proveedores, la generación de órdenes de compra automáticas o la integración con un sistema externo de logística.

El problema es que Flask, en su configuración básica, corre con un solo hilo de ejecución. Esto significa que mientras ese proceso de 7 segundos está corriendo para un usuario, todos los demás usuarios que intenten usar el sistema en ese momento tendrán que esperar en fila hasta que termine. Si diez usuarios registran salidas al mismo tiempo y todos generan alerta, el último usuario esperaría más de un minuto para recibir respuesta. En un entorno de producción real, esto se resolvería usando un sistema de colas, que ejecuta las tareas pesadas en segundo plano sin bloquear las respuestas al usuario.

---

## Cómo levantar el proyecto

```bash
# 1. Clonar el repositorio
git clone [https://github.com/KevinAdmp/Avance_Proyecto-Kevin_Morales.git]
cd equipo-Kevin_Morales

# 2. Crear las tablas en RDS
mysql -h avanceproyecto.cluster-cyxc6kunv0mo.us-east-1.rds.amazonaws.com \
      -u admin -p < schema.sql

# 3. Construir la imagen
docker build -t inventario-technova .

# 4. Correr el contenedor
docker run -d -p 5000:5000 \
  -e DB_HOST=avanceproyecto.cluster-cyxc6kunv0mo.us-east-1.rds.amazonaws.com \
  -e DB_USER=admin \
  -e DB_PASSWORD=PASSWORD \
  -e DB_NAME=inventario_db \
  inventario-technova

# 5. Abrir en navegador
http:/54.196.150.27/:5000
# la IP de la Ec2 cambia de vez en cuando


Decisiones técnicas
La base de datos se diseñó con tres tablas separadas siguiendo el principio de responsabilidad única: productos guarda el catálogo y el estado actual del stock, movimientos actúa como un log inmutable de cada operación para tener trazabilidad completa, y alertas_reposicion existe como una entidad independiente porque una alerta tiene su propio ciclo de vida (puede resolverse sin afectar el movimiento que la originó). Para el manejo de errores se optó por bloques try/except/finally en todas las rutas, garantizando que las conexiones a la base de datos siempre se cierren correctamente incluso cuando ocurre una excepción, evitando así fugas de conexiones que podrían saturar RDS. Todas las consultas SQL usan parámetros posicionales (%s) en lugar de concatenación de strings para prevenir inyección SQL. Lo más desafiante fue coordinar la actualización del stock, el registro del movimiento y la generación de la alerta dentro de una misma transacción, asegurando que si cualquier paso falla, los datos no queden en un estado inconsistente.
