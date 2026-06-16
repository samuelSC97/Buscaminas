# Buscaminas — TDD Project

Laboratorio 09: Test-Driven Development  
Universidad Católica de Santa María — Ingeniería de Sistemas  
Autor: Sucasaire Cueva Arnold Samuel (2023706451)

## Estructura

```
buscaminas/
├── src/
│   ├── models.py   # Lógica pura del tablero (sin GUI)
│   └── main.py     # Interfaz gráfica con pygame-ce
├── tests/
│   └── test_core.py  # 30 pruebas unitarias (TDD)
├── requirements.txt
└── README.md
```

## Requisitos

- Python 3.11+
- pygame-ce
- pytest

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecutar el juego

```bash
python src/main.py
```

## Ejecutar las pruebas

```bash
pytest tests/ -v
```

## Controles

| Acción | Control |
|--------|---------|
| Revelar casilla | Clic izquierdo |
| Colocar/quitar bandera | Clic derecho |
| Reiniciar | R o clic en cabecera |
| Salir | ESC |

## Ciclo TDD aplicado

Cada funcionalidad siguió el ciclo **Red → Green → Refactor**:

1. **RED** — Se escribe la prueba. Falla porque el código no existe.
2. **GREEN** — Se escribe el código mínimo para que la prueba pase.
3. **REFACTOR** — Se limpia el código sin romper ninguna prueba.

## Cobertura

30 pruebas cubren los 7 requisitos funcionales (RF01–RF07):
- Creación del tablero
- Revelar casilla segura (RF02)
- Flood fill / revelado en cadena (RF03)
- Conteo de minas adyacentes (RF04)
- Condición de derrota (RF05)
- Condición de victoria (RF06)
- Bandera / toggle (RF02)
- Casos borde (posiciones inválidas, primer clic seguro)
