# Calculadora de Costos 3D

Aplicación de escritorio para Windows, escrita en **Python 3.12+ y PySide6**.
Funciona completamente offline, con controles nativos Qt Widgets y tema oscuro.
La interfaz se dibuja con QPalette y QPainter; no utiliza HTML, CSS, navegador ni servidor.

![Ejemplo de cálculo](docs/calculadora.png)

## Abrir el ejecutable

Abre `dist\CalculadoraCostos3D.exe`. No requiere instalar Python ni las dependencias.
El programa conserva la configuración en la carpeta del usuario, por lo que puedes
mover el ejecutable a otra ubicación.

## Ejecutar el código fuente

En PowerShell, dentro de la carpeta del proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\Activate.ps1
python main.py
```

Si PowerShell no permite activar el entorno, ejecútalo directamente:

```powershell
.\.venv\Scripts\python.exe main.py
```

La instalación inicial de dependencias necesita acceso a los paquetes; el uso de
la aplicación no necesita conexión. Dependencia de ejecución: `PySide6==6.11.2`.
Las pruebas usan `unittest`, incluido en Python, y `QtTest`, incluido en PySide6.

## Uso

1. Revisa **Gastos Fijos**. Los valores iniciales son: filamento $ 80.000/kg,
   energía $ 863,61/kWh, consumo 120 W, vida útil 2.880 h, mantenimiento $ 60.000,
   margen de error 8 % y recargo Mercado Libre 20 %.
2. Ingresa horas, minutos, gramos e insumos de la pieza. Los minutos van de 0 a 59;
   las horas y minutos deben ser enteros. Los gramos y los importes admiten decimales.
3. Selecciona **Minorista ×4**, **Mayorista ×3**, **Llaveros ×5** o **Personalizado**.
   El campo para escribir el multiplicador aparece al seleccionar Personalizado.
4. Presiona **CALCULAR** o **Ctrl + Enter**.
5. Usa **Copiar Resumen** para llevar el desglose y precios al portapapeles.

En los campos escribe números **sin separadores de miles**: `80000`, `863.61`
o `863,61`. Tanto el punto como la coma se interpretan como separador decimal.
Los resultados se muestran en COP, por ejemplo `$ 80.000` y `$ 863,61`.

Los campos incompletos o inválidos se marcan en rojo y se muestra un mensaje al
calcular. Cero es válido para costos, tiempo y gramos; la vida útil y el
multiplicador deben ser mayores que cero. No se admiten valores negativos.
El porcentaje de recargo puede ser mayor que 100: se aplica literalmente como
recargo. No existe un límite artificial de 24 horas de impresión.

**Limpiar Pieza** deja horas, minutos e insumos en cero y vacía los gramos;
conserva gastos fijos y opciones de ganancia. Al editar una entrada se limpia
el resumen anterior y se desactiva su copia hasta volver a calcular.

La ventana inicia en 1100 × 750 y se puede redimensionar. En tamaños pequeños,
las columnas permiten desplazamiento y el botón CALCULAR permanece accesible.

## Fórmulas y precisión

Las fórmulas implementadas son exactamente:

```text
tiempo_horas = horas + minutos / 60
costo_material = precio_kg_filamento / 1000 * gramos_filamento
costo_luz = tiempo_horas * (consumo_w / 1000) * precio_kwh
desgaste_maquina = (precio_repuestos / horas_desgaste) * tiempo_horas
costo_luz_material = costo_material + costo_luz
margen_error = costo_luz_material * (porcentaje_margen_error / 100)
costo_total = costo_material + costo_luz + desgaste_maquina + margen_error + insumos
total_cobrar = costo_total * multiplicador
precio_mercadolibre = total_cobrar * (1 + porcentaje_mercadolibre / 100)
```

El margen de error se aplica **solamente a material y luz**. Mercado Libre es
un recargo multiplicativo, tal como se solicitó.

Las entradas se leen con `Decimal` y los cálculos usan `Fraction` de la biblioteca
estándar. Esto conserva exactamente incluso divisiones periódicas, como 20/60 y
150000/2880. No se redondea ningún valor intermedio. Solo la presentación aplica
redondeo comercial a dos decimales; los centavos `,00` se omiten. Por ello, sumar
manualmente los importes ya redondeados puede producir una diferencia de un centavo
frente al costo total calculado con precisión completa.

## Ejemplo de validación

Entradas: precio/kg 15000, precio/kWh 140, consumo 120 W, desgaste 2880 h,
repuestos 150000, margen 8 %, tiempo 19 h 20 min, filamento 465 g,
insumos 0, multiplicador 4, recargo Mercado Libre 20 %.

| Resultado | COP |
| --- | ---: |
| Precio material | $ 6.975 |
| Precio luz | $ 324,80 |
| Desgaste máquina | $ 1.006,94 |
| Margen de error | $ 583,98 |
| Insumos | $ 0 |
| Costo luz y material | $ 7.299,80 |
| Costo total | $ 8.890,73 |
| Total a cobrar | $ 35.562,91 |
| Precio Mercado Libre | $ 42.675,50 |

## Configuración automática

`utils/settings.py` obtiene la ubicación mediante
`QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation)`.
Con la configuración usual de Windows será:

```text
%LOCALAPPDATA%\Calculadora3D\CalculadoraCostos3D\config.json
```

La ruta efectiva aparece al poner el cursor sobre el mensaje de guardado en el
pie de la ventana. Se guardan los siete gastos fijos y los multiplicadores,
incluido el personalizado. No se guardan horas, minutos, gramos, insumos ni
resultados de piezas. El tipo de venta inicia en Minorista.

El guardado ocurre 500 ms después de editar, al calcular y al cerrar. Los campos
inválidos conservan su último valor válido guardado. Se escribe primero un
archivo temporal y se reemplaza `config.json` de forma atómica. Si el archivo
está dañado, se conserva como `config.danado-FECHA.json` y se usan los valores
iniciales. Los problemas de lectura o escritura se informan sin cerrar la aplicación.

## Pruebas y revisión visual

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe scripts\verify_ui.py
```

