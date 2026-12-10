# Atlas de estudio

Plataforma personal de estudio con ruta calendarizada (candados de dominio, repasos espaciados y exportación a tu calendario), un mapa topográfico con 16 montañas (lecciones, tarjetas, ejercicios, exámenes, cuaderno con colores, agilidad mental, letra de la ley) y una biblioteca de 107 lecturas, cursos y comunidades verificadas en OpenAlex.

- **Abrir en cel o compu:** https://andymsan.github.io/atlas-de-estudio/
  - En el cel: menú del navegador → «Agregar a pantalla de inicio» (o «Instalar app»). Funciona sin internet después de la primera visita.
  - En la compu (Chrome o Edge): ícono de instalar en la barra de direcciones.
- **Kindle:** descarga [`atlas-de-estudio.epub`](atlas-de-estudio.epub) y mándalo con *Send to Kindle* (https://www.amazon.com/sendtokindle).

El avance se guarda en cada dispositivo. Para pasarlo de uno a otro usa «Exportar respaldo» e «Importar respaldo» al final de la página.

## Actualizar

```
python herramientas/build.py ruta/al/index.html
```

Regenera `index.html`, la app instalable, los íconos y el EPUB a partir de la versión del Atlas en Claude.
