// Filtro de platos por categoría en el catálogo (Catalogo/menus.html)

// 1. Seleccionamos los botones y las tarjetas de platos
const botones = document.querySelectorAll('.filtro');
const platos = document.querySelectorAll('.seccion');   // cada sección lleva su clase cat-CATEGORIA

// 2. A cada botón le ponemos un "escuchador" de clic
botones.forEach(boton => {
  boton.addEventListener('click', () => {
    const categoria = boton.value;   // PRIMERO, SEGUNDO, POSTRE, BEBIDA o TODOS

    // 3. Marcamos el botón pulsado y desmarcamos el resto
    botones.forEach(b => b.classList.remove('activo'));
    boton.classList.add('activo');

    // 4. Enseñamos o escondemos cada tarjeta
    platos.forEach(plato => {
      if (categoria === 'TODOS' || plato.classList.contains('cat-' + categoria)) {
        plato.classList.remove('oculto');
      } else {
        plato.classList.add('oculto');
      }
    });

    // Aplicamos también la búsqueda al cambiar de categoría.
    buscarPlatos();
  });
});

// Buscador de platos
const buscador = document.querySelector('#buscar-plato');
const mensajeVacio = document.querySelector('#sin-resultados');

// Permite buscar sin distinguir mayúsculas ni tildes.
function normalizar(texto) {
  return texto.trim().toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
}

function buscarPlatos() {
  const busqueda = normalizar(buscador.value);
  const categoria = document.querySelector('.filtro.activo').value;
  let totalVisibles = 0;

  platos.forEach(seccion => {
    const coincideCategoria =
      categoria === 'TODOS' ||
      seccion.classList.contains('cat-' + categoria);

    let visibles = 0;

    seccion.querySelectorAll('.plato').forEach(plato => {
      const nombre = plato.querySelector('.plato-nombre').textContent;
      const mostrar =
        coincideCategoria &&
        normalizar(nombre).includes(busqueda);

      plato.classList.toggle('oculto', !mostrar);

      if (mostrar) {
        visibles++;
      }
    });

    // Ocultamos las secciones sin coincidencias durante la búsqueda.
    seccion.classList.toggle(
      'oculto',
      !coincideCategoria || (busqueda !== '' && visibles === 0)
    );

    totalVisibles += visibles;
  });

  mensajeVacio.classList.toggle(
    'oculto',
    busqueda === '' || totalVisibles > 0
  );
}

// Actualizamos los resultados mientras se escribe.
buscador.addEventListener('input', buscarPlatos);
buscarPlatos();