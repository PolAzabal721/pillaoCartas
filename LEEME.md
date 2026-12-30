# Pillao Tecno (prototipo)

Comparador de consolas, móviles, auriculares y relojes de segunda mano. Guardado el 30-dic-2026. **No está publicado en ninguna web**: es un prototipo que se abre en el navegador.

- **Empieza por aquí:** `prototipo/pillao-tecno.html` (la mezcla elegida: estructura del diseño 1 con el 3D del 2). Los otros dos archivos son las versiones anteriores.
- 68 modelos y unas 4.000 ofertas reales del 28-dic-2026 (precios fijos de ese día, no se actualizan).
- `codigo/`: `mezcla.html` (página), `comun-m.js` y `comun.css` (lógica y estilo compartidos), `monta4.py` (lo junta todo en un archivo), `modelos.mjs` (lista de modelos), `cruza.py` y `ofertas.py` (casan cada oferta con su modelo y quitan accesorios y averiados), `alfa.py` (recorte de las fotos).
- `datos/`: ofertas ya casadas y fotos recortadas. `letras/`: tipografías. `capturas/`: móvil y ordenador.
- «Lo normal» es la mitad central de los precios pedidos (ni el cuarto más barato ni el más caro).
- Las rutas de los programas apuntan a la carpeta donde se hizo; hay que cambiarlas para volver a montarlo.
- La lectura de las tiendas no está aquí porque usa piezas privadas: está en la rama `tecno-datos` del repositorio privado de Pillao Juegos.

Pendiente si se monta de verdad: repositorio propio, actualizar precios solo, más tiendas y comprobar el botón de Wallapop.