La suite comprueba el ejemplo completo, precisión exacta, límites de entrada,
formato COP, multiplicadores, persistencia, recuperación ante errores, portapapeles,
limpieza, teclado y acciones de la interfaz. Las pruebas de interfaz abren
ventanas temporalmente; no modifican la configuración real.

`scripts/verify_ui.py` ejecuta la interfaz con el ejemplo, verifica sus nueve
resultados visibles y genera capturas en `docs/` de inicio, cálculo,
multiplicador personalizado, errores y ventana pequeña. Utiliza una carpeta
temporal para la configuración.

## Generar un .exe con PyInstaller

Desde Windows y en la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name CalculadoraCostos3D --icon assets\app.ico main.py
```

También puedes ejecutar `./build.ps1`, que instala las dependencias de compilación,
exige que pasen las pruebas y genera el ejecutable. Resultado:

```text
dist\CalculadoraCostos3D.exe
```

`--windowed` evita la consola y `--onefile` empaqueta Python y Qt en un archivo.
La compilación usa `PyInstaller==6.22.3`. El ejecutable sigue almacenando
la configuración en la carpeta del usuario, incluso al ejecutarlo desde una
carpeta sin permisos de escritura.

## Arquitectura

```text
main.py                 Inicio de QApplication
core/
  models.py             Entradas, resultados y validación numérica
  calculator.py         Fórmulas puras; sin dependencias de PySide6
ui/
  main_window.py        Ventana, formularios y acciones
  widgets.py            Controles nativos dibujados con QPainter
  summary.py            Desglose, precios y resumen copiable
  styles.py             Paleta y tipografía nativas
utils/
  currency.py           Formato COP y redondeo de presentación
  numbers.py            Lectura de entradas decimales
  settings.py           QStandardPaths, JSON y guardado atómico
tests/                  Pruebas de cálculo, formato, guardado e interfaz
scripts/verify_ui.py     Verificación y capturas reproducibles
assets/app.ico          Icono del ejecutable
docs/                   Capturas de la aplicación
requirements.txt        Dependencias de ejecución
requirements-build.txt  Dependencias de empaquetado
build.ps1               Compilación reproducible en Windows
```

Referencias técnicas: [QStandardPaths de Qt](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QStandardPaths.html)
y [opciones de PyInstaller](https://pyinstaller.org/en/stable/usage.html).
